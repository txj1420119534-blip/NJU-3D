"""A typographic end card with the campus plan from the measured assembly."""
import argparse,json
from pathlib import Path
from math import cos,sin
from PIL import Image,ImageDraw,ImageFont
import numpy as np

W,H=2048,864
D=2
FONTS=Path('/usr/share/fonts/opentype/noto')


def face(size,serif=False,bold=False):
    name='Noto'+('Serif' if serif else 'Sans')+'CJK-'+('Bold' if bold else 'Regular')+'.ttc'
    return ImageFont.truetype(str(FONTS/name),size*D,index=2)


def drawing(metric):
    base=(9,26,26)
    paper=Image.new('RGB',(D*W,D*H),base)
    g=ImageDraw.Draw(paper)
    def pt(p):
        x=p[0]+25.
        y=p[1]+88.
        u=cos(.146)*x+sin(.146)*y
        v=cos(.146)*y-sin(.146)*x
        # Match the main avenue to vertical, without changing any distance.
        return (round(D*(1542+2.31*u)),round(D*(439-2.31*v)))
    s=metric['surface']
    pts=[pt(q) for q in s['vertices']]
    for i,t in enumerate(s['faces']):
        tone={'walk':'#1b3331','asphalt':'#263e3b','pond':'#133a39','lawn':'#0f211f'}.get(s['materials'][s['index'][i]])
        if tone:g.polygon([pts[j] for j in t],fill=tone)
    for x,y,_,r in metric['trees']:
        a,b=pt((x,y))
        d=max(3.,D*r*6.8)
        g.ellipse((a-d,b-d,a+d,b+d),outline='#29443a',width=2)
    for _,kind,_,ring,*_ in metric['sports']:
        path=list(map(pt,ring))
        g.polygon(path,outline='#536453',width=2)
    for b in metric['buildings']:
        points=list(map(pt,b['ring']))
        key=b.get('asset')
        stroke,fill=('#b39466','#3c4535') if key else ('#486054','#172e2a')
        if key=='north':stroke,fill='#e1b078','#775032'
        g.polygon(points,fill=fill,outline=stroke,width=3 if key else 2)
    p=Image.new('RGB',paper.size,base)
    x=np.arange(paper.width,dtype='f')/D
    y=np.arange(paper.height,dtype='f')/D
    u=np.clip((x-868)/440,0,1)*np.clip((2120-x)/206,0,1)
    v=np.clip((934-y)/245,0,1)*np.clip((y+124)/245,0,1)
    alpha=(np.outer(v,u)*222).astype('uint8')
    p.paste(paper,mask=Image.fromarray(alpha))
    g=ImageDraw.Draw(p)
    def text(x,y,string,size,color,serif=False,bold=False,spacing=0):
        font=face(size,serif,bold)
        xx=x*D
        if not spacing:
            g.text((xx,y*D),string,font=font,fill=color,anchor='ls')
            return
        for ch in string:
            g.text((round(xx),y*D),ch,font=font,fill=color,anchor='ls')
            xx+=font.getlength(ch)+spacing*D
    def line(x,y,right,col):
        g.line((x*D,y*D,right*D,y*D),fill=col,width=2)
    text(170,169,'南 京 大 学',32,'#c8b48f',True)
    line(367,157,439,'#ab997e')
    text(462,169,'鼓 楼 校 区',32,'#c8b48f',True)
    text(158,372,'梧桐深处',137,'#faf0d9',True,False,30)
    text(171,451,'BENEATH THE PLANE TREES',25,'#e4c08c',False,False,6)
    line(170,520,809,'#49554a')
    text(170,592,'三维重建第六稿',32,'#f4ebdb',True,False,3)
    text(171,665,'建筑细部与室内陈设含推定，放映场景与声音为艺术创作。',23,'#b3bfaf')
    text(171,778,'© OpenStreetMap contributors    ·    openstreetmap.org/copyright    ·    ODbL 1.0',19,'#b0bfae')
    return p.resize((W,H),Image.Resampling.LANCZOS)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('metric',type=Path)
    parser.add_argument('image',type=Path)
    opt=parser.parse_args()
    data=json.loads(opt.metric.read_text())
    with opt.image.open('xb') as f:drawing(data).save(f,format='PNG')
