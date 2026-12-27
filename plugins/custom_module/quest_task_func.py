"""Normalize and replace the automatic quest snapshot shared by both DAGs."""

from contextlib import closing
import json

from custom_module.queries import quest as sql
from custom_module.tarkov_json_api import _request_json, get_tasks


def v3_quest_objectives_process(item_en, item_ko=None, item_ja=None):
    quest_id = item_en.get("id")
    objectives = item_en.get("objectives") or []
    objectives_ko = {
        obj.get("id"): obj
        for obj in (item_ko or {}).get("objectives") or []
        if obj.get("id")
    }
    objectives_ja = {
        obj.get("id"): obj
        for obj in (item_ja or {}).get("objectives") or []
        if obj.get("id")
    }
    rows = []
    seen = set()
    for obj in objectives:
        objective_id = obj.get("id")
        if not objective_id:
            continue
        key = (objective_id, quest_id)
        if key in seen:
            continue
        seen.add(key)
        sort_order = len(rows) + 1
        rows.append(
            (
                objective_id,
                quest_id,
                obj.get("type"),
                obj.get("description"),
                objectives_ko.get(objective_id, {}).get("description"),
                objectives_ja.get(objective_id, {}).get("description"),
                obj.get("count"),
                obj.get("foundInRaid"),
                obj.get("optional", False),
                sort_order,
            )
        )
    return rows


def v3_quest_objective_items_process(item_en):
    objectives = item_en.get("objectives") or []
    rows = []
    for obj in objectives:
        objective_id = obj.get("id")
        if not objective_id:
            continue
        # questItem
        quest_item = obj.get("questItem") or {}
        quest_item_id = quest_item.get("id")
        if quest_item_id:
            rows.append((objective_id, quest_item_id, "questItem"))
        # items[]
        for item in obj.get("items") or []:
            item_id = item.get("id")
            if item_id:
                rows.append((objective_id, item_id, "item"))
        # markerItem
        marker_item = obj.get("markerItem") or {}
        marker_item_id = marker_item.get("id")
        if marker_item_id:
            rows.append((objective_id, marker_item_id, "markerItem"))
    return rows


def v3_quest_objective_required_keys_process(item_en):
    objectives = item_en.get("objectives") or []
    rows = []
    for obj in objectives:
        objective_id = obj.get("id")
        if not objective_id:
            continue
        required_keys_groups = obj.get("requiredKeys")
        if required_keys_groups:
            for group_idx, group in enumerate(required_keys_groups):
                for key in group or []:
                    key_id = key.get("id")
                    if key_id:
                        rows.append((objective_id, key_id))
    return rows


def v3_quest_objective_maps_process(item_en):
    objectives = item_en.get("objectives") or []
    rows = []
    for obj in objectives:
        objective_id = obj.get("id")
        if not objective_id:
            continue
        for map_data in obj.get("maps") or []:
            map_id = map_data.get("id")
            if map_id:
                rows.append((objective_id, map_id))
    return rows


def v3_quest_process(item_en, item_ko, item_ja):
    item_ko = item_ko or {}
    item_ja = item_ja or {}
    quest_id = item_en.get("id")
    normalized_name = item_en.get("normalizedName")
    name_en = item_en.get("name")
    name_ko = item_ko.get("name")
    name_ja = item_ja.get("name")
    trader_id = (item_en.get("trader") or {}).get("id")
    experience = item_en.get("experience")
    delay_max = item_en.get("availableDelaySecondsMax")
    delay_min = item_en.get("availableDelaySecondsMin")
    kappa_required = item_en.get("kappaRequired")
    min_player_level = item_en.get("minPlayerLevel")
    wiki_url = item_en.get("wikiLink")

    return (
        quest_id,
        normalized_name,
        name_en,
        name_ko,
        name_ja,
        trader_id,
        experience,
        delay_max,
        delay_min,
        kappa_required,
        min_player_level,
        wiki_url,
    )


def v3_quest_relations_process(item_en):
    quest_id = item_en.get("id")
    task_requirements = item_en.get("taskRequirements") or []
    rows = []
    for relation in task_requirements:
        required_task = relation.get("task") or {}
        related_quest_id = required_task.get("id")
        if related_quest_id:
            rows.append((quest_id, related_quest_id, "require"))
    return rows


def v3_quest_finish_rewards_process(item_en, item_ko, item_ja):
    item_ko = item_ko or {}
    item_ja = item_ja or {}
    quest_id = item_en.get("id")
    finish_rewards = item_en.get("finishRewards") or {}
    finish_rewards_ko = item_ko.get("finishRewards") or {}
    finish_rewards_ja = item_ja.get("finishRewards") or {}
    skill_map = {}
    standing_map = {}
    offer_map = {}

    for idx, reward in enumerate(finish_rewards.get("skillLevelReward") or []):
        skill_name_en = reward.get("name")
        level = reward.get("level")
        skill_name_ko = None
        skill_name_ja = None
        try:
            skill_name_ko = (finish_rewards_ko.get("skillLevelReward") or [])[idx].get(
                "name"
            )
        except Exception:
            pass
        try:
            skill_name_ja = (finish_rewards_ja.get("skillLevelReward") or [])[idx].get(
                "name"
            )
        except Exception:
            pass
        if skill_name_en:
            skill_map[(quest_id, skill_name_en, level)] = (
                quest_id,
                skill_name_en,
                skill_name_ko,
                skill_name_ja,
                level,
            )

    for reward in finish_rewards.get("traderStanding") or []:
        trader_id = (reward.get("trader") or {}).get("id")
        standing = reward.get("standing")
        if trader_id:
            standing_map[(quest_id, trader_id)] = (quest_id, trader_id, standing)

    for reward in finish_rewards.get("offerUnlock") or []:
        offer_id = reward.get("id")
        trader_id = (reward.get("trader") or {}).get("id")
        item_id = (reward.get("item") or {}).get("id")
        level = reward.get("level")
        if offer_id:
            offer_map[(quest_id, offer_id, item_id)] = (
                quest_id,
                offer_id,
                trader_id,
                item_id,
                level,
            )

    return list(skill_map.values()), list(standing_map.values()), list(offer_map.values())


def v3_quest_finish_reward_items_process(item_en):
    quest_id = item_en.get("id")
    finish_rewards = item_en.get("finishRewards") or {}

    item_map = {}  # item_id 기준 dedupe

    for reward in finish_rewards.get("items") or []:
        item_id = (reward.get("item") or {}).get("id")
        quantity = reward.get("quantity")

        if not item_id:
            continue

        # 마지막 값으로 overwrite
        item_map[item_id] = (
            quest_id,
            item_id,
            quantity,
        )

    return list(item_map.values())


def v3_quest_finish_reward_craft_unlocks_process(item_en):
    quest_id = item_en.get("id")
    finish_rewards = item_en.get("finishRewards") or {}

    row_map = {}

    for craft in finish_rewards.get("craftUnlock") or []:
        craft_id = craft.get("id")
        station_level = craft.get("level")

        if craft_id:
            row_map[(quest_id, craft_id)] = (
                quest_id,
                craft_id,
                station_level,
            )

    return list(row_map.values())



def get_task_snapshot():
    raw_tasks = get_tasks(None)
    snapshot = {}
    for lang in ("en", "ko", "ja"):
        translations = _request_json(f"regular/tasks_{lang}")["data"]
        snapshot[lang] = [
            {
                **task,
                "name": translations.get(task.get("name")) or None,
                "objectives": [
                    {
                        **objective,
                        "description": translations.get(objective.get("description")) or None,
                    }
                    for objective in task.get("objectives", [])
                ],
            }
            for task in raw_tasks
        ]
    return snapshot


def fetch_quest_files(paths):
    snapshot = get_task_snapshot()
    for lang, path in paths.items():
        with open(path, "w") as file:
            json.dump(snapshot[lang], file)
    return paths


def read_quest_files(paths):
    snapshot = {}
    for lang in ("en", "ko", "ja"):
        with open(paths[lang]) as file:
            snapshot[lang] = {task["id"]: task for task in json.load(file)}
    return snapshot


def build_quest_rows(snapshot):
    if not snapshot["en"]:
        raise ValueError("Empty quest snapshot")
    rows_by_table = {
        "task_definitions": (sql.QUEST_SQL, []),
        "task_objectives": (sql.OBJECTIVE_SQL, []),
        "task_objective_items": (sql.OBJECTIVE_ITEM_SQL, []),
        "task_objective_required_keys": (sql.OBJECTIVE_REQUIRED_KEY_SQL, []),
        "task_objective_maps": (sql.OBJECTIVE_MAP_SQL, []),
        "task_relations": (sql.RELATION_SQL, []),
        "task_finish_reward_skills": (sql.SKILL_REWARD_SQL, []),
        "task_finish_reward_trader_standing": (sql.STANDING_REWARD_SQL, []),
        "task_finish_reward_offer_unlock": (sql.OFFER_REWARD_SQL, []),
        "task_finish_reward_items": (sql.FINISH_REWARD_ITEM_SQL, []),
        "task_finish_reward_craft_unlocks": (sql.FINISH_REWARD_CRAFT_UNLOCK_SQL, []),
    }
    for task_id, en in snapshot["en"].items():
        ko = snapshot["ko"].get(task_id)
        ja = snapshot["ja"].get(task_id)
        skills, standing, offers = v3_quest_finish_rewards_process(en, None, None)
        rows_by_table["task_definitions"][1].append(v3_quest_process(en, ko, ja))
        rows_by_table["task_objectives"][1].extend(v3_quest_objectives_process(en, ko, ja))
        rows_by_table["task_objective_required_keys"][1].extend(
            (task_id, *row) for row in v3_quest_objective_required_keys_process(en)
        )
        for table, children in (
            ("task_objective_items", v3_quest_objective_items_process(en)),
            ("task_objective_maps", v3_quest_objective_maps_process(en)),
        ):
            rows_by_table[table][1].extend(
                (task_id, *row, order) for order, row in enumerate(children, start=1)
            )
        for table, rows in (
            ("task_relations", v3_quest_relations_process(en)),
            ("task_finish_reward_skills", skills),
            ("task_finish_reward_trader_standing", standing),
            ("task_finish_reward_offer_unlock", offers),
            ("task_finish_reward_items", v3_quest_finish_reward_items_process(en)),
            ("task_finish_reward_craft_unlocks", v3_quest_finish_reward_craft_unlocks_process(en)),
        ):
            rows_by_table[table][1].extend((*row, order) for order, row in enumerate(rows, start=1))
    return rows_by_table


def replace_quest_snapshot(cursor, rows_by_table, execute_values):
    # Serialize the two loaders. DELETE keeps the old snapshot visible until commit.
    cursor.execute("LOCK TABLE task_definitions IN SHARE ROW EXCLUSIVE MODE")
    for table in reversed(rows_by_table):
        cursor.execute(f"DELETE FROM {table}")
    for command, rows in rows_by_table.values():
        if rows:
            execute_values(cursor, command, rows, page_size=500)
    cursor.execute(sql.INSERT_QUEST_RELATIONS)


def load_quest_files(paths, postgres_conn_id):
    from airflow.providers.postgres.hooks.postgres import PostgresHook
    from custom_module.postgres_bulk import execute_values

    rows_by_table = build_quest_rows(read_quest_files(paths))
    with closing(PostgresHook(postgres_conn_id).get_conn()) as conn:
        with conn, closing(conn.cursor()) as cursor:
            replace_quest_snapshot(cursor, rows_by_table, execute_values)
