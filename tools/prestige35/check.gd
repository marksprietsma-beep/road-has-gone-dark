extends SceneTree
const Rules = preload("res://tools/prestige35/advancement.gd")
var checks := 0
var failures := 0

func check(condition: bool, label: String) -> void:
    checks += 1
    if not condition:
        failures += 1
        printerr("FAILED ", label)

func _initialize() -> void:
    var examples := {
        Rules.DUELIST: {"bab": 6, "ranks": {"perform-dance": 3, "tumble": 5}, "feats": ["dodge", "mobility", "weapon-finesse"]},
        Rules.KNIGHT: {"all_martial_weapons": true, "arcane": {"wizard": 3, "bard": 1}},
        Rules.SHADOW: {"ranks": {"hide": 10, "move-silently": 8, "perform-dance": 5}, "feats": ["combat-reflexes", "dodge", "mobility"]},
        Rules.DEFENDER: {"bab": 7, "feats": ["dodge","endurance","toughness"], "race": "dwarf", "alignment": "LN"}
    }
    for id in examples:
        var facts: Dictionary = examples[id]
        check(Rules.missing(id, facts).is_empty(), id + " qualifies")
        check(not Rules.missing(id, {}).is_empty(), id + " missing data")
        for key in facts:
            var altered: Dictionary = facts.duplicate(true)
            altered.erase(key)
            check(not Rules.missing(id, altered).is_empty(), id + " missing " + key)
        for feat in facts.get("feats", []):
            var altered: Dictionary = facts.duplicate(true)
            altered.feats.erase(feat)
            check(Rules.missing(id, altered) == [feat], id + " needs " + feat)
        for skill in facts.get("ranks", {}):
            var altered: Dictionary = facts.duplicate(true)
            altered.ranks[skill] -= 0.5
            check(not Rules.missing(id, altered).is_empty(), id + " short " + skill)
        for n in range(1, 11):
            var level := Rules.progression(id, n)
            var good: int = [2,3,3,4,4,5,5,6,6,7][n-1]
            var poor: int = [0,0,1,1,1,2,2,2,3,3][n-1]
            check(level.bab == ([0,1,2,3,3,4,5,6,6,7][n-1] if id == Rules.SHADOW else n), id + " BAB")
            check(level.saves.fortitude == (good if id in [Rules.DEFENDER,Rules.KNIGHT] else poor), id + " Fort")
            check(level.saves.reflex == (good if id in [Rules.DUELIST,Rules.SHADOW] else poor), id + " Ref")
            check(level.saves.will == (good if id == Rules.DEFENDER else poor), id + " Will")
            check(not level.gains.is_empty(), id + " progression")
        check(Rules.progression(id,0).is_empty() and Rules.progression(id,11).is_empty(), id + " limits")
    var knight: Dictionary = examples[Rules.KNIGHT]
    check(not Rules.missing(Rules.KNIGHT, {"arcane":{"wizard":2,"bard":2},"all_martial_weapons":true}).is_empty(),"no summed tiers")
    check(Rules.casting_advances(knight,1,[]).increases.is_empty(),"first level")
    check(Rules.casting_advances(knight,10,["wizard","bard","wizard","wizard","wizard","wizard","bard","wizard","wizard"]).increases == {"wizard":7,"bard":2},"nine advances")
    check(not Rules.casting_advances(knight,2,["sorcerer"]).ok,"absent parent")
    check(not Rules.casting_advances(knight,2,[]).ok,"mandatory choice")
    check(not Rules.casting_advances(knight,1,["wizard"]).ok,"no first-level spell")
    check(Rules.precise_strike_dice(10,true,true,false,false,true,false)==2,"precise strike")
    check(Rules.precise_strike_dice(5,true,true,false,false,true,false)==1,"first die")
    check(Rules.precise_strike_dice(10,true,true,false,false,true,true)==0,"crit immunity")
    check(Rules.precise_strike_dice(10,true,true,true,false,true,false)==0,"shield")
    check(Rules.duelist_defence(2,5,true,false,true,true,false,false).canny_defense==2,"int cap")
    check(Rules.duelist_defence(7,5,true,false,true,false,false,true).canny_defense==0,"denied dex")
    check(Rules.shadow_jump(4,0,5,true,true).remaining_feet==10,"minimum cost")
    check(not Rules.shadow_jump(4,10,15,true,true).ok,"insufficient distance")
    check(not Rules.shadow_jump(10,0,10,false,true).ok,"origin light")
    check(not Rules.shadow_jump(10,0,10,true,false).ok,"destination light")
    check(Rules.shadow_jump(10,0,160,true,true).remaining_feet==0,"daily cap")
    check(Rules.stance(7,14,14,0).step_feet_per_round==0,"defend in place")
    var stance := Rules.stance(8,15,14,3)
    check(stance.step_feet_per_round==5 and stance.hp_change==30 and stance.rounds==7,"mobile defense")
    check(Rules.stance(8,15,14,4).is_empty(),"daily use cap")
    check(Rules.progression(Rules.DEFENDER,10).damage_reduction==6,"damage reduction")
    print("PRESTIGE35 ",checks," checks, ",failures," failures")
    quit(1 if failures else 0)
