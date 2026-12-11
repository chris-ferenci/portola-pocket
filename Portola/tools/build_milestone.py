"""Prepare guarded native edits for onboarding, starter goals and audio.

Run after build_zone_scripts.py when regenerating festival content. Only scene
initialization, the gate host and explicitly owned objective prefixes change.
Existing schedule pages, vendor content, dancer updates and portals survive.
"""
import copy,json,uuid,textwrap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
WELCOME='61502c47-6cb5-5120-a734-3e57aeec1879'
GROUND='6524a0df-2b83-5952-b31f-63b95fb735cc'
MUSIC=str(uuid.uuid5(NS,'music/harbor-beat'))
VARIABLES={50:'Festival wristband',51:'First stage discovered',52:'Food discovered',53:'Explorer badge',54:'Music off',55:'Effects off',56:'Welcome menu choice',57:'First visit introduction',59:'Field menu choice'}
VARIABLES.update({60:'Stage lights off',61:'Settings choice',62:'DJ choice',63:'Light phase',75:'Meet the DJs badge',**{70+i:'Met DJ '+s for i,s in enumerate(['Tide','Gantry','Rivet','Buoy','Orbit'])}})
VARIABLES.update({80:'Avatar skin tone',81:'Avatar outfit',82:'Builder selected row',90:'Raccoon Bucks',**{i:'Raccoon Bucks receipt '+str(i) for i in range(100,115)}})
VARIABLES.update({115:'Bucks receipt / dance champion',120:'Battle / your vibe',121:'Battle / Orbit vibe',122:'Battle / focus',123:'Battle / Orbit cue',124:'Battle / move',125:'Battle / round',126:'Despacio Dance Champion',130:'Battle / return x',131:'Battle / return y'})
VARIABLES.update({127:'Despacio encounter spent this visit',128:'Battle / walk-in encounter'})
SPRITES=[json.loads((ROOT/f'assets/sprites/attendee_{x}.png.gbsres').read_text())['id'] for x in ['cap','crop','bob']]
def uid(s):return str(uuid.uuid5(NS,'milestone/'+s))
def ev(command,args=None,children=None):
    e=dict(command=command,args=args or {})
    if children is not None:e['children']=children
    return e
def val(n):return dict(type='number',value=n)
def setv(v,n):return ev('EVENT_SET_VALUE',dict(variable=str(v),value=val(n)))
def condition(v,n):return dict(type='eq',valueA=dict(type='variable',value=str(v)),valueB=val(n))
def iff(v,n,yes,no=None):return ev('EVENT_IF',dict(condition=condition(v,n)),{'true':yes,'false':no or []})
def text(s):
    lines=[part for line in s.split('\n') for part in (textwrap.wrap(line,16) or [''])]
    pages=['\n'.join(lines[i:i+3]) for i in range(0,len(lines),3)]
    return ev('EVENT_TEXT',dict(text=pages[0] if len(pages)==1 else pages))
def menu(v,options,cancel=True):return ev('EVENT_MENU',dict(variable=str(v),items=len(options),layout='menu',cancelOnB=cancel,cancelOnLastOption=False,**{'option'+str(i+1):s for i,s in enumerate(options)}))
def assign(es,key):
    for i,e in enumerate(es):
        e['id']=uid(key+'/'+str(i))
        for branch,children in e.get('children',{}).items():assign(children,key+'/'+str(i)+'/'+branch)
    return es
def switch(scene,x,y,d='down'):return ev('EVENT_SWITCH_SCENE',dict(sceneId=scene,x=val(x),y=val(y),direction=d,fadeSpeed='2'))
def sprite(i):return ev('EVENT_ACTOR_SET_SPRITE',dict(actorId='player',spriteSheetId=SPRITES[i]))
def restore():
    from player_progress import restore as detailed_restore
    return detailed_restore()
def music():return iff(54,0,[ev('EVENT_MUSIC_PLAY',dict(musicId=MUSIC))],[ev('EVENT_MUSIC_STOP')])
def chime():return iff(55,0,[ev('EVENT_SOUND_PLAY_EFFECT',dict(type='tone',frequency=880,duration=.08,wait=True,priority='medium')),ev('EVENT_SOUND_PLAY_EFFECT',dict(type='tone',frequency=1175,duration=.1,wait=True,priority='medium'))])
def reward():
    return iff(50,1,[iff(51,1,[iff(52,1,[iff(53,0,[setv(53,1),chime(),text('EXPLORER BADGE!\nYour first three\nmemories earned.'),text('Keep exploring.\nFive stage stamps\nand secrets wait!')])])])])
def award(v,title):return iff(v,0,[setv(v,1),chime(),text(title+'\nMemory collected'),reward()])
def objectives():
    out=[text('YOUR FIRST THREE\nCollect memories\nat your own pace.')]
    for v,title,hint in [(50,'Meet the host','Under the arch.'),(51,'Find a stage','Read any board.'),(52,'Discover food','Visit FOOD.')]:
        out.append(iff(v,1,[text(title+'\nSTAMP COLLECTED')],[text(title+'\n'+hint)]))
    out.append(iff(53,1,[text('EXPLORER BADGE\nCollected!')],[text('Three memories\nearn your first\nExplorer badge.')]))
    return out
def next_hint():return iff(50,0,[text('NEXT: GATE HOST\nUnder the arch.\nWalk up. Press Z.')],[iff(51,0,[text('NEXT: A STAGE\nFind a set-times\nboard. Press Z.')],[iff(52,0,[text('NEXT: FOOD\nFood is east of\nthe Warehouse.')],[text('All three earned!\nTry five stages\nand disco clues.')])])])
def look():
    from player_progress import look as detailed_look
    return detailed_look()
def start_menu(old_stamps):
    passport=[menu(1,['Goals','Stages','Close']),iff(1,1,objectives()+[next_hint()]),iff(1,2,old_stamps)]
    save=ev('EVENT_SAVE_DATA',{'saveSlot':0},{'true':[text('Progress saved.')],'load':[music(),*restore(),text('Welcome back!')]})
    load=ev('EVENT_IF_SAVED_DATA',{'saveSlot':0},{'true':[ev('EVENT_LOAD_DATA',{'saveSlot':0})],'false':[text('No save yet.\nUse Save progress\nto keep your trip.')]})
    body=[menu(59,['Passport','Guide','Look','Save','Load','Music','Effects','Close']),
          iff(59,1,passport),iff(59,2,[text('POCKET GUIDE\nArrows: walk\nZ: interact'),text('Enter: passport\nP: change look\nX: close menu'),next_hint()]),iff(59,3,look()),iff(59,4,[save]),iff(59,5,[load]),
          iff(59,6,[iff(54,0,[setv(54,1),ev('EVENT_MUSIC_STOP'),text('Music off.')],[setv(54,0),ev('EVENT_MUSIC_PLAY',{'musicId':MUSIC}),text('Music on.')])]),
          iff(59,7,[iff(55,0,[setv(55,1),text('Effects off.')],[setv(55,0),chime(),text('Effects on.')])])]
    return ev('EVENT_SET_INPUT_SCRIPT',{'input':['start'],'override':True},{'true':body})
def prepare():
    cfg=json.loads((ROOT/'figma-world.json').read_text());plans=[]
    for z in cfg['zones']:
        path=ROOT/z['scenePath'];scene=json.loads(path.read_text());init=scene['script']
        # Extract the original, generated stage passport from either menu version.
        def find_stamps(es):
            for e in es:
                if e.get('command')=='EVENT_TEXT' and e.get('args',{}).get('text')=='STAGE PASSPORT\nRead each board\nto earn a stamp.':return es
                for branch in e.get('children',{}).values():
                    result=find_stamps(branch)
                    if result:return result
        stamps=copy.deepcopy(find_stamps(init));assert stamps,'Missing existing stage passport'
        script=[ev('EVENT_TEXT_SET_ANIMATION_SPEED',{'speedIn':0,'speedOut':0,'speed':0,'allowFastForward':True}),start_menu(stamps),ev('EVENT_SET_INPUT_SCRIPT',{'input':['select'],'override':True},{'true':look()}),*restore(),music()]
        if z['id']=='grounds':script.append(iff(57,0,[setv(57,1),text('WELCOME TO\nPORTOLA! Meet the\nhost at the arch'),text('Arrows: walk\nZ: talk or read\nEnter: passport')]))
        ops=[dict(type='scene.update',properties={'script':assign(script,z['id']+'/init')})]
        for p in (path.parent/'actors').glob('*.gbsres'):
            a=json.loads(p.read_text())
            from player_progress import strip_owned
            original=strip_owned(a['script']);name=a['name'];owned=uid(z['id']+'/'+name+'/prefix/0')
            if original and original[0]['id']==owned:original=original[1:]
            prefix=[]
            if name=='Gate host':
                content=[iff(50,0,[text('Hey! Your\nwristband and\npassport are here.'),award(50,'WRISTBAND READY'),text('Try a stage board\nand the food list.\nEnter: your goals.')],[text('Welcome back!\nYour passport has\nyour next clue.'),next_hint()])]
            elif name.endswith('set times'):
                # Replace the original unconditional stage flag with first-read feedback.
                flag=int(next(e for e in original if e['command']=='EVENT_SET_VALUE')['args']['variable']) if any(e['command']=='EVENT_SET_VALUE' for e in original) else next(10+i for i,s in enumerate(json.loads((ROOT/'festival.json').read_text())['stages']) if s['name']+' set times'==name)
                original=[e for e in original if not(e['command']=='EVENT_SET_VALUE' and e['args']['variable']==str(flag))]
                prefix=[iff(flag,0,[setv(flag,1),chime(),text('STAGE STAMP\n'+name.replace(' set times','')+'\nPassport stamped'),award(51,'FIRST STAGE')])]
                content=assign(prefix,z['id']+'/'+name+'/prefix')+original
            elif name=='Food directory':content=assign([award(52,'FOOD DISCOVERED')],z['id']+'/'+name+'/prefix')+original
            else:continue
            if name=='Gate host':content=assign(content,z['id']+'/host')
            ops.append(dict(type='actor.update',actorId=a['id'],properties={'script':content}))
        plans.append(dict(sceneId=z['sceneId'],operations=ops))
    # The title appears on each boot; Continue only appears when slot zero exists.
    title=[text('PORTOLA POCKET\n2026 / PIER 80'),ev('EVENT_IF_SAVED_DATA',{'saveSlot':0},{'true':[menu(56,['New trip','Continue'],False)],'false':[menu(56,['New trip'],False)]}),iff(56,2,[ev('EVENT_LOAD_DATA',{'saveSlot':0})])]
    reset=[setv(v,0) for v in [0,1,10,11,12,13,14,40,*VARIABLES.keys()] if v!=56]
    room_init=[ev('EVENT_TEXT_SET_ANIMATION_SPEED',{'speedIn':0,'speedOut':0,'speed':0,'allowFastForward':True}),music(),*title,*reset,music(),ev('EVENT_SET_INPUT_SCRIPT',{'input':['start'],'override':True},{'true':[text('CHOOSE YOUR LOOK\nWalk to a dancer.\nZ: preview look.')]}),ev('EVENT_SET_INPUT_SCRIPT',{'input':['select'],'override':True},{'true':[text('All three looks\nare above you.\nZ: preview look.')]}),text('CHOOSE YOUR LOOK\nWalk to a dancer.\nZ: preview look.')]
    ops=[dict(type='scene.update',properties={'script':assign(room_init,'welcome/init')}),dict(type='collision.edit',edits=[dict(shape='rectangle',x=0,y=0,width=20,height=4,value=15),dict(shape='rectangle',x=0,y=4,width=1,height=14,value=15),dict(shape='rectangle',x=19,y=4,width=1,height=14,value=15),dict(shape='rectangle',x=1,y=17,width=18,height=1,value=15)])]
    welcome_path=ROOT/'project/scenes/portola_welcome_and_avatar_selection'
    existing={json.loads(p.read_text())['id'] for p in (welcome_path/'actors').glob('*.gbsres')} if (welcome_path/'actors').exists() else set()
    for i,name in enumerate(['Cap','Crop','Bob']):
        aid=uid('avatar/'+str(i));script=[sprite(i),text(name.upper()+'\nA look for your\nfestival story.'),menu(1,['Go!','Browse'],False),iff(1,1,[setv(0,i+1),switch(GROUND,8,33)])]
        dance=[]
        for direction in ['left','down','right','down']:dance.extend([ev('EVENT_ACTOR_SET_DIRECTION',{'actorId':'$self$','direction':{'type':'direction','value':direction}}),ev('EVENT_WAIT',{'frames':val(18),'units':'frames'})])
        op=dict(type='actor.update' if aid in existing else 'actor.create',name='Avatar / '+name,x=3+i*6,y=7,spriteSheetId=SPRITES[i],direction='down',properties={'script':assign(script,'welcome/avatar/'+str(i)),'updateScript':assign(dance,'welcome/dance/'+str(i)),'moveSpeed':1,'animSpeed':15})
        op['actorId' if aid in existing else 'id']=aid;ops.append(op)
    ops.extend(dict(type='variable.upsert',variableId=str(v),name=name,symbol='var_portola_'+str(v)) for v,name in VARIABLES.items())
    plans.append(dict(sceneId=WELCOME,operations=ops))
    from quick_start import replace_onboarding
    replace_onboarding(plans)
    from stage_hosts import enhance
    enhance(plans)
    from dance_battle import enhance as battle_enhance
    battle_enhance(plans)
    from player_progress import enhance as player_enhance
    player_enhance(plans)
    (ROOT/'tools/milestone-plan.json').write_text(json.dumps(plans,indent=2)+'\n')
    print('Prepared quick startup, music controls, and starter objectives across',len(plans),'scenes.')
if __name__=='__main__':prepare()
