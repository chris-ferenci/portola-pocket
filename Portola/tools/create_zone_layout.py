"""Seed the four-zone world; Figma becomes authoritative after the first import."""
import json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
def uid(name):return str(uuid.uuid5(NS,name))
class Zone:
    def __init__(self,key,name,w,h,spawn):
        self.data=dict(id=key,name=name,sceneId=uid('scene/'+key),width=w*8,height=h*8,spawn=dict(x=spawn[0]*8,y=spawn[1]*8,width=16,height=16),groups=[])
        self.group('Ground',0,0,w*8,h*8)
    def group(self,name,x,y,w,h):
        self.g=dict(name=name,x=x,y=y,width=w,height=h,rects=[],texts=[],solids=[],actors=[],portals=[]);self.data['groups'].append(self.g)
    def r(self,x,y,w,h,slot=0,shade=0):self.g['rects'].append([x,y,w,h,slot,shade])
    def text(self,x,y,s,slot=0,shade=3,size=6):self.g['texts'].append([x,y,s,slot,shade,size])
    def solid(self,x,y,w,h):self.g['solids'].append(dict(x=x*8,y=y*8,width=w*8,height=h*8))
    def actor(self,name,x,y):self.g['actors'].append(dict(id=uid('actor/'+self.data['id']+'/'+name),name=name,x=x*8,y=y*8,width=16,height=16))
    def portal(self,id,pair,x,y,w,h,ax,ay,direction):self.g['portals'].append(dict(id=id,pairId=pair,triggerId=uid('portal/'+id),x=x*8,y=y*8,width=w*8,height=h*8,arrival=dict(x=ax*8,y=ay*8,width=16,height=16),direction=direction))
    def boundary(self):
        w=self.data['width']//8;h=self.data['height']//8
        self.r(0,0,w*8,h*8,0,0)
        for x,y,ww,hh in [(0,0,w,1),(0,h-1,w,1),(0,0,1,h),(w-1,0,1,h)]:self.solid(x,y,ww,hh);self.r(x*8,y*8,ww*8,hh*8,0,3)
    def building(self,label,x,y,w,h,slot,door=None):
        self.group('Stage / '+label,x*8,y*8,w*8,h*8)
        self.r(x*8,y*8,w*8,h*8,slot,3);self.r(x*8+3,y*8+3,w*8-6,h*8-6,slot,1)
        for xx in range(x*8+8,(x+w)*8-5,8):self.r(xx,y*8+4,3,h*8-8,slot,2)
        lines=label.split(' ') if len(label)>9 else [label]
        for i,s in enumerate(lines):
            yy=y*8+h*4-8+i*10;self.r(x*8+5,yy-2,w*8-10,10,slot,3);self.text(x*8+(w*8-len(s)*6)//2,yy,s,slot,0)
        self.solid(x,y,w,h)
        if door:
            side,dy=door;xx=x*8 if side=='left' else (x+w)*8-4
            self.r(xx,dy*8,4,16,1,1)
    def booth(self,name,x,y):
        self.group('Booth / '+name,x*8,y*8,64,48)
        self.r(x*8,y*8,64,32,4,3);self.r(x*8+2,y*8+2,60,10,4,1)
        for xx in range(x*8+4,x*8+60,12):self.r(xx,y*8+2,6,10,4,0)
        self.r(x*8+3,y*8+16,58,13,0,0);self.text(x*8+(64-len(name)*6)//2,y*8+19,name)
        self.solid(x,y,8,4)
    def room(self,slot):
        w=self.data['width'];h=self.data['height'];self.boundary();self.r(8,8,w-16,h-16,slot,0)
        for yy in range(16,h-16,16):
            for xx in range(16,w-16,16):self.r(xx,yy,2,2,slot,1)
    def write(self):return self.data

g=Zone('grounds','Festival grounds',64,64,(8,33));g.boundary()
g.r(496,0,16,512,2,2);g.r(0,496,512,16,2,2)
for y in range(0,512,8):g.r(500,y+2,8,1,2,0)
for x in range(0,512,8):g.r(x+2,500,4,1,2,0)
g.solid(62,0,2,64);g.solid(0,62,64,2)
g.r(8,16,32,480,1,0);g.text(10,240,'GATE',1,3)
g.solid(5,2,21,17);g.r(40,16,168,136,0,2);g.r(44,20,160,128,0,3);g.text(92,76,'PORT',0,1)
for x in range(48,496,32):g.r(x,8,16,2,0,2)
for y in range(160,480,32):
    for x in range(48,480,32):g.r(x+6,y+6,1,1,0,1)
# Broad continuous circulation rather than a hub-and-spokes fantasy town.
g.r(48,256,296,24,1,0);g.r(272,184,24,288,1,0)
for x in range(56,344,16):g.r(x,266,6,2,1,1)
for y in range(192,472,16):g.r(282,y,3,6,1,1)
g.actor('Gate host',9,30);g.actor('Festival friend',31,31);g.actor('Disco raccoon',59,22)
g.building('PIER',28,5,12,16,1);g.r(304,48,12,112,2,1);g.actor('Pier Stage set times',41,16)
g.building('DESPACIO',53,5,8,10,2,('left',11));g.portal('grounds-despacio','despacio-grounds',51,11,2,2,49,11,'left')
g.building('WAREHOUSE',12,42,22,16,3,('right',50));g.portal('grounds-warehouse','warehouse-grounds',34,50,2,2,36,50,'right')
g.building('SHIP TENT',44,43,8,16,4,('left',51));g.portal('grounds-ship','ship-grounds',42,51,2,2,40,51,'left')
g.building('CRANE',55,43,7,16,1);g.r(448,448,40,16,2,1);g.actor('Crane Stage set times',56,40)
g.booth('FOOD',36,42);g.actor('Food directory',39,47)
g.booth('MERCH',35,56);g.actor('Merch table',38,60)
g.booth('STYLE',5,36);g.actor('Style booth',8,41)
g.booth('WATER',43,24);g.actor('Water station',46,29)
g.group('Watering hole',360,264,40,40);g.r(360,264,40,40,2,3);g.r(364,268,32,32,2,1);g.r(368,272,24,24,2,2);g.solid(45,33,5,5)
g.group('Wayfinding',168,224,96,24);g.text(168,224,'PORTOLA 2026',0,3);g.text(174,236,'PIER 80',0,2)

w=Zone('warehouse','Warehouse interior',40,32,(34,17));w.room(3)
w.group('Stage / WAREHOUSE',24,32,40,176);w.r(24,32,40,176,3,3);w.r(28,36,32,168,3,2);w.solid(3,4,5,22)
for y in range(40,200,16):w.r(32,y,24,4,1,1)
w.group('Ground labels',80,16,168,24);w.text(104,16,'WAREHOUSE',3,3)
w.group('Sound booth',192,64,40,24);w.r(192,64,40,24,3,3);w.r(196,68,32,8,3,1);w.solid(24,8,5,3)
w.group('Pillars',112,48,144,152)
for x,y in [(14,6),(14,23),(31,6),(31,23)]:w.r(x*8,y*8,16,16,3,2);w.solid(x,y,2,2)
w.group('People',80,120,192,64);w.actor('Warehouse set times',10,15);w.actor('Warehouse dancer',23,20)
w.group('Exit / grounds',280,128,32,32);w.text(272,120,'EXIT',1,3);w.r(304,136,8,16,1,1);w.portal('warehouse-grounds','grounds-warehouse',37,17,2,2,34,17,'left')

s=Zone('ship','Ship Tent interior',32,36,(4,23));s.room(4)
s.group('Stage / SHIP TENT',24,232,208,32);s.r(24,232,208,32,4,3);s.r(28,236,200,20,4,1);s.solid(3,29,26,4)
for xx in range(32,224,16):s.r(xx,240,8,8,4,2)
s.group('Tent beams',16,32,224,128)
for y in [4,18]:s.r(16,y*8,224,4,4,2)
for x,y in [(3,6),(27,6),(3,18),(27,18)]:s.r(x*8,y*8,8,16,4,3);s.solid(x,y,1,2)
s.text(104,16,'SHIP TENT',4,3)
s.group('People',112,160,80,64);s.actor('Ship Tent set times',14,26);s.actor('Ship dancer',22,21)
s.group('Exit / grounds',8,176,40,40);s.text(16,176,'EXIT',1,3);s.r(8,184,8,16,1,1);s.portal('ship-grounds','grounds-ship',1,23,2,2,4,23,'right')

d=Zone('despacio','Despacio interior',32,32,(4,25));d.room(2)
d.group('Disco floor',48,56,160,128)
for y in range(7,23,2):
    for x in range(6,26,2):d.r(x*8,y*8,16,16,2,1 if (x+y)%4 else 0)
d.text(104,16,'DESPACIO',2,3)
d.group('Sound system',24,32,208,160)
for x,y in [(3,4),(26,4),(3,22),(26,22)]:
    d.r(x*8,y*8,16,24,2,3);d.r(x*8+4,y*8+4,8,6,2,1);d.r(x*8+4,y*8+14,8,6,2,1);d.solid(x,y,2,3)
d.group('People',112,96,64,56);d.actor('Despacio set times',14,12);d.actor('Despacio dancer',21,17)
d.group('Exit / grounds',8,192,40,40);d.text(16,192,'EXIT',1,3);d.r(8,200,8,16,1,1);d.portal('despacio-grounds','grounds-despacio',1,25,2,2,4,25,'right')

zones=[z.write() for z in [g,w,s,d]]
(ROOT/'tools/zones-layout.json').write_text(json.dumps({'version':2,'entryZoneId':'grounds','zones':zones},indent=2)+'\n')
print(json.dumps([{'id':z['id'],'sceneId':z['sceneId'],'name':z['name'],'width':z['width']//8,'height':z['height']//8} for z in zones]))
