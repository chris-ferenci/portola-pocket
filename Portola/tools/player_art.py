"""Editable 24x32 festival avatars, authored from the existing attendee looks.

Nine hand-placed poses per look. Source colors stay native; head and clothing
use independent object palettes. Native collision remains the old 16x8 feet.
"""
import copy,hashlib,json,uuid
from pathlib import Path
from PIL import Image,ImageDraw
from draw_assets import Canvas,COLORS
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('2d25c120-7a24-40bd-b144-bc499f7ce068')
def uid(s):return str(uuid.uuid5(NS,'player-v2/'+s))
STYLES=['cap','crop','bob']
SKINS=[('Light',['D8F8FF','FFD7B0','C58B68','17243F']),('Warm',['D8F8FF','D49A70','965C45','17243F']),('Deep',['D8F8FF','A96C50','6F4039','17243F'])]
OUTFITS=[('Portola',['D8F8FF','5EDFFF','217CE5','17243F']),('Coral',['D8F8FF','FFBB8A','E66662','17243F']),('Mint',['D8F8FF','A7F0C6','389C9B','17243F']),('Night',['D8F8FF','A4B9EA','5265A7','17243F'])]
def pose(style,direction,step):
    im=Image.new('RGB',(24,32),'#65ff00');d=ImageDraw.Draw(im)
    dark='#071821';mid='#86c06c';light='#e0f8cf'
    def r(box,c):d.rectangle(box,fill=c)
    # Feet and trouser hems have alternating footfalls, not scaled old pixels.
    bob=1 if step else 0;left=1 if step==1 else 0;right=1 if step==2 else 0
    r((7,24,10,29-left),dark);r((13,24,16,29-right),dark)
    r((7,25,8,27-left),mid);r((13,25,14,27-right),mid)
    r((6,29-left,10,30-left),dark);r((13,29-right,18,30-right),dark)
    r((7,29-left,10,29-left),light);r((14,29-right,17,29-right),light)
    # Jacket, sleeve seams, waist shadow, lanyard and a cross-body festival bag.
    r((6,15+bob,17,24),dark);r((7,16+bob,16,22),mid)
    r((8,16+bob,11,21),light);r((15,17+bob,16,23),dark)
    r((4,17+bob,6,23-left),dark);r((17,17+bob,19,23-right),dark)
    r((4,18+bob,5,21-left),light);r((18,18+bob,19,21-right),mid)
    r((4,22-left,6,23-left),light);r((17,22-right,19,23-right),light)
    r((4,21-left,6,21-left),mid) # wristband
    r((8,23,15,24),dark);r((10,24,13,24),light)
    if direction=='front':
        d.line((9,16+bob,15,22),fill=dark,width=1);r((12,20,16,23),dark);r((13,20,15,21),light)
        r((11,16+bob,12,18+bob),dark);r((11,18+bob,12,19+bob),light)
    elif direction=='back':
        r((8,17+bob,15,22),dark);r((9,18+bob,14,21),mid);r((9,18+bob,13,18+bob),light)
    else:
        r((8,17+bob,12,23),dark);r((9,18+bob,11,21),mid);r((14,17+bob,15,21),light)
    # Large face: separate eyes, temples, cheek shadow and a lit nose bridge.
    r((7,3+bob,16,12+bob),dark);r((6,6+bob,17,10+bob),mid)
    r((8,5+bob,15,12+bob),light);r((9,13+bob,14,14+bob),mid)
    r((10,14+bob,13,15+bob),light);r((15,7+bob,16,11+bob),mid)
    if direction=='front':
        r((9,8+bob,9,9+bob),dark);r((14,8+bob,14,9+bob),dark)
        r((11,10+bob,12,10+bob),mid);r((11,12+bob,13,12+bob),dark)
        r((8,6+bob,10,6+bob),mid);r((13,6+bob,15,6+bob),mid)
    elif direction=='back':r((7,4+bob,16,12+bob),dark);r((8,5+bob,15,7+bob),mid)
    else:
        r((7,5+bob,11,12+bob),dark);r((16,8+bob,18,10+bob),light)
        r((15,8+bob,15,9+bob),dark);r((14,12+bob,16,12+bob),mid)
    # Distinct silhouettes keep the old cap / crop / bob identities.
    if style=='cap':
        r((7,2+bob,16,5+bob),dark);r((8,2+bob,14,3+bob),mid)
        r((7,5+bob,18 if direction=='right' else 17,6+bob),dark)
        if direction!='back':r((10,3+bob,12,3+bob),light)
    elif style=='crop':
        r((7,3+bob,16,5+bob),dark);r((8,2+bob,10,3+bob),dark);r((12,1+bob,14,3+bob),dark)
        r((8,3+bob,9,3+bob),mid);r((12,2+bob,13,2+bob),mid)
    else:
        r((6,3+bob,7,13+bob),dark);r((16,3+bob,17,13+bob),dark)
        r((7,2+bob,16,5+bob),dark);r((8,3+bob,13,3+bob),mid)
        if direction=='back':r((7,6+bob,16,13+bob),dark);r((8,7+bob,9,11+bob),mid)
    return im
def metadata(style,png):
    template=json.loads((ROOT/'assets/sprites/attendee_cap.png.gbsres').read_text())
    st=template['states'][0];anims=[]
    # GB Studio editor slots: right, left, up, down, then movement versions.
    frames=[[6],[],[3],[0],[7,6,8,6],[],[4,3,5,3],[1,0,2,0]]
    for a,indices in enumerate(frames):
        af=[]
        for f,source in enumerate(indices or [None]):
            tiles=[]
            if source is not None:
                for y in range(2):
                    for x in range(3):
                        tiles.append(dict(id=uid(f'{style}/{a}/{f}/{x}/{y}'),x=x*8-4,y=(1-y)*16,sliceX=source*24+x*8,sliceY=y*16,flipX=False,flipY=False,palette=0,paletteIndex=1 if y==0 else 2,objPalette='OBP0',priority=False))
            af.append(dict(id=uid(f'{style}/{a}/{f}'),tiles=tiles))
        anims.append(dict(id=uid(f'{style}/{a}'),frames=af))
    patterns=set()
    im=Image.open(png)
    for y in range(0,32,16):
        for x in range(0,216,8):patterns.add(im.crop((x,y,x+8,y+16)).tobytes())
    return dict(_resourceType='sprite',id=uid(style),name='Festival '+style,symbol='sprite_festival_'+style,filename=png.name,width=216,height=32,checksum=hashlib.sha1(png.read_bytes()).hexdigest(),numTiles=len(patterns),canvasOriginX=0,canvasOriginY=0,canvasWidth=24,canvasHeight=32,boundsX=0,boundsY=0,boundsWidth=16,boundsHeight=8,animSpeed=10,states=[dict(id=uid(style+'/state'),name='',animationType='multi_movement',flipLeft=True,animations=anims)])
def main():
    folder=ROOT/'artwork/player-v2';folder.mkdir(parents=True,exist_ok=True)
    # A snapshot makes gameplay-script transformations independently reviewable.
    snapshot=ROOT/'references/player-v2-before.json'
    if not snapshot.exists():snapshot.write_text(json.dumps({str(p.relative_to(ROOT)):json.loads(p.read_text()) for p in (ROOT/'project').rglob('*.gbsres')},indent=2)+'\n')
    out=dict(styles=[],palettes=[])
    for style in STYLES:
        sheet=Image.new('RGB',(216,32),'#65ff00')
        for di,direction in enumerate(['front','back','right']):
            for step in range(3):sheet.paste(pose(style,direction,step),((di*3+step)*24,0))
        png=folder/(style+'.png');sheet.save(png);meta=metadata(style,png);mp=png.with_suffix('.json');mp.write_text(json.dumps(meta,indent=2)+'\n')
        out['styles'].append(dict(id=uid('registered/'+style),name='Festival '+style,sourcePath=str(png.relative_to(ROOT)),assetPath='assets/sprites/festival_'+style+'_v2.png',sprite=dict(profile='native_metadata',metadataPath=str(mp.relative_to(ROOT)),sourceSha256=hashlib.sha256(png.read_bytes()).hexdigest(),metadataSha256=hashlib.sha256(mp.read_bytes()).hexdigest())))
        c=Canvas(160,144,3)
        c.rect(4,4,152,136,2);c.rect(6,6,148,132,3)
        c.text(17,11,'MAKE YOUR FESTIVAL',0);c.text(17,24,'UP/DOWN: EDIT A: GO',1)
        c.rect(48,30,64,68,0)
        front=pose(style,'front',0)
        # Portrait is redrawn at exactly 2x, with palette slots split on y=64.
        cmap={'65ff00':0,'e0f8cf':1,'86c06c':2,'071821':3}
        for y in range(32):
            for x in range(24):
                color=''.join(f'{v:02x}' for v in front.getpixel((x,y)));c.rect(56+x*2,32+y*2,2,2,cmap[color])
        c.text(20,103,'STYLE',0);c.text(20,113,'TONE',0);c.text(20,123,'OUTFIT',0)
        c.text(17,135,'LEFT/RIGHT: CHANGE',0)
        # Values and active-row cursor are non-blocking native text draws.
        c.save(ROOT/f'assets/backgrounds/builder_{style}_v2.png')
    for family,values in [('skin',SKINS),('outfit',OUTFITS)]:
        for i,(name,colors) in enumerate(values):
            out['palettes'].append(dict(id=uid(f'palette/{family}/{i}'),name='Player portrait / '+name,colors=colors))
            # GB Studio's object palette event maps colors 0,1,3 to the three
            # visible source shades; backgrounds use all four directly.
            out['palettes'].append(dict(id=uid(f'palette/{family}-sprite/{i}'),name='Player sprite / '+name,colors=[colors[1],colors[2],colors[2],colors[3]]))
    out['palettes'].append(dict(id=uid('palette/ui'),name='Pocket ice UI',colors=['D8F8FF','6ED7EF','287FC0','10264A']))
    (ROOT/'tools/player-assets.json').write_text(json.dumps(out,indent=2)+'\n')
    # Authored art comparison, not a running-game capture.
    review=Image.new('RGB',(160,80),'#10264a')
    for i,style in enumerate(STYLES):
        im=pose(style,'front',0);p=im.load()
        for y in range(32):
            for x in range(24):
                color=p[x,y];h=''.join(f'{v:02x}' for v in color)
                vals=SKINS[0][1] if y<16 else OUTFITS[i][1]
                p[x,y]=tuple(bytes.fromhex(vals[cmap[h]]))
        review.paste(im.resize((48,64),Image.Resampling.NEAREST),(5+i*52,8))
    review.save(folder/'preview.png')
    print('Authored three 24x32 looks, 9 poses each, and palette-driven builder portraits.')
if __name__=='__main__':main()
