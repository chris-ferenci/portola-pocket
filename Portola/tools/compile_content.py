"""Compile editable festival data to a semantic scene_apply operation plan."""
import json, textwrap, uuid, runpy, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if json.loads((ROOT/'figma-world.json').read_text()).get('version')==2:
    runpy.run_path(str(ROOT/'tools/build_zone_scripts.py'),run_name='__main__')
    sys.exit(0)
SCENE='cfe0309a-920b-5405-ac40-ff448a7132ca'
def event(command,args=None,children=None):
    v={'id':str(uuid.uuid4()),'command':command,'args':args or {}}
    if children is not None: v['children']=children
    return v
def text(s):
    lines=[line for original in s.split('\n') for line in (textwrap.wrap(original,16) or [''])]
    pages=['\n'.join(lines[i:i+3]) for i in range(0,len(lines),3)]
    return event('EVENT_TEXT',{'text':pages[0] if len(pages)==1 else pages})
def setv(v,n): return event('EVENT_SET_VALUE',{'variable':str(v),'value':{'type':'number','value':n}})
def cond(v,n,yes,no=None):
    return event('EVENT_IF',{'condition':{'type':'eq','valueA':{'type':'variable','value':str(v)},'valueB':{'type':'number','value':n}}},{'true':yes,'false':no or []})
def menu(v,options,cancel_on_b=True):
    return event('EVENT_MENU',{'variable':str(v),'items':len(options),'layout':'menu','cancelOnB':cancel_on_b,'cancelOnLastOption':False,**{f'option{i+1}':s for i,s in enumerate(options)}})
sprites=[json.loads((ROOT/f'assets/sprites/attendee_{s}.png.gbsres').read_text())['id'] for s in ['cap','crop','bob']]
board=json.loads((ROOT/'assets/sprites/noticeboard.png.gbsres').read_text())['id']
def looks():
    return [text('YOUR AVATAR\nChoose a look.\nChange it later.'),menu(0,['Cap','Cropped hair','Bob'],False),*[cond(0,i+1,[event('EVENT_ACTOR_SET_SPRITE',{'actorId':'player','spriteSheetId':s})]) for i,s in enumerate(sprites)]]
guide=[text('POCKET GUIDE\nArrow keys: walk\nZ: read signs'),text('Enter: this menu\nP: new look\nX: close menu'),text('Yellow path:\nFollow it north.\n5 stages to find!')]
pause=[menu(1,['Field guide','Change look','Save progress','Load progress','Passport','Close']),cond(1,1,guide),cond(1,2,looks()),cond(1,3,[event('EVENT_SAVE_DATA',{'saveSlot':0},{'true':[text('Progress saved.')],'load':[text('Welcome back!')]})]),cond(1,4,[event('EVENT_IF_SAVED_DATA',{'saveSlot':0},{'true':[event('EVENT_LOAD_DATA',{'saveSlot':0})],'false':[text('No save yet.\nUse Save progress\nto keep your trip.')]})])]
intro=[event('EVENT_TEXT_SET_ANIMATION_SPEED',{'speedIn':0,'speedOut':0,'speed':0,'allowFastForward':True}),event('EVENT_SET_INPUT_SCRIPT',{'input':['start'],'override':True},{'true':pause}),event('EVENT_SET_INPUT_SCRIPT',{'input':['select'],'override':True},{'true':looks()}),text('PORTOLA POCKET\n2026 / PIER 80\nExplore your way'),text('Unofficial game.\nStylized layout.\nExplore freely.'),*looks(),text('Arrow keys: walk\nZ: read signs\nEnter: menu')]
ops=[{'type':'scene.update','properties':{'script':intro}}]
def actor(name,x,y,script,sprite=board):
    existing=[json.loads(p.read_text()) for p in (ROOT/'project/scenes/portola_2026_pier_80/actors').glob('*.gbsres')]
    match=next((a for a in existing if a['name']==name),None)
    op={'type':'actor.update' if match else 'actor.create','name':name,'x':x,'y':y,'spriteSheetId':sprite,'direction':'down','properties':{'script':script,'isPinned':False,'collisionGroup':''}}
    if match: op['actorId']=match['id']
    ops.append(op)
data=json.loads((ROOT/'festival.json').read_text())
passport=[text('STAGE PASSPORT\nRead each board\nto earn a stamp.')]
for i,s in enumerate(data['stages']):
    passport.append(cond(10+i,1,[text(s['name']+'\nStamp collected!')],[text(s['name']+'\nNot visited yet.')]))
passport.append(cond(40,1,[text('DISCO BADGE\nSecret collected!')],[text('DISCO BADGE\nKeep exploring.')]))
pause.append(cond(1,5,passport))
for i,s in enumerate(data['stages']):
    def pages(day):
        result=[text(f"{s['name'].upper()}\n{'SAT SEP 26' if day==0 else 'SUN SEP 27'}\nAll times PDT.")]
        for name,time in s['days'][day]:
            result.append(text('\n'.join(textwrap.wrap(name,16))+f'\n{time}'))
        return result
    actor(s['name']+' set times',s['x'],s['y'],[setv(10+i,1),menu(1,['Saturday','Sunday','Close']),cond(1,1,pages(0)),cond(1,2,pages(1))])
actor('Food directory',6,22,[text('FOOD DIRECTORY\n2026 vendor picks\nBrowse the list.'),*[text(name) for name in data['food']],text('Vendor selection\nfrom official\n2026 food guide.')])
actor('Merch table',15,22,[text('MERCH / DEMO\nSample catalog.\nStock unverified.'),menu(1,['Festival tee','Hoodie','Poster','Cap','Close']),*[cond(1,i+1,[text(f'{name.upper()}\nPreview item.\nNo purchase here.')]) for i,name in enumerate(data['merch']['items'])]])
actor('Style booth',6,44,looks())
actor('Water station',32,44,[text('WATER STATION\nTake a breather.\nRefill and roam.')])
actor('Gate host',25,42,[text('Welcome to\nPortola Pocket!\nEnter: field guide'),text('Try all 5 stage\nboards. There is\na disco secret.')],sprites[1])
actor('Disco raccoon',43,20,[cond(40,1,[text('The raccoon nods.\nYou already have\nthe disco badge.')],[text('A disco raccoon!\nYou found the\nsecret badge.'),setv(40,1),text('Save your trip\nfrom the Enter\nmenu to keep it.')])],json.loads((ROOT/'assets/sprites/disco_raccoon.png.gbsres').read_text())['id'])
actor('Festival friend',24,25,[text('Meet me by the\ncrane after\nthat last set!')],sprites[0])
ops += [{'type':'variable.upsert','variableId':str(i),'name':name,'symbol':f'var_portola_{i}'} for i,name in [(0,'Avatar choice'),(1,'Menu choice'),(40,'Disco badge'),*[(10+i,s['name']+' visited') for i,s in enumerate(data['stages'])]]]
(ROOT/'tools/content-plan.json').write_text(json.dumps({'sceneId':SCENE,'operations':ops},indent=2)+'\n')
print(f'Compiled {len(ops)} operations from festival.json')
