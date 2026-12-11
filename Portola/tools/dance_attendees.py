"""Prepare small stationary dance loops without adding more hardware sprites."""
import json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/'figma-world.json').read_text())
NS=uuid.UUID('ba852cb6-d205-45f5-8f85-6aa1e69c866e')
plans=[]
for zi,z in enumerate(cfg['zones']):
    if z['id']=='grounds':continue
    actors_dir=(ROOT/z['scenePath']).parent/'actors'
    dancer=next(json.loads(p.read_text()) for p in actors_dir.glob('*.gbsres') if 'dancer' in json.loads(p.read_text())['name'].lower())
    def ev(command,args,i):return dict(id=str(uuid.uuid5(NS,z['id']+'/'+str(i))),command=command,args=args)
    script=[]
    for i,direction in enumerate(['left','down','right','down']):
        script.append(ev('EVENT_ACTOR_SET_DIRECTION',{'actorId':'$self$','direction':{'type':'direction','value':direction}},i*2))
        script.append(ev('EVENT_WAIT',{'units':'frames','frames':{'type':'number','value':18+zi*2}},i*2+1))
    old=dancer['updateScript']
    if old and [x['id'] for x in old]!=[x['id'] for x in script]:raise ValueError('Preserve the existing dancer update script: '+dancer['name'])
    plans.append(dict(sceneId=z['sceneId'],operations=[dict(type='actor.update',actorId=dancer['id'],properties={'updateScript':script})]))
(ROOT/'tools/dancer-plan.json').write_text(json.dumps(plans,separators=(',',':')))
print('Prepared three stationary dance loops; native actor counts are unchanged.')
