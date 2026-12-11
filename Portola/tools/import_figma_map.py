"""Validate a whole connected world before preparing any native writes.

Usage: managed-python tools/import_figma_map.py references/zones-manifest.json references/zones
The PNG directory contains grounds.png, warehouse.png, ship.png and despacio.png.
All native mutations remain explicit semantic tool operations in the output plan.
"""
import argparse,hashlib,json,math,re,uuid
from pathlib import Path
from collections import deque
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SOURCE=['E0F8CF','86C06C','306850','071821']
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
def fail(message):raise ValueError(message)
def integer(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and abs(v-round(v))<0.001
def dimensions(z):
    w,h=z['width'],z['height']
    if not all(integer(v) and v%8==0 for v in [w,h]):fail(z['id']+': dimensions must be multiples of 8 pixels')
    if not 160<=w<=2040 or not 144<=h<=2040 or w*h>1048320:fail(z['id']+': dimensions exceed native scene limits')
    return int(w)//8,int(h)//8
def rect(r,name,w,h):
    for k in ['x','y','width','height']:
        if not integer(r[k]) or round(r[k])%8:fail(name+': '+k+' must be a multiple of 8 pixels')
    x,y,rw,rh=[round(r[k])//8 for k in ['x','y','width','height']]
    if x<0 or y<0 or rw<1 or rh<1 or x+rw>w or y+rh>h:fail(name+': outside the map')
    return x,y,rw,rh
def cells(r):
    x,y,w,h=r;return{(x+dx,y+dy) for dx in range(w) for dy in range(h)}
def navigation(z,cfg):
    w,h=dimensions(z);name=z['id']
    if z['sceneId']!=cfg['sceneId'] or z['mapNodeId']!=cfg['mapNodeId']:fail(name+': linked scene/frame identity mismatch')
    ids=[a['id'] for a in z['actors']]
    if len(set(ids))!=len(ids) or set(ids)!={a['id'] for a in cfg['actors']}:fail(name+': actor markers are missing, duplicated or unknown')
    if len(ids)>20 or len(z['portals'])>30:fail(name+': native actor or trigger limit exceeded')
    pids=[p['id'] for p in z['portals']]
    expected={p['id']:p for p in cfg['portals']}
    if len(set(pids))!=len(pids) or set(pids)!=set(expected):fail(name+': portal markers are missing, duplicated or unknown')
    solids=[rect(r,name+'/'+r['owner'],w,h) for r in z['solids']]
    actors=[(a,rect(a,name+'/'+a['name'],w,h)) for a in z['actors']]
    spawn=rect(z['spawn'],name+'/spawn',w,h)
    if spawn[2:]!=(2,2) or any(r[2:]!=(2,2) for a,r in actors):fail(name+': actor and spawn markers must remain 16 by 16')
    blocked=set().union(*(cells(r) for r in solids)) if solids else set()
    occupied=blocked|set().union(*(cells(r) for a,r in actors)) if actors else blocked
    def open_at(x,y):return 0<=x<w-1 and 0<=y<h-1 and not (cells((x,y,2,2))&occupied)
    sx,sy=spawn[:2]
    if not open_at(sx,sy):fail(name+': spawn is blocked')
    reached={(sx,sy)};q=deque(reached)
    while q:
        x,y=q.popleft()
        for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if (nx,ny) not in reached and open_at(nx,ny):reached.add((nx,ny));q.append((nx,ny))
    for a,(x,y,rw,rh) in actors:
        if not ({(x,y+2),(x,y-2),(x+2,y),(x-2,y)}&reached):fail(name+': no walkable approach to '+a['name'])
    portals=[]
    for p in z['portals']:
        e=expected[p['id']]
        if any(p[k]!=e[k] for k in ['triggerId','pairId']):fail(name+': portal pairing identity mismatch')
        if p['direction'] not in ['up','down','left','right']:fail(name+': invalid arrival direction')
        trigger=rect(p,name+'/'+p['id'],w,h);arrival=rect(p['arrival'],name+'/'+p['id']+'/arrival',w,h)
        if arrival[2:]!=(2,2) or not open_at(*arrival[:2]):fail(name+': blocked or invalid portal landing '+p['id'])
        if arrival[:2] not in reached:fail(name+': portal landing is disconnected '+p['id'])
        if not(cells(trigger)&reached):fail(name+': entrance is unreachable '+p['id'])
        if cells(arrival)&cells(trigger):fail(name+': arrival overlaps its entrance (would cause a transition loop) '+p['id'])
        portals.append((p,trigger,arrival))
    # No landing may overlap another entrance in the same scene either.
    for p,tr,ar in portals:
        if any(cells(ar)&cells(other) for _,other,_ in portals):fail(name+': arrival overlaps a portal '+p['id'])
    light_ids=[l['id'] for l in z.get('lights',[])]
    if len(set(light_ids))!=len(light_ids) or set(light_ids)!=set(cfg.get('lights',[])):fail(name+': light markers are missing, duplicated or unknown')
    used=set()
    for light in z.get('lights',[]):
        area=cells(rect(light,name+'/light/'+light['id'],w,h))
        if used&area:fail(name+': overlapping light panels')
        if any(area&cells(r) for _,r in actors) or any(area&(cells(tr)|cells(ar)) for _,tr,ar in portals) or area&cells(spawn):fail(name+': light panel overlaps an actor or doorway')
        used|=area
    return dict(width=w,height=h,solids=solids,actors=actors,spawn=spawn,portals=portals,reached=reached)
def validate_world(manifest,config):
    if manifest.get('version')!=2 or config.get('version')!=2:fail('Expected a version 2 connected-world export')
    if manifest['fileKey']!=config['fileKey'] or manifest['entryZoneId']!=config['entryZoneId']:fail('World identity mismatch')
    expected={z['id']:z for z in config['zones']};zs=manifest['zones'];ids=[z['id'] for z in zs]
    if len(set(ids))!=len(ids) or set(ids)!=set(expected):fail('Zone exports are missing, duplicated or unknown')
    checked={z['id']:navigation(z,expected[z['id']]) for z in zs}
    portals={p['id']:(z['id'],p) for z in zs for p in z['portals']}
    graph={id:set() for id in ids}
    for id,(zone,p) in portals.items():
        if p['pairId'] not in portals:fail('Missing paired portal '+p['pairId'])
        target,pair=portals[p['pairId']]
        if pair['pairId']!=id or target==zone:fail('Portals must form reciprocal pairs between different zones: '+id)
        graph[zone].add(target)
    seen={manifest['entryZoneId']};queue=list(seen)
    for z in queue:
        for n in graph[z]-seen:seen.add(n);queue.append(n)
    if seen!=set(ids):fail('Some zones cannot be reached from the festival grounds')
    return checked,portals
def convert(z,cfg,png):
    w,h=dimensions(z)
    if len(z['palettes'])!=len(cfg['palettes']) or not 1<=len(z['palettes'])<=7:fail(z['id']+': invalid palette count')
    for i,p in enumerate(z['palettes']):
        if p['slot']!=i or p['id']!=cfg['palettes'][i]['id'] or len(p['colors'])!=4 or any(not re.fullmatch(r'[0-9a-fA-F]{6}',c) for c in p['colors']):fail(z['id']+': palette identity/color mismatch')
    im=Image.open(png).convert('RGBA')
    if im.size!=(w*8,h*8) or im.getextrema()[3]!=(255,255):fail(z['id']+': export a fully opaque PNG at 1x')
    rgb=im.convert('RGB');out=Image.new('RGB',im.size)
    palettes=[[tuple(bytes.fromhex(c)) for c in p['colors']] for p in z['palettes']];source=[tuple(bytes.fromhex(c)) for c in SOURCE]
    def error(a,b):return sum((a[i]-b[i])**2 for i in range(3))
    light_cells=set().union(*(cells(rect(r,z['id']+'/light',w,h)) for r in z.get('lights',[]))) if z.get('lights') else set()
    if light_cells and len(palettes)<=5:fail(z['id']+': stage lights need their dedicated palette slot')
    slots=[];total=0;cache={}
    for ty in range(h):
        for tx in range(w):
            pixels=[rgb.getpixel((tx*8+xx,ty*8+yy)) for yy in range(8) for xx in range(8)];candidates=[]
            for pi,palette in enumerate(palettes):
                ix=[];err=0
                for color in pixels:
                    key=(pi,color)
                    if key not in cache:
                        shade=min(range(4),key=lambda n:error(color,palette[n]));cache[key]=(shade,error(color,palette[shade]))
                    shade,distance=cache[key];ix.append(shade);err+=distance
                candidates.append((err,ix))
            allowed=[5] if (tx,ty) in light_cells else [i for i in range(len(palettes)) if i!=5]
            slot=min(allowed,key=lambda s:candidates[s][0]);err,indices=candidates[slot];slots.append(slot);total+=err
            for i,shade in enumerate(indices):out.putpixel((tx*8+i%8,ty*8+i//8),source[shade])
    rmse=math.sqrt(total/(w*h*64*3))
    if rmse>20:fail(z['id']+': art exceeds palette conversion tolerance')
    tiles=set()
    for y in range(0,h*8,8):
        for x in range(0,w*8,8):
            tile=[out.getpixel((x+dx,y+dy)) for dy in range(8) for dx in range(8)]
            tiles.add(min(tuple(tile[(7-yy if fy else yy)*8+(7-xx if fx else xx)] for yy in range(8) for xx in range(8)) for fx,fy in [(0,0),(1,0),(0,1),(1,1)]))
    if len(tiles)>384:fail(z['id']+': exceeds 384 unique background tiles')
    paint=[]
    for y in range(h):
        x=0
        while x<w:
            slot=slots[y*w+x];end=x+1
            while end<w and slots[y*w+end]==slot:end+=1
            previous=next((p for p in paint if p['x']==x and p['width']==end-x and p['y']+p['height']==y and p['slot']==slot),None)
            if previous:previous['height']+=1
            else:paint.append(dict(x=x,y=y,width=end-x,height=1,slot=slot))
            x=end
    digest=hashlib.sha256(png.read_bytes()+json.dumps(z,sort_keys=True).encode()).hexdigest()[:12]
    relative=f'assets/backgrounds/zone_{z["id"]}_{digest}.png'
    return out,dict(assetPath=relative,assetName='Portola / '+z['id']+' / '+digest,paletteEdits=paint,uniqueTilesWithFlips=len(tiles),conversionRmse=round(rmse,4))
def prepare(manifest,config,png_dir):
    checked,portals=validate_world(manifest,config);expected={z['id']:z for z in config['zones']};plans=[];outputs=[]
    for z in manifest['zones']:
        c=expected[z['id']];nav=checked[z['id']];im,art=convert(z,c,png_dir/(z['id']+'.png'));outputs.append((im,ROOT/art['assetPath']))
        w,h=nav['width'],nav['height']
        # Two ordered scene updates deliberately clear the old-sized grid before resize.
        ops=[{'type':'scene.update','properties':{'collisions':''}},{'type':'scene.update','properties':{'width':w,'height':h,'paletteIds':[p['id'] for p in z['palettes']]}}]
        ops.append({'type':'collision.edit','edits':[dict(shape='rectangle',x=0,y=0,width=w,height=h,value=0)]+[dict(shape='rectangle',x=x,y=y,width=rw,height=rh,value=15) for x,y,rw,rh in nav['solids']]})
        ops += [dict(type='actor.update',actorId=a['id'],x=x,y=y) for a,(x,y,rw,rh) in nav['actors']]
        for p,tr,ar in nav['portals']:
            target_id,pair=portals[p['pairId']];target=expected[target_id]
            ev=dict(id=str(uuid.uuid5(NS,'transition/'+p['id'])),command='EVENT_SWITCH_SCENE',args=dict(sceneId=target['sceneId'],x=dict(type='number',value=pair['arrival']['x']//8),y=dict(type='number',value=pair['arrival']['y']//8),direction=pair['direction'],fadeSpeed='2'))
            x,y,rw,rh=tr;ops.append(dict(type='trigger.update',triggerId=p['triggerId'],x=x,y=y,width=rw,height=rh,properties={'script':[ev]}))
        plans.append(dict(zoneId=z['id'],sceneId=z['sceneId'],width=w,height=h,**art,paletteUpdates=z['palettes'],operations=ops,spawn=dict(startX=nav['spawn'][0],startY=nav['spawn'][1]),validation=dict(reachablePlayerPositions=len(nav['reached']),reachableInteractions=len(nav['actors']),reachablePortals=len(nav['portals']))))
    # Publish nothing until every zone, portal and PNG has passed validation.
    for im,path in outputs:
        if not path.exists():im.save(path)
    entry=next(p for p in plans if p['zoneId']==manifest['entryZoneId'])
    return dict(version=2,entryZoneId=manifest['entryZoneId'],zones=plans,settings=config.get('launch',dict(startSceneId=entry['sceneId'],**entry['spawn'])))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('manifest',type=Path);ap.add_argument('png_directory',type=Path);args=ap.parse_args()
    manifest=json.loads(args.manifest.read_text());config=json.loads((ROOT/'figma-world.json').read_text());plan=prepare(manifest,config,args.png_directory)
    (ROOT/'tools/import-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps([dict(zone=z['zoneId'],size=[z['width'],z['height']],tiles=z['uniqueTilesWithFlips'],**z['validation']) for z in plan['zones']]))
if __name__=='__main__':main()
