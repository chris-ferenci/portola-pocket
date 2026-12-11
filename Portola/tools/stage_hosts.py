"""Native stage hosts and a dedicated, scene-wide LED palette timer.

All coordinates come from Figma; lights use background palette 5 exclusively.
Run build_milestone.py after map import to regenerate these guarded edits.
"""
import copy,json,uuid
from pathlib import Path
import build_milestone as m
ROOT=Path(__file__).resolve().parents[1]
def uid(s):return str(uuid.uuid5(m.NS,'stages/'+s))
PHASES={
    'peak':['D8F8FF','68DFFF','2379DC','0A1E53'],
    'chase':['A8EBFF','2379DC','68DFFF','0A1E53'],
    'dim':['6C9AB5','224D79','16365D','0A1E53'],
}
def palette(id):
    return m.ev('EVENT_PALETTE_SET_BACKGROUND',{**{'palette'+str(i):'keep' for i in range(8)},'palette5':id})
def light_state(base):return m.iff(60,0,[palette(base)],[palette(uid('palette/dim'))])
def dj_passport(hosts):
    return [m.text('MEET THE DJs\nFive hosts.\nExplore at will.'),*[m.iff(s['metVariable'],1,[m.text(s['host']+'\nMET / '+s['name'])],[m.text(s['host']+'\nFind: '+s['name'])]) for s in hosts],m.iff(75,1,[m.text('MEET THE DJs\nBADGE COLLECTED!')],[m.text('Meet all five\nto earn a badge.')])]
def badge(hosts):
    e=m.iff(75,0,[m.setv(75,1),m.chime(),m.text('MEET THE DJs!\nAll five hosts.\nBadge collected!')])
    for s in reversed(hosts):e=m.iff(s['metVariable'],1,[e])
    return e
def dance(host):
    out=[]
    for d in ['left','down','right','down']:
        out.extend([m.ev('EVENT_ACTOR_SET_DIRECTION',{'actorId':a,'direction':{'type':'direction','value':d}}) for a in [host,'player']])
        out.append(m.ev('EVENT_WAIT',{'frames':m.val(12),'units':'frames'}))
    return out
def walk(es):
    for e in es:
        yield e
        for child in e.get('children',{}).values():yield from walk(child)
def enhance(plans):
    cfg=json.loads((ROOT/'figma-world.json').read_text());hosts=cfg['stageHosts']
    for p in plans:
        init=p['operations'][0]['properties']['script']
        z=next((z for z in cfg['zones'] if z['sceneId']==p['sceneId']),None)
        if z is None:
            init.insert(0,m.ev('EVENT_TIMER_DISABLE',{'timer':4}))
            m.assign(init,'stage/title/'+p['sceneId']);continue
        base=z['palettes'][5]['id']
        # Extend the existing start menu, preserving its stamps and save branches.
        start=next(e for e in init if e['command']=='EVENT_SET_INPUT_SCRIPT' and e['args']['input']==['start'])
        body=start['children']['true']
        body[0]=m.menu(59,['Passport','Guide','Look','Save','Load','Settings','Close'])
        passport=next(e for e in body if e.get('command')=='EVENT_IF' and e['args']['condition']==m.condition(59,1))['children']['true']
        passport[0]=m.menu(1,['Goals','Stages','DJs','Close'])
        passport.append(m.iff(1,3,dj_passport(hosts)))
        music_toggle=next(e for e in body if e.get('command')=='EVENT_IF' and e['args']['condition']==m.condition(59,6))['children']['true']
        effects_toggle=next(e for e in body if e.get('command')=='EVENT_IF' and e['args']['condition']==m.condition(59,7))['children']['true']
        body[:]=[e for e in body if not(e.get('command')=='EVENT_IF' and e['args'].get('condition') in [m.condition(59,6),m.condition(59,7)])]
        lights=m.iff(60,0,[m.setv(60,1),palette(uid('palette/dim')),m.text('Stage lights off.')],[m.setv(60,0),palette(base),m.text('Stage lights on.')])
        body.append(m.iff(59,6,[m.menu(61,['Music','Effects','Lights','Back']),m.iff(61,1,music_toggle),m.iff(61,2,effects_toggle),m.iff(61,3,[lights])]))
        for e in walk(body):
            if e['command']=='EVENT_SAVE_DATA':e['children']['load'].insert(0,light_state(base))
        # Timer 4 runs even when a DJ sprite is offscreen. No floor or UI palette changes.
        phases=[base,uid('palette/peak'),uid('palette/chase'),uid('palette/peak')]
        tick=[m.ev('EVENT_INC_VALUE',{'variable':'63'}),m.iff(63,4,[m.setv(63,0)])]
        for i,id in enumerate(phases):tick.append(m.iff(63,i,[palette(id)]))
        init.extend([m.setv(63,0),light_state(base),m.ev('EVENT_SET_TIMER_SCRIPT',{'timer':4,'units':'frames','frames':32},{'script':[m.iff(60,0,tick,[palette(uid('palette/dim'))])]})])
        for s in [s for s in hosts if s['zone']==z['id']]:
            board=next(op['properties']['script'] for op in p['operations'] if op['type']=='actor.update' and next((json.loads(a.read_text())['name'] for a in (ROOT/z['scenePath']).parent.joinpath('actors').glob('*.gbsres') if json.loads(a.read_text())['id']==op['actorId']),None)==s['name']+' set times')
            script=[m.iff(s['metVariable'],0,[m.setv(s['metVariable'],1),m.chime(),m.text(s['host']+'\nWelcome to\n'+s['name']+'!'),badge(hosts)],[m.text(s['host']+'\nBack for more?')]),m.menu(62,['Times','Dance','Close']),m.iff(62,1,copy.deepcopy(board)),m.iff(62,2,dance(s['actorId']))]
            update=[]
            for d in ['left','down','right','down']:
                update.extend([m.ev('EVENT_ACTOR_SET_DIRECTION',{'actorId':'$self$','direction':{'type':'direction','value':d}}),m.ev('EVENT_WAIT',{'frames':m.val(24),'units':'frames'})])
            p['operations'].append(dict(type='actor.update',actorId=s['actorId'],properties={'script':m.assign(script,'dj/'+s['id']),'updateScript':m.assign(update,'dj/update/'+s['id'])}))
        m.assign(init,z['id']+'/init')
