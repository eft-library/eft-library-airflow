"""Validate and collect regular-mode achievements before writing to PostgreSQL."""

from contextlib import closing
from decimal import Decimal
from html import escape
import logging
import re

from custom_module.queries.achievement import UPSERT_ACHIEVEMENTS
from custom_module.tarkov_json_api import _request_json

LOGGER = logging.getLogger(__name__)
LANGUAGES = ("en", "ko", "ja")


def _text(value, field):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Invalid achievement {field}")
    return value if value.strip() else None


def _percent(value, field):
    if value is None:
        return None
    if type(value) not in (int, float):
        raise ValueError(f"Invalid achievement {field}")
    result = Decimal(str(value))
    if not result.is_finite() or not 0 <= result <= 100:
        raise ValueError(f"Invalid achievement {field}")
    return result


def fetch_achievement_rows():
    achievements = _request_json("regular/tasks")["data"].get("achievements")
    if not isinstance(achievements, dict) or not achievements:
        raise ValueError("Empty or invalid regular achievements snapshot")

    translations = {}
    for lang in LANGUAGES:
        translation = _request_json(f"regular/tasks_{lang}")["data"]
        if not isinstance(translation, dict) or not translation:
            raise ValueError(f"Invalid achievement translation payload for {lang}")
        translations[lang] = translation

    rows = []
    for achievement_id, entry in achievements.items():
        if (
            not re.fullmatch(r"[A-Za-z0-9_-]+", achievement_id)
            or not isinstance(entry, dict)
            or entry.get("id") != achievement_id
        ):
            raise ValueError(f"Invalid achievement ID: {achievement_id!r}")
        hidden = entry.get("hidden")
        if hidden is not None and type(hidden) is not bool:
            raise ValueError(f"Invalid achievement hidden flag: {achievement_id}")
        localized = []
        for field in ("name", "description"):
            translation_key = _text(entry.get(field), field)
            localized.extend(
                _text(translations[lang].get(translation_key), f"{field}_{lang}")
                for lang in LANGUAGES
            )
        rows.append((
            achievement_id,
            _text(entry.get("normalizedName"), "normalizedName"),
            *localized,
            hidden,
            _text(entry.get("side"), "side"),
            _text(entry.get("normalizedSide"), "normalizedSide"),
            _text(entry.get("rarity"), "rarity"),
            _text(entry.get("normalizedRarity"), "normalizedRarity"),
            _percent(entry.get("playersCompletedPercent"), "playersCompletedPercent"),
            _percent(entry.get("adjustedPlayersCompletedPercent"), "adjustedPlayersCompletedPercent"),
            f"https://assets.tarkov.dev/achievement-{achievement_id}-icon.webp",
        ))
    return rows


def achievement_change_html(previous_ids, current_ids):
    if previous_ids is None:
        return None
    previous = set(previous_ids)
    current = set(current_ids)
    if previous == current:
        return None

    added = ", ".join(sorted(current - previous))
    missing = ", ".join(sorted(previous - current))
    return (
        f"<p>업적 수 {len(previous)}개 → {len(current)}개</p>"
        f"<p>추가 ID {escape(added) if added else '없음'}</p>"
        f"<p>누락 ID {escape(missing) if missing else '없음'}</p>"
    )


def persist_achievement_rows(cursor, rows, execute_values):
    current_ids = {row[0] for row in rows}
    cursor.execute("SELECT id FROM achievements")
    missing = {row[0] for row in cursor.fetchall()} - current_ids
    if missing:
        LOGGER.warning("Achievement IDs absent from the source and kept in DB: %s",
                       ", ".join(sorted(missing)))
    execute_values(cursor, UPSERT_ACHIEVEMENTS, rows, page_size=500)


def collect_achievements(postgres_conn_id, **context):
    from airflow.providers.postgres.hooks.postgres import PostgresHook
    from custom_module.postgres_bulk import execute_values

    rows = fetch_achievement_rows()
    current_ids = sorted(row[0] for row in rows)
    ti = context["ti"]
    previous_run = ti.get_previous_dagrun(state="success")
    previous_ids = None
    if previous_run is not None:
        previous = ti.xcom_pull(task_ids=ti.task_id, run_id=previous_run.run_id, map_indexes=None)
        if previous is not None:
            previous_ids = previous["ids"]

    with closing(PostgresHook(postgres_conn_id).get_conn()) as conn:
        with conn, closing(conn.cursor()) as cursor:
            persist_achievement_rows(cursor, rows, execute_values)

    counts = {
        field: sum(row[index] is not None for row in rows)
        for index, field in (
            (2, "name_en"), (3, "name_ko"), (4, "name_ja"),
            (5, "description_en"), (6, "description_ko"), (7, "description_ja"),
            (13, "players_completed_percent"), (14, "adjusted_players_completed_percent"),
        )
    }
    LOGGER.info("Achievements loaded: rows=%d unique_ids=%d %s", len(rows), len(set(current_ids)), counts)
    return {"ids": current_ids, "html_content": achievement_change_html(previous_ids, current_ids)}
