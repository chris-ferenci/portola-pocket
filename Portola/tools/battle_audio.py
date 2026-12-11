"""A separate, quiet native hUGETracker battle loop at 150 BPM."""
import json,struct,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
MUSIC=str(uuid.uuid5(NS,'dance-battle/music/despacio-duel'))
def author():
    b=bytearray()
    def u32(n):b.extend(struct.pack('<I',n))
    def u8(n):b.append(n)
    def string(s):
        raw=s.encode('ascii');b.extend(bytes([len(raw)])+raw+bytes(255-len(raw)))
    u32(5);string('Despacio Duel');string('Portola Pocket');string('Original battle loop: sparse pluck, rolling minor bass, kick and closed hat.')
    for i in range(45):
        kind=i//15;u32(kind);string({0:'Low kick',1:'Soft battle pluck',15:'Minor bass',30:'Closed hat'}.get(i,''))
        u32(224 if kind==1 else 10 if i==1 else 8 if kind==0 else 4);u8(1);u8(3 if i==1 else 5 if kind==0 else 3);u32(2 if i==1 else 1);u8(1)
        u32(1 if i==0 else 0);u32(1 if i==0 else 0);u32(5 if i==0 else 0);u8(2)
        u32(2 if kind==1 else 0);u32(0);u32(0);u32(0);u32(0);b.extend(bytes(6))
    wave=[8,9,10,11,12,13,14,14,15,14,14,13,12,11,10,9,8,7,6,5,4,3,2,2,1,2,2,3,4,5,6,7]
    for _ in range(16):b.extend(bytes(wave))
    u32(6);u32(4)
    bass=[21,24,28,24,17,24,29,24,19,23,26,23,16,23,28,23]
    rows=[bar*16+step for bar in range(4) for step in [0,6,8,14]]
    lead={0:45,12:48,24:52,28:50,32:43,44:47,56:50,60:47}
    for ch in range(4):
        u32(ch)
        for row in range(64):
            note,ins=90,0
            if ch==0 and row%4==0:note,ins=18,1
            if ch==1 and row in lead:note,ins=lead[row],2
            if ch==2 and row in rows:note,ins=bass[rows.index(row)],1
            if ch==3 and row%4==2:note,ins=48,1
            b.extend(struct.pack('<iiiB',note,ins,0,0))
    for ch in range(4):u32(2);u32(ch);u32(0)
    for _ in range(16):u32(0)
    p=ROOT/'assets/music/despacio_duel.uge';p.write_bytes(b)
    p.with_suffix('.uge.gbsres').write_text(json.dumps(dict(_resourceType='music',id=MUSIC,name='Despacio Duel',symbol='song_despacio_duel',settings={},filename=p.name,type='uge'),indent=2)+'\n')
    print('Authored Despacio Duel: a distinct 150 BPM battle loop.')
if __name__=='__main__':author()
