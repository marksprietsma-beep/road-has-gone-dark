extends RefCounted
## Published 3.5 advancement only. Callers supply permanent, pre-entry facts.
## Do not convert compressed skill totals or temporary effects into ranks.
const DUELIST := "duelist"
const KNIGHT := "eldritch-knight"
const SHADOW := "shadowdancer"
const DEFENDER := "dwarven-defender"
const CLASSES := {
    DUELIST: {
        "die": 10, "skill_points": 4, "good_saves": ["reflex"],
        "bab": 6, "ranks": {"perform": 3, "tumble": 5},
        "feats": ["dodge", "mobility", "weapon-finesse"],
        "gains": [
            ["canny-defense"], ["improved-reaction"], ["enhanced-mobility"],
            ["grace"], ["precise-strike"], ["acrobatic-charge"],
            ["elaborate-parry"], ["improved-reaction"], ["deflect-arrows"], ["precise-strike"]
        ]
    },
    KNIGHT: {
        "die": 6, "skill_points": 2, "good_saves": ["fortitude"],
        "bab": 0, "ranks": {}, "feats": []
    },
    SHADOW: {
        "die": 8, "skill_points": 6, "good_saves": ["reflex"],
        "bab": 0, "ranks": {"move-silently": 8, "hide": 10, "perform-dance": 5},
        "feats": ["combat-reflexes", "dodge", "mobility"],
        "gains": [
            ["hide-in-plain-sight"], ["evasion", "darkvision", "uncanny-dodge"],
            ["shadow-illusion", "summon-shadow"], ["shadow-jump"],
            ["defensive-roll", "improved-uncanny-dodge"], ["shadow-jump", "summon-shadow"],
            ["slippery-mind"], ["shadow-jump"], ["summon-shadow"],
            ["shadow-jump", "improved-evasion"]
        ]
    },
    DEFENDER: {
        "die": 12, "skill_points": 2, "good_saves": ["fortitude", "will"],
        "bab": 7, "ranks": {}, "feats": ["dodge", "endurance", "toughness"],
        "gains": [
            ["defensive-stance"], ["uncanny-dodge"], ["defensive-stance"],
            ["trap-sense"], ["defensive-stance"], ["damage-reduction", "improved-uncanny-dodge"],
            ["defensive-stance"], ["mobile-defense", "trap-sense"], ["defensive-stance"],
            ["damage-reduction"]
        ]
    }
}

static func _number(value: Variant) -> bool:
    return (value is int or value is float) and is_finite(float(value)) and value >= 0

static func _arcane(facts: Dictionary) -> Dictionary:
    # Map class IDs to the highest spell level actually castable in each class.
    var levels: Variant = facts.get("arcane", {})
    if not levels is Dictionary:
        return {}
    var result := {}
    for id in levels:
        if id is String and not id.is_empty() and _number(levels[id]) and levels[id] == floori(levels[id]) and levels[id] <= 9:
            result[id] = int(levels[id])
    return result

static func missing(id: String, facts: Dictionary) -> Array:
    if not CLASSES.has(id):
        return ["unknown-class"]
    var row: Dictionary = CLASSES[id]
    var errors := []
    var bab: Variant = facts.get("bab")
    if row.bab > 0 and (not _number(bab) or bab != floori(bab) or bab < row.bab):
        errors.append("bab")
    var feats: Variant = facts.get("feats", [])
    for feat in row.feats:
        if not feats is Array or not feats.has(feat):
            errors.append(feat)
    var ranks: Variant = facts.get("ranks", {})
    for skill in row.ranks:
        var value: Variant = ranks.get(skill) if ranks is Dictionary else null
        # Perform is a family of separate skills. Never sum different disciplines.
        if skill == "perform" and ranks is Dictionary:
            for key in ranks:
                if str(key).begins_with("perform-") and _number(ranks[key]):
                    if not _number(value) or value < ranks[key]:
                        value = ranks[key]
        if not _number(value) or value < row.ranks[skill]:
            errors.append(skill)
    if id == KNIGHT:
        if not facts.get("all_martial_weapons") is bool or not facts.all_martial_weapons:
            errors.append("all-martial-weapons")
        if not _arcane(facts).values().any(func(tier): return tier >= 3):
            errors.append("third-level-arcane")
    if id == DEFENDER:
        if facts.get("race") != "dwarf":
            errors.append("dwarf")
        if facts.get("alignment") not in ["LG", "LN", "LE"]:
            errors.append("lawful")
    return errors

## Cumulative contribution from this prestige class. Features are gains at this level only.
static func progression(id: String, level: int) -> Dictionary:
    if not CLASSES.has(id) or level < 1 or level > 10:
        return {}
    var row: Dictionary = CLASSES[id]
    var result := {
        "hit_die": row.die, "base_skill_points": row.skill_points,
        "bab": floori(0.75 * level) if id == SHADOW else level,
        "saves": {}, "gains": []
    }
    for save in ["fortitude", "reflex", "will"]:
        result.saves[save] = 2 + floori(level / 2.0) if save in row.good_saves else floori(level / 3.0)
    if id == KNIGHT:
        result.gains = ["fighter-bonus-feat"] if level == 1 else ["advance-arcane"]
        result.casting_advances = level - 1
    else:
        result.gains = row.gains[level - 1].duplicate()
    match id:
        DUELIST:
            result.initiative = 4 if level >= 8 else (2 if level >= 2 else 0)
        SHADOW:
            result.jump_feet_per_day = [0,0,0,20,20,40,40,80,80,160][level - 1]
        DEFENDER:
            result.dodge_ac = 1 + floori((level - 1) / 3.0)
            result.stances_per_day = ceili(level / 2.0)
            result.trap_sense = floori(level / 4.0)
            result.damage_reduction = 6 if level == 10 else (3 if level >= 6 else 0)
    return result

## Pre-entry arcane classes only. One explicit selection per level after first.
static func casting_advances(facts: Dictionary, level: int, history: Array) -> Dictionary:
    if not missing(KNIGHT, facts).is_empty() or level < 1 or level > 10 or history.size() != level - 1:
        return {"ok": false}
    var owned := _arcane(facts)
    var increases := {}
    for parent in history:
        if not owned.has(parent):
            return {"ok": false}
        increases[parent] = int(increases.get(parent, 0)) + 1
    return {"ok": true, "increases": increases}

static func precise_strike_dice(level: int, piercing: bool, light_or_one_handed: bool,
        uses_shield: bool, attacks_offhand: bool, living_with_anatomy: bool, protected_from_crits: bool) -> int:
    if level < 5 or level > 10 or not piercing or not light_or_one_handed:
        return 0
    if uses_shield or attacks_offhand or not living_with_anatomy or protected_from_crits:
        return 0
    return 2 if level == 10 else 1

static func duelist_defence(level: int, intelligence_modifier: int, unarmoured: bool,
        uses_shield: bool, melee_weapon: bool, dexterity_retained: bool,
        leaving_threatened_square: bool, defensive_melee: bool) -> Dictionary:
    if level < 1 or level > 10:
        return {}
    var free := unarmoured and not uses_shield
    return {
        "canny_defense": clampi(intelligence_modifier, 0, level) if free and melee_weapon and dexterity_retained else 0,
        "enhanced_mobility": 4 if free and level >= 3 and leaving_threatened_square else 0,
        "grace_reflex": 2 if free and level >= 4 else 0,
        "parry_dodge": level if level >= 7 and defensive_melee and dexterity_retained else 0
    }

static func shadow_jump(level: int, spent_feet: int, distance_feet: int, from_shadow: bool, to_shadow: bool) -> Dictionary:
    if level < 4 or level > 10 or spent_feet < 0 or spent_feet % 10 != 0 or distance_feet <= 0 or distance_feet > 160:
        return {"ok": false}
    var allowance: int = progression(SHADOW, level).jump_feet_per_day
    var cost := 10 * ceili(distance_feet / 10.0)
    if not from_shadow or not to_shadow or spent_feet > allowance - cost:
        return {"ok": false}
    return {"ok": true, "spent_feet": spent_feet + cost, "remaining_feet": allowance - spent_feet - cost}

static func stance(level: int, character_level: int, constitution: int, uses_today: int) -> Dictionary:
    if level < 1 or level > 10 or character_level < level or constitution < 1 or uses_today < 0:
        return {}
    if uses_today >= progression(DEFENDER, level).stances_per_day:
        return {}
    return {
        "strength": 2, "constitution": 4, "resistance_saves": 2, "dodge_ac": 4,
        "rounds": 3 + floori((constitution + 4 - 10) / 2.0),
        "hp_change": 2 * character_level, "step_feet_per_round": 5 if level >= 8 else 0,
        "strength_after": -2
    }
