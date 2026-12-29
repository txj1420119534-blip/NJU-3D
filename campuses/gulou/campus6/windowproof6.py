"""A camera-matched, before/after plate for the two window interiors."""
from pathlib import Path
import argparse,json,sys
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest

CJK=Path('/usr/share/fonts/opentype/noto')
INK='#1a2829'
LETTER='#f3ebda'
OCHRE='#e3b373'


def board(o):
    def pull(roll,i,k):
        original=o.before/k
        stock=json.loads((original/'review.json').read_text())
        old=original/'middle.jpg'
        new=roll/f'F{i:04}.png'
        rec=json.loads(new.with_suffix('.json').read_text())
        spec=json.loads((roll/'exposure.json').read_text())
        if (digest(roll/'exposure.json')!=rec['exposure'] or rec['sha256']!=digest(new)
                or spec['shot']!=k[3:] or spec['engine']!='Cycles CPU'
                or digest(old)!=stock['still'] or stock['plate_frame']!=i or rec['frame']!=i):
            raise ValueError(('Frame',i))
        return old,new,spec
    sets=[pull(o.jia,2745,'28-bottle'),pull(o.wu,2829,'29-office')]
    if (sets[0][2]['track']!=sets[1][2]['track'] or sets[0][2]['geometry']!=sets[1][2]['geometry']):
        raise ValueError('Scene mismatch')
    page=Image.new('RGB',(1784,1112),INK)
    pen=ImageDraw.Draw(page)
    def note(x,y,msg,size=21,color=LETTER,title=False,anchor='lt'):
        font=ImageFont.truetype(str(CJK/('NotoSerifCJK-Bold.ttc' if title else 'NotoSansCJK-Regular.ttc')),size,index=2)
        b=pen.textbbox((x,y),msg,font=font,anchor=anchor)
        if b[0]<28 or b[2]>page.width-26 or b[3]>page.height-24:raise ValueError(msg)
        pen.text((x,y),msg,font=font,fill=color,anchor=anchor)
    note(48,40,'两扇窗',44,title=True)
    note(231,57,'南京大学鼓楼校区     /     两段室内镜头的同机位试拍',22)
    note(1734,55,'GULOU     06        ·        WINDOW STUDIES',20,OCHRE,anchor='rt')
    for j,(label,source) in enumerate(zip(['甲乙楼    ·    从床前看向书桌','戊己庚楼    ·    白色办公空间'],sets)):
        old,new,info=source
        top=123+439*j
        note(48,top,label,25,OCHRE)
        note(880,top+6,'F%04d    /    原镜头'%[2745,2829][j],18,anchor='rt')
        note(904,top+4,'布景复拍    /    Cycles     %s × %s     %d 次采样'%(*info['size'],info['samples']),20)
        for i,f in enumerate((old,new)):
            with Image.open(f) as im:
                if im.width*27!=im.height*64 or im.width<832:raise ValueError(f)
                img=im.convert('RGB')
                if img.width>832:img=img.resize((832,351),Image.Resampling.LANCZOS)
                page.paste(img,(48+i*856,top+44))
    pen.line((48,993,1736,993),fill='#62736e',width=1)
    note(48,1023,'两次拍摄沿用相同的摄影机位置、方向、焦距与对焦距离。窗洞和近处树木取自校区模型。',20)
    note(48,1059,'室内参照南大档案馆《筑言》宿舍楼群图文。书桌、灯光与个人物品均为情景推定。',19,'#cbd2c8')
    note(1736,1059,'© OpenStreetMap contributors   /   ODbL 1.0',18,'#cbd2c8',anchor='rt')
    o.out.parent.mkdir(exist_ok=True,parents=True)
    with o.out.open('xb') as f:page.save(f,'JPEG',quality=96,subsampling=0)
    print(o.out,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('before','jia','wu','out'):p.add_argument(k,type=Path)
    board(p.parse_args())
