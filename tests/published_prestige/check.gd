extends SceneTree
var source: RulesRegistry
var kernel: RulesCharacter
var checks := 0
var failures := 0
const EK := "eldritch-knight"
const HW := "horizon-walker"

func _initialize() -> void:
 call_deferred("run")

func check(valid: bool, label: String, result: Dictionary={}) -> bool:
 checks+=1
 if not valid:
  failures+=1
  printerr("FAILED ",label," ",JSON.stringify(result.get("errors",[])).left(1000))
 return valid

func blank() -> Dictionary:
 return kernel.create("witness",{"INT":15,"DEX":14,"CON":13,"STR":12,"WIS":10,"CHA":8},"heritage-human")

func advance(actor: Dictionary, cls: String, feat := "steady-study", selection: Dictionary={}) -> Dictionary:
 var proposal := kernel.suggested_choice(actor,cls,feat)
 if not check(proposal.ok,"suggest "+cls,proposal):return {}
 proposal.choice.specialisations.merge(selection,true)
 var result := kernel.apply_advancement(actor,proposal.choice,actor.revision)
 if not check(result.ok,"advance "+cls+" at "+str(actor.revision),result):return {}
 return result.candidate

func eligible(actor: Dictionary, cls: String) -> bool:
 var choices := kernel.available_advancement(actor)
 return choices.ok and choices.classes[cls].ok

func walk(cls: String) -> void:
 var actor := blank()
 for n in range(1,6):
  var proposal := kernel.suggested_choice(actor,cls,"endurance" if n==1 else "steady-study")
  if not check(proposal.ok,"geography proposal",proposal):return
  var allocation: Dictionary=proposal.choice.skill_allocations
  var desired := 4 if n==1 else 1
  var left := desired-int(allocation.get("geography",0))
  for key in allocation.keys():
   if key=="geography":continue
   var take := mini(left,int(allocation[key]))
   allocation[key]-=take
   left-=take
  allocation.geography=desired
  var changed := kernel.apply_advancement(actor,proposal.choice,actor.revision)
  if not check(changed.ok,"geography "+cls+str(n),changed):return
  actor=changed.candidate
  check(eligible(actor,HW)==(n==5),"geography rank threshold "+cls+str(n))
 var invalid: Dictionary=kernel.suggested_choice(actor,HW).choice
 invalid.specialisations["terrain-1"]="fiery"
 check(not kernel.preview_advancement(actor,invalid).ok,"planar entry before 6")
 for n in range(1,11):
  if n==2:
   var duplicate: Dictionary=kernel.suggested_choice(actor,HW).choice
   duplicate.specialisations["terrain-2"]="aquatic"
   check(not kernel.preview_advancement(actor,duplicate).ok,"duplicate terrain")
  actor=advance(actor,HW)
  if actor.is_empty():return
  var derived := kernel.derive_character(actor)
  if not check(derived.ok,"terrain replay",derived):return
  check(derived.snapshot.terrain_masteries.size()==n,"unique terrain "+str(n))
 var saved: Dictionary=RulesJson.normalize(JSON.parse_string(JSON.stringify(actor)))
 var replay := RulesCharacter.new(RulesRecords.registry(saved)).derive_character(saved)
 if not check(replay.ok,"walker cold replay",replay):return
 var snap: Dictionary=replay.snapshot
 check(snap.capabilities.resistances.get("cold",0)==20 and snap.capabilities.resistances.get("fire",0)==20,"planar resistance")
 check(RulesCapabilities.reduce_damage(26,"fire",snap.capabilities)==6,"actual damage reducer")
 check(snap.tremorsense_feet==30 and snap.darkvision_feet==60,"sensory ranges")
 check(snap.skills.swim.total==int(snap.skills.swim.ranks)+5+(3 if snap.skills.swim.ranks>0 else 0),"swim competence")
 check(not eligible(saved,HW),"walker cap")

func knight() -> void:
 var actor := blank()
 for n in 5:
  actor=advance(actor,"wizard")
  if actor.is_empty():return
 check(not eligible(actor,EK),"wizard lacks full martial proficiency")
 actor=advance(actor,"fighter")
 if actor.is_empty() or not check(eligible(actor,EK),"wizard fighter qualifies"):return
 var bad: Dictionary=kernel.suggested_choice(actor,EK).choice
 bad.specialisations["knight-feat"]="steady-study"
 check(not kernel.preview_advancement(actor,bad).ok,"reject nonfighter bonus")
 for n in range(1,11):
  if n==2:
   var unowned: Dictionary=kernel.suggested_choice(actor,EK).choice
   unowned.specialisations["knight-casting-2"]="bard"
   check(not kernel.preview_advancement(actor,unowned).ok,"unowned parent")
  actor=advance(actor,EK)
  if actor.is_empty():return
  var derived := kernel.derive_character(actor)
  if not check(derived.ok,"knight replay",derived):return
  check(derived.snapshot.casting_levels.wizard==4+n,"caster progression "+str(n))
  check(derived.snapshot.feats.count("improved-initiative")==1,"one bonus feat")
  check(derived.snapshot.class_levels.wizard==5,"no extra base features")
 var saved: Dictionary=RulesJson.normalize(JSON.parse_string(JSON.stringify(actor)))
 var replay := RulesCharacter.new(RulesRecords.registry(saved)).derive_character(saved)
 check(replay.ok and replay.snapshot.casting_levels.wizard==14,"knight cold replay",replay)
 check(not eligible(saved,EK),"knight cap")

func run() -> void:
 source=RulesRecords.new_character_registry()
 if not check(source.ready(),"load",{"errors":source.errors}):
  quit(1)
  return
 kernel=RulesCharacter.new(source)
 check(source.rules_ref().pack_id=="trhgd-character-v37","default")
 check(kernel.starting_classes().size()==32 and not kernel.starting_classes().has(HW),"32 bases")
 knight()
 walk("ranger")
 walk("scout")
 var old := RulesRegistry.new()
 var loaded := old.load_pack("res://data/rules/trhgd-character-v34.json")
 check(loaded.ok and old.definition("classes",EK).max_level==5 and old.definition("classes",HW).is_empty(),"unmodified v34")
 print("PUBLISHED_PRESTIGE ",checks," checks, ",failures," failures")
 quit(0 if failures==0 else 1)
