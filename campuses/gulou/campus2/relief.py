"""Contour plate derived from the actual mesh, not from a second interpolator."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from review import font, INK, RED, GREY, PAPER, RULE
from terrain import LABELS


def ramp(z):
    stops=[-17,-13,-9,-5,-2,0]
    colors=np.array([[63,111,128],[107,157,155],[168,192,155],[218,206,151],[222,171,97],[189,103,60]])
    return np.stack([np.interp(z,stops,c) for c in colors.T],axis=-1).astype('uint8')


def plate(raw):
    w,h=1060,1130
    def screen(p):
        return (np.array(p)[...,:2]-[-680,243])*[1.09,-1.09]
    mesh=raw['surface']
    pts=np.array(mesh['vertices'])
    faces=np.array(mesh['faces'])
    xy=screen(pts)
    ids=np.full((h,w),-1,np.int32)
    for i,tri in enumerate(np.rint(xy[faces]*16).astype('int32')):
        cv2.fillConvexPoly(ids,tri,i,shift=4)
    y,x=np.nonzero(ids>=0)
    # Barycentric Z. Clamp extrapolation along subpixel triangle edges.
    tri=faces[ids[y,x]]
    a,b,c=xy[tri].transpose(1,2,0)
    d=np.array([x,y])-a
    def wedge(u,v):
        return u[0]*v[1]-u[1]*v[0]
    det=wedge(b-a,c-a)
    weights=np.array([wedge(d,c-a),wedge(b-a,d)])/det
    weights=np.clip(np.vstack([1-weights.sum(0),weights]),0,1)
    z=(pts[tri.T,2]*weights).sum(0)/weights.sum(0)
    levels=np.zeros_like(ids,dtype='f')
    levels[y,x]=z
    rgb=ramp(levels)
    for i in range(2,17,2):
        contours,_=cv2.findContours(((levels>=-i)&(ids>=0)).astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(rgb,contours,-1,(93,106,76),1,cv2.LINE_AA)
    im=Image.new('RGB',(1770,1450),PAPER)
    im.paste(Image.fromarray(rgb),(48,169),Image.fromarray((ids>=0).astype('uint8')*255))
    draw=ImageDraw.Draw(im)
    def text(x,y,caption,n=22,color=INK,anchor='lm',serif=False):
        draw.text((x,y),caption,font=font(n,serif),anchor=anchor,fill=color)
    def poly(points):
        return [tuple(p) for p in screen(points)+[48,169]]
    draw.line(poly(raw['border']),fill=INK,width=2)
    for b in raw['buildings']:
        draw.polygon(poly(b['ring']),fill='#eeeada',outline='#656859')
    text(71,67,'鼓楼校区   /   相对地形研究',48,INK,serif=True)
    text(71,132,'以北大楼南门外为零点　·　等高距 2 m　·　建筑显示 OSM 轮廓　·　高程均为推算值',23,GREY)
    text(1691,73,'NJU–3D     /     CAMPUS    02',24,RED,'rm')
    draw.line((1128,196,1128,1311),fill=RULE,width=2)
    text(1185,224,'门前地坪',33,INK,serif=True)
    text(1687,229,'相对高差  /  m',20,GREY,'rm')
    points={b['asset']:b for b in raw['buildings'] if b['asset']}
    for i,(key,label) in enumerate(LABELS.items(),1):
        b=points[key]
        x,y=screen(b['pose'])+[48,169]
        h=243+i*58
        for u,v in [(x,y),(1201,h)]:
            draw.ellipse((u-16,v-16,u+16,v+16),fill=INK,outline=PAPER,width=2)
            text(u,v-1,str(i),16,'white','mm')
        text(1244,h,label,24)
        text(1687,h,f"{b['grade']:.1f}",25,RED,'rm')
    for i in range(508):
        draw.line((1182+i,956,1182+i,979),fill=tuple(ramp(-17+i/507*17)))
    for i in [-17,-12,-8,-4,0]:
        text(1182+(i+17)/17*507,1007,str(i),21,GREY,'mm')
    check=raw['report']['terrain']['crosscheck']
    text(1185,1093,'两组高程数据的一致性',31,INK,serif=True)
    for i,s in enumerate((f"校界内 {check['interior_knots']} 点的相对高差之差",f"绝对值中位数 {check['median_abs_m']} m，P90 为 {check['p90_abs_m']} m。",
                          '建筑与树冠会影响采样。地表经门坪、','操场及地下室约束，仍需水准测量。')):
        text(1185,1152+42*i,s,22,GREY)
    x,y=115,1000
    draw.polygon([(x,y-43),(x-14,y+12),(x,y),(x+14,y+12)],fill=INK)
    text(x,y-69,'N',23,INK,'mm')
    draw.line((114,1106,332,1106),fill=INK,width=4)
    for i in (0,1,2):
        draw.line((114+109*i,1095,114+109*i,1109),fill=INK,width=3)
        text(114+109*i,1134,['0','100','200 m'][i],18,INK,'mm')
    text(106,1230,'地表趋势    Skadi  /  SRTM    ·    独立对读    Copernicus GLO-30',21,GREY)
    text(106,1275,'平面坐标    WGS 84  /  UTM 50N    ·    网格北向上',21,GREY)
    draw.line((70,1353,1691,1353),fill=RULE,width=2)
    text(70,1397,'SRTM data courtesy of the U.S. Geological Survey     /     © OpenStreetMap contributors    ·    openstreetmap.org/copyright    ·    ODbL 1.0',19,GREY)
    return im


if __name__=='__main__':
    with Path(sys.argv[2]).open('xb') as out:
        plate(json.loads(Path(sys.argv[1]).read_text())).save(out,format='PNG')
