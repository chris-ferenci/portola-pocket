"""Prepare editable DJ markers/light panels and native headphone sprite variants."""
import json,uuid,copy
from pathlib import Path
from PIL import Image,ImageDraw
from import_figma_map import validate_world
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
def uid(s):return str(uuid.uuid5(NS,'stages/'+s))
STAGES=[
 dict(id='pier',zone='grounds',name='Pier Stage',host='DJ Tide',x=40,y=12,style='cap',light=[39,7,1,12]),
 dict(id='crane',zone='grounds',name='Crane Stage',host='DJ Gantry',x=54,y=40,style='crop',light=[56,43,5,1]),
 dict(id='warehouse',zone='warehouse',name='Warehouse',host='DJ Rivet',x=8,y=12,style='bob',light=[7,6,1,18]),
 dict(id='ship',zone='ship',name='Ship Tent',host='DJ Buoy',x=18,y=27,style='cap',light=[5,29,22,1]),
 dict(id='despacio',zone='despacio',name='Despacio',host='DJ Orbit',x=14,y=8,style='bob',light=[12,10,6,1]),
]
def main():
    cfg=json.loads((ROOT/'figma-world.json').read_text());world=json.loads((ROOT/'references/world-before-stage-hosts.json').read_text())
    for s in STAGES:
        s['actorId']=uid('dj/'+s['id']);s['metVariable']=str(70+STAGES.index(s))
        z=next(z for z in cfg['zones'] if z['id']==s['zone']);w=next(z for z in world['zones'] if z['id']==s['zone'])
        z['actors'].append(dict(id=s['actorId'],name=s['host']));w['actors'].append(dict(id=s['actorId'],name=s['host'],x=s['x']*8,y=s['y']*8,width=16,height=16))
        # A small controller and headphones are edits of the project's existing
        # attendee art, retaining its exact directional slices and source shades.
        im=Image.open(ROOT/f'assets/sprites/attendee_{s["style"]}.png').convert('RGB');d=ImageDraw.Draw(im)
        for f in range(6):
            x=f*16
            d.rectangle((x+3,1,x+12,2),fill='#071821');d.rectangle((x+2,3,x+4,6),fill='#86c06c');d.rectangle((x+12,3,x+14,6),fill='#86c06c')
            if f//2==0:
                d.rectangle((x+1,12,x+14,15),fill='#071821');d.rectangle((x+3,13,x+5,14),fill='#e0f8cf');d.rectangle((x+10,13,x+12,14),fill='#e0f8cf');d.point((x+7+(f%2),13),fill='#86c06c')
        path=ROOT/f'assets/sprites/dj_{s["id"]}.png';im.save(path);s['assetPath']=str(path.relative_to(ROOT))
        # Exact horizontal pixel runs also let Figma retain editable sprite art.
        sprite=im.crop((0,0,16,16));runs=[]
        colors=['e0f8cf','86c06c','071821','65ff00']
        for y in range(16):
            x=0
            while x<16:
                c=sprite.getpixel((x,y));end=x+1
                while end<16 and sprite.getpixel((end,y))==c:end+=1
                h=''.join(f'{v:02x}' for v in c)
                if h!='65ff00':runs.append([x,y,end-x,colors.index(h)])
                x=end
        s['runs']=runs
    wh=next(z for z in world['zones'] if z['id']=='warehouse');p=next(p for p in wh['portals'] if p['id']=='warehouse-north-grounds')
    p.update(x=160,y=16,direction='down');p['arrival'].update(x=160,y=40)
    next(p for z in cfg['zones'] for p in z['portals'] if p['id']=='warehouse-north-grounds')['direction']='down'
    de=next(z for z in world['zones'] if z['id']=='despacio');p=de['portals'][0];p['y']=144;p['arrival']['y']=144
    # Validate DJ approaches, all ten door directions and the moved landings.
    validate_world(world,cfg)
    for z in cfg['zones']:
        z['palettes'].append(dict(id=uid('palette/'+z['id']+'/lights'),name='Stage Lights'))
        z['lights']=[s['id'] for s in STAGES if s['zone']==z['id']]
    cfg['variables'] += [dict(slot=5,shade=i,id='VariableID:2:'+str(52+i)) for i in range(4)]
    cfg['stageHosts']=STAGES;cfg['artVersion']=5
    (ROOT/'tools/stage-layout.json').write_text(json.dumps(dict(config=cfg,stages=STAGES),indent=2)+'\n')
    print('Prepared five headphone DJs, five isolated LED strips, and matching north/west doors.')
if __name__=='__main__':main()
