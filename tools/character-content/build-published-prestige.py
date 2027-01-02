"""Build the published prestige extension from main's immutable v34.
35 and 36 belong to separate, incompatible experiments. Do not reuse their IDs.
"""
import json, hashlib, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/rules'
PACK = 'trhgd-character-v37'
OLD = 'trhgd-character-v34'
PROV = dict(origin='D&D 3.5 SRD and Complete Adventurer prestige mechanics. Original project implementation.',
            license='Original project code. See source references in tools/prestige35/README.md.',
            revision='game171-37')
def req(op, key, minimum=None):
    item = dict(op=op, id=key)
    if minimum is not None:
        item['min'] = minimum
    return item

def series(*terms):
    return dict(op='all', args=list(terms))

def option(key, name, desc, gate, features=None, **extra):
    return dict(id=key, name=name, description=desc, requirements=gate,
                features=features or [], **extra)

def advance(cls, name, hp, points, requirements, skills, text):
    cid=cls['id']
    level=req('class_level',cid)
    def div(n):
        return dict(op='floor_divide',args=[level,dict(op='const',value=n)])
    cls.update(name=name,max_level=10,hp_per_level=hp//2,hit_die=hp,skill_points=points,
               bab=level,saves=dict(fortitude=dict(op='sum',args=[dict(op='const',value=2),div(2)]),
                                    will=div(3),reflex=div(3)),
               features=[],career_choices=[],bonus_feat_levels=[],proficiencies=[],
               class_skills=skills,requirements=requirements,description=text,provenance=PROV)

def content():
    p=json.loads((DATA/(OLD+'.json')).read_text(encoding='utf-8'))
    p.update(pack_id=PACK,rules_version='37.0.0')
    classes={c['id']:c for c in p['classes']}
    feats={f['id']:f for f in p['feats']}
    ek=classes['eldritch-knight']
    arcane=[c for c in p['classes'] if c.get('class_kind')=='base' and c['casting_tradition']=='arcane']
    advance(ek,'Eldritch Knight',6,2,
            series(req('tag','all-martial-weapons'),req('spell_tier','arcane',3)),
            ['concentration','craft','decipher-script','jump','arcana','nobility','ride','insight','spellcraft','swim'],
            'Requires all martial weapons and actual third-level arcane spells. Choose a fighter bonus feat at entry. Levels 2–10 each advance one arcane class held before entry.')
    # The existing feat catalogue is a subset of the fighter list. Do not offer
    # non-fighter feats or grant a second copy of an already owned feat.
    opts=[]
    for key in ['improved-initiative','dodge','mobility','combat-expertise','point-blank-shot','spring-attack']:
        feat=feats[key]
        gate=series(feat['requirements'],dict(op='not',arg=req('feat',key)))
        opts.append(option(key,feat['name'],'Fighter bonus feat · '+feat['name'],gate))
    ek['career_choices'].append(dict(id='knight-feat',name='Fighter bonus feat',at=1,options=opts))
    for n in range(2,11):
        opts=[option(c['id'],c['name'],'Advance '+c['name']+' spellcasting by one level only.',
                    req('tag','knight-parent-'+c['id']),advance_casting=c['id'],progression_class=ek['id']) for c in arcane]
        ek['career_choices'].append(dict(id=f'knight-casting-{n}',name='Advance arcane casting',at=n,options=opts))
    hw=dict(ek,id='horizon-walker',recommended_equipment=[])
    advance(hw,'Horizon Walker',8,4,series(req('skill','geography',8),req('feat','endurance')),
            ['balance','climb','persuasion','animal-handling','hide','geography','listen','move-silently','profession','ride','spot','survival'],
            'Requires Endurance and eight ranks in Knowledge (geography). Choose a different terrain at each level. Planar choices open at level 6. Only implemented masteries are shown.')
    p['classes'].append(hw)
    skill_stats={'search':'INT','geography':'INT','hide':'DEX','move-silently':'DEX','swim':'STR','climb':'STR',
                 'spot':'WIS','listen':'WIS','balance':'DEX','ride':'DEX','profession':'WIS',
                 'concentration':'CON','jump':'STR','decipher-script':'INT','nobility':'INT'}
    for key,stat in skill_stats.items():
        name={'geography':'Knowledge (geography)','nobility':'Knowledge (nobility and royalty)'}.get(key,key.replace('-',' ').title())
        p['skills'].append(dict(id=key,name=name,attribute=stat,trained_only=key in ('geography','nobility','decipher-script','profession'),
                                max_rank='character_level',tags=[],provenance=PROV,modifiers=[]))
    for key in ['ranger','scout','bard','wizard']:
        classes[key]['class_skills'].append('geography')
    terrain={'aquatic':'swim','forest':'hide','hills':'listen','marsh':'move-silently','mountains':'climb','plains':'spot'}
    ordinary=[]
    planar=[]
    for key in list(terrain)+['underground','fiery','cold','cavernous']:
        fid='mastery-'+key
        feature=dict(id=fid,name=key.title()+' mastery',abilities=[],resources=[],tags=[],senses=[],
                     modifiers=[],grants=[],hooks=[],provenance=PROV,unique_selection=True)
        if key in terrain:
            skill=next(x for x in p['skills'] if x['id']==terrain[key])
            skill['modifiers'].append(dict(type='competence',value=dict(op='const',value=4),when=req('feature',fid)))
            desc='+4 competence to '+skill['name']+' checks, in every terrain.'
        elif key in ('fiery','cold'):
            damage='fire' if key=='fiery' else 'cold'
            feature['capabilities']=dict(resistances={damage:20})
            desc='Resistance 20 against '+damage+' damage.'
        elif key=='underground':
            feature['senses']=['darkvision']
            desc='Darkvision 60 ft, or 120 ft with existing darkvision.'
        else:
            feature['senses']=['tremorsense']
            desc='Tremorsense 30 ft.'
        feature['description']=desc
        p['features'].append(feature)
        group=ordinary if key in terrain or key=='underground' else planar
        group.append(option(key,key.title(),desc,dict(op='not',arg=req('feature',fid)),[fid]))
    for n in range(1,11):
        hw['career_choices'].append(dict(id='terrain-'+str(n),name='Terrain mastery' if n<6 else 'Terrain or planar mastery',
                                        at=n,options=ordinary if n<6 else ordinary+planar))
    # Complete Adventurer p. 54. Only permanent precision features qualify.
    stalker=dict(hw,id='highland-stalker')
    entry=series(dict(op='bab',min=5),req('feat','track'),
                 *(req('skill',s,8) for s in ('listen','spot','survival')),
                 dict(op='any',args=[req('feature','scout-skirmish'),req('feature','rogue-sneak')]))
    advance(stalker,'Highland Stalker',8,4,entry,
            ['balance','climb','craft','hide','jump','geography','nature','listen','move-silently','search','spot','survival'],
            'Requires Track, BAB +5, eight ranks each in Listen, Spot and Survival, and Skirmish or Sneak Attack. Move ten feet before attacking to gain Skirmish. Light or no armour only.')
    stalker['proficiencies']=['light']
    def grant(key,name,desc):
        p['features'].append(dict(id=key,name=name,description=desc,grants=[],abilities=[],resources=[],
                                  tags=[],senses=[],hooks=[],modifiers=[],provenance=PROV))
    grant('track-sign','Track','Use Survival to follow tracks. The party trail system is pending.')
    p['feats'].append(dict(id='track',name='Track',requirements=series(),features=['track-sign'],
                           repeatable=False,choice_parameters=[],provenance=PROV))
    for n,name,benefit in [(1,'Mountain Stride','Normal speed across scree, rubble, slopes and stairs. Requires elevations.'),
       (2,'Skirmish +1d6','After moving ten feet, add a die on eligible own-turn hits within 30 ft.'),
       (3,'Swift Tracker','Follow tracks at normal speed. Requires the trail system.'),
       (4,'Skirmish +1 AC','Moving ten feet grants a competence bonus to defence until next activation.'),
       (5,'Surefooted','Ignore terrain penalties on scree and steep inclines. Requires elevations.'),
       (6,'Skirmish +2d6','Two dice of precision damage.'),
       (7,'Camouflage','Allows Hide checks without cover in natural terrain. Requires exploration hiding.'),
       (8,'Skirmish +2 AC','The conditional defence bonus rises to two.'),
       (10,'Skirmish +3d6','Three dice of precision damage.')]:
        key='highland-stalker-'+str(n)
        grant(key,name,benefit)
        stalker['features'].append(dict(at=n,id=key))
    p['classes'].append(stalker)
    if 'survival' not in classes['scout']['class_skills']:classes['scout']['class_skills'].append('survival')
    for cid in ['scout','ranger','rogue','bard','monk','barbarian','druid']:
        for skill in ['listen','spot']:
            if cid=='bard' and skill=='spot':continue
            if skill not in classes[cid]['class_skills']:classes[cid]['class_skills'].append(skill)
    return p

def digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def write(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def enable_versions(text):
    text=re.sub(r'"trhgd-character-v34"(\s*)\]',r'"trhgd-character-v34","trhgd-character-v37"\1]',text)
    text=text.replace('["trhgd-character-v34","34.0.0",3]]','["trhgd-character-v34","34.0.0",3],["trhgd-character-v37","37.0.0",3]]')
    return text.replace('const NEW_PACK := "trhgd-character-v34"','const NEW_PACK := "trhgd-character-v37"')

if __name__=='__main__':
    pack=content()
    manifest=json.loads((DATA/'packs.json').read_text(encoding='utf-8'))
    rows=manifest['packs']
    if rows[-1]['rules_ref']['pack_id']==PACK:
        rows.pop()
    assert rows[-1]['rules_ref']['pack_id']==OLD
    pin={k:pack[k] for k in ('pack_id','rules_version','schema_version','engine_schema')}
    pin['content_hash']=digest(pack)
    rows.append(dict(path='res://data/rules/'+PACK+'.json',rules_ref=pin))
    write(DATA/(PACK+'.json'),pack)
    write(DATA/'packs.json',manifest)
    for path in (ROOT/'scripts').rglob('*.gd'):
        text=path.read_text(encoding='utf-8')
        after=enable_versions(text)
        if after!=text:
            path.write_text(after,encoding='utf-8',newline='\n')
    print(pin)
