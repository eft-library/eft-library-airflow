"""SQL for automatic achievement collection."""

UPSERT_ACHIEVEMENTS = """
    INSERT INTO achievements (
        id, normalized_name, name_en, name_ko, name_ja,
        description_en, description_ko, description_ja,
        hidden, side, normalized_side, rarity, normalized_rarity,
        players_completed_percent, adjusted_players_completed_percent, image_link
    ) VALUES %s
    ON CONFLICT (id) DO UPDATE SET
        normalized_name = EXCLUDED.normalized_name,
        name_en = EXCLUDED.name_en,
        name_ko = EXCLUDED.name_ko,
        name_ja = EXCLUDED.name_ja,
        description_en = EXCLUDED.description_en,
        description_ko = EXCLUDED.description_ko,
        description_ja = EXCLUDED.description_ja,
        hidden = EXCLUDED.hidden,
        side = EXCLUDED.side,
        normalized_side = EXCLUDED.normalized_side,
        rarity = EXCLUDED.rarity,
        normalized_rarity = EXCLUDED.normalized_rarity,
        players_completed_percent = EXCLUDED.players_completed_percent,
        adjusted_players_completed_percent = EXCLUDED.adjusted_players_completed_percent,
        image_link = EXCLUDED.image_link,
        update_time = now()
"""
