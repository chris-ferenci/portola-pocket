"""Prepare stable native scripts for the authored multi-zone world."""
import json,uuid,copy,textwrap
from pathlib import Path
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
ROOT=Path(__file__).resolve().parents[1]
world=json.loads((ROOT/'world-zones.json').read_text())
old=json.loads((ROOT/'project/scenes/portola_2026_pier_80/scene.gbsres').read_text())
actors={a['name']:a for p in (ROOT/'project/scenes/portola_2026_pier_80/actors').glob('*.gbsres') for a in [json.loads(p.read_text())]}
data=json.loads((ROOT/'festival.json').read_text())
sprites=[json.loads((ROOT/f'assets/sprites/attendee_{s}.png.gbsres').read_text())['id'] for s in ['cap','crop','bob']]
board=json.loads((ROOT/'assets/sprites/noticeboard.png.gbsres').read_text())['id']
def uid(s):return str(uuid.uuid5(NS,s))
def remap(events,prefix):
    out=copy.deepcopy(events)
    def walk(es,path):
        for i,e in enumerate(es):
            key=f'{path}/{i}';e['id']=uid(key)
            if e.get('command')=='EVENT_TEXT' and 'Yellow path' in str(e.get('args')): e['args']['text']='PORTOLA ZONES\nDoorways lead to\nindoor stages.'
            for branch,children in e.get('children',{}).items():walk(children,key+'/'+branch)
    walk(out,prefix);return out
def event(command,args=None,children=None):
    r={'command':command,'args':args or {}}
    if children is not None:r['children']=children
    return r
def text(s):
    lines=[x for l in s.split('\n') for x in textwrap.wrap(l,16)]
    pages=['\n'.join(lines[i:i+3]) for i in range(0,len(lines),3)]
    return event('EVENT_TEXT',{'text':pages[0] if len(pages)==1 else pages})
def cond(v,n,yes):return event('EVENT_IF',{'condition':{'type':'eq','valueA':{'type':'variable','value':str(v)},'valueB':{'type':'number','value':n}}},{'true':yes,'false':[]})
def schedule(stage,index):
    script=[event('EVENT_SET_VALUE',{'variable':str(10+index),'value':{'type':'number','value':1}}),event('EVENT_MENU',{'variable':'1','items':3,'layout':'menu','cancelOnB':True,'option1':'Saturday','option2':'Sunday','option3':'Close'})]
    for day in range(2):
        pages=[text(stage['name'].upper()+'\n'+('SAT SEP 26' if day==0 else 'SUN SEP 27')+'\nAll times PDT.')]
        pages += [text(name+'\n'+time) for name,time in stage['days'][day]]
        script.append(cond(1,day+1,pages))
    return script
plans=[]
for z in world['zones']:
    scene_dir=(ROOT/z['scenePath']).parent
    existing_actors={a['id']:a for p in (scene_dir/'actors').glob('*.gbsres') for a in [json.loads(p.read_text())]}
    existing_triggers={json.loads(p.read_text())['id'] for p in (scene_dir/'triggers').glob('*.gbsres')}
    # Rebind scene-local inputs; global avatar and passport variables survive.
    initial=remap(old['script'][:3],z['id']+'/init/common')
    if z['id']=='grounds':initial+=remap([cond(0,0,old['script'][3:])],z['id']+'/init/first-visit')
    for i,s in enumerate(sprites):initial+=remap([cond(0,i+1,[event('EVENT_ACTOR_SET_SPRITE',{'actorId':'player','spriteSheetId':s})])],z['id']+'/init/restore/'+str(i))
    ops=[{'type':'scene.update','properties':{'script':initial}}]
    for a in z['actors']:
        source=actors.get(a['name']);props={}
        if source:
            sprite=source['spriteSheetId'];script=source['script']
            props={k:copy.deepcopy(v) for k,v in source.items() if k not in ['id','_index','_resourceType','symbol','x','y','name','spriteSheetId','script']}
        else:sprite=sprites[1];script=[text('Feel that bass.\nSee you at the\nnext stage!')]
        if a['name'].endswith('set times'):
            ix=next(i for i,s in enumerate(data['stages']) if s['name']+' set times'==a['name']);script=schedule(data['stages'][ix],ix)
        props['script']=remap(script,z['id']+'/actor/'+a['name'])
        existing=existing_actors.get(a['id'])
        op={'type':'actor.update' if existing else 'actor.create','name':a['name'],'symbol':'actor_'+z['id']+'_'+a['name'].lower().replace(' ','_'),'x':existing['x'] if existing else a['x']//8,'y':existing['y'] if existing else a['y']//8,'spriteSheetId':sprite,'direction':'down','properties':props}
        op['actorId' if existing else 'id']=a['id'];ops.append(op)
    for p in z['portals']:
        if p['triggerId'] not in existing_triggers:
            ops.append({'type':'trigger.create','id':p['triggerId'],'name':'Portal / '+p['id'],'x':p['x']//8,'y':p['y']//8,'width':p['width']//8,'height':p['height']//8})
    plans.append({'sceneId':z['sceneId'],'operations':ops})
(ROOT/'tools/zone-scripts-plan.json').write_text(json.dumps(plans,separators=(',',':')))
print('Prepared',len(plans),'zone script plans')
