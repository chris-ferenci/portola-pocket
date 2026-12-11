"""Rebuild original, palette-safe pixel artwork with Python's standard library."""
from pathlib import Path
import struct, zlib, json

ROOT = Path(__file__).resolve().parents[1]
COLORS = ['e0f8cf', '86c06c', '306850', '071821', '65ff00']
GLYPHS = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-:!?./ ', [
'01110100011000111111100011000110001','11110100011000111110100011000111110','01111100001000010000100001000001111','11110100011000110001100011000111110','11111100001000011110100001000011111','11111100001000011110100001000010000','01111100001000010111100011000101111','10001100011000111111100011000110001','11111001000010000100001000010011111','00111000100001000010100101001001100','10001100101010011000101001001010001','10000100001000010000100001000011111','10001110111010110101100011000110001','10001110011010110011100011000110001','01110100011000110001100011000101110','11110100011000111110100001000010000','01110100011000110001101011001001101','11110100011000111110101001001010001','01111100001000001110000010000111110','11111001000010000100001000010000100','10001100011000110001100011000101110','10001100011000110001100010101000100','10001100011000110101101011010101010','10001100010101000100010101000110001','10001100010101000100001000010000100','11111000010001000100010001000011111',
'01110100011001110101110011000101110','00100011000010000100001000010001110','01110100010000100010001000100011111','11110000010000101110000010000111110','00010001100101010010111110001000010','11111100001000011110000010000111110','01110100001000011110100011000101110','11111000010001000100010000100001000','01110100011000101110100011000101110','01110100011000101111000010000101110',
'00000000000000011111000000000000000','00000001000010000000001000010000000','00100001000010000100001000000000100','01110100010001000100001000000000100','00000000000000000000000000010000100','00001000100001000100010000100010000','00000000000000000000000000000000000']))

class Canvas:
    def __init__(self,w,h,bg=0):
        self.w,self.h=w,h; self.p=[bg]*(w*h)
        self.ops=[]; self.scope='Ground'; self.record=True
    def rect(self,x,y,w,h,c):
        if self.record: self.ops.append(['r',self.scope,x,y,w,h,c])
        for yy in range(max(0,y),min(self.h,y+h)):
            for xx in range(max(0,x),min(self.w,x+w)): self.p[yy*self.w+xx]=c
    def text(self,x,y,s,c=3,scale=1):
        if self.record: self.ops.append(['t',self.scope,x,y,s,c,scale])
        recording=self.record; self.record=False
        for char in s:
            bits=GLYPHS.get(char,GLYPHS[' '])
            for i,b in enumerate(bits):
                if b=='1': self.rect(x+(i%5)*scale,y+(i//5)*scale,scale,scale,c)
            x+=6*scale
        self.record=recording
    def save(self,p):
        def chunk(t,d): return struct.pack('!I',len(d))+t+d+struct.pack('!I',zlib.crc32(t+d)&0xffffffff)
        rgb=[bytes.fromhex(c) for c in COLORS]
        raw=b''.join(b'\0'+b''.join(rgb[c] for c in self.p[y*self.w:(y+1)*self.w]) for y in range(self.h))
        Path(p).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',self.w,self.h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))

def festival():
    a=Canvas(384,384,0)
    # Repeating asphalt joints; repeated tiles keep the cartridge art compact.
    for y in range(0,384,32):
        for x in range(0,384,32): a.rect(x+6,y+6,1,1,1); a.rect(x+24,y+22,2,1,1)
    a.rect(0,0,384,16,2); a.rect(368,0,16,384,2)
    for y in range(0,384,8): a.rect(372,y+2,8,1,0)
    a.rect(0,16,8,368,3); a.rect(0,376,368,8,3)
    for x in range(8,368,16): a.rect(x,16,8,3,3); a.rect(x,372,8,3,3)
    # Main pedestrian spine and yellow lane markers.
    a.rect(168,24,32,344,1)
    for y in range(32,360,16): a.rect(182,y,4,6,0)
    a.rect(16,176,344,24,1); a.rect(16,288,344,24,1)
    for x in range(24,360,16): a.rect(x,186,6,3,0)
    def stage(x,y,w,h,label,warehouse=False):
        a.scope='Stage / '+label
        a.rect(x+4,y+4,w,h,2); a.rect(x,y,w,h,3); a.rect(x+4,y+4,w-8,h-8,1)
        for xx in range(x+8,x+w-8,8): a.rect(xx,y+8,4,h-24,2)
        a.rect(x+8,y+16,w-16,16,3); a.text(x+(w-len(label)*6)//2,y+20,label,0)
        for xx in [x+5,x+w-13]:
            a.rect(xx,y+h-20,8,16,3); a.rect(xx+2,y+h-17,4,4,0); a.rect(xx+2,y+h-9,4,4,1)
        a.rect(x+16,y+h-7,w-32,3,0)
        for xx in range(x+8,x+w-8,16): a.rect(xx,y+h+12,8,2,2)
        a.scope='Ground'
    stage(24,32,128,80,'WAREHOUSE',True)
    stage(224,32,128,72,'CRANE')
    stage(24,216,112,56,'SHIP TENT')
    stage(224,216,128,56,'PIER')
    # Working port crane silhouette.
    a.scope='Crane structure'
    a.rect(320,112,6,48,3); a.rect(280,112,64,5,3); a.rect(284,117,2,24,3); a.rect(280,140,10,3,3)
    a.scope='Ground'
    def booth(x,y,label):
        a.scope='Booth / '+label
        a.rect(x+3,y+3,64,32,2); a.rect(x,y,64,32,3); a.rect(x+2,y+2,60,10,1)
        for xx in range(x+4,x+60,12): a.rect(xx,y+2,6,10,0)
        a.rect(x+3,y+16,58,13,0); a.text(x+(64-len(label)*6)//2,y+19,label)
        a.scope='Ground'
    booth(24,136,'FOOD'); booth(96,136,'MERCH')
    booth(232,320,'WATER'); booth(24,320,'STYLE')
    a.rect(104,328,56,24,0); a.text(106,332,'PORTOLA'); a.text(116,344,'2026')
    a.rect(168,352,32,16,3); a.text(170,356,'GATE',0)
    # Benches, plant tubs and a small disco hideaway.
    for x,y in [(216,136),(320,320),(104,312)]:
        a.scope=f'Planter / {x} / {y}'
        a.rect(x,y,16,16,2); a.rect(x+2,y+2,12,10,1); a.rect(x+5,y,6,8,3)
    a.scope='Disco hideaway'
    a.rect(304,168,48,24,3); a.text(307,176,'DISCO',0)
    a.save(ROOT/'assets/backgrounds/portola_grounds.png')
    # Human-readable source overview, color-mapped separately from native art.
    return a

def sprite(style):
    a=Canvas(96,16,4)
    for frame in range(6):
        x=frame*16; direction=frame//2; step=frame%2
        a.rect(x+5,1,7,3,3); a.rect(x+4,3,9,5,0); a.rect(x+5,7,7,6,1)
        a.rect(x+3,9,2,3,0); a.rect(x+12,9,2,3,0)
        a.rect(x+5,13,3,2+step,3); a.rect(x+10,13,2,3-step,3)
        if direction==0:
            a.rect(x+6,4,1,1,3); a.rect(x+10,4,1,1,3)
        if direction==1: a.rect(x+4,2,9,5,3)
        if direction==2: a.rect(x+11,4,2,1,3); a.rect(x+4,2,5,5,3)
        if style=='cap': a.rect(x+3,1,11,2,1); a.rect(x+9,3,5,1,3)
        if style=='bob': a.rect(x+3,2,2,6,3); a.rect(x+12,2,2,6,3)
    a.save(ROOT/f'assets/sprites/attendee_{style}.png')

def board():
    a=Canvas(16,16,4); a.rect(7,10,2,6,3); a.rect(1,1,14,10,3); a.rect(3,3,10,6,0)
    a.rect(5,4,6,1,3); a.rect(5,7,4,1,1); a.save(ROOT/'assets/sprites/noticeboard.png')

def raccoon():
    a=Canvas(16,16,4)
    a.rect(2,2,3,4,3); a.rect(11,2,3,4,3)
    a.rect(3,4,10,7,1); a.rect(2,6,12,3,3)
    a.rect(4,6,2,1,0); a.rect(10,6,2,1,0); a.rect(7,9,2,1,3)
    a.rect(5,11,6,4,1); a.rect(3,12,2,3,3); a.rect(11,12,3,3,3)
    a.rect(12,11,3,1,0); a.rect(13,13,3,1,0)
    a.save(ROOT/'assets/sprites/disco_raccoon.png')

if __name__=='__main__':
    festival(); board(); raccoon()
    for s in ['cap','crop','bob']: sprite(s)
    print('Generated festival grounds, three animated attendees, and noticeboard.')
