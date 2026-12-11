"""Palette-driven builder, exploration HUD, and one-time Raccoon Bucks ledger.

The native window is shared with dialogues: they temporarily take its space;
every interaction/menu restores the two-row status bar when control returns.
"""
import copy,json
from pathlib import Path
import build_milestone as m
from player_art import uid,STYLES,SKINS,OUTFITS
from player_simple_art import sprite_id
from quick_start import SELECTORS
ROOT=Path(__file__).resolve().parents[1]
MARK='__portolaProgress'
REWARDS={50:(100,5),**{10+i:(101+i,10) for i in range(5)},**{70+i:(106+i,5) for i in range(5)},52:(111,5),53:(112,20),40:(113,25),75:(114,25),126:(115,25)}
VARIABLES={80:'Avatar skin tone',81:'Avatar outfit',82:'Builder selected row',90:'Raccoon Bucks',**{claim:'Bucks receipt / '+str(flag) for flag,(claim,amount) in REWARDS.items()}}
def own(events,key):
    def tag(es):
        for e in es:
            e.setdefault('args',{})[MARK]=True
            for branch in e.get('children',{}).values():tag(branch)
    tag(events);return m.assign(events,'player/'+key)
def strip_owned(events):
    out=[]
    for e in copy.deepcopy(events):
        if e.get('args',{}).get(MARK):continue
        if 'children' in e:e['children']={k:strip_owned(es) for k,es in e['children'].items()}
        out.append(e)
    return out
def draw(text,x,y,location='overlay'):return m.ev('EVENT_TEXT_DRAW',dict(text=text,x=x,y=y,location=location))
def palette(command,slot,id):return m.ev(command,{**{'palette'+str(i):'keep' for i in range(8)},'palette'+str(slot):id})
def color_options(command):
    suffix='-sprite' if command=='EVENT_PALETTE_SET_SPRITE' else ''
    return [*[m.iff(80,i,[palette(command,1,uid('palette/skin'+suffix+'/'+str(i)))]) for i in range(len(SKINS))],*[m.iff(81,i,[palette(command,2,uid('palette/outfit'+suffix+'/'+str(i)))]) for i in range(len(OUTFITS))]]
def restore():
    return [m.iff(0,0,[m.setv(0,1)]),*[m.iff(0,i+1,[m.ev('EVENT_ACTOR_SET_SPRITE',{'actorId':'player','spriteSheetId':sprite_id(style)})]) for i,style in enumerate(STYLES)],*color_options('EVENT_PALETTE_SET_SPRITE')]
def look():
    return [m.menu(0,['Cap','Crop','Bob'],False),m.menu(80,[s[0] for s in SKINS],False),m.ev('EVENT_VARIABLE_MATH',{'vectorX':'80','operation':'sub','other':'val','value':1}),m.menu(81,[s[0] for s in OUTFITS],False),m.ev('EVENT_VARIABLE_MATH',{'vectorX':'81','operation':'sub','other':'val','value':1}),*restore()]
def hud():
    out=[m.ev('EVENT_OVERLAY_SHOW',dict(color='white',x=0,y=16)),draw('STAMPS',1,0),draw('RACCOON',11,0),draw('$0090$ RB',11,1)]
    # P=Pier W=Warehouse S=Ship C=Crane D=Despacio, always in a stable order.
    stages=json.loads((ROOT/'festival.json').read_text())['stages']
    flags={s['name']:10+i for i,s in enumerate(stages)}
    for i,(name,letter) in enumerate([('Pier Stage','P'),('Warehouse','W'),('Ship Tent','S'),('Crane Stage','C'),('Despacio','D')]):
        out.append(m.iff(flags[name],1,[draw(letter,1+i*2,1)],[draw('-',1+i*2,1)]))
    return out
def hide():return m.ev('EVENT_OVERLAY_HIDE')
def change(var,delta,n):
    return [m.ev('EVENT_VARIABLE_MATH',dict(vectorX=str(var),operation='add',other='val',value=delta+n)),m.ev('EVENT_VARIABLE_MATH',dict(vectorX=str(var),operation='mod',other='val',value=n))]
def builder_draw(style):
    out=color_options('EVENT_PALETTE_SET_BACKGROUND')+[draw(style.upper().ljust(7),9,13,'background')]
    for v,values,y in [(80,SKINS,14),(81,OUTFITS,15)]:
        out += [m.iff(v,i,[draw(name.upper().ljust(7),9,y,'background')]) for i,(name,colors) in enumerate(values)]
    for i,y in enumerate([13,14,15]):out.append(m.iff(82,i,[draw('>',1,y,'background')],[draw(' ',1,y,'background')]))
    return out
def builder_init(i,background):
    def bind(buttons,events):return m.ev('EVENT_SET_INPUT_SCRIPT',{'input':buttons,'override':True},{'true':events})
    def jump(scene):
        e=m.switch(scene,9,12);e['args']['fadeSpeed']='0';return e
    refresh=builder_draw(STYLES[i]);out=[m.ev('EVENT_TIMER_DISABLE',{'timer':4}),hide(),m.ev('EVENT_REMOVE_INPUT_SCRIPT',{'input':['a','b','left','right','up','down','start','select']}),m.ev('EVENT_ACTOR_HIDE',{'actorId':'player'}),m.ev('EVENT_PALETTE_SET_UI',{'palette':uid('palette/ui')}),m.setv(0,i+1),m.music(),*refresh]
    for button,delta in [('left',-1),('right',1)]:
        edits=[m.iff(82,0,[jump(SELECTORS[(i+delta)%3])]),m.iff(82,1,change(80,delta,len(SKINS))+copy.deepcopy(refresh)),m.iff(82,2,change(81,delta,len(OUTFITS))+copy.deepcopy(refresh))]
        out.append(bind([button],edits))
    for button,delta in [('up',-1),('down',1)]:out.append(bind([button],change(82,delta,3)+copy.deepcopy(refresh)))
    out.extend([bind(['b'],[jump(m.WELCOME)]),bind(['a'],[m.setv(57,1),m.switch(m.GROUND,8,33)])])
    return m.assign(out,'builder/'+STYLES[i])
def credit(flag):
    claim,amount=REWARDS[flag]
    return m.iff(claim,0,[m.setv(claim,1),m.ev('EVENT_VARIABLE_MATH',dict(vectorX='90',operation='add',other='val',value=amount,clamp=True))])
def inject_credits(events,key):
    out=[]
    for e in events:
        if 'children' in e:e['children']={k:inject_credits(es,key+'/'+str(i)+'/'+k) for i,(k,es) in enumerate(e['children'].items())}
        old_player_styles={**dict(zip(m.SPRITES,STYLES)),**{uid('registered/'+s):s for s in STYLES}}
        if e['command']=='EVENT_ACTOR_SET_SPRITE' and e.get('args',{}).get('actorId')=='player' and e['args'].get('spriteSheetId') in old_player_styles:
            e['args']['spriteSheetId']=sprite_id(old_player_styles[e['args']['spriteSheetId']])
        out.append(e)
        args=e.get('args',{});v=args.get('variable');value=args.get('value')
        if e['command']=='EVENT_SET_VALUE' and v is not None and int(v) in REWARDS and value==m.val(1):out+=own([credit(int(v))],key+'/credit/'+e['id'])
    return out
def enhance(plans):
    cfg=json.loads((ROOT/'figma-world.json').read_text());assets=json.loads((ROOT/'tools/player-registered.json').read_text())
    for p in plans:
        init=p['operations'][0]['properties']['script'];sid=p['sceneId']
        if sid in SELECTORS:
            i=SELECTORS.index(sid);p['operations'][0]['properties'].update(script=builder_init(i,assets[STYLES[i]]),backgroundId=assets[STYLES[i]],paletteIds=[uid('palette/ui'),uid('palette/skin/0'),uid('palette/outfit/0')]);continue
        if sid==m.WELCOME:
            init.insert(0,hide());continue
        z=next((z for z in cfg['zones'] if z['sceneId']==sid),None)
        if z is None:continue
        # Hide before menus, restore only after the whole input handler finishes.
        for e in init:
            if e['command']=='EVENT_SET_INPUT_SCRIPT':
                child=e['children']['true'];child[:0]=own([hide()],'menu/hide/'+sid+'/'+str(e['args']['input']))
                child+=own(hud(),'menu/hud/'+sid+'/'+str(e['args']['input']))
        # A save's VM continuation also reconstructs appearance and HUD after load.
        init[:0]=[m.ev('EVENT_PALETTE_SET_UI',{'palette':uid('palette/ui')})]
        init+=own(hud(),'init/hud/'+sid)
        scripts={op['actorId']:op for op in p['operations'] if op['type']=='actor.update' and 'script' in op.get('properties',{})}
        for path in (ROOT/z['scenePath']).parent.joinpath('actors').glob('*.gbsres'):
            a=json.loads(path.read_text());aid=a['id']
            if aid not in scripts:
                op=dict(type='actor.update',actorId=aid,properties={'script':strip_owned(a['script'])});p['operations'].append(op);scripts[aid]=op
            script=inject_credits(scripts[aid]['properties']['script'],'actor/'+aid)
            if script:scripts[aid]['properties']['script']=own([hide()],'actor/hide/'+aid)+script+own(hud(),'actor/hud/'+aid)
        # Explain earnings in the existing optional guide, with no launch dialogs.
        start=next(e for e in init if e['command']=='EVENT_SET_INPUT_SCRIPT' and e['args']['input']==['start'])
        guide=next(e for e in start['children']['true'] if e['command']=='EVENT_IF' and e['args']['condition']==m.condition(59,2))
        guide['children']['true'].append(m.text('RACCOON BUCKS\nEarn RB on first\nvisits and stamps.'))
        p['operations'].extend(dict(type='variable.upsert',variableId=str(v),name=name,symbol='var_portola_'+str(v)) for v,name in VARIABLES.items())
