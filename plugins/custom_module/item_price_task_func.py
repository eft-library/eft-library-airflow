from datetime import datetime, timezone

from custom_module.queries import item_price as sql_queries


FLEA_MARKET_VENDOR_NAME = "Flea Market"


def validate_season_flea_prices(cursor, season_id, items):
    """Hold matching flea prices until this item has a distinct price in the new season."""
    cursor.execute(sql_queries.SELECT_UNVERIFIED_FLEA_PRICES, (season_id, season_id))
    previous_prices = dict(cursor.fetchall())
    validated = []
    held = 0
    for item in items:
        price = item.get("lastLowPrice")
        if price is not None and previous_prices.get(item["id"]) == price:
            item = {
                **item,
                "lastLowPrice": None,
                "historicalPrices": [],
                "sellFor": [
                    offer for offer in item["sellFor"]
                    if offer["vendor"]["name"] != FLEA_MARKET_VENDOR_NAME
                ],
            }
            held += 1
        validated.append(item)
    print(f"[item_price] season={season_id} held_flea_prices={held}")
    return validated


def v3_item_price_row(item_en, game_mode, trader_name_map, season_id=None):
    if not item_en:
        return None

    item_id = item_en.get("id")
    sell_for = item_en.get("sellFor") or []
    if not sell_for:
        return None
    highest_trader_price = None
    highest_trader_id = None
    flea_market_price = None
    trader_count = 0
    has_flea = False

    for sell in sell_for:
        vendor = sell.get("vendor") or {}
        vendor_name = vendor.get("name")
        price = sell.get("priceRUB")

        if price is None:
            continue

        if vendor_name == FLEA_MARKET_VENDOR_NAME:
            has_flea = True
            flea_market_price = price
            continue

        trader_id = trader_name_map.get(vendor_name)
        if not trader_id:
            print(
                f"[item_price] Missing trader mapping for vendor='{vendor_name}' item_id='{item_id}'"
            )
            continue

        trader_count += 1
        if highest_trader_price is None or price > highest_trader_price:
            highest_trader_price = price
            highest_trader_id = trader_id

    return (
        item_id,
        game_mode,
        season_id,
        highest_trader_price,
        highest_trader_id,
        flea_market_price,
        trader_count,
        has_flea,
    )


def v3_item_trader_price_rows(item_en, game_mode, trader_name_map, season_id=None):
    if not item_en:
        return []

    item_id = item_en.get("id")
    sell_for = item_en.get("sellFor") or []
    if not sell_for:
        return []
    rows = []

    for sell in sell_for:
        vendor = sell.get("vendor") or {}
        vendor_name = vendor.get("name")
        price = sell.get("priceRUB")

        if vendor_name == FLEA_MARKET_VENDOR_NAME or price is None:
            continue

        trader_id = trader_name_map.get(vendor_name)
        if not trader_id:
            print(
                f"[item_price] Skip trader row. Missing trader mapping for vendor='{vendor_name}' item_id='{item_id}'"
            )
            continue

        scope = f"{game_mode}:{season_id}" if season_id is not None else game_mode
        row_id = f"{scope}:{item_id}:{trader_id}"
        rows.append((row_id, item_id, game_mode, season_id, trader_id, price))

    return rows


def v3_item_price_history_rows(item_en, game_mode, season_id=None):
    if not item_en:
        return []

    item_id = item_en.get("id")
    sell_for = item_en.get("sellFor") or []
    if not sell_for:
        return []
    rows = []

    for price_info in item_en.get("historicalPrices") or []:
        price = price_info.get("price")
        timestamp = price_info.get("timestamp")

        if price is None or timestamp is None:
            continue

        try:
            price_time = datetime.fromtimestamp(int(timestamp) / 1000, timezone.utc)
        except (TypeError, ValueError):
            continue

        rows.append((item_id, price, game_mode, season_id, price_time))

    return rows
