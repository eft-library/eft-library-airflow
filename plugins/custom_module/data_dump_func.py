import logging
from datetime import datetime, timedelta, timezone

import pendulum


DATA_DUMP_TABLES = [
    "achievements",
    "achievement_manual",
    "bosses",
    "boss_manual_details",
    "maps",
    "map_points",
    "main_contents",
    "menu_groups",
    "menu_sub_groups",
    "news_items",
    "user_info",
    "information",
    "user_roadmap",
    "roadmap_node",
    "roadmap_edge",
    "wipe",
    "user_hideout",
    "sitemap",
    "user_progress_item",
    "progress_item",
    "story",
    "story_roadmap",
    "story_objectives",
    "story_requirements",
    "story_requirement_items",
    "story_objective_items",
    "story_objective_reward_items",
    "story_objective_reward_texts",
    "story_reward_trader_standing",
    "story_reward_items",
    "community_posts",
    "community_posts_views",
    "community_posts_reactions",
    "user_follows",
    "community_posts_bookmark",
    "community_comments",
    "community_comments_reactions",
    "user_block",
    "user_penalty",
    "comment_report",
    "post_report",
    "user_report",
    "user_notifications",
    "live_map_floors",
    "live_map_floor_zones",
    "live_map_points",
    "live_map_point_details",
    "live_map_static_points",
    "live_map_story_points",
    "live_map_story_point_details",
    "live_map_story_requirement_points",
    "live_map_story_requirement_point_details",
    "live_map_event_objectives",
    "live_map_events",
    "live_map_event_objective_items",
    "live_map_event_reward_trader_standing",
    "live_map_event_reward_items",
    "live_map_event_reward_texts",
    "live_map_event_point_details",
    "live_map_event_points",
    "task_definitions",
    "task_relations",
    "task_objectives",
    "task_objective_items",
    "task_objective_required_keys",
    "task_objective_maps",
    "task_finish_reward_skills",
    "task_finish_reward_trader_standing",
    "task_finish_reward_offer_unlock",
    "task_finish_reward_items",
    "task_finish_reward_craft_unlocks",
    "task_manual_definitions",
    "task_manual_relations",
    "task_manual_objectives",
    "task_manual_objective_items",
    "task_manual_objective_required_keys",
    "task_manual_objective_maps",
    "task_manual_finish_reward_skills",
    "task_manual_finish_reward_trader_standing",
    "task_manual_finish_reward_offer_unlock",
    "task_manual_finish_reward_items",
    "task_manual_finish_reward_craft_unlocks",
    "task_manual_overrides",
    "task_manual_objective_overrides",
    "task_manual_reward_customizations",
    "user_kord_breach_preset",
    "user_kord_breach_preset_modifier",
    "traders",
    "item_identities",
    "items",
    "item_manual_definitions",
    "item_manual_details",
    "ammo_efficiency",
    "price_seasons",
    "deployment_notice",
    "where_am_i_releases",
    "where_am_i_map_aliases",
    "live_map_btr_routes",
    "live_map_btr_route_points",
    "live_map_btr_route_stops",
    "battle_pass_seasons",
    "battle_pass_pages",
    "battle_pass_documents",
    "battle_pass_rewards",
    "battle_pass_reward_requirements",
    "live_map_party_rooms",
    "live_map_party_members",
    "live_map_party_markers",
    "live_map_chat_users",
    "live_map_chat_blocks",
    "live_map_chat_restrictions",
    "live_map_chat_invite_preferences",
    # 회원이 저장한 무기 조립
    "user_weapon_builds",
    "user_weapon_build_nodes",
    "user_weapon_build_publications",
    "user_weapon_build_votes",
    "user_weapon_build_comments",
    # 직접 입력해서 다시 수집할 수 없는 자료
    "live_map_manual_static_points",
    "community_posts_hot_issue",
    "customizations",
    "customization_items",
    "prestige_levels",
    "prestige_conditions",
    "prestige_condition_items",
    "prestige_condition_maps",
    "prestige_condition_statuses",
    "prestige_reward_items",
    "prestige_reward_skills",
    "prestige_reward_customizations",
    "prestige_transfer_settings",
    "prestige_transfer_filter_values",
    "kord_breach_modifier",
    "kord_breach_modifier_conflict",
    "kord_breach_rewards",
    "kord_breach_reward_conditions",
    "kord_breach_reward_snapshots",
]


def get_today():
    """
    년, 월, 일 추출
    """
    now = pendulum.now()

    year = now.year
    month = now.month
    day = now.day

    return f"{year}_{month}_{day}"


def dump_script(file_path: str = None):
    """
    postgresql dump 뜨고 결과 넘기기
    """
    if file_path is None:
        file_path = f"/opt/airflow/latest_data/{get_today()}_backup.dump"
    table_args = " \\\n        ".join(
        f"-t public.{table_name}" for table_name in DATA_DUMP_TABLES
    )

    return f"""
        pg_dump -h 172.30.1.100 -p 13245 -U tkl \\
        --format=custom --file="{file_path}" \\
        {table_args} \\
        platform_db
    """


def remove_old_file_script():
    """
    3일 지난 백업 파일들 제거 하기
    """

    return "find /opt/airflow/latest_data -type f -mtime +2 -delete"


def remove_old_rustfs_backups():
    """Delete PostgreSQL bucket objects older than 14 days."""
    from airflow.providers.amazon.aws.hooks.s3 import S3Hook

    bucket = "postgresql"
    cutoff = datetime.now(timezone.utc) - timedelta(days=14)
    hook = S3Hook(aws_conn_id="rustfs_storage")
    paginator = hook.get_conn().get_paginator("list_objects_v2")
    expired_keys = [
        obj["Key"]
        for page in paginator.paginate(Bucket=bucket)
        for obj in page.get("Contents", [])
        if obj["LastModified"] < cutoff
    ]

    if expired_keys:
        hook.delete_objects(bucket=bucket, keys=expired_keys)

    logging.getLogger(__name__).info(
        "RustFS cleanup: deleted %d objects from %s older than %s",
        len(expired_keys), bucket, cutoff.isoformat(),
    )
