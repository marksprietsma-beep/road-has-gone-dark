"""Independent coverage checks against the installed rules, not the recipe."""
import hashlib,json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/'data/rules'
manifest=json.loads((root/'packs.json').read_text(encoding='utf-8'))['packs']
def read(version):
    row=manifest[version-1]
    assert row['path']==f'res://data/rules/trhgd-character-v{version}.json'
    data=json.loads((root/Path(row['path']).name).read_text(encoding='utf-8'))
    assert row['rules_ref']['content_hash']==hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return data

before,current=read(35),read(36)
for key in before:
    if key in ('features','resources','statuses','abilities'):
        assert current[key][:len(before[key])]==before[key]
    elif key not in ('pack_id','rules_version','classes'):
        assert current[key]==before[key]
def table(key):
    rows=current[key]
    result={row['id']:row for row in rows}
    assert len(rows)==len(result)
    return result
abilities=table('abilities')
features=table('features')
resources=table('resources')
schools=set()
routes=0
signatures=set()
for base,cls in zip(before['classes'],current['classes'],strict=True):
    if cls['class_kind']!='base':
        assert base==cls
        continue
    cid=cls['id']
    pool='path-'+cid
    groups=[g for g in cls['career_choices'] if g['id']==pool]
    assert len(groups)==1 and groups[0]['at']==5 and len(groups[0]['options'])==3
    assert dict(cls,career_choices=[g for g in cls['career_choices'] if g['id']!=pool])==base
    assert resources[pool]['refresh']=='eligible_rest'
    alternatives=set()
    for path in groups[0]['options']:
        assert path['requirements']==dict(op='all',args=[])
        schools.add(path['name'])
        feature=features[path['features'][0]]
        assert feature['resources']==[pool] and len(feature['abilities'])==3
        route=[]
        for level,key in zip([5,10,15],feature['abilities'],strict=True):
            row=abilities[key]
            assert row['requirements']==dict(op='class_level',id=cid,min=level)
            assert row['cost']['resources']=={pool:2 if level==15 else 1}
            assert row['cost']['main']+row['cost']['move']==1
            assert row['effects']
            route.append(json.dumps([row['targeting'],row['effects'],row['cost']['main']],sort_keys=True))
        alternatives.add(tuple(route))
        signatures.add(tuple(route))
        routes+=1
    assert len(alternatives)==3,cid
assert routes==96 and len(schools)==len(signatures)==34
print('Verified 96 alternatives, 34 distinct mechanical sequences, unchanged prestige rules and existing content.')
