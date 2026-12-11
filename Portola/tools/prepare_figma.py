"""Prepare editable source geometry, palettes and gameplay anchors for Figma."""
import json,sys,re
from pathlib import Path
from collections import defaultdict
from draw_assets import festival
ROOT=Path(__file__).resolve().parents[1]
scene=json.loads((ROOT/'project/scenes/portola_2026_pier_80/scene.gbsres').read_text())
bg=json.loads((ROOT/'assets/backgrounds/portola_grounds.png.gbsres').read_text())
def decode(s):
    result=[]
    for m in re.finditer(r'([0-9a-f]{2})(?:!|([0-9a-f]+)\+)',s): result.extend([int(m[1],16)]*(int(m[2],16) if m[2] else 1))
    return result
slots=decode(bg['tileColors']); slots += [0]*(48*48-len(slots))
def slot(x,y): return slots[min(47,max(0,int(y)//8))*48+min(47,max(0,int(x)//8))]&7
def split_rect(x,y,w,h,shade):
    xs=sorted(set([x,x+w]+[q for q in range(0,385,8) if x<q<x+w]))
    ys=sorted(set([y,y+h]+[q for q in range(0,385,8) if y<q<y+h]))
    result=[]
    for y0,y1 in zip(ys,ys[1:]):
        line=[]
        for x0,x1 in zip(xs,xs[1:]):
            s=slot(x0,y0)
            if line and line[-1][4]==s: line[-1][2]+=x1-x0
            else: line.append([x0,y0,x1-x0,y1-y0,s,shade])
        for r in line:
            prev=next((p for p in result if p[0]==r[0] and p[1]+p[3]==r[1] and p[2]==r[2] and p[4:]==r[4:]),None)
            if prev: prev[3]+=r[3]
            else: result.append(r)
    return result
groups=defaultdict(lambda:{'rects':[],'texts':[],'solids':[],'actors':[]})
for o in festival().ops:
    g=groups[o[1]]
    if o[0]=='r':
        _,_,x,y,w,h,shade=o
        g['rects']+=split_rect(x,y,w,h,shade)
    else:
        _,_,x,y,s,shade,scale=o
        g['texts'].append([x,y,s,slot(x,y),shade,scale])
for name,rects in {
    'Ground':[[0,0,384,16],[0,16,8,368],[368,0,16,384],[0,376,384,8]],
    'Stage / WAREHOUSE':[[24,32,128,80]],'Stage / CRANE':[[224,32,128,72]],
    'Stage / SHIP TENT':[[24,216,112,56]],'Stage / PIER':[[224,216,128,56]],
    'Booth / FOOD':[[24,136,64,32]],'Booth / MERCH':[[96,136,64,32]],
    'Booth / STYLE':[[24,320,64,32]],'Booth / WATER':[[232,320,64,32]],
    'Crane structure':[[320,112,8,48],[280,112,64,8]],
    'Disco hideaway':[[304,168,48,24]],
    'Planter / 216 / 136':[[216,136,16,16]],
    'Planter / 320 / 320':[[320,320,16,16]],
    'Planter / 104 / 312':[[104,312,16,16]]}.items(): groups[name]['solids']=rects
owners={'Warehouse set times':'Stage / WAREHOUSE','Crane Stage set times':'Stage / CRANE','Ship Tent set times':'Stage / SHIP TENT','Pier Stage set times':'Stage / PIER','Despacio set times':'Disco hideaway','Food directory':'Booth / FOOD','Merch table':'Booth / MERCH','Style booth':'Booth / STYLE','Water station':'Booth / WATER','Disco raccoon':'Disco hideaway'}
for p in (ROOT/'project/scenes/portola_2026_pier_80/actors').glob('*.gbsres'):
    a=json.loads(p.read_text()); groups[owners.get(a['name'],'Ground')]['actors'].append({'id':a['id'],'name':a['name'],'x':a['x']*8,'y':a['y']*8})
for name,g in groups.items():
    if name=='Ground': x,y,w,h=0,0,384,384
    else:
        x=min(r[0] for r in g['rects']); y=min(r[1] for r in g['rects'])
        w=max(r[0]+r[2] for r in g['rects'])-x; h=max(r[1]+r[3] for r in g['rects'])-y
    g.update(name=name,x=x,y=y,width=w,height=h)
palettes=[]
for id in scene['paletteIds']:
    p=next(json.loads(p.read_text()) for p in (ROOT/'project/palettes').glob('*.gbsres') if json.loads(p.read_text())['id']==id)
    palettes.append({'id':id,'name':p['name'],'day':p['colors']})
night=[['718397','506374','304151','101D2D'],['F4DC91','C59B52','7F663E','272C40'],['819FC4','526F99','334A74','132B4B'],['D2BDEC','A18AC9','665F91','282C50'],['EDC1BC','CA8997','86566F','362D49']]
for i,p in enumerate(palettes): p['night']=night[i]
out={'sceneId':scene['id'],'palettes':palettes,'groups':list(groups.values()),'spawn':{'x':176,'y':336}}
(ROOT/'tools/figma-source.json').write_text(json.dumps(out,separators=(',',':')))
print('Prepared',len(groups),'editable objects;',sum(len(g['rects']) for g in groups.values()),'pixel rectangles')
