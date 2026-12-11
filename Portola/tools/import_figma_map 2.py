"""Validate a Figma export and prepare native assets plus semantic edit plans.

Usage: <managed-python> tools/import_figma_map.py references/figma-map.png references/figma-manifest.json
This prepares files only. Apply import-plan.json through the selected ModRetro
project tools, then build and playtest. No existing native resources are replaced.
"""
import argparse,hashlib,json,math
from pathlib import Path
from collections import deque
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SOURCE=['E0F8CF','86C06C','306850','071821']
def fail(message): raise ValueError(message)
def integer(v): return isinstance(v,(int,float)) and math.isfinite(v) and abs(v-round(v))<0.001
def rect(r,name):
    for k in ['x','y','width','height']:
        if not integer(r[k]) or round(r[k])%8: fail(f'{name}: {k} must be a multiple of 8 pixels')
    x,y,w,h=[round(r[k])//8 for k in ['x','y','width','height']]
    if x<0 or y<0 or w<1 or h<1 or x+w>48 or y+h>48: fail(f'{name}: outside the map')
    return x,y,w,h
def main():
    ap=argparse.ArgumentParser();ap.add_argument('png',type=Path);ap.add_argument('manifest',type=Path);args=ap.parse_args()
    m=json.loads(args.manifest.read_text()); cfg=json.loads((ROOT/'figma-world.json').read_text())
    if m['sceneId']!=cfg['sceneId'] or m['fileKey']!=cfg['fileKey'] or m['mapNodeId']!=cfg['mapNodeId']: fail('Export identity differs from linked world')
    if (m['width'],m['height'])!=(384,384): fail('Map must be 384 by 384 pixels')
    actors={json.loads(p.read_text())['id'] for p in (ROOT/'project/scenes/portola_2026_pier_80/actors').glob('*.gbsres')}
    ids=[a['id'] for a in m['actors']]
    if len(set(ids))!=len(ids) or set(ids)!=actors: fail('Actor markers are missing, duplicated, or unknown')
    if len(m['palettes'])!=5 or any(len(p['colors'])!=4 for p in m['palettes']): fail('Expected five four-color palettes')
    for i,p in enumerate(m['palettes']):
        if p['slot']!=i or p['id']!=cfg['palettes'][i]['id']: fail('Palette slot identity mismatch')
    solids=[rect(r,r['owner']) for r in m['solids']]
    positions=[(a,rect(a,a['name'])) for a in m['actors']]
    sx,sy,sw,sh=rect(m['spawn'],'Spawn')
    if (sw,sh)!=(2,2) or any((w,h)!=(2,2) for a,(x,y,w,h) in positions): fail('Actor and spawn markers must remain 16 by 16 pixels')
    blocked={(x+dx,y+dy) for x,y,w,h in solids for dx in range(w) for dy in range(h)}
    occupied=blocked|{(x+dx,y+dy) for a,(x,y,w,h) in positions for dx in range(w) for dy in range(h)}
    def open_at(x,y): return 0<=x<47 and 0<=y<47 and not any((x+dx,y+dy) in occupied for dx in (0,1) for dy in (0,1))
    if not open_at(sx,sy): fail('Spawn is blocked')
    reached={(sx,sy)};q=deque(reached)
    while q:
        x,y=q.popleft()
        for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if (nx,ny) not in reached and open_at(nx,ny): reached.add((nx,ny));q.append((nx,ny))
    for a,(x,y,w,h) in positions:
        approaches={(x,y+2),(x,y-2),(x+2,y),(x-2,y)}
        if not (approaches&reached): fail('No walkable approach to '+a['name'])
    im=Image.open(args.png).convert('RGBA')
    if im.size!=(384,384): fail('PNG must be exported at 1x (384 by 384)')
    if im.getextrema()[3]!=(255,255): fail('Map PNG must be fully opaque')
    rgb=im.convert('RGB');out=Image.new('RGB',im.size)
    palettes=[[tuple(bytes.fromhex(c)) for c in p['colors']] for p in m['palettes']]
    source=[tuple(bytes.fromhex(c)) for c in SOURCE]
    def error(a,b): return sum((a[i]-b[i])**2 for i in range(3))
    slots=[];total_error=0;cache={}
    for ty in range(48):
        for tx in range(48):
            pixels=[rgb.getpixel((tx*8+xx,ty*8+yy)) for yy in range(8) for xx in range(8)]
            candidates=[]
            for palette in palettes:
                idx=[];err=0
                for color in pixels:
                    key=(tuple(palette),color)
                    if key not in cache:
                        shade=min(range(4),key=lambda n:error(color,palette[n]));cache[key]=(shade,error(color,palette[shade]))
                    shade,distance=cache[key];idx.append(shade);err+=distance
                candidates.append((err,idx))
            slot=min(range(5),key=lambda s:candidates[s][0]);err,indices=candidates[slot]
            slots.append(slot);total_error+=err
            for i,shade in enumerate(indices): out.putpixel((tx*8+i%8,ty*8+i//8),source[shade])
    rmse=math.sqrt(total_error/(384*384*3))
    if rmse>20: fail(f'Art exceeds the palette conversion tolerance (RGB RMSE {rmse:.2f}); use the bound game colors')
    def variants(tile):
        return [tuple(tile[(7-y if fy else y)*8+(7-x if fx else x)] for y in range(8) for x in range(8)) for fx,fy in [(False,False),(True,False),(False,True),(True,True)]]
    tiles=set()
    for y in range(0,384,8):
        for x in range(0,384,8): tiles.add(min(variants([out.getpixel((x+dx,y+dy)) for dy in range(8) for dx in range(8)])))
    if len(tiles)>384: fail(f'Background uses {len(tiles)} unique tiles; maximum is 384')
    digest=hashlib.sha256(args.png.read_bytes()+json.dumps(m,sort_keys=True).encode()).hexdigest()[:12]
    relative=f'assets/backgrounds/portola_figma_{digest}.png';dest=ROOT/relative
    if not dest.exists(): out.save(dest)
    # Coalesce same-slot tile runs into rectangles before palette_paint.
    paint=[]
    for y in range(48):
        x=0
        while x<48:
            s=slots[y*48+x];end=x+1
            while end<48 and slots[y*48+end]==s: end+=1
            previous=next((p for p in paint if p['x']==x and p['width']==end-x and p['y']+p['height']==y and p['slot']==s),None)
            if previous: previous['height']+=1
            else: paint.append({'x':x,'y':y,'width':end-x,'height':1,'slot':s})
            x=end
    edits=[{'shape':'rectangle','x':0,'y':0,'width':48,'height':48,'value':0}]+[{'shape':'rectangle','x':x,'y':y,'width':w,'height':h,'value':15} for x,y,w,h in solids]
    plan={'sceneId':m['sceneId'],'assetPath':relative,'assetName':'Portola / Figma '+digest,'paletteEdits':paint,'paletteUpdates':m['palettes'],'operations':[{'type':'collision.edit','edits':edits}]+[{'type':'actor.update','actorId':a['id'],'x':x,'y':y} for a,(x,y,w,h) in positions],'settings':{'startX':sx,'startY':sy},'validation':{'reachablePlayerPositions':len(reached),'reachableInteractions':len(positions),'uniqueTilesWithFlips':len(tiles),'conversionRmse':round(rmse,4)}}
    (ROOT/'tools/import-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps({'assetPath':relative,**plan['validation']}))
if __name__=='__main__':main()
