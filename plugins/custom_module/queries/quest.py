"""SQL for quest. Execution and transactions belong to the caller."""


SELECT_QUESTS = """
                    select id, normalized_name, name_en, name_ko, name_ja,
                           trader_id, experience, delay_max, delay_min,
                           kappa_required, min_player_level, wiki_url
                    from task_definitions
                    """


SELECT_QUEST_OBJECTIVES = """
                    select objective_id, task_id, type, description_en,
                           description_ko, description_ja,
                           count, found_in_raid, optional, sort_order
                    from task_objectives
                    """


SELECT_QUEST_OBJECTIVE_ITEMS = "select task_id, objective_id, item_id, item_type from task_objective_items"

SELECT_QUEST_OBJECTIVE_REQUIRED_KEYS = "select task_id, objective_id, key_id from task_objective_required_keys"

SELECT_QUEST_OBJECTIVE_MAPS = "select task_id, objective_id, map_id from task_objective_maps"


SELECT_QUEST_RELATIONS = """
                    select task_id, related_task_id, relation_type
                    from task_relations
                    where relation_type = 'require'
                    """


SELECT_QUEST_FINISH_REWARD_SKILLS = """
                        select task_id, name_en, skill_level
                        from task_finish_reward_skills
                    """


SELECT_QUEST_FINISH_REWARD_TRADER_STANDING = """
                        select task_id, trader_id, standing
                        from task_finish_reward_trader_standing
                    """


SELECT_QUEST_FINISH_REWARD_OFFER_UNLOCK = """
                        select task_id, offer_id, trader_id, item_id, level
                        from task_finish_reward_offer_unlock
                    """


SELECT_QUEST_FINISH_REWARD_ITEMS = """
                        select task_id, item_id, quantity
                        from task_finish_reward_items
                    """


SELECT_QUEST_FINISH_REWARD_CRAFT_UNLOCKS = """
                        select task_id, craft_id, station_level
                        from task_finish_reward_craft_unlocks
                    """


SELECT_ITEMS = "select id, name_en from item_definitions_effective"


SELECT_MAPS = "select id, name_en from maps"


SELECT_TRADERS = "select id, name_en from traders"


QUEST_SQL = """
            INSERT INTO task_definitions (
                id,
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
                wiki_url
            )
            VALUES %s
            ON CONFLICT (id) DO UPDATE
            SET
                normalized_name = EXCLUDED.normalized_name,
                name_en = EXCLUDED.name_en,
                name_ko = EXCLUDED.name_ko,
                name_ja = EXCLUDED.name_ja,
                trader_id = EXCLUDED.trader_id,
                experience = EXCLUDED.experience,
                delay_max = EXCLUDED.delay_max,
                delay_min = EXCLUDED.delay_min,
                kappa_required = EXCLUDED.kappa_required,
                min_player_level = EXCLUDED.min_player_level,
                wiki_url = EXCLUDED.wiki_url,
                update_time = now()
        """


OBJECTIVE_SQL = """
            INSERT INTO task_objectives (
                objective_id,
                task_id,
                type,
                description_en,
                description_ko,
                description_ja,
                count,
                found_in_raid,
                optional,
                sort_order
            )
            VALUES %s
            ON CONFLICT (objective_id, task_id) DO UPDATE
            SET
                type = EXCLUDED.type,
                description_en = EXCLUDED.description_en,
                description_ko = EXCLUDED.description_ko,
                description_ja = EXCLUDED.description_ja,
                count = EXCLUDED.count,
                found_in_raid = EXCLUDED.found_in_raid,
                optional = EXCLUDED.optional,
                sort_order = EXCLUDED.sort_order,
                update_time = now()
        """


OBJECTIVE_ITEM_SQL = """
            INSERT INTO task_objective_items (
                task_id,
                objective_id,
                item_id,
                item_type,
                sort_order
            )
            VALUES %s
            ON CONFLICT (task_id, objective_id, item_id, item_type) DO NOTHING
        """


OBJECTIVE_REQUIRED_KEY_SQL = """
            INSERT INTO task_objective_required_keys (
                task_id,
                objective_id,
                key_id
            )
            VALUES %s
            ON CONFLICT (task_id, objective_id, key_id) DO NOTHING
        """


OBJECTIVE_MAP_SQL = """
            INSERT INTO task_objective_maps (
                task_id,
                objective_id,
                map_id,
                sort_order
            )
            VALUES %s
            ON CONFLICT (task_id, objective_id, map_id) DO NOTHING
        """


RELATION_SQL = """
            INSERT INTO task_relations (
                task_id,
                related_task_id,
                relation_type,
                sort_order
            )
            VALUES %s
            ON CONFLICT (task_id, related_task_id, relation_type) DO NOTHING
        """


SKILL_REWARD_SQL = """
            INSERT INTO task_finish_reward_skills (
                task_id,
                name_en,
                name_ko,
                name_ja,
                skill_level,
                sort_order
            )
            VALUES %s
            ON CONFLICT DO NOTHING
        """


STANDING_REWARD_SQL = """
            INSERT INTO task_finish_reward_trader_standing (
                task_id,
                trader_id,
                standing,
                sort_order
            )
            VALUES %s
            ON CONFLICT DO NOTHING
        """


OFFER_REWARD_SQL = """
            INSERT INTO task_finish_reward_offer_unlock (
                task_id,
                offer_id,
                trader_id,
                item_id,
                level,
                sort_order
            )
            VALUES %s
            ON CONFLICT DO NOTHING
        """


FINISH_REWARD_ITEM_SQL = """
            INSERT INTO task_finish_reward_items (
                task_id,
                item_id,
                quantity,
                sort_order
            )
            VALUES %s
            ON CONFLICT DO NOTHING
        """


FINISH_REWARD_CRAFT_UNLOCK_SQL = """
            INSERT INTO task_finish_reward_craft_unlocks (
                task_id,
                craft_id,
                station_level,
                sort_order
            )
            VALUES %s
            ON CONFLICT DO NOTHING
        """


INSERT_QUEST_RELATIONS = """
                    insert into task_relations (
                        task_id,
                        related_task_id,
                        relation_type,
                        sort_order
                    )
                    select
                        related_task_id as task_id,
                        task_id as related_task_id,
                        'next' as relation_type,
                        sort_order
                    from task_relations
                    where relation_type = 'require'
                    on conflict (task_id, related_task_id, relation_type) do nothing
                    """


INSERT_ROADMAP_NODE = """
                    insert into roadmap_node (
                        id,
                        total_x_coordinate,
                        total_y_coordinate,
                        single_x_coordinate,
                        single_y_coordinate,
                        total_kappa_x_coordinate,
                        total_kappa_y_coordinate,
                        single_kappa_x_coordinate,
                        single_kappa_y_coordinate
                    )
                    select
                        q.id,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0,
                        0
                    from task_definitions_effective q
                    where q.is_use is true
                    on conflict (id) do nothing
                    """
