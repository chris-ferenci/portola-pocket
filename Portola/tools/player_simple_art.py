"""Small 16x16 player, keeping independent skin and outfit customization."""
import json,hashlib,uuid
from pathlib import Path
from PIL import Image,ImageDraw
from draw_assets import Canvas
from player_art import NS,STYLES,SKINS,OUTFITS
ROOT=Path(__file__).resolve().parents[1]
def uid(s):return str(uuid.uuid5(NS,'player-simple-v3/'+s))
def sprite_id(style):return uid('registered/'+style)
def pose(style,direction,step):
    im=Image.new('RGB',(16,16),'#65ff00');d=ImageDraw.Draw(im)
    dark='#071821';mid='#86c06c';light='#e0f8cf'
    def r(box,c):d.rectangle(box,fill=c)
    r((5,1,11,3),dark);r((4,3,12,6),mid);r((5,3,11,6),light)
    if direction=='front':r((6,4,6,4),dark);r((10,4,10,4),dark);r((7,6,9,6),mid)
    elif direction=='back':r((4,2,12,6),dark);r((6,2,9,2),mid)
    else:r((4,2,8,6),dark);r((11,4,12,4),dark)
    if style=='cap':r((3,1,13,2),mid);r((4,1,10,1),light);r((9,3,13,3),dark)
    elif style=='bob':r((3,2,4,7),dark);r((12,2,13,7),dark);r((5,1,11,2),dark);r((6,1,9,1),mid)
    else:r((5,1,6,2),dark);r((8,0,10,2),dark)
    r((5,8,11,12),mid);r((6,8,8,11),light);r((5,12,11,12),dark)
    r((3,9,4,11),light);r((12,9,13,11),mid);r((3,10,4,10),dark)
    if direction=='front':r((10,9,12,11),dark);r((10,9,11,9),light)
    elif direction=='back':r((6,9,10,11),dark);r((7,9,9,9),light)
    else:r((6,9,8,12),dark)
    r((5,13,7,14 if step==1 else 15),dark);r((10,13,12,14 if step==2 else 15),dark)
    r((5,14 if step==1 else 15,7,14 if step==1 else 15),light);r((10,14 if step==2 else 15,12,14 if step==2 else 15),light)
    return im
def main():
    folder=ROOT/'artwork/player-simple-v3';folder.mkdir(parents=True,exist_ok=True)
    out={'styles':[]}
    for style in STYLES:
        sheet=Image.new('RGB',(144,32),'#65ff00')
        for di,direction in enumerate(['front','back','right']):
            for step in range(3):
                im=pose(style,direction,step);x=(di*3+step)*16
                sheet.paste(im.crop((0,0,16,8)),(x,0));sheet.paste(im.crop((0,8,16,16)),(x,24))
        png=folder/(style+'.png');sheet.save(png)
        anims=[]
        for a,indices in enumerate([[6],[],[3],[0],[7,6,8,6],[],[4,3,5,3],[1,0,2,0]]):
            frames=[]
            for f,source in enumerate(indices or [None]):
                tiles=[]
                if source is not None:
                    for layer in range(2):
                        for x in range(2):tiles.append(dict(id=uid(f'{style}/{a}/{f}/{layer}/{x}'),x=x*8,y=0,sliceX=source*16+x*8,sliceY=layer*16,flipX=False,flipY=False,palette=0,paletteIndex=layer+1,objPalette='OBP0',priority=False))
                frames.append(dict(id=uid(f'{style}/{a}/{f}'),tiles=tiles))
            anims.append(dict(id=uid(f'{style}/{a}'),frames=frames))
        patterns={sheet.crop((x,y,x+8,y+16)).tobytes() for y in [0,16] for x in range(0,144,8)}
        meta=dict(_resourceType='sprite',id=uid(style),name='Pocket '+style,symbol='sprite_pocket_'+style,filename=png.name,width=144,height=32,checksum=hashlib.sha1(png.read_bytes()).hexdigest(),numTiles=len(patterns),canvasOriginX=0,canvasOriginY=0,canvasWidth=16,canvasHeight=16,boundsX=0,boundsY=0,boundsWidth=16,boundsHeight=8,animSpeed=12,states=[dict(id=uid(style+'/state'),name='',animationType='multi_movement',flipLeft=True,animations=anims)])
        mp=png.with_suffix('.json');mp.write_text(json.dumps(meta,indent=2)+'\n')
        out['styles'].append(dict(id=sprite_id(style),name='Pocket '+style,sourcePath=str(png.relative_to(ROOT)),assetPath='assets/sprites/pocket_'+style+'_v3.png',sprite=dict(profile='native_metadata',metadataPath=str(mp.relative_to(ROOT)),sourceSha256=hashlib.sha256(png.read_bytes()).hexdigest(),metadataSha256=hashlib.sha256(mp.read_bytes()).hexdigest())))
        c=Canvas(160,144,3);c.rect(4,4,152,136,2);c.rect(6,6,148,132,3)
        c.text(17,11,'MAKE YOUR FESTIVAL',0);c.text(17,24,'UP/DOWN: EDIT A: GO',1);c.rect(48,30,64,68,0)
        front=pose(style,'front',0);mapping={'65ff00':0,'e0f8cf':1,'86c06c':2,'071821':3}
        for y in range(16):
            for x in range(16):c.rect(56+x*3,40+y*3,3,3,mapping[''.join(f'{v:02x}' for v in front.getpixel((x,y)))])
        for y,label in [(103,'STYLE'),(113,'TONE'),(123,'OUTFIT')]:c.text(20,y,label,0)
        c.text(17,135,'LEFT/RIGHT: CHANGE',0);c.save(ROOT/f'assets/backgrounds/builder_{style}_v3.png')
    (ROOT/'tools/player-simple-assets.json').write_text(json.dumps(out,indent=2)+'\n')
    preview=Image.new('RGB',(120,64),'#10264a')
    for i,style in enumerate(STYLES):
        im=pose(style,'front',0)
        for y in range(16):
            for x in range(16):
                h=''.join(f'{v:02x}' for v in im.getpixel((x,y)));colors=SKINS[0][1] if y<8 else OUTFITS[i][1]
                im.putpixel((x,y),tuple(bytes.fromhex(colors[mapping[h]])))
        preview.paste(im.resize((32,32),Image.Resampling.NEAREST),(8+i*36,16))
    preview.save(folder/'preview.png');print('Prepared small 16x16 players and matching builder portraits.')
if __name__=='__main__':main()
