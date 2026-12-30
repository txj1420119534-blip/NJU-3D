"""Locate the diagnostic views on three actual polylines through the atrium."""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),*(str(HERE.parent/k) for k in ('film','campus','web'))]
from stops import face,DARK,PAGE,WINE,MUTED
from geometry import wing,read_model
from check import apply
from figures_check import people
from circuits import atrium


# Before humans were included, on the first detour, and after the full sweep.
START=(1.31,-64.10)
END=(1.31,-97.86)
DIRECT=sh.LineString([START,END])
TRIAL=sh.LineString([START,(-1.652,-73.064),(1.142,-87.043),(2.264,-93.861),END])
FINAL=sh.LineString([START,*atrium(),END])
TO_LOCAL=np.array([wing(1,0),wing(0,1)]).T
TEAL='#096659'
OCHRE='#996120'
HEADINGS=[('Seat','斜线从座前经过，右前方是立柱','从柱西侧通过，给座前留出空间'),
          ('Before','正对站立的背包客','从立柱和花池之间向南'),
          ('Close','原路继续直走将穿过人物','仍能看到前方立柱和红色折屏')]


def sections(faces,z):
    # Keep short chords. A 26 cm threshold as on the general locator map
    # would hide the curved sides of the benches and cylindrical columns.
    next_vertex=np.roll(faces,-1,axis=1)
    sel=(faces[:,:,2]<z)!=(next_vertex[:,:,2]<z)
    sel&=(sel.sum(1)==2)[:,None]
    a,b=faces[sel],next_vertex[sel]
    k=(z-a[:,2])/(b[:,2]-a[:,2])
    return (a[:,:2]+k[:,None]*(b[:,:2]-a[:,:2])).reshape(-1,2,2)


def plan(site,poses):
    w,h=524,1254
    base=Image.new('RGB',(w,h),'#edf0ea')
    g=ImageDraw.Draw(base)
    label=face('Noto Sans CJK SC:style=Bold',19)
    small=face('Noto Sans CJK SC',17)
    def xy(x,y):return int(round(w/2+76*(x-.45))),int(round(50+76*(-82-y)))
    for x in range(-3,5):g.line([xy(x,-80),xy(x,-100)],fill='#dbe2d9',width=1)
    for y in range(-99,-80):g.line([xy(-5,y),xy(6,y)],fill='#dbe2d9',width=1)
    data,get=read_model(site)
    # Furniture/low parapets and upright faces at two different cut planes.
    for part in data['parts']:
        if not part['key'].startswith(('nanyong_','ridge_','atrium_')):continue
        v,f,_,instances=get(part)
        for t in instances:
            values=apply(v,t)
            values[:,:2]=values[:,:2]@TO_LOCAL
            p=values[f]
            useful=(p[:,:,0].min(1)<4)&(p[:,:,0].max(1)>-4)&(
                    p[:,:,1].min(1)<-81)&(p[:,:,1].max(1)>-98)
            for cut,ink in [(.32,'#acae95'),(.42,'#928e6a'),(1.21,'#596b66')]:
                for a,b in sections(p[useful],cut):
                    g.line([xy(*a),xy(*b)],fill=ink,width=3)
    for path,color in [(DIRECT,WINE),(TRIAL,OCHRE),(FINAL,TEAL)]:
        if path==FINAL:
            tile=Image.new('RGBA',base.size)
            ImageDraw.Draw(tile).polygon([xy(*p) for p in path.buffer(.385).exterior.coords],
                                         fill='#12857430')
            base.paste(tile,(0,0),tile)
        points=[xy(*p) for p in path.coords]
        for width,c in [(10,'#fffff6'),(6,color)]:
            g.line(points,fill=c,width=width,joint='curve')
    keys,shapes,heights=people(site)
    selected={}
    for key,shape,(lo,hi) in zip(keys,shapes,heights):
        if lo>1.70 or hi<.01:continue
        hull=sh.Polygon(sh.get_coordinates(shape)@TO_LOCAL)
        x,y=hull.centroid.coords[0]
        if not (-3<x<4 and -97<y<-82):continue
        g.polygon([xy(*pt) for pt in hull.exterior.coords],fill='#5b3047',outline='#fffef6',width=2)
        selected[tuple(key)]=hull
    seat=selected['sitting_2',2]
    walker=selected['person_7',2]
    gaps=[seat.distance(TRIAL),walker.distance(DIRECT),seat.distance(FINAL),walker.distance(FINAL)]
    assert gaps[0]<.385 and gaps[1]<.001 and min(gaps[2:])>.385,gaps
    print('distance to seat / standing person in m, earlier and revised',gaps)
    def badge(p,text,ink,anchor='mm'):
        x,y=p
        a,b,c,d=g.textbbox(p,text,font=label,anchor=anchor)
        g.rounded_rectangle((a-9,b-6,c+9,d+7),radius=5,fill='#fffdf4')
        g.text(p,text,font=label,anchor=anchor,fill=ink)
    for i in range(3):
        old,new=poses[2*i:2*i+2]
        a,b=old[:2]@TO_LOCAL,new[:2]@TO_LOCAL
        assert abs(a[1]-b[1])<1e-6
        assert (TRIAL if i==0 else DIRECT).distance(sh.Point(a))<.001
        assert FINAL.distance(sh.Point(b))<.001
        y=xy(*a)[1]
        g.line((27,y,w-12,y),fill='#6e7872',width=1)
        for n,ink in [(a,OCHRE if i==0 else WINE),(b,TEAL)]:
            x=xy(*n)[0]
            g.ellipse((x-10,y-10,x+10,y+10),fill=ink,outline='white',width=3)
        badge((17,y-1),str(i+1).zfill(2),DARK,'lm')
    badge((w-20,xy(0,-87)[1]),'坐姿',WINE,'rm')
    badge((w-20,xy(0,-93)[1]+15),'站姿',WINE,'rm')
    for x,txt,c in [(26,'修订',TEAL),(247,'斜线',OCHRE),(385,'直线',WINE)]:
        g.rounded_rectangle((x-10,13,x+103,55),radius=5,fill='#fffdf4')
        g.line((x,33,x+28,33),fill=c,width=5)
        g.text((x+40,32),txt,anchor='lm',fill=c,font=label)
    g.rectangle((14,h-102,w-14,h-12),'#fffdf4')
    g.line((31,h-55,31,h-45,107,h-45,107,h-55),DARK,3)
    g.text((69,h-66),'1 m',font=label,fill=DARK,anchor='mm')
    g.text((140,h-85),'南雍楼局部轴 Y 向上，视线向下',fill=DARK,font=small)
    g.text((140,h-53),'绿色带为修订线两侧各 0.385 m',fill=DARK,font=small)
    return base

def sheet(site,folder,out):
    poses=np.loadtxt(folder/'camera.txt')
    if poses.shape!=(8,8) or not np.all(poses[:,[2,5,6]]==[1.63,1.1,21.5]):
        raise ValueError('Expected the eight original comparison poses')
    page=Image.new('RGB',(2100,1520),PAGE)
    g=ImageDraw.Draw(page)
    title=face('Noto Serif CJK SC:style=Bold',40)
    head=face('Noto Sans CJK SC:style=Bold',23)
    body=face('Noto Sans CJK SC',20)
    g.text((44,20),'南雍楼  ·  从座椅走向中庭南端',font=title,fill=DARK)
    g.text((2056,38),'苏州校区    01     /     一层人眼对照',anchor='ra',font=head,fill=WINE)
    g.line((44,93,2056,93),WINE,width=2)
    for x,s,c in [(44,'路线与人物水平轮廓',DARK),(596,'原测试线  /  01 斜线，02、03 直线',WINE),
                  (1344,'修订线  /  三处均从西侧通过',TEAL)]:
        g.text((x,112),s,font=head,fill=c)
    page.paste(plan(site,poses),(44,162))
    for i,(key,was,now) in enumerate(HEADINGS):
        for suffix,x,caption in [('Old',596,was),('New',1344,now)]:
            y=162+i*429
            with Image.open(folder/(key+suffix+'.jpg')) as im:
                if abs(im.width/im.height-16/9)>.003:raise ValueError(im.size)
                page.paste(im.convert('RGB').resize((712,400),Image.Resampling.LANCZOS),(x,y))
            p=poses[2*i,:2]@TO_LOCAL
            label=f'{i+1:02d}   Y {p[1]:.2f} m   ·   {caption}'
            g.text((x,y+399),label,font=body,fill=DARK)
    g.line((44,1462,2056,1462),'#c5c9bf',width=2)
    g.text((44,1472),'同一整校、相同纵坐标与朝向，横向位置随路线变化。视高 1.63 m，镜头 21.5 mm。',font=body,fill=MUTED)
    g.text((2056,1472),'© OpenStreetMap contributors  ·  ODbL 1.0',anchor='ra',font=body,fill=MUTED)
    with out.open('xb') as fp:page.save(fp,format='JPEG',subsampling=0,quality=91)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('site','views','out'):p.add_argument(k,type=Path)
    a=p.parse_args()
    sheet(a.site,a.views,a.out)
