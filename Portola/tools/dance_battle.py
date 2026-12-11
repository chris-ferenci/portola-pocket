"""Native walk-in Despacio encounter, plus optional DJ Orbit rematches."""
import copy,json,uuid
from pathlib import Path
import build_milestone as m
from draw_assets import Canvas
from battle_audio import MUSIC as BATTLE_MUSIC
ROOT=Path(__file__).resolve().parents[1]
def uid(s):return str(uuid.uuid5(m.NS,'dance-battle/'+s))
SCENE=uid('despacio/scene')
DESPACIO='c5483fee-8d62-53ee-b656-a9c2c25312bf'
OPPONENT=uid('despacio/opponent')
ENCOUNTER=uid('despacio/floor-encounter')
VARIABLES={120:'Battle / your vibe',121:'Battle / Orbit vibe',122:'Battle / focus',123:'Battle / Orbit cue',124:'Battle / move',125:'Battle / round',126:'Despacio Dance Champion',127:'Despacio encounter spent this visit',128:'Battle / walk-in encounter',130:'Battle / return x',131:'Battle / return y',115:'Bucks receipt / dance champion'}
def wait(frames):return m.ev('EVENT_WAIT',{'frames':m.val(frames),'units':'frames'})
def position(actor,x,y):return m.ev('EVENT_ACTOR_SET_POSITION',{'actorId':actor,'x':m.val(x),'y':m.val(y),'units':'pixels'})
def direction(actor,d):return m.ev('EVENT_ACTOR_SET_DIRECTION',{'actorId':actor,'direction':{'type':'direction','value':d}})
def home(actor):return (32,80,'up') if actor=='player' else (112,48,'left')
def intro_slide():
    out=[m.ev('EVENT_ACTOR_HIDE',{'actorId':OPPONENT}),position(OPPONENT,168,48),position('player',0,80),direction(OPPONENT,'left'),direction('player','up'),m.ev('EVENT_ACTOR_SHOW',{'actorId':OPPONENT})]
    for step in range(15):out.extend([position(OPPONENT,168-step*4,48),position('player',round(step*32/14),80),wait(3)])
    return out
def move_animation(actor,kind):
    x,y,facing=home(actor);out=[]
    if kind=='spin':
        for i,d in enumerate(['left','up','right','down']):out.extend([direction(actor,d),position(actor,x,y-(3 if i%2 else 0)),wait(5)])
    elif kind=='pose':out.extend([direction(actor,'down'),position(actor,x,y-4),wait(12),position(actor,x,y),wait(5)])
    else:
        for dx,d in [(-4,'left'),(4,'right'),(0,facing)]:out.extend([position(actor,x+dx,y),direction(actor,d),wait(5)])
    out.extend([position(actor,x,y),direction(actor,facing)])
    return out
def recoil(actor,blocked=False):
    x,y,facing=home(actor);dx=(-1 if actor=='player' else 1)*(2 if blocked else 5)
    return [position(actor,x+dx,y),wait(5),position(actor,x,y),wait(4)]
def move_sound(kind):
    return m.iff(55,0,[m.ev('EVENT_SOUND_PLAY_EFFECT',{'type':'tone','frequency':{'groove':550,'spin':880,'pose':440}[kind],'duration':.06,'wait':False,'priority':'medium'})])
def action(actor,kind,target=None,blocked=False):
    return [move_sound(kind),*move_animation(actor,kind),*(recoil(target,blocked) if target else [])]
def victory_animation():
    out=move_animation('player','spin')
    for step in range(1,9):out.extend([position(OPPONENT,112+step*7,48),wait(3)])
    return out
def compare(v,op,n,yes,no=None):
    return m.ev('EVENT_IF',{'condition':{'type':op,'valueA':{'type':'variable','value':str(v)},'valueB':m.val(n)}},{'true':yes,'false':no or []})
def math(v,operation,value):return m.ev('EVENT_VARIABLE_MATH',dict(vectorX=str(v),operation=operation,other='val',value=value,clamp=True))
def return_to_floor():
    e=m.switch(DESPACIO,0,0,'down');e['args'].update(x={'type':'variable','value':'130'},y={'type':'variable','value':'131'});return e
def enter(automatic=False):return [m.setv(127,1),m.setv(128,int(automatic)),m.ev('EVENT_ACTOR_GET_POSITION',{'actorId':'player','vectorX':'130','vectorY':'131','units':'tiles'}),m.switch(SCENE,4,10,'up')]
def encounter_script():return m.assign([m.iff(126,0,[m.iff(127,0,enter(True))])],'dance-battle/encounter')
def battle_music():return m.iff(54,0,[m.ev('EVENT_MUSIC_PLAY',{'musicId':BATTLE_MUSIC})],[m.ev('EVENT_MUSIC_STOP')])
def stats():
    # Background glyphs must not share the window's transient VWF tile cache.
    # Each counter/meter cell owns a unique background tile, replaced from a
    # native tileset. Labels are baked into the authored backdrop.
    def var(v):return {'type':'variable','value':str(v)}
    def op(kind,a,b):return {'type':kind,'valueA':a,'valueB':b}
    def tile(x,y,index):return m.ev('EVENT_REPLACE_TILE_XY',{'x':m.val(x),'y':m.val(y),'tilesetId':uid('digits'),'tileIndex':index,'tileSize':'8px'})
    out=[]
    for v,x,y,div in [(90,15,1,100),(90,16,1,10),(90,17,1,1),(121,5,5,10),(121,6,5,1),(120,13,10,10),(120,14,10,1),(122,13,11,1)]:
        out.append(tile(x,y,op('mod',op('div',var(v),m.val(div)),m.val(10))))
    for v,x,y in [(121,1,6),(120,12,9)]:
        for i in range(6):
            fill=op('min',m.val(4),op('max',m.val(0),op('sub',var(v),m.val(i*4))))
            out.append(tile(x+i,y,op('add',m.val(10),fill)))
    return out
def groove():return [*action('player','groove',OPPONENT),m.iff(123,2,[math(121,'sub',7),*stats(),m.text('Groove breaks\nthe pose!\nOrbit vibe -7.')],[math(121,'sub',4),*stats(),m.text('Keep the groove.\nOrbit vibe -4.')])]
def player_turn():
    return [m.iff(124,1,groove()),m.iff(124,2,[compare(122,'gt',0,[math(122,'sub',1),*action('player','spin',OPPONENT),m.iff(123,0,[math(121,'sub',9),*stats(),m.text('Spin counters\nthe groove!\nOrbit vibe -9.')],[math(121,'sub',7),*stats(),m.text('A sharp spin!\nOrbit vibe -7.')])],[m.text('Low focus.\nGroove instead.'),*groove()])]),m.iff(124,3,[*action('player','pose'),math(120,'add',4),compare(120,'gt',24,[m.setv(120,24)]),math(122,'add',1),compare(122,'gt',3,[m.setv(122,3)]),math(121,'sub',1),*stats(),m.text('Catch the beat.\nVibe +4 Focus +1\nOrbit vibe -1.')])]
def opponent_turn():
    return [m.iff(123,0,[*action(OPPONENT,'groove','player'),math(120,'sub',5),*stats(),m.text('Orbit grooves.\nYour vibe -5.')]),m.iff(123,1,[m.iff(124,3,[*action(OPPONENT,'spin','player',True),math(120,'sub',1),*stats(),m.text('Pose blocked it!\nYour vibe -1.')],[*action(OPPONENT,'spin','player'),math(120,'sub',8),*stats(),m.text('Orbit spins!\nYour vibe -8.')])]),m.iff(123,2,[*action(OPPONENT,'pose'),math(121,'add',3),compare(121,'gt',24,[m.setv(121,24)]),*stats(),m.text('Orbit resets.\nOrbit vibe +3.')])]
def init():
    from player_progress import restore,hide,credit
    from player_art import uid as palette_uid
    win=[*victory_animation(),m.iff(126,0,[m.setv(126,1),credit(126),*stats(),m.chime(),m.text('DANCE CHAMPION!\n25 RACCOON BUCKS\nFirst win bonus.')],[m.text('Great rematch!\nChampion status\nalready earned.')]),return_to_floor()]
    lose=[m.text('Out of vibe!\nCatch your breath.\nNo Bucks lost.'),return_to_floor()]
    leave=[m.text('Another time!\nNo Bucks lost.'),return_to_floor()]
    body=[*stats(),m.iff(123,0,[m.text('ORBIT: GROOVE\nSpin hits harder.')]),m.iff(123,1,[m.text('ORBIT: SPIN\nPose blocks it.')]),m.iff(123,2,[m.text('ORBIT: POSE\nGroove breaks it.')]),m.menu(124,['Groove','Spin','Pose','Leave']),m.iff(124,0,copy.deepcopy(leave)),m.iff(124,4,copy.deepcopy(leave)),*player_turn(),*stats(),compare(121,'lte',0,win),*opponent_turn(),*stats(),compare(120,'lte',0,lose),math(123,'add',1),math(123,'mod',3),math(125,'add',1)]
    # A walk-in battle counts as meeting Orbit, without duplicating DJ rewards.
    from stage_hosts import badge
    from player_progress import inject_credits
    hosts=json.loads((ROOT/'figma-world.json').read_text())['stageHosts']
    dj_badge=inject_credits(m.assign([badge(hosts)],'battle/meet-djs'),'battle/meet-djs')
    script=[m.ev('EVENT_TIMER_DISABLE',{'timer':4}),hide(),m.ev('EVENT_ACTOR_HIDE',{'actorId':OPPONENT}),m.ev('EVENT_REMOVE_INPUT_SCRIPT',{'input':['a','b','up','down','left','right','start','select']}),m.ev('EVENT_ACTOR_SHOW',{'actorId':'player'}),m.ev('EVENT_TEXT_SET_ANIMATION_SPEED',{'speedIn':0,'speedOut':0,'speed':0,'allowFastForward':True}),m.ev('EVENT_PALETTE_SET_UI',{'palette':palette_uid('palette/ui')}),*restore(),battle_music(),m.iff(74,0,[m.setv(74,1),credit(74)]),m.setv(120,24),m.setv(121,24),m.setv(122,3),m.setv(123,0),m.setv(125,1),*stats(),*intro_slide(),m.iff(128,1,[m.text('Oh no! A wild\nDJ Orbit\nappeared!')],[m.text('DJ Orbit wants\na dance battle!')]),*dj_badge,m.ev('EVENT_LOOP',{}, {'true':body})]
    return m.assign(script,'dance-battle/init')
def artwork():
    c=Canvas(160,144,3);c.rect(0,0,160,24,2);c.text(8,8,'DANCE BATTLE',0)
    # Reusable stage-floor motifs, mirror ball and raised battle platforms.
    for x in range(8,160,16):c.rect(x,26,6,2,1);c.rect(x,102,6,1,2)
    for x,y,w in [(100,65,48),(16,97,48)]:
        c.rect(x+4,y,w-8,3,2);c.rect(x,y+3,w,4,1);c.rect(x+4,y+7,w-8,2,2)
    c.rect(122,25,1,5,0);c.rect(118,31,10,8,2)
    for y in range(32,39,3):
        for x in range(118,128,3):c.rect(x,y,2,1,0)
    c.text(14,112,'GROOVE - SPIN - POSE',1);c.text(17,127,'FIND YOUR COUNTER',0)
    c.rect(4,30,86,30,0);c.rect(70,70,86,28,0);c.rect(104,8,48,8,0)
    c.text(104,8,'RB',3);c.text(8,32,'DJ ORBIT',3);c.text(8,40,'VIBE',3);c.text(57,40,'/24',3)
    c.text(72,72,'YOU',3);c.text(72,80,'VIBE',3);c.text(121,80,'/24',3);c.text(72,88,'FOCUS',3);c.text(113,88,'/3',3)
    targets=[(15,1),(16,1),(17,1),(5,5),(6,5),(13,10),(14,10),(13,11)]+[(1+i,6) for i in range(6)]+[(12+i,9) for i in range(6)]
    for i,(x,y) in enumerate(targets):
        c.rect(x*8,y*8,8,8,0)
        for dx,dy in [(0,0),(7,1),(2,7)]:c.rect(x*8+dx,y*8+dy,1,1,1)
        for bit in range(5):
            if (i+1)&(1<<bit):c.rect(x*8+2+bit,y*8+2,1,1,2)
    c.save(ROOT/'assets/backgrounds/despacio_dance_battle_v2.png')
    atlas=Canvas(120,8,0)
    for i in range(10):atlas.text(i*8+1,0,str(i),3)
    for i in range(5):
        x=(10+i)*8;atlas.rect(x,2,8,5,3);atlas.rect(x+1,3,6,3,0)
        if i:atlas.rect(x+1,3,[0,1,3,5,6][i],3,1)
    path=ROOT/'assets/tilesets/battle_digits.png';atlas.save(path)
    # No tileset importer is exposed; this is the installed native schema.
    path.with_suffix('.png.gbsres').write_text(json.dumps(dict(_resourceType='tileset',id=uid('digits'),name='Battle digits and meters',symbol='tileset_battle_digits',filename=path.name,width=15,height=1,imageWidth=120,imageHeight=8),indent=2)+'\n')
    print('Authored battle backdrop and persistent native counter/meter tiles.')
def enhance(plans):
    for plan in plans:
        if plan['sceneId'] not in {z['sceneId'] for z in json.loads((ROOT/'figma-world.json').read_text())['zones']}:continue
        init_script=plan['operations'][0]['properties']['script']
        start=next(e for e in init_script if e['command']=='EVENT_SET_INPUT_SCRIPT' and e['args']['input']==['start'])
        passport=next(e for e in start['children']['true'] if e['command']=='EVENT_IF' and e['args']['condition']==m.condition(59,1))['children']['true']
        passport[0]=m.menu(1,['Goals','Stages','DJs','Battles','Close'])
        passport.append(m.iff(1,4,[m.iff(126,1,[m.text('DESPACIO\nDANCE CHAMPION\nBadge collected!')],[m.text('DANCE BATTLE\nEnter Despacio.\nWalk up the aisle.')])]))
    p=next(p for p in plans if p['sceneId']==DESPACIO)
    orbit=next(o for o in p['operations'] if o.get('actorId')=='c4cd1f55-1d23-50b1-b9b9-270d1b700f7c')
    script=orbit['properties']['script'];script[1]=m.menu(62,['Times','Dance','Battle','Close'])
    script.append(m.iff(62,3,enter()));m.assign(script,'dj/despacio')
    encounter=json.loads((ROOT/'encounters.json').read_text())['despacio']
    # Validate the aisle against current Figma-derived navigation before writes.
    from import_figma_map import navigation,cells
    cfg=json.loads((ROOT/'figma-world.json').read_text());world=json.loads((ROOT/'references/zones-manifest.json').read_text())
    zone=next(z for z in world['zones'] if z['id']=='despacio');definition=next(z for z in cfg['zones'] if z['id']=='despacio')
    nav=navigation(zone,definition);r=tuple(encounter[k] for k in ['x','y','width','height'])
    assert all(isinstance(v,int) and v>=0 for v in r) and r[2]>0 and r[3]>0
    assert r[0]+r[2]<=nav['width'] and r[1]+r[3]<=nav['height']
    assert cells(r)&nav['reached'],'Encounter must have a walkable approach'
    assert not any(cells(r)&(cells(tr)|cells(ar)) for _,tr,ar in nav['portals']),'Encounter must avoid doorway landings'
    trigger_folder=(ROOT/definition['scenePath']).parent/'triggers'
    exists=any(json.loads(f.read_text())['id']==ENCOUNTER for f in trigger_folder.glob('*.gbsres'))
    p['operations'].append(dict(type='trigger.update' if exists else 'trigger.create',**({'triggerId':ENCOUNTER} if exists else {'id':ENCOUNTER}),name=encounter['name'],x=r[0],y=r[1],width=r[2],height=r[3],properties={'script':encounter_script()}))
    # Rearm only when coming from the grounds; a battle return leaves latch 127 set.
    ground=next(z for z in cfg['zones'] if z['id']=='grounds');plan=next(p for p in plans if p['sceneId']==ground['sceneId'])
    from stage_hosts import walk
    for f in (ROOT/ground['scenePath']).parent.joinpath('triggers').glob('*.gbsres'):
        trigger=json.loads(f.read_text());original=[e for e in trigger['script'] if not e.get('args',{}).get('__portolaEncounterReset')]
        if any(e['command']=='EVENT_SWITCH_SCENE' and e['args'].get('sceneId')==DESPACIO for e in walk(original)):
            reset=m.setv(127,0);reset['args']['__portolaEncounterReset']=True
            plan['operations'].append(dict(type='trigger.update',triggerId=trigger['id'],properties={'script':m.assign([reset],'encounter/rearm/'+trigger['id'])+original}))
    asset=json.loads((ROOT/'tools/dance-battle-assets.json').read_text())['backgroundId']
    ops=[dict(type='scene.update',properties={'script':init(),'backgroundId':asset,'paletteIds':[__import__('player_art').uid('palette/ui')]}),dict(type='collision.edit',edits=[dict(shape='rectangle',x=0,y=0,width=20,height=18,value=15)]),dict(type='actor.update',actorId=OPPONENT,properties={'isPinned':True})]
    ops.extend(dict(type='variable.upsert',variableId=str(v),name=name,symbol='var_portola_'+str(v)) for v,name in VARIABLES.items())
    plans.append(dict(sceneId=SCENE,operations=ops))
if __name__=='__main__':artwork()
