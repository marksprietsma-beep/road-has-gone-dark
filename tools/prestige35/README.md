# D&D 3.5 prestige advancement

Part of [#171](https://github.com/marksprietsma-beep/road-has-gone-dark/issues/171). This standalone Godot module can be preloaded without importing game assets. It does not modify installed rules packs or character saves. No class counts as playable from this work alone.

## Using the module

Pass permanent facts from immediately before prestige entry to `missing`. An empty list means that the supplied facts satisfy this class's entry criteria. Feats must already be legally owned. Use actual skill ranks, excluding ability and equipment modifiers. Treat Perform disciplines separately. Supply the effective dwarf race qualification, lawful alignment code, permanent all-martial proficiency and actual arcane tiers only where relevant. Missing required facts fail closed. See check.gd for examples.

`progression` returns cumulative base attack and saves from this class alone, its Hit Die, base skill points, gains at the queried class level and class-specific counters. Do not add cumulative totals repeatedly. Use `casting_advances` to reconstruct Eldritch Knight casting choices from the frozen pre-entry arcane roster. Its first level grants a fighter-list feat and no spell advancement. The caller must validate the selected feat and apply advances to spellcasting only.

`precise_strike_dice` returns eligible d6 count. The combat engine retains dice authority. `duelist_defence` returns separate bonuses for stacking. `shadow_jump` quotes the distance cost, leaving the caller to verify teleportation and the map. `stance` describes one activation. The Constitution hit point change is reversible and is not temporary HP. The caller must enforce stance state, fatigue and usage history.

## Integration work outstanding

The current game combines some skills and lacks several prerequisites. Do not infer separate Hide and Move Silently ranks from Stealth, Tumble from Acrobatics, or a Perform specialism from a total. Connect real skill, feat, alignment and proficiency histories in a versioned pack before enabling entry. Keep prior characters on their existing pins. Remaining work includes selectable fighter feats, class skills and proficiency grants, spell slots, conditions, companion progression, combat and map resolution, player interface, earned journeys and save/load. Feature identifiers are not proof of implemented abilities.

## Rule references

- [Duelist](https://www.d20srd.org/srd/prestigeClasses/duelist.htm)
- [Eldritch Knight](https://www.d20srd.org/srd/prestigeClasses/eldritchKnight.htm)
- [Shadowdancer](https://www.d20srd.org/srd/prestigeClasses/shadowdancer.htm)
- [Dwarven Defender](https://www.d20srd.org/srd/prestigeClasses/dwarvenDefender.htm)

Mechanics are expressed in original code. No book prose or artwork is embedded.
