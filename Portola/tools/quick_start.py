"""One-look carousel, a two-press launch flow and a quiet kick/hat loop."""
import copy,json,struct,uuid
from pathlib import Path
from PIL import Image
from draw_assets import Canvas,COLORS
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
def uid(s):return str(uuid.uuid5(NS,s))
SELECTORS=[uid('scene/selector/'+s) for s in ['cap','crop','bob']]
BEAT=uid('music/harbor-beat')

def artwork():
    c=Canvas(160,144,3)
    c.rect(8,8,144,128,2);c.rect(10,10,140,124,3)
    c.text(17,29,'PORTOLA',0,3);c.text(44,60,'POCKET / 2026',1)
    for x in range(24,144,16):c.rect(x,82,8,2,1)
    c.text(35,99,'A: NEW FESTIVAL',0)
    c.text(44,117,'PIER 80 / SF',1)
    c.save(ROOT/'assets/backgrounds/launch_portola.png')
    rgb=[tuple(bytes.fromhex(x)) for x in COLORS]
    for index,(style,label) in enumerate([('cap','CAP'),('crop','CROP'),('bob','BOB')]):
        c=Canvas(160,144,0)
        c.rect(0,0,160,32,3);c.text(32,8,'CHOOSE YOUR LOOK',0);c.text(41,21,'MAKE IT YOURS',1)
        c.rect(48,36,64,60,3);c.rect(50,38,60,56,1);c.rect(56,40,48,48,0)
        # Enlarge the exact existing avatar pixels, with no interpolation.
        source=Image.open(ROOT/f'assets/sprites/attendee_{style}.png').convert('RGB')
        for y in range(16):
            for x in range(16):
                color=source.getpixel((x,y));shade=rgb.index(color)
                if shade!=4:c.rect(56+x*3,40+y*3,3,3,shade)
        for step in range(5):
            c.rect(24+step*2,64-step*2,2,2,3);c.rect(24+step*2,64+step*2,2,2,3)
            c.rect(134-step*2,64-step*2,2,2,3);c.rect(134-step*2,64+step*2,2,2,3)
        c.text((160-len(label)*6)//2,101,label,3)
        for j in range(3):c.rect(66+j*12,114,4,4,3 if j==index else 1)
        c.text(38,125,'LEFT / RIGHT',3);c.text(53,136,'A: SELECT',3)
        c.save(ROOT/f'assets/backgrounds/select_{style}.png')

def beat():
    # UGE v5: one repeating 64-row phrase. Pulse 1 supplies only a short,
    # low swept kick; noise supplies an offbeat closed hat. Wave adds a soft,
    # syncopated A minor / F / C / G pop bass figure.
    b=bytearray()
    def u32(n):b.extend(struct.pack('<I',n))
    def u8(n):b.append(n)
    def string(s):
        raw=s.encode('ascii');b.extend(bytes([len(raw)])+raw+bytes(255-len(raw)))
    u32(5);string('Harbor Beat');string('Portola Pocket');string('Original kick, offbeat hat and a soft syncopated pop bass figure.')
    for i in range(45):
        kind=i//15;u32(kind);string('Low kick' if i==0 else 'Round pop bass' if i==15 else 'Closed hat' if i==30 else '')
        u32(224 if kind==1 else 8 if kind==0 else 4);u8(1);u8(5 if kind==0 else 3);u32(1);u8(1)
        u32(1 if kind==0 else 0);u32(1 if kind==0 else 0);u32(5 if kind==0 else 0);u8(2)
        u32(2 if kind==1 else 0);u32(0);u32(0);u32(0);u32(0);b.extend(bytes(6))
    wave=[8,9,10,11,12,13,14,14,15,14,14,13,12,11,10,9,8,7,6,5,4,3,2,2,1,2,2,3,4,5,6,7]
    for _ in range(16):b.extend(bytes(wave))
    u32(7);u32(4)
    bass=[21,28,24,28,17,24,21,24,24,31,28,31,19,26,23,26]
    bass_rows=[bar*16+step for bar in range(4) for step in [0,6,8,14]]
    for ch in range(4):
        u32(ch)
        for row in range(64):
            note,ins=90,0
            if ch==0 and row%4==0:note,ins=18,1
            if ch==3 and row%4==2:note,ins=48,1
            if ch==2 and row in bass_rows:note,ins=bass[bass_rows.index(row)],1
            b.extend(struct.pack('<iiiB',note,ins,0,0))
    for ch in range(4):u32(2);u32(ch);u32(0)
    for _ in range(16):u32(0)
    p=ROOT/'assets/music/harbor_beat.uge';p.write_bytes(b)
    p.with_suffix('.uge.gbsres').write_text(json.dumps(dict(_resourceType='music',id=BEAT,name='Harbor Beat',symbol='song_harbor_beat',settings={},filename=p.name,type='uge'),indent=2)+'\n')

def replace_onboarding(plans):
    import build_milestone as m
    def bind(buttons,script):return m.ev('EVENT_SET_INPUT_SCRIPT',{'input':buttons,'override':True},{'true':script})
    def jump(scene):
        event=m.switch(scene,9,12);event['args']['fadeSpeed']='0';return event
    def clear():return m.ev('EVENT_REMOVE_INPUT_SCRIPT',{'input':['a','b','left','right','up','down','start','select']})
    assets=json.loads((ROOT/'tools/quick-start-assets.json').read_text())
    # Map arrival is immediately playable; tutorial hints remain in the guide.
    for p in plans[:-1]:
        init=p['operations'][0]['properties']['script']
        init[:0]=[clear(),m.ev('EVENT_ACTOR_SHOW',{'actorId':'player'})]
        init[:]=[e for e in init if not(e.get('command')=='EVENT_IF' and e.get('args',{}).get('condition')==m.condition(57,0))]
        m.assign(init,next(z['id'] for z in json.loads((ROOT/'figma-world.json').read_text())['zones'] if z['sceneId']==p['sceneId'])+'/init')
    reset=[m.setv(v,0) for v in [0,1,10,11,12,13,14,40,*m.VARIABLES.keys()] if v!=56]+[m.setv(57,1)]
    new_trip=reset+[jump(SELECTORS[0])]
    common=[clear(),m.ev('EVENT_ACTOR_HIDE',{'actorId':'player'}),m.music()]
    title=copy.deepcopy(common)+[bind(['a'],new_trip),m.ev('EVENT_IF_SAVED_DATA',{'saveSlot':0},{'true':[m.ev('EVENT_TEXT_DRAW',{'text':'START: CONTINUE','x':2,'y':16,'location':'background'}),bind(['start'],[m.ev('EVENT_LOAD_DATA',{'saveSlot':0})])],'false':[bind(['start'],new_trip)]})]
    welcome=plans[-1];welcome['operations']=[dict(type='scene.update',properties={'name':'Portola / Launch','backgroundId':assets['launch'],'autoFadeSpeed':0,'script':m.assign(title,'launch/init')}),dict(type='collision.edit',edits=[dict(shape='rectangle',x=0,y=0,width=20,height=18,value=15)])]
    for path in (ROOT/'project/scenes/portola_welcome_and_avatar_selection/actors').glob('*.gbsres'):
        a=json.loads(path.read_text())
        if a['id'] in [m.uid('avatar/'+str(i)) for i in range(3)]:welcome['operations'].append(dict(type='actor.update',actorId=a['id'],properties={'script':[],'updateScript':[],'startScript':m.assign([m.ev('EVENT_ACTOR_HIDE',{'actorId':'$self$'})],'launch/hidden/'+a['id'])}))
    welcome['operations'].extend(dict(type='variable.upsert',variableId=str(v),name=name,symbol='var_portola_'+str(v)) for v,name in m.VARIABLES.items())
    for i,scene in enumerate(SELECTORS):
        init=copy.deepcopy(common)+[bind(['left'],[jump(SELECTORS[(i-1)%3])]),bind(['right'],[jump(SELECTORS[(i+1)%3])]),bind(['b'],[jump(m.WELCOME)]),bind(['a'],[m.setv(0,i+1),m.setv(57,1),m.switch(m.GROUND,8,33)])]
        plans.append(dict(sceneId=scene,operations=[dict(type='scene.update',properties={'backgroundId':assets[['cap','crop','bob'][i]],'autoFadeSpeed':0,'script':m.assign(init,'selector/'+str(i))}),dict(type='collision.edit',edits=[dict(shape='rectangle',x=0,y=0,width=20,height=18,value=15)])]))

if __name__=='__main__':artwork();beat();print('Authored launch, three centered looks and kick/hat beat.')
