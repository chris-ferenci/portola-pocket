"""Author a small palette-safe welcome room and an original editable UGE song."""
import json, struct, uuid
from pathlib import Path
from draw_assets import Canvas

ROOT = Path(__file__).resolve().parents[1]
NS = uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
def uid(key): return str(uuid.uuid5(NS, key))

def welcome_room():
    c = Canvas(160,144,0)
    c.rect(0,0,160,32,3)
    c.text(38,7,'PORTOLA POCKET',0)
    c.text(47,19,'YOUR FESTIVAL',1)
    for y in range(40,136,16): c.rect(8,y,144,1,1)
    for x,label in [(24,'CAP'),(72,'CROP'),(120,'BOB')]:
        c.rect(x-8,48,32,40,3); c.rect(x-6,50,28,36,1)
        c.rect(x-4,52,24,24,0); c.text(x-1 if label!='CROP' else x-4,79,label,0)
    c.rect(0,96,160,16,0); c.text(14,100,'WALK UP. Z TO CHOOSE.',3)
    c.rect(8,128,144,8,3);c.text(29,129,'CHANGE LOOK LATER',0)
    c.rect(0,32,8,112,3); c.rect(152,32,8,112,3); c.rect(8,136,144,8,3)
    c.save(ROOT/'assets/backgrounds/welcome_room.png')

def original_song():
    # UGE v5: 45 instruments, 16 waveforms, 64-row channel patterns.
    # Original A-minor phrase; 128 rows at six ticks/row, approximately 12.8s.
    b=bytearray(); u32=lambda n:b.extend(struct.pack('<I',n))
    u8=lambda n:b.append(n)
    def string(s):
        raw=s.encode('ascii'); b.extend(bytes([len(raw)])+raw+bytes(255-len(raw)))
    u32(5);string('Harbor Afterglow');string('Portola Pocket');string('Original festival loop. Authored for this game. A minor, 150 BPM.')
    for i in range(45):
        kind=i//15;u32(kind);string(['Soft pulse','Round bass','Soft shaker'][kind] if i%15==0 else '')
        u32(0);u8(0);u8([6,5,4][kind]);u32(0);u8([2,0,2][kind])
        u32(0);u32(0);u32(0);u8(2 if i%15==0 else 1)
        u32(2);u32(0);u32(0);u32(0);u32(0);b.extend(bytes(6))
    wave=[0,2,4,6,8,10,12,14,15,14,12,10,8,6,4,2]*2
    for _ in range(16):b.extend(bytes(wave))
    u32(6);u32(8)
    melodies=[[45,48,52,48,43,47,50,47,41,45,48,45,43,47,50,52],
              [45,52,55,52,43,50,53,50,41,48,52,48,43,47,50,43]]
    for block in range(2):
        for ch in range(4):
            u32(block*4+ch)
            for row in range(64):
                note,ins,fx,param=90,0,0,0
                if ch==0 and row%4==0: note=melodies[block][row//4];ins=1
                if ch==1 and row%8==4: note=[36,35,33,35][row//16];ins=1
                if ch==2 and row%8==0: note=[21,19,17,19][row//16];ins=1
                if ch==3 and row%4==2: note=40 if row%8==2 else 44;ins=1
                b.extend(struct.pack('<iiiB',note,ins,fx,param))
    for ch in range(4):u32(3);u32(ch);u32(ch+4);u32(0)
    # Empty hUGETracker routine strings.
    for _ in range(16):u32(0)
    target=ROOT/'assets/music/harbor_afterglow.uge';target.parent.mkdir(exist_ok=True)
    target.write_bytes(b)
    metadata=dict(_resourceType='music',id=uid('music/harbor-afterglow'),name='Harbor Afterglow',symbol='song_harbor_afterglow',settings={},filename=target.name,type='uge')
    target.with_suffix('.uge.gbsres').write_text(json.dumps(metadata,indent=2)+'\n')
    print('Authored welcome room and original Harbor Afterglow UGE loop.')

if __name__=='__main__':welcome_room();original_song()
