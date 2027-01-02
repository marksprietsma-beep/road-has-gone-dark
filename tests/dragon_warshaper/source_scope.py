"""Exact v34 data/version extension, retaining the proven GAME-165 footer."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess
ROOT=Path(__file__).resolve().parents[2];BASE='0a7b690fe17f665c9ab1c581a0f0ddc91aa5d154'
def original(path):return subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT)
def recipe():
 spec=importlib.util.spec_from_file_location('dragon_warshaper_recipe',ROOT/'tools/character-content/build-dragon-warshaper-pack.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def expected_exporter():
 text=original('tools/release/export-game.mjs').decode();old="'res://tests/sentinel_turn/review.tscn'].includes(qaScene)";assert text.count(old)==1
 return text.replace(old,"'res://tests/sentinel_turn/review.tscn','res://tests/dragon_warshaper/review.tscn'].includes(qaScene)")
def verify_readiness():
 path='docs/implementation/game129/READINESS.json'
 if (ROOT/path).read_bytes()==original(path):return
 native=ROOT/'docs/implementation/game123-dragon-warshaper/evidence/native-proof.json';assert native.exists(),'No promotion without committed matching-source native receipt'
 spec=importlib.util.spec_from_file_location('dragon_readiness',ROOT/'tools/character-content/readiness_dragon_warshaper.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 pack=json.loads((ROOT/'data/rules/trhgd-character-v34.json').read_text(encoding='utf-8'));pin=json.loads((ROOT/'data/rules/packs.json').read_text(encoding='utf-8'))['packs'][33]['rules_ref']
 expected=module.expected_report(ROOT,pack,pin,json.loads(native.read_text(encoding='utf-8')))
 assert json.loads((ROOT/path).read_text(encoding='utf-8'))==expected,'Only exact evidence-gated pair promotion is allowed'

def verify_manifest():
 manifest=json.loads((ROOT/'data/rules/packs.json').read_text(encoding='utf-8'));old=json.loads(original('data/rules/packs.json'))
 assert len(old['packs'])==33 and len(manifest['packs'])==35 and manifest['packs'][:33]==old['packs']
 for row in old['packs']:
  path=row['path'].removeprefix('res://');assert (ROOT/path).read_bytes()==original(path),path
 p=json.loads((ROOT/'data/rules/trhgd-character-v34.json').read_text(encoding='utf-8'));expected=recipe().content();assert p==expected,'Exact UTF-8 authored34 differs from reproducible recipe'
 pin=manifest['packs'][33]['rules_ref'];assert pin['pack_id']==p['pack_id']=='trhgd-character-v34'
 assert hashlib.sha256(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()==pin['content_hash']
 released='38247341cb2a1c21c4dd6982cc0b64920093e2bf'
 def at_release(path):return subprocess.check_output(['git','show',released+':'+path],cwd=ROOT)
 assert manifest['packs'][:34]==json.loads(at_release('data/rules/packs.json'))['packs']
 path='data/rules/trhgd-character-v34.json'
 assert (ROOT/path).read_bytes()==at_release(path)
 spec=importlib.util.spec_from_file_location('published',ROOT/'tools/character-content/build-published-prestige.py')
 published=importlib.util.module_from_spec(spec);spec.loader.exec_module(published)
 row=manifest['packs'][34]
 assert row['path']=='res://data/rules/trhgd-character-v37.json'
 new=json.loads((ROOT/row['path'][6:]).read_text(encoding='utf-8'))
 assert new==published.content()
 assert row['rules_ref']==dict({k:new[k] for k in ('pack_id','rules_version','schema_version','engine_schema')},content_hash=published.digest(new))
 return manifest

def verify_production():
 m=recipe();manifest=verify_manifest();deltas={}
 before=json.loads(original('data/rules/trhgd-character-v33.json'));after=json.loads((ROOT/'data/rules/trhgd-character-v34.json').read_text(encoding='utf-8'))
 expected={'classes':{'dragon-disciple','warshaper'},'features':{'dragon-disciple-scales'}|{'dragon-disciple-technique-'+str(n)+'-feature'for n in [1,4,7,10]}|{'warshaper-technique-'+str(n)+'-feature'for n in [1,3,5]},'resources':{'dragon-disciple-uses','warshaper-uses'},'statuses':{'warshaper-technique-'+str(n)+'-form'for n in [1,3,5]},'abilities':{'dragon-disciple-technique-'+str(n)for n in [1,4,7,10]}|{'warshaper-technique-'+str(n)for n in [1,3,5]}}
 for category in ['classes','features','feats','skills','resources','statuses','abilities','equipment','ancestries','backgrounds','creatures','psychic_powers']:
  a={r['id']:r for r in before[category]};b={r['id']:r for r in after[category]}
  assert set(b)-set(a)==({'dragon-disciple-scale-mantle'}if category=='statuses'else set()),category
  assert not set(a)-set(b),category
  changed={k for k in a if a[k]!=b[k]};assert changed==expected.get(category,set()),(category,changed)
  deltas[category]=sorted(changed)
 reviewed={
  "scripts/ui/components/spellbook_editor.gd": "0e95be9669b660742df75bb295659c5d5cfd307887bb758b5ddd51c6db9ccef7",
  "scripts/rules/rules_character.gd": "462cb0003681b2767aed7e85453aa44731157f068e9cce762f879c9544f248be",
  "scripts/rules/rules_wave_five.gd": "c235bdb9d85d5dd1d916109f95bb6b75835957b60a6958123e7721717dde5331",
  "scripts/rules/rules_martial.gd": "3454e0957d280e8dc8cfaada4a497e5f57986307873ab9f8608403cd69aa2ee8",
  "scripts/ui/components/build_editor.gd": "193f7974ff6ca79e2bbaf7c9186b801d5fcb3dc4f89d2e360a8078c724d48c03",
  "scripts/rules/rules_wave_four.gd": "c510e984203aa482291533e574cd224032e2c51a65755129b5a75ea8f64bd260",
  "scripts/rules/rules_records.gd": "3cf26a385babd64ae492048ec759ce25dbf07710422debe9c792a8ce83b79881",
  "scripts/combat/tactical_auras.gd": "0a280ab9fd81304105edbdf61b98a69d4af5b08dca33915ce9c017220510f11b",
  "scripts/rules/rules_effects.gd": "eca665e49c2dcae8431aac942300e083cd76e9919dd7cb5e71283f07878d7195",
  "scripts/rules/rules_psychic.gd": "3a1669d7632f672029a560a823dd07bad26984952e647c30d2fef8aaede7899b",
  "scripts/rules/rules_registry.gd": "d22f7771469dad45b9b5dc42856f3480ebc6e48b44b95884164d7b3c72658e95",
  "scripts/rules/rules_career.gd": "fde748d09a30f3261f0a45f97aa5d74026118f9f6405b6c407a646e86734ad14",
  "scripts/rules/rules_entities.gd": "e10597f10cb849cfa6f2c49ac1854fcdfe7311967f0b4d9bc0c1a949c3d29147",
  "scripts/ui/first_adventure.gd": "f4b3d3f97fa51ca1d85b40d496c56e5055b8ceb961ccd09612d8811482869af2",
  "scripts/rules/rules_core_content.gd": "79038d7509c5a3de03699c719439567ddb408aaf512e70188e8d71a3a851f48b",
  "scripts/rules/rules_capabilities.gd": "fb732f40795bdd6a1f31d089bda19f177a387d57bd66f388fd10d4f7cd3914c6",
  "scripts/rules/rules_completeness.gd": "c383a030f27985dce9861e6fe6bb4d935c96a5636e5cc882491e62329decb259"
}
 for path in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'scripts'],cwd=ROOT,text=True).splitlines():
  actual=(ROOT/path).read_text(encoding='utf-8')
  if path in reviewed:assert hashlib.sha256(actual.encode()).hexdigest()==reviewed[path],path
  else:assert actual==m.enable_versions(original(path).decode()),path
 for path in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'data'],cwd=ROOT,text=True).splitlines():
  if path!='data/rules/packs.json':assert (ROOT/path).read_bytes()==original(path),path
 assert (ROOT/'tools/release/export-game.mjs').read_text(encoding='utf-8')==expected_exporter()
 frozen=['scripts/combat/tactical_combat.gd','scripts/combat/combat_entities.gd','scripts/rules/rules_rng.gd','scripts/game_world/game_playthrough_store.gd']
 for path in frozen:assert (ROOT/path).read_bytes()==original(path),path
 verify_readiness()
 return dict(baseline=BASE,historical_pack_bytes_and_pins=34,rules_ref=manifest['packs'][34]['rules_ref'],roster_unchanged=False,v34_deltas=deltas,frozen_authorities=frozen,new_classes=['highland-stalker','horizon-walker'],revised_progression='eldritch-knight')
