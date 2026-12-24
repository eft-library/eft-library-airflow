"""Short-lived sharing of scheduled reference-data requests across workers."""

import fcntl
import json
import logging
import os
from pathlib import Path
import tempfile
import time


CACHE_DIR = Path("/opt/airflow/tmp/reference-api-cache")
CACHE_TTL_SECONDS = 30 * 60
REFERENCE_ENDPOINTS = {"maps", "tasks", "crafts"}
logger = logging.getLogger(__name__)


def scheduled_reference_request(path, fetch):
    """Share reference data only during scheduled runs; manual runs fetch live."""
    mode, _, endpoint = path.partition("/")
    if mode != "regular" or endpoint.split("_", 1)[0] not in REFERENCE_ENDPOINTS:
        return fetch(path)

    try:
        from airflow.sdk import get_current_context
        context = get_current_context()
        dag_run = context.get("dag_run")
    except (ImportError, RuntimeError):
        return fetch(path)
    if getattr(dag_run, "run_type", None) != "scheduled":
        return fetch(path)

    attempt = getattr(context.get("ti"), "try_number", 1)
    return cached_request(path, fetch, refresh=attempt > 1)


def _cacheable(path, payload):
    if not isinstance(payload, dict):
        return False
    data = payload.get("data")
    endpoint = path.split("/", 1)[1]
    if endpoint == "maps":
        return isinstance(data, dict) and all(
            isinstance(data.get(key), dict) and data[key] for key in ("maps", "mobs")
        )
    if endpoint == "tasks":
        return isinstance(data, dict) and all(
            isinstance(data.get(key), dict) and data[key]
            for key in ("tasks", "questItems", "achievements")
        )
    if endpoint == "crafts":
        return isinstance(data, list) and bool(data)
    return isinstance(data, dict) and bool(data)


def cached_request(path, fetch, *, refresh=False):
    filename = path.replace("/", "_")
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        lock = (CACHE_DIR / f"{filename}.lock").open("a")
    except OSError:
        logger.warning("Reference API cache unavailable for %s", path)
        return fetch(path)

    with lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
        except OSError:
            return fetch(path)

        cache_file = CACHE_DIR / f"{filename}.json"
        try:
            age = time.time() - cache_file.stat().st_mtime
            if not refresh and 0 <= age < CACHE_TTL_SECONDS:
                with cache_file.open(encoding="utf-8") as stream:
                    payload = json.load(stream)
                if _cacheable(path, payload):
                    logger.info("Reference API cache hit: %s", path)
                    return payload
        except (OSError, ValueError):
            pass

        payload = fetch(path)
        if not _cacheable(path, payload):
            return payload

        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=CACHE_DIR, delete=False
            ) as stream:
                temporary_path = Path(stream.name)
                json.dump(payload, stream, ensure_ascii=False, separators=(",", ":"))
            os.replace(temporary_path, cache_file)
        except OSError:
            logger.warning("Could not save reference API cache for %s", path)
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    logger.warning("Could not remove temporary cache for %s", path)
        return payload
