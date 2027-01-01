"""Reproducible v36 extension. Keep v35 and all previous saves pinned."""
from pathlib import Path
import hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[2]
# Each row is an alternative at *class* level 5, with techniques at 5/10/15.
# Shared schools are intentional. Each character pays from one training reserve.
ROUTES = {
'barbarian':'Berserker|Juggernaut|Wild Ravager',
'fighter':'Weapon Master|Guardian|Marksman',
'monk':'Open Palm|Wind Walker|Iron Body',
'rogue':'Assassin|Saboteur|Blade Dancer',
'scout':'Pathfinder|Marksman|Saboteur',
'swashbuckler':'Blade Dancer|Weapon Master|Daring Captain',
'knight':'Guardian|Warlord|Juggernaut',
'warblade':'Weapon Master|Warlord|Berserker',
'crusader':'Guardian|War Priest|Inquisitor',
'swordsage':'Open Palm|Blade Dancer|Wind Walker',
'marshal':'Warlord|Daring Captain|Field Surgeon',
'cleric':'War Priest|Radiant Servant|Inquisitor',
'paladin':'Guardian|Radiant Servant|War Priest',
'druid':'Wild Ravager|Spirit Walker|Thorn Keeper',
'ranger':'Pathfinder|Marksman|Thorn Keeper',
'spirit-shaman':'Spirit Walker|Radiant Servant|Storm Caller',
'warlock':'Hellfire Adept|Pact Master|Hex Weaver',
'binder':'Pact Master|Spirit Walker|Soul Reaver',
'dragonfire-adept':'Hellfire Adept|Dragon Ascendant|Storm Caller',
'soulknife':'Mindblade Master|Astral Stalker|Soul Reaver',
'psion':'Mindbreaker|Dream Warden|Force Shaper',
'psychic-warrior':'Mindblade Master|Iron Body|Force Shaper',
'wilder':'Mindbreaker|Storm Caller|Soul Reaver',
'ardent':'Dream Warden|Spirit Walker|Force Shaper',
'lurk':'Astral Stalker|Saboteur|Mindbreaker',
'erudite':'Force Shaper|Mindbreaker|Dream Warden',
'divine-mind':'Dream Warden|Warlord|Mindblade Master',
'wizard':'Siege Mage|Spell Warden|Storm Caller',
'sorcerer':'Dragon Ascendant|Siege Mage|Storm Caller',
'beguiler':'Hex Weaver|Astral Stalker|Dream Warden',
'bard':'Daring Captain|Hex Weaver|Warlord',
'duskblade':'Spell Warden|Weapon Master|Siege Mage'}
# Each route has its own action sequence. Adjacent allies, enemies and the
# user have different targeting rules. Costs compete across the whole route.
SCHOOLS = {
'Berserker':'fury rend drain',
'Juggernaut':'brace crush bulwark',
'Wild Ravager':'pounce hamstring fury',
'Weapon Master':'precision expose rend',
'Guardian':'cover rally bulwark',
'Marksman':'aim pin volley',
'Open Palm':'stagger centre crush',
'Wind Walker':'dash stagger veil',
'Iron Body':'centre brace riposte',
'Assassin':'expose veil rend',
'Saboteur':'pin expose silence',
'Blade Dancer':'dash riposte precision',
'Pathfinder':'trail pin rally',
'Daring Captain':'rally dash exploit',
'Warlord':'command cover exploit',
'Field Surgeon':'mend trail rescue',
'War Priest':'smite command sanctuary',
'Radiant Servant':'grace sanctuary rescue',
'Inquisitor':'censure smite silence',
'Spirit Walker':'ward grace haunt',
'Thorn Keeper':'root cover thorns',
'Storm Caller':'bolt gale tempest',
'Hellfire Adept':'burn bargain inferno',
'Pact Master':'bargain haunt drain',
'Hex Weaver':'hex silence haunt',
'Dragon Ascendant':'scales burn gale',
'Mindblade Master':'edge pounce fracture',
'Astral Stalker':'veil thought pounce',
'Soul Reaver':'drain hex bargain',
'Mindbreaker':'thought fracture haunt',
'Dream Warden':'lucid ward serenity',
'Force Shaper':'impact bulwark prison',
'Siege Mage':'impact burn barrage',
'Spell Warden':'ward impact sanctuary'}
# (Display name, target, range, action, effects). All numbers are authored
# budgets. Power comes at the expense of a turn, positioning or a scarce use.
MOVES = {
'fury':('Blood rush','self',0,'move','rage'),
'rend':('Sundering blow','creature',1,'main','physical:11 exposed'),
'drain':('Reap strength','creature',1,'main','psychic:7 siphon:5'),
'brace':('Plant feet','self',0,'move','brace shield:5'),
'crush':('Break formation','creature',1,'main','physical:8 slowed'),
'bulwark':('Hold the line','ally',2,'main','guard shield:10'),
'pounce':('Hunting stride','self',0,'move','hunt'),
'hamstring':('Hamstring','creature',1,'main','physical:6 slowed exposed'),
'precision':('Perfect measure','self',0,'move','precision'),
'expose':('Find an opening','creature',2,'move','exposed'),
'cover':('Interpose','ally',1,'move','guard'),
'rally':('Second wind','ally',3,'main','heal:6 clear'),
'aim':('Steady aim','self',0,'move','aim'),
'pin':('Pinning shot','creature',5,'main','physical:5 slowed'),
'volley':('Piercing shot','creature',7,'main','physical:10 exposed'),
'stagger':('Disrupt balance','creature',1,'move','stagger'),
'centre':('Measured breath','self',0,'move','clear resolve'),
'dash':('Flowing footwork','self',0,'main','swift shield:4'),
'veil':('Slip from sight','self',0,'move','elusive'),
'riposte':('Crossing blades','self',0,'move','guarded'),
'silence':('Break concentration','creature',4,'main','disrupt psychic:6'),
'trail':('Clear a passage','ally',3,'move','clear swift'),
'exploit':('Press the advantage','ally',4,'move','inspire'),
'command':('Call the attack','ally',4,'main','inspire shield:4'),
'mend':('Bind wounds','ally',1,'main','heal:8'),
'rescue':('Emergency aid','ally',2,'main','heal:12 clear shield:4'),
'smite':('Judgement','creature',1,'main','radiant:8'),
'sanctuary':('Hallowed refuge','ally',3,'main','resolve shield:9'),
'grace':('Restoring light','ally',4,'main','heal:6'),
'censure':('Brand the guilty','creature',4,'main','radiant:4 exposed'),
'ward':('Sheltering veil','ally',3,'move','resolve'),
'haunt':('Ancestral dread','creature',4,'main','psychic:8 shaken'),
'root':('Grasping roots','creature',4,'main','physical:4 slowed'),
'thorns':('Briar cage','creature',4,'main','physical:8 slowed exposed'),
'bolt':('Forked spark','creature',5,'main','electricity:7'),
'gale':('Freezing gust','creature',5,'main','cold:6 slowed'),
'tempest':('Thunderclap','creature',4,'main','electricity:11 stagger'),
'burn':('Cinder lance','creature',4,'main','fire:8'),
'bargain':('Borrowed might','self',0,'move','bargain shield:5'),
'inferno':('Furnace heart','creature',3,'main','fire:14 risk'),
'hex':('Crooked luck','creature',4,'move','shaken'),
'scales':('Harden scales','self',0,'move','guard'),
'edge':('Focus the edge','self',0,'move','edge'),
'fracture':('Fracture the mind','creature',3,'main','psychic:8 exposed'),
'thought':('Needling thought','creature',5,'main','psychic:5 shaken'),
'lucid':('Lucid moment','ally',4,'move','clear resolve'),
'serenity':('Quiet haven','ally',4,'main','heal:8 resolve'),
'impact':('Force dart','creature',5,'main','force:6'),
'prison':('Crushing field','creature',3,'main','force:9 slowed'),
'barrage':('Shatter wards','creature',6,'main','force:10 disrupt')}
MODS={
'rage':dict(damage=3,defence=-2,melee_attack=2),
'exposed':dict(defence=-2),'brace':dict(defence=3,stride=-2),
'guard':dict(defence=2,fortitude=2),'hunt':dict(stride=2,damage=2),
'precision':dict(melee_attack=3,damage=1),'aim':dict(ranged_attack=3,damage=2,stride=-2),
'stagger':dict(melee_attack=-3,ranged_attack=-3),'resolve':dict(will=3,fortitude=2),
'swift':dict(stride=3,reflex=2),'elusive':dict(defence=3,damage=-1),
'guarded':dict(defence=2,melee_attack=2),'disrupt':dict(save_dc=-3,will=-2),
'inspire':dict(melee_attack=2,ranged_attack=2,damage=2),
'shaken':dict(will=-3,fortitude=-2),'bargain':dict(save_dc=2,damage=2,defence=-3),
'risk':dict(defence=-3),'edge':dict(melee_attack=2,damage=2)}

PROV=dict(origin='Original TRHGD class path system',license='Original project-authored content',revision='game171-paths-1')
def const(n):return dict(op='const',value=n)
def ident(s):return s.lower().replace(' ','-')
def digest(p):return hashlib.sha256(json.dumps(p,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def effects(spec):
    for token in spec.split():
        kind,_,num=token.partition(':')
        if kind=='clear':yield dict(op='remove_status',id='slowed')
        elif kind in ('shield','siphon'):
            e=dict(op='temporary_hp',amount=const(int(num)))
            if kind=='siphon':e['recipient']='actor'
            yield e
        elif kind=='heal':yield dict(op='heal',amount=const(int(num)))
        elif num:yield dict(op='damage',damage_type=kind,amount=const(int(num)))
        elif kind=='slowed':yield dict(op='apply_status',id=kind)
        else:
            assert kind in MODS
            e=dict(op='apply_status',id='path-'+kind)
            if kind=='risk':e['recipient']='actor'
            yield e

def explain(token):
    key,_,num=token.partition(':')
    if key in MODS:
        return ('self ' if key=='risk' else '')+', '.join('%s %+d'%(k.replace('_',' '),v)for k,v in MODS[key].items())+' (2 rounds)'
    if num:return num+' '+dict(shield='temporary HP',siphon='temporary HP for you',heal='HP healed').get(key,key+' damage')
    return {'clear':'remove slow','slowed':'slow for one activation'}[key]

def content():
    p=json.loads((ROOT/'data/rules/trhgd-character-v35.json').read_text(encoding='utf-8'))
    p.update(pack_id='trhgd-character-v36',rules_version='36.0.0')
    bases={c['id']:c for c in p['classes'] if c['class_kind']=='base'}
    assert set(bases)==set(ROUTES) and len(bases)==32
    assert set(SCHOOLS)=={s for row in ROUTES.values() for s in row.split('|')}
    assert set(MOVES)=={m for seq in SCHOOLS.values() for m in seq.split()}
    for key,stats in MODS.items():
        mods=[dict(stat=k,type='condition' if v<0 else 'training',value=const(v)) for k,v in stats.items()]
        p['statuses'].append(dict(id='path-'+key,tags=[],duration=dict(type='round',expiry='global_round_start',amount=2),
                                  stacking='refresh',modifiers=mods,effects=[],provenance=PROV))
    for cid,cls in bases.items():
        school_ids=ROUTES[cid].split('|')
        assert len(set(school_ids))==len(school_ids)==3
        pool='path-'+cid
        # Two points at entry. A single pool avoids additive, independent cooldowns.
        capacity=dict(op='sum',args=[const(1),dict(op='floor_divide',args=[dict(op='class_level',id=cid),const(5)])])
        p['resources'].append(dict(id=pool,name=cls['name']+' training',capacity=capacity,refresh='eligible_rest',provenance=PROV))
        group=dict(id=pool,name=cls['name']+' path',at=5,options=[])
        cls['career_choices'].append(group)
        cls['career_choices'].sort(key=lambda x:x['at'])
        for school in school_ids:
            sid=ident(school)
            fid=pool+'-'+sid
            actions=[]
            titles=[]
            for level,move in zip([5,10,15],SCHOOLS[school].split(),strict=True):
                name,target,distance,action,spec=MOVES[move]
                aid=fid+'-'+str(level)
                actions.append(aid)
                titles.append(str(level)+' '+name)
                cost=2 if level==15 else 1
                desc=f"{action.title()} action · {target} · range {distance} · {cost} training · "+' / '.join(map(explain,spec.split()))
                tags=[] if move in 'fury rend brace crush bulwark pounce hamstring precision expose cover rally aim pin volley stagger centre dash veil riposte trail exploit command mend rescue'.split() else ['supernatural']
                p['abilities'].append(dict(id=aid,name=name,cost=dict(main=int(action=='main'),move=int(action=='move'),reaction=0,resources={pool:cost}),
                    effects=list(effects(spec)),tags=tags,timing=dict(kind='instant'),requirements=dict(op='class_level',id=cid,min=level),
                    targeting=dict(kind=target,range=distance,radius=0),description=desc,provenance=PROV))
            desc=' · '.join(titles)+'. Shared training refills on rest. '+MOVES[SCHOOLS[school].split()[0]][0]+' — '+p['abilities'][-3]['description']
            p['features'].append(dict(id=fid,name=school,abilities=actions,resources=[pool],modifiers=[],tags=[],senses=[],hooks=[],grants=[],description=desc,provenance=PROV))
            group['options'].append(dict(id=sid,name=school,description=desc,features=[fid],requirements=dict(op='all',args=[])))
    for cat in ['statuses','features','abilities','resources']:
        assert len(set(r['id'] for r in p[cat]))==len(p[cat])
    return p

def enable_versions(text):
    text=re.sub(r'"trhgd-character-v35"(\s*)\]',r'"trhgd-character-v35","trhgd-character-v36"\1]',text)
    text=text.replace('["trhgd-character-v35","35.0.0",3]]','["trhgd-character-v35","35.0.0",3],["trhgd-character-v36","36.0.0",3]]')
    text=text.replace('pack_id=="trhgd-character-v35"','pack_id in ["trhgd-character-v35","trhgd-character-v36"]')
    text=text.replace('const NEW_PACK := "trhgd-character-v35"','const NEW_PACK := "trhgd-character-v36"')
    needle='   if not context[key].has(value): context[key].append(value)'
    if 'func _feature(context:' in text and 'path_unlock' not in text:
        assert text.count(needle)==1
        text=text.replace(needle,'''   # Resolve training from permanent class levels, including replay and multiclassing.
   if key=="abilities" and str(value).begins_with("path-") and registry.rules_ref().pack_id=="trhgd-character-v36":
    var path_unlock: Dictionary=registry.definition("abilities",value).requirements
    if int(context.classes.get(path_unlock.id,0))<int(path_unlock.min):continue
'''+needle)
    return text

if __name__=='__main__':
    p=content()
    root=ROOT/'data/rules'
    target=root/'trhgd-character-v36.json'
    manifest=root/'packs.json'
    m=json.loads(manifest.read_text(encoding='utf-8'))
    pin={k:p[k]for k in ['pack_id','schema_version','rules_version','engine_schema']}
    pin['content_hash']=digest(p)
    m['packs']=[r for r in m['packs'] if r['rules_ref']['pack_id']!=pin['pack_id']]
    m['packs'].append(dict(path='res://data/rules/'+target.name,rules_ref=pin))
    if '--check' in sys.argv:
        assert json.loads(target.read_text(encoding='utf-8'))==p
        assert json.loads(manifest.read_text(encoding='utf-8'))==m
    else:
        target.write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
        manifest.write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8',newline='\n')
        for path in (ROOT/'scripts').rglob('*.gd'):
            src=path.read_text(encoding='utf-8')
            updated=enable_versions(src)
            if src!=updated:path.write_text(updated,encoding='utf-8',newline='\n')
    print(pin)
