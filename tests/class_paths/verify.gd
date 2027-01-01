extends SceneTree
## Exercise permanent advancement, round trips, resource budgets and real effects.
var source: RulesRegistry
var kernel: RulesCharacter
var effects: RulesEffects
var failures := 0
var executed := 0
var completed := 0

func _initialize() -> void:
 call_deferred("run")

func verify(ok: bool, label: String, result: Dictionary = {}) -> bool:
 if not ok:
  failures+=1
  printerr(label," ",JSON.stringify(result.get("errors",[])).left(700))
 return ok

func run() -> void:
 source=RulesRecords.new_character_registry()
 if not verify(source.ready(),"v36 failed to load",{"errors":source.errors}):
  quit(1)
  return
 kernel=RulesCharacter.new(source)
 effects=RulesEffects.new(source)
 verify(source.rules_ref().pack_id=="trhgd-character-v36","wrong default")
 verify(kernel.starting_classes().size()==32,"roster changed")
 for cls in kernel.starting_classes():
  var groups: Array=RulesCareer.groups(source,cls,5).filter(func(g: Dictionary):return g.id=="path-"+cls)
  if not verify(groups.size()==1 and groups[0].options.size()==3,cls):continue
  for option in groups[0].options:
   exercise(cls,option)
  print("CLASS_PATHS ",cls," ",completed," routes ",executed," actions ",failures," failures")
 verify(completed==96 and executed==288,"incomplete coverage")
 print("CLASS_PATHS_RESULT ",completed," ",executed," ",failures)
 quit(0 if failures==0 else 1)

# Build a different person through legal advancement. Renaming a clone of a
# Druid or Ranger would leave the companion bound to the original owner.
func participant(id: String) -> Dictionary:
 var attrs := {"STR":15,"DEX":14,"CON":13,"INT":12,"WIS":10,"CHA":8}
 var blank: Dictionary=kernel.create(id,attrs,"heritage-human")
 var choice: Dictionary=kernel.suggested_choice(blank,"fighter")
 var step: Dictionary=kernel.apply_advancement(blank,choice.choice,0)
 var person: Dictionary=step.candidate
 if id=="friend":person.runtime.hp=1
 return person

func exercise(cls: String, option: Dictionary) -> void:
 var pool: String="path-"+cls
 var label: String=cls+" "+option.id
 var data: Dictionary=source.definition("classes",cls)
 var attrs := {}
 var order: Array=data.get("attribute_priority",[]).duplicate()
 for key in RulesExpressions.ATTRIBUTES:
  if not order.has(key):order.append(key)
 for i in 6:attrs[order[i]]=source.rule("standard_array")[i]
 var record: Dictionary=kernel.create("path-actor",attrs,"heritage-human")
 var moves: Array=source.definition("features",option.features[0]).abilities
 for n in range(1,16):
  var proposal: Dictionary=kernel.suggested_choice(record,cls)
  if not verify(proposal.ok,label+" suggest "+str(n),proposal):return
  if n==5:
   proposal.choice.specialisations[pool]="invalid-path"
   if not verify(not kernel.preview_advancement(record,proposal.choice).ok,label+" accepts forged path"):return
   proposal.choice.specialisations[pool]=option.id
  var result: Dictionary=kernel.apply_advancement(record,proposal.choice,record.revision)
  if not verify(result.ok,label+" level "+str(n),result):return
  record=result.candidate
  var unlocked: Array=result.snapshot.abilities.filter(func(id: String):return id.begins_with("path-"))
  if not verify(unlocked.size()==int(n/5),label+" unlocks "+str(n)):return
  if n%5!=0:continue
  record=RulesJson.normalize(JSON.parse_string(JSON.stringify(record)))
  var replay: Dictionary=kernel.derive_character(record)
  if not verify(replay.ok and replay.snapshot.snapshot_hash==result.snapshot.snapshot_hash,label+" replay",replay):return
  var aid: String=moves[int(n/5)-1]
  if not verify(unlocked.has(aid) and int(replay.snapshot.resource_capacities[pool])==1+int(n/5),label+" grant "+aid):return
  var ability: Dictionary=source.definition("abilities",aid)
  var target: Dictionary=record.duplicate(true)
  if ability.targeting.kind!="self":target=participant("friend" if ability.targeting.kind=="ally" else "foe")
  var budget := {"main":1,"move":1,"reaction":1}
  var rng: Dictionary=RulesRng.initial("path-proof")
  var attempt: Dictionary=effects.use_ability(record,target,aid,budget,rng)
  if not verify(attempt.ok,label+" "+aid,attempt):return
  if not verify(attempt.actor.runtime.resources[pool]==record.runtime.resources[pool]-ability.cost.resources[pool],label+" cost"):return
  if not verify(attempt.target.runtime!=target.runtime,label+" no effect "+aid):return
  if not verify(not effects.validate_ability_cost(aid,record.runtime,attempt.budget).ok,label+" free repeat"):return
  var empty: Dictionary=record.runtime.duplicate(true)
  empty.resources[pool]=0
  if not verify(not effects.validate_ability_cost(aid,empty,budget).ok,label+" empty pool"):return
  var rested: Dictionary=effects.refresh_resources(empty,replay.snapshot.resource_capacities,"eligible_rest")
  if not verify(rested.ok and rested.runtime.resources[pool]==1+int(n/5),label+" rest",rested):return
  if not battlefield(record,aid,ability,pool):return
  executed+=1
 completed+=1

# Small controlled board, real targeting, action dispatcher, aura layer and turn budget.
func battlefield(record: Dictionary, aid: String, ability: Dictionary, pool: String) -> bool:
 var engine:=TacticalAuras.new(record)
 var units := {}
 var positions := {"path-actor":[1,1],"friend":[1,2],"foe":[2,1]}
 for id in positions:
  var actor: Dictionary=record.duplicate(true) if id=="path-actor" else participant(id)
  units[id]=engine.unit(id,id,"enemy" if id=="foe" else "party",positions[id],actor,"unarmed")
 var turn := {"version":1,"order":["path-actor","friend","foe"],"cursor":0,"round":1,"status":"active","revision":0,"board":{"width":6,"height":6,"blocked":[]},"units":units,"rng":RulesRng.initial("path-turn"),"budget":{"main":1,"move":1},"log":[],"commands":[]}
 var aim: String={"self":"path-actor","ally":"friend","creature":"foe"}[ability.targeting.kind]
 var invalid: String="friend" if aim=="foe" else "foe"
 var intent := {"kind":aid,"actor_id":"path-actor","target_id":invalid,"revision":0}
 if not verify(not engine.command(turn,intent).ok,aid+" illegal target"):return false
 intent.target_id=aim
 var result: Dictionary=engine.command(turn,intent)
 if not verify(result.ok,aid+" tactical command "+str(result.get("error",""))):return false
 var after: Dictionary=result.battle
 if not verify(after.units["path-actor"].record.runtime.resources[pool]==record.runtime.resources[pool]-ability.cost.resources[pool],aid+" tactical cost"):return false
 if not verify(after.budget.main==1-ability.cost.main and after.budget.move==1-ability.cost.move,aid+" tactical budget"):return false
 return verify(after.units[aim].record.runtime!=units[aim].record.runtime,aid+" unchanged target")
