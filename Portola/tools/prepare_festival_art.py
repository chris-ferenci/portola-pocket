"""Prepare palette-bound pixel clusters and crowd positions over existing zones.

This changes artwork only unless an added prop has explicit solid tiles. Existing
doorways, actors, labels and user-edited world positions remain authoritative.
"""
import json,sys
from pathlib import Path
from collections import deque
from PIL import Image
from import_figma_map import validate_world,cells
ROOT=Path(__file__).resolve().parents[1]
world=json.loads((ROOT/'references/zones-before-art.json').read_text())
cfg=json.loads((ROOT/'figma-world.json').read_text())
checked,_=validate_world(world,cfg)

class Art:
    def __init__(self,name,w,h,slot=0):self.data=dict(name=name,width=w,height=h,rects=[],texts=[]);self.slot=slot
    def r(self,x,y,w,h,c=0,s=None):
        if w>0 and h>0:self.data['rects'].append([x,y,w,h,self.slot if s is None else s,c])
    def t(self,x,y,label,s=None,c=0,size=6):self.data['texts'].append([x,y,label,self.slot if s is None else s,c,size])
    def edge(self,x,y,w,h,c=3):
        self.r(x,y,w,2,c);self.r(x,y+h-2,w,2,c);self.r(x,y,2,h,c);self.r(x+w-2,y,2,h,c)

def speaker(a,x,y,s=None):
    slot=a.slot if s is None else s
    a.r(x,y,16,24,3,slot);a.r(x+2,y+2,12,20,2,slot)
    for yy in [y+3,y+13]:
        a.r(x+5,yy,6,2,0,slot);a.r(x+3,yy+2,10,4,1,slot);a.r(x+5,yy+3,6,3,3,slot);a.r(x+5,yy+6,6,1,2,slot)
    a.r(x+1,y+1,1,20,0,slot)

def deck(name,w,h,slot):
    a=Art(name,w,h,slot);a.r(0,0,w,h,3);a.r(2,2,w-4,h-4,2)
    for x in range(8,w-8,8):a.r(x,4,2,h-8,1)
    a.edge(0,0,w,h);return a

parts={}
a=deck('Pier Stage',96,128,2)
a.r(8,12,48,104,3);a.r(12,16,36,96,1)
for y in range(24,104,16):a.r(16,y,28,5,2);a.r(16,y+1,12,1,0)
for y in [8,96]:speaker(a,64,y)
a.r(84,8,8,112,0);a.r(86,12,3,104,1)
for y in range(8,120,16):a.r(82,y,10,2,3)
a.r(8,4,72,10,3);a.t(18,5,'PIER STAGE',c=0)
a.r(32,55,16,20,3);a.r(34,57,12,5,0);a.r(36,65,8,6,2)
parts['grounds / Stage / PIER']=a.data

a=Art('Warehouse roof',176,128,3)
a.r(0,0,176,128,3);a.r(4,4,168,100,2)
for x in range(8,168,8):a.r(x,8,3,88,1);a.r(x+3,8,1,88,3)
a.r(8,4,160,4,0);a.r(8,100,160,4,3);a.r(4,104,168,20,1)
for x in [24,72,120]:
    a.r(x,24,24,32,3);a.r(x+2,26,20,26,0);a.r(x+4,28,16,22,2)
    for yy in range(30,48,6):a.r(x+4,yy,16,2,1)
a.r(52,108,72,12,3);a.t(61,110,'WAREHOUSE',c=0)
a.r(170,64,6,16,0);a.r(172,66,4,12,3)
parts['grounds / Stage / WAREHOUSE']=a.data

a=Art('Ship Tent canopy',64,128,4)
a.r(0,0,64,128,3);a.r(4,4,56,116,2)
for i in range(4):a.r(4+i*4,4+i*2,56-i*8,108-i*2,1)
a.r(28,8,4,108,0);a.r(32,8,3,108,2)
for yy in range(16,112,16):a.r(8,yy,16,2,0);a.r(38,yy+4,16,2,3)
a.r(4,112,56,12,3);a.r(8,114,48,2,0)
a.r(4,46,56,22,3);a.t(8,48,'SHIP TENT',c=0)
a.r(0,64,6,16,0);a.r(0,66,3,12,3)
parts['grounds / Stage / SHIP TENT']=a.data

a=Art('Despacio hall',64,80,2)
a.r(0,4,64,72,3);a.r(4,0,56,80,3);a.r(6,6,52,68,2)
for x in range(8,56,8):a.r(x,8,3,58,1)
a.r(12,10,40,24,3)
for yy in [12,20,28]:a.r(16,yy,32,2,0)
a.r(4,40,56,12,3);a.t(8,42,'DESPACIO',c=0)
a.r(0,48,6,16,0);a.r(0,50,3,12,3)
parts['grounds / Stage / DESPACIO']=a.data

a=deck('Crane Stage',56,128,2)
a.r(6,16,44,76,3);a.r(10,20,36,64,1)
for y in range(24,80,16):a.r(12,y,32,4,2);a.r(12,y+1,12,1,0)
speaker(a,4,96);speaker(a,36,96)
a.r(4,4,48,10,3);a.t(12,5,'CRANE',c=0)
a.r(24,96,8,24,0);a.r(26,98,4,20,2)
parts['grounds / Stage / CRANE']=a.data

a=Art('Warehouse stage rig',40,176,3)
a.r(0,0,40,176,3);a.r(3,3,34,170,2);a.r(4,4,5,168,0)
for y in range(8,168,16):a.r(6,y,5,2,3)
a.r(12,24,20,128,3)
for y in range(32,144,16):a.r(14,y,16,7,1);a.r(16,y+1,12,2,0)
speaker(a,16,4);speaker(a,16,148)
a.r(22,76,12,24,0);a.r(24,78,8,20,2)
parts['warehouse / Stage / WAREHOUSE']=a.data

a=Art('Ship Tent stage',208,32,4)
a.r(0,0,208,32,3);a.r(4,4,200,24,2);a.r(8,24,192,4,1)
for x in range(8,200,16):a.r(x,4,8,3,0)
speaker(a,8,4);speaker(a,184,4)
a.r(64,4,80,16,3);a.r(68,6,72,10,1);a.r(72,8,64,2,0)
parts['ship / Stage / SHIP TENT']=a.data

for name in ['FOOD','MERCH','STYLE','WATER']:
    a=Art(name+' kiosk',64,32,4);a.r(0,0,64,32,3);a.r(2,2,60,10,1)
    for x in range(4,60,12):a.r(x,2,6,10,0);a.r(x,11,6,2,2)
    a.r(3,14,58,14,2);a.r(5,15,54,11,3);a.t((64-len(name)*6)//2,17,name,c=0)
    a.r(0,28,64,4,3);a.r(4,28,56,1,0);a.r(2,13,2,14,0)
    parts['grounds / Booth / '+name]=a.data

extras={z['id']:[] for z in world['zones']}
def prop(zone,name,x,y,w,h,art,solids=None):
    data=dict(name=name,x=x,y=y,width=w,height=h,art=art.data,solids=solids or [],crowds=[])
    extras[zone].append(data);return data
def solid(x,y,w,h):return dict(x=x,y=y,width=w,height=h)

# A recognizable working-port gantry and cargo yard, within the existing yard wall.
a=Art('Port 80 gantry',168,136,0);a.r(0,0,168,136,2);a.r(4,4,160,128,3)
a.r(16,24,136,8,1);a.r(20,24,128,2,0)
for x in [32,128]:
    a.r(x,32,8,88,1);a.r(x,32,2,88,0)
    for yy in range(36,112,16):
        for i in range(4):a.r(x+i*2,yy+i*3,2,4,2)
a.r(88,32,2,64,0);a.r(84,92,10,4,1);a.r(88,96,6,5,1)
for x,y in [(8,104),(72,104),(104,64)]:
    a.r(x,y,48,24,1);a.edge(x,y,48,24)
    for xx in range(x+6,x+44,8):a.r(xx,y+4,2,16,2)
a.t(56,8,'PIER 80',c=0)
prop('grounds','Port 80 gantry and containers',40,16,168,136,a)

# Paved slab details are restrained; all source paths retain their user colors.
a=Art('Concrete joints',512,512,0)
for y in range(0,496,32):
    for x in range(0,496,32):
        a.r(x+4,y+30,24,1,2);a.r(x+30,y+4,1,24,2)
        a.r(x+7,y+6,4,1,2)
prop('grounds','Pavement tile details',0,0,512,512,a)

a=Art('Portola entrance arch',96,40,0)
a.r(0,8,8,32,3);a.r(88,8,8,32,3);a.r(2,10,3,28,1);a.r(90,10,3,28,1)
a.r(0,0,96,16,3);a.r(4,2,88,12,2);a.t(24,5,'PORTOLA',c=0)
prop('grounds','Entrance arch',24,216,96,40,a,[solid(24,232,8,24),solid(112,232,8,24)])

# A round basin replaces the placeholder square without changing its footprint.
a=Art('Watering hole basin',40,40,2)
for inset,width in [(0,24),(2,32),(6,36)]:a.r(20-width//2,inset,width,40-2*inset,3)
a.r(6,6,28,28,1);a.r(4,12,32,16,1);a.r(12,4,16,32,1)
for y in [12,20,28]:a.r(10,y,18,2,2);a.r(12,y,6,1,0)
a.r(18,10,4,16,0);a.r(15,10,10,2,0);a.r(19,6,2,4,0)
parts['grounds / Watering hole']=a.data

def plant():
    a=Art('Potted palm',16,24,1);a.r(0,0,16,24,0)
    a.r(7,5,2,13,3);a.r(2,16,12,7,2);a.r(4,18,8,5,3);a.r(3,16,10,2,1)
    for x,y,w in [(3,2,10),(0,5,7),(9,5,7),(1,9,6),(10,9,5)]:a.r(x,y,w,3,1)
    a.r(6,0,4,7,3);return a
for i,(x,y) in enumerate([(456,224),(456,264),(192,192),(144,288)]):
    prop('grounds','Palm planter '+str(i+1),x,y,16,24,plant(),[solid(x,y+16,16,8)])

def bench():
    a=Art('Slatted bench',32,16,0);a.r(0,0,32,16,0)
    for y in [2,5,8]:a.r(2,y,28,2,2);a.r(3,y,26,1,1)
    a.r(4,10,3,5,3);a.r(25,10,3,5,3);return a
for i,(x,y) in enumerate([(168,192),(200,288),(432,192)]):prop('grounds','Courtyard bench '+str(i+1),x,y,32,16,bench(),[solid(x,y,32,16)])

# Industrial floors, canvas ribs and a mirror-ball club get different identities.
a=Art('Warehouse floor seams',320,256,3)
for y in range(16,240,32):
    for x in range(16,304,32):a.r(x,y+28,28,1,3);a.r(x+28,y,1,28,3)
prop('warehouse','Industrial floor seams',0,0,320,256,a)
a=Art('Warehouse light trusses',240,16,3);a.r(0,0,240,4,3)
for x in range(8,232,24):a.r(x,4,8,6,0);a.r(x+2,10,4,2,1)
prop('warehouse','Overhead light truss',64,32,240,16,a)

a=Art('Ship Tent canvas bunting',224,16,4);a.r(0,0,224,2,3)
for x in range(8,216,16):a.r(x,2,8,3,1);a.r(x+2,5,4,3,0);a.r(x+3,8,2,2,1)
prop('ship','Canvas bunting',16,32,224,16,a)
a=Art('Ship Tent floor planks',256,288,0)
for y in range(16,280,16):a.r(8,y,240,1,1)
prop('ship','Tent floor planks',0,0,256,288,a)

a=Art('Disco floor grid',160,128,2);a.r(0,0,160,128,3)
for y in range(0,128,16):
    for x in range(0,160,16):a.r(x+1,y+1,14,14,2 if (x+y)%32==0 else 3);a.r(x+1,y+1,12,1,1)
parts['despacio / Disco floor']=a.data
a=Art('High fidelity stacks',208,160,2)
for x,y in [(0,0),(184,0),(0,144),(184,144)]:speaker(a,x,y)
parts['despacio / Sound system']=a.data
a=Art('Mirror ball',32,40,2);a.r(15,0,2,8,0)
a.r(8,8,16,24,0);a.r(4,12,24,16,0);a.r(2,16,28,8,0)
for yy in range(10,32,4):
    for xx in range(6,28,4):
        if (xx-16)**2+(yy-20)**2<155:a.r(xx,yy,3,3,1 if (xx+yy)%8 else 2)
a.r(8,12,5,2,0);a.r(3,34,4,1,1);a.r(25,34,4,1,1)
prop('despacio','Mirror ball',112,16,32,40,a)

# Reuse the project's original attendee sprite cells as editable crowd components.
templates={}
color_map={'071821':3,'86c06c':1,'e0f8cf':0}
for style in ['cap','crop','bob']:
    sheet=Image.open(ROOT/f'assets/sprites/attendee_{style}.png').convert('RGB')
    for face,fx in [('back',32),('front',0)]:
        rows=[]
        for y in range(16):
            x=0
            while x<16:
                color=sheet.getpixel((fx+x,y));c=''.join(f'{v:02x}' for v in color)
                if c=='65ff00':x+=1;continue
                end=x+1
                while end<16 and sheet.getpixel((fx+end,y))==color:end+=1
                rows.append([x,y,end-x,1,color_map[c]]);x=end
        templates[style+'/'+face]=rows

def reserved(nav):
    reached=nav['reached'];spawn=nav['spawn'][:2];q=deque([spawn]);parent={spawn:None}
    while q:
        x,y=q.popleft()
        for p in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if p in reached and p not in parent:parent[p]=(x,y);q.append(p)
    dist={}
    def distance(p):
        if p not in dist:
            n=0;a=p
            while parent[a] is not None:n+=1;a=parent[a]
            dist[p]=n
        return dist[p]
    goals=[]
    for a,(x,y,w,h) in nav['actors']:
        choices=[p for p in [(x,y+2),(x,y-2),(x+2,y),(x-2,y)] if p in reached]
        goals.append(min(choices,key=distance))
    for p,tr,ar in nav['portals']:
        goals.append(min(cells(tr)&reached,key=distance));goals.append(ar[:2])
    keep=set()
    for p in goals:
        while p is not None:keep|=cells((*p,2,2));p=parent[p]
    return keep

positions={
 'grounds':[(x,y,'back',0,0) for x in [44,47] for y in [7,10,13,16,19]]+[(x,y,'front',0,0) for x in [53,56,59] for y in [34,37]]+[(8,y,'front',0,0) for y in [46,49,52]]+[(10,44,'front',0,0)]+[(x,y,'back',0,0) for x in [55,58] for y in [17,20]]+[(44,39,'front',0,0),(47,39,'front',0,0)],
 'warehouse':[(x,y,'back',3,2) for x in [12,16,20] for y in [8,12,16,20,26]],
 'ship':[(x,y,'front',0,0) for x in [6,10,20,24] for y in [8,12,16,20,26]],
 'despacio':[(x,y,'back',2,3) for x in [7,11,18,23] for y in [8,12,16,20]]
}
crowds={}
for z in world['zones']:
    name=z['id'];nav=checked[name];keep=reserved(nav)
    if name=='grounds':
        # Keep the broad circulation routes used by both humans and playtests.
        keep|={(x,y) for x in [34,35,51,52] for y in range(10,54)}
    blocked=set().union(*(cells(s) for s in nav['solids']))|set().union(*(cells(r) for a,r in nav['actors']))
    chosen=[]
    for i,(x,y,face,slot,bg) in enumerate(positions[name]):
        footprint=cells((x,y,2,2))
        if footprint&(blocked|keep):continue
        chosen.append(dict(x=x*8,y=y*8,template=['cap','crop','bob'][i%3]+'/'+face,slot=slot,floor=bg))
        blocked|=footprint
    crowds[name]=chosen
    solids=[dict(x=p['x'],y=p['y'],width=16,height=16,owner='Ambient crowd') for p in chosen]
    z['solids']+=solids
    for propdata in extras[name]:z['solids']+=[dict(r,owner=propdata['name']) for r in propdata['solids']]
validate_world(world,cfg)
out=dict(parts=parts,extras=extras,crowds=crowds,templates=templates)
(ROOT/'tools/festival-art-plan.json').write_text(json.dumps(out,separators=(',',':')))
print(json.dumps({'crowdCount':{k:len(v) for k,v in crowds.items()},'parts':len(parts),'extras':{k:len(v) for k,v in extras.items()}}))
