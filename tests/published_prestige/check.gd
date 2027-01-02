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
  printerr("FAILED ",label," ",JSON.stringify(result.get("errors",result.get("error",[]))).left(1000))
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

func stalker() -> void:
 var actor := blank()
 for n in range(1,8):
  var proposal := kernel.suggested_choice(actor,"scout","track" if n==1 else "steady-study")
  if not check(proposal.ok,"scout",proposal):return
  var points := 0
  for x in proposal.choice.skill_allocations.values():points+=int(x)
  var training := 2 if n<=3 else (1 if n<=5 else 0)
  var split := {"listen":training,"spot":training,"survival":training}
  var left := points-3*training
  var room: Dictionary=kernel.preview_choices(actor,"scout",{"attribute_increase":proposal.choice.attribute_increase}).skill_rank_room
  for key in ["stealth","nature","perception","athletics","craft","arcana","persuasion","insight","religion","spellcraft"]:
   var amount := mini(left,int(room[key]))
   if amount>0:split[key]=amount;left-=amount
  proposal.choice.skill_allocations=split
  var advanced := kernel.apply_advancement(actor,proposal.choice,actor.revision)
  if not check(advanced.ok,"scout ranks "+str(n),advanced):return
  actor=advanced.candidate
  check(eligible(actor,"highland-stalker")==(n==7),"stalker BAB "+str(n))
 for n in 10:
  actor=advance(actor,"highland-stalker")
  if actor.is_empty():return
 var foe := blank()
 foe.character_id="foe"
 for n in 12:
  foe=advance(foe,"fighter")
  if foe.is_empty():return
 foe.runtime.hp=kernel.derive_character(foe).snapshot.stats.HP
 actor.runtime.hp=kernel.derive_character(actor).snapshot.stats.HP
 var engine := TacticalAuras.new(actor)
 var attacker := engine.unit("witness","Scout","party",[0,0],actor,"shortblade")
 var enemy := engine.unit("foe","Foe","enemy",[3,0],foe,"shortblade")
 var b := {"version":1,"order":["witness","foe"],"cursor":0,"round":1,"status":"active","revision":0,"board":{"width":8,"height":6,"blocked":[]},"units":{"witness":attacker,"foe":enemy},"rng":RulesRng.initial("highland"),"budget":{"main":1,"move":1},"log":[],"commands":[]}
 var before: int=engine.stats(attacker).defence
 var move := {"kind":"move","actor_id":"witness","destination":[1,0],"revision":0}
 var small := engine.command(b,move)
 if not check(small.ok,"short move",small):return
 check(engine.stats(small.battle.units.witness).defence==before,"no short move bonus")
 move.destination=[2,0]
 var moved := engine.command(b,move)
 if not check(moved.ok,"ten feet",moved):return
 var restored: Dictionary=RulesJson.normalize(JSON.parse_string(JSON.stringify(moved.battle)))
 check(engine.stats(restored.units.witness).defence==before+2,"competence defence after replay")
 var attack := {"kind":"attack","actor_id":"witness","target_id":"foe","revision":1}
 var landed := false
 for n in 12:
  restored.rng=RulesRng.initial("highland-"+str(n))
  var hit := engine.command(restored,attack)
  if not check(hit.ok,"strike "+str(hit.get("error",""))):return
  if str(hit.battle.log).contains("Highland Stalker skirmish 3d6"):
   landed=true
   var replay := engine.command(restored,attack)
   check(replay.battle.state_hash==hit.battle.state_hash,"deterministic strike")
   break
 check(landed,"confirmed skirmish")
 engine.next_turn(restored)
 check(engine.stats(restored.units.witness).defence==before+2,"AC until own activation")
 engine.next_turn(restored)
 check(engine.stats(restored.units.witness).defence==before,"bonus expires")

func duskblade() -> void:
 var actor := blank()
 for n in 10:
  actor=advance(actor,"duskblade")
  if actor.is_empty():return
 check(not eligible(actor,EK),"spontaneous caster needs a known spell")
 var sheet := kernel.derive_character(actor)
 for aid in sheet.snapshot.abilities:
  var spell := source.definition("abilities",aid)
  if spell.get("casting_class")=="duskblade" and spell.get("spell_tier")==3 and not spell.has("channel_spell"):
   actor.choices.prepared_abilities=[aid]
   break
 if not check(eligible(actor,EK),"known tier three duskblade",kernel.derive_character(actor)):return
 for n in 10:
  actor=advance(actor,EK)
  if actor.is_empty():return
 check(kernel.derive_character(actor).snapshot.casting_levels.duskblade==19,"pure duskblade + nine")

func run() -> void:
 source=RulesRecords.new_character_registry()
 if not check(source.ready(),"load",{"errors":source.errors}):
  quit(1)
  return
 kernel=RulesCharacter.new(source)
 check(source.rules_ref().pack_id=="trhgd-character-v37","default")
 check(kernel.starting_classes().size()==32 and not kernel.starting_classes().has(HW),"32 bases")
 knight()
 duskblade()
 stalker()
 walk("ranger")
 walk("scout")
 var old := RulesRegistry.new()
 var loaded := old.load_pack("res://data/rules/trhgd-character-v34.json")
 check(loaded.ok and old.definition("classes",EK).max_level==5 and old.definition("classes",HW).is_empty(),"unmodified v34")
 print("PUBLISHED_PRESTIGE ",checks," checks, ",failures," failures")
 quit(0 if failures==0 else 1)
