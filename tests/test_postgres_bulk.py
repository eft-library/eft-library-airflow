from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins"))
from custom_module.postgres_bulk import execute_values


class PostgresBulkTests(unittest.TestCase):
    def test_batches_bind_values_without_driver_specific_cursor_methods(self):
        cursor = MagicMock(spec=["execute"])
        rows = iter([("a", "한글"), ("b", None), ("c", "O'Brien")])
        execute_values(cursor, "INSERT INTO t VALUES %s ON CONFLICT DO NOTHING", rows, page_size=2)
        self.assertEqual(cursor.execute.call_args_list, [
            call("INSERT INTO t VALUES (%s, %s), (%s, %s) ON CONFLICT DO NOTHING",
                 ("a", "한글", "b", None)),
            call("INSERT INTO t VALUES (%s, %s) ON CONFLICT DO NOTHING", ("c", "O'Brien")),
        ])

    def test_json_template_and_empty_input(self):
        cursor = MagicMock(spec=["execute"])
        sql = "UPDATE t SET data = v.data FROM (VALUES %s) AS v(id, data) WHERE t.id = v.id"
        execute_values(cursor, sql, [], template="(%s, %s::jsonb)")
        cursor.execute.assert_not_called()
        execute_values(cursor, sql, [("a", "{}")], template="(%s, %s::jsonb)")
        cursor.execute.assert_called_once_with(sql.replace("%s", "(%s, %s::jsonb)"), ("a", "{}"))
