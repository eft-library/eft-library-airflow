from pathlib import Path
import os
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins"))
from custom_module import reference_api_cache as cache


class ReferenceApiCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache_dir = Path(self.temp.name)
        directory = patch.object(cache, "CACHE_DIR", self.cache_dir)
        directory.start()
        self.addCleanup(directory.stop)
        self.fetch = MagicMock(return_value={"data": {"maps": {"a": 1}, "mobs": {"a": 1},
                                             "tasks": {"a": 1}, "questItems": {"a": 1},
                                             "achievements": {"a": 1}}})

    def test_reuses_fresh_response_and_refetches_expired_response(self):
        path = "regular/maps"
        self.assertEqual(cache.cached_request(path, self.fetch), self.fetch.return_value)
        self.assertEqual(cache.cached_request(path, self.fetch), self.fetch.return_value)
        self.fetch.assert_called_once_with(path)
        old = time.time() - cache.CACHE_TTL_SECONDS - 1
        os.utime(self.cache_dir / "regular_maps.json", (old, old))
        cache.cached_request(path, self.fetch)
        self.assertEqual(self.fetch.call_count, 2)

    def test_retry_refreshes_and_partial_response_is_not_cached(self):
        path = "regular/maps"
        cache.cached_request(path, self.fetch)
        self.fetch.return_value = {"data": {"maps": {"b": 1}, "mobs": {"b": 1}}}
        self.assertEqual(cache.cached_request(path, self.fetch, refresh=True), self.fetch.return_value)
        self.assertEqual(cache.cached_request(path, self.fetch), self.fetch.return_value)
        self.fetch.assert_called_with(path)
        self.assertEqual(self.fetch.call_count, 2)

        self.fetch.return_value = {"data": {"tasks": {}}}
        cache.cached_request("regular/tasks", self.fetch)
        self.assertFalse((self.cache_dir / "regular_tasks.json").exists())

    def test_corrupt_response_is_refetched_and_failure_propagates(self):
        (self.cache_dir / "regular_tasks.json").write_text("invalid")
        self.fetch.side_effect = RuntimeError("API failed")
        with self.assertRaisesRegex(RuntimeError, "API failed"):
            cache.cached_request("regular/tasks", self.fetch)

    def test_only_scheduled_reference_data_is_cached(self):
        sdk = types.ModuleType("airflow.sdk")
        sdk.get_current_context = MagicMock(return_value={
            "dag_run": types.SimpleNamespace(run_type="scheduled")
        })
        with patch.dict(sys.modules, {"airflow.sdk": sdk}):
            for _ in range(2):
                cache.scheduled_reference_request("regular/tasks", self.fetch)
                cache.scheduled_reference_request("regular/items", self.fetch)
                cache.scheduled_reference_request("pvp-season/season", self.fetch)
            sdk.get_current_context.return_value["dag_run"].run_type = "manual"
            cache.scheduled_reference_request("regular/tasks", self.fetch)
        self.assertEqual(self.fetch.call_count, 6)


if __name__ == "__main__":
    unittest.main()
