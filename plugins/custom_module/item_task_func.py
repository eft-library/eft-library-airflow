import re
from collections import defaultdict

# item_penalties 테이블 row 변환
def v3_item_penalties_row(item_en):
    if not item_en:
        return (None, None, None, None, None)
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    return (
        item_en.get("id"),
        props.get("ergoPenalty"),
        props.get("turnPenalty"),
        props.get("speedPenalty"),
        props.get("distanceModifier"),
    )


# weapon_items 테이블 row 변환
def v3_weapon_items_row(item_en):
    if not item_en:
        return None
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    if not ("caliber" in props or "fireRate" in props):
        return None
    fire_modes = props.get("fireModes", [])
    return (
        item_en.get("id"),
        props.get("caliber"),
        props.get("fireRate"),
        props.get("ergonomics"),
        props.get("recoilHorizontal"),
        props.get("recoilVertical"),
        (
            props.get("defaultAmmo", {}).get("id")
            if isinstance(props.get("defaultAmmo"), dict)
            else None
        ),
        "Single fire" in fire_modes,
        "Full auto" in fire_modes,
        "Burst fire" in fire_modes,
        "Double action" in fire_modes,
        "Double tap" in fire_modes,
        "Semi-automatic" in fire_modes,
    )


# weapon_allowed_ammo 테이블 row 변환
def v3_weapon_allowed_ammo_rows(item_en):
    if not item_en:
        return []
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    allowed = props.get("allowedAmmo", [])
    return [(item_en.get("id"), ammo["id"]) for ammo in allowed if "id" in ammo]


# ammo_items 테이블 row 변환
def v3_ammo_items_row(item_en):
    if not item_en:
        return None
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    if not ("damage" in props or "penetrationPower" in props):
        return None
    return (
        item_en.get("id"),
        props.get("damage"),
        props.get("armorDamage"),
        props.get("penetrationPower"),
        props.get("recoilModifier"),
        props.get("accuracyModifier"),
        props.get("heavyBleedModifier"),
        props.get("lightBleedModifier"),
    )


# melee_items 테이블 row 변환
def v3_melee_items_row(item_en):
    if not item_en:
        return None
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    if not ("slashDamage" in props or "stabDamage" in props):
        return None
    return (
        item_en.get("id"),
        props.get("hitRadius"),
        props.get("slashDamage"),
        props.get("stabDamage"),
    )


# throwable_items 테이블 row 변환
def v3_throwable_items_row(item_en):
    if not item_en:
        return None
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    if not ("type" in props or "fuse" in props):
        return None
    return (
        item_en.get("id"),
        props.get("type"),
        props.get("fuse"),
        props.get("fragments"),
        props.get("contusionRadius"),
        props.get("minExplosionDistance"),
        props.get("maxExplosionDistance"),
    )


# storage_items, storage_grids 테이블 row 변환
def v3_storage_items_and_grids(item_en):
    if not item_en:
        return None, []
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    # storage_type 구분
    storage_type = None
    if "capacity" in props and "grids" in props:
        storage_type = "container"
    elif "capacity" in props:
        storage_type = "backpack"
    if not storage_type:
        return None, []
    storage_row = (
        item_en.get("id"),
        storage_type,
        props.get("capacity"),
    )
    grids = props.get("grids", [])
    grid_rows = [
        (item_en.get("id"), idx, grid.get("width"), grid.get("height"))
        for idx, grid in enumerate(grids)
    ]
    return storage_row, grid_rows


# protection_items 테이블 row 변환
def v3_protection_items_row(item_en):
    if not item_en:
        return None
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    # armor/helmet/glasses 등
    if not ("class" in props or "durability" in props):
        return None
    # zone 정보
    zones = props.get("zones") or props.get("headZones") or []
    zone_map = {
        "HeadTop": "is_head_top",
        "HeadNape": "is_head_nape",
        "Ears": "is_head_ears",
        "Face": "is_head_face",
        "Jaws": "is_head_jaws",
        "Eyes": "is_head_eyes",
        "Throat": "is_thorax_throat",
        "Neck": "is_thorax_neck",
        "Thorax": "is_thorax",
        "UpperBack": "is_upper_back",
        "Stomach": "is_stomach",
        "LeftSide": "is_left_side",
        "RightSide": "is_right_side",
        "LowerBack": "is_lower_back",
        "Groin": "is_groin",
        "Buttocks": "is_buttocks",
        "LeftShoulder": "is_left_shoulder",
        "RightShoulder": "is_right_shoulder",
        "FrontPlate": "is_front_plate",
        "BackPlate": "is_back_plate",
        "LeftPlate": "is_left_plate",
        "RightPlate": "is_right_plate",
        "SidePlate": "is_side_plate",
    }
    zone_flags = {k: False for k in zone_map.values()}
    for z in zones:
        if z in zone_map:
            zone_flags[zone_map[z]] = True
    return (
        item_en.get("id"),
        props.get("type") or props.get("protectionType"),
        props.get("class"),
        props.get("durability"),
        (
            props.get("material", {}).get("name")
            if isinstance(props.get("material"), dict)
            else props.get("material")
        ),
        props.get("ricochetY"),
        props.get("deafening"),
        props.get("blindnessProtection"),
        *[zone_flags[k] for k in zone_map.values()],
    )


# consumable_items, consumable_cures, consumable_stim_effects row 변환
def v3_consumable_items_and_effects(item_en):
    if not item_en:
        return None, [], []
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    # consumable_type 구분
    ctype = None
    if "energy" in props and "hydration" in props:
        ctype = "fooddrink"
    elif "hitpoints" in props:
        ctype = "medkit"
    elif "painkillerDuration" in props:
        ctype = "painkiller"
    elif "stimEffects" in props:
        ctype = "stim"
    if not ctype:
        return None, [], []
    item_row = (
        item_en.get("id"),
        ctype,
        props.get("energy"),
        props.get("hydration"),
        props.get("units"),
        props.get("useTime"),
        props.get("hitpoints"),
        props.get("painkillerDuration"),
        props.get("energyImpact"),
        props.get("hydrationImpact"),
    )
    cures = props.get("cures", [])
    cure_rows = [(item_en.get("id"), cure) for cure in cures]
    stim_effects = props.get("stimEffects", [])
    stim_rows = [
        (
            item_en.get("id"),
            idx,
            eff.get("type"),
            eff.get("value"),
            eff.get("delay"),
            eff.get("duration"),
            eff.get("skillName"),
        )
        for idx, eff in enumerate(stim_effects)
    ]
    return item_row, cure_rows, stim_rows


# usage_items 테이블 row 변환
def v3_usage_items_row(item_en):
    if not item_en:
        return None
    props = item_en.get("properties")
    if not isinstance(props, dict):
        props = {}
    if "uses" not in props:
        return None
    return (
        item_en.get("id"),
        props.get("uses"),
    )


# item 데이터 가공 함수: 언어별 데이터를 id로 매칭해 DB row로 변환
def v3_item_row_process(item_en, item_ko, item_ja):
    item_ko = item_ko or {}
    item_ja = item_ja or {}
    # category 정보 추출
    parent_category = item_en.get("category", {}).get("parent", {}).get("name")
    category = item_en.get("category", {}).get("name")
    return (
        item_en.get("id"),
        parent_category,
        category,
        item_en.get("name"),
        item_ko.get("name"),
        item_ja.get("name"),
        item_en.get("normalizedName"),
        item_en.get("weight"),
        item_en.get("width"),
        item_en.get("height"),
        item_en.get("gridImageLink"),
    )


def assign_unique_normalized_names(item_rows, existing_normalized_names_by_id):
    incoming_ids = {row[0] for row in item_rows}
    used_names = {
        normalized_name
        for item_id, normalized_name in existing_normalized_names_by_id.items()
        if item_id not in incoming_ids and normalized_name
    }
    existing_for_incoming = {
        item_id: normalized_name
        for item_id, normalized_name in existing_normalized_names_by_id.items()
        if item_id in incoming_ids and normalized_name
    }

    assigned_names_by_id = {}
    pending_rows_by_base = defaultdict(list)

    for row in sorted(item_rows, key=lambda r: ((r[6] or ""), r[0])):
        item_id = row[0]
        base_name = row[6]
        existing_name = existing_for_incoming.get(item_id)

        if _is_same_slug_family(base_name, existing_name) and existing_name not in used_names:
            assigned_names_by_id[item_id] = existing_name
            used_names.add(existing_name)
            continue

        pending_rows_by_base[base_name].append(row)

    unique_rows = []
    for row in item_rows:
        item_id = row[0]
        base_name = row[6]

        if item_id not in assigned_names_by_id:
            assigned_names_by_id[item_id] = _next_available_slug(base_name, used_names)

        unique_rows.append((*row[:6], assigned_names_by_id[item_id], *row[7:]))

    return unique_rows


def _is_same_slug_family(base_name, candidate_name):
    if not base_name or not candidate_name:
        return False

    return candidate_name == base_name or bool(
        re.fullmatch(rf"{re.escape(base_name)}-\d+", candidate_name)
    )


def _next_available_slug(base_name, used_names):
    if not base_name:
        return None

    if base_name not in used_names:
        used_names.add(base_name)
        return base_name

    suffix = 1
    while True:
        candidate = f"{base_name}-{suffix}"
        if candidate not in used_names:
            used_names.add(candidate)
            return candidate
        suffix += 1
