"""Offline screening map generated from the metric ground and the keyed camera."""
import argparse
from pathlib import Path
import math,json,base64
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
def load(p):
    return json.loads(p.read_text())

def map_image(folder):
    # One SVG viewBox unit = one metre. The raster below covers the route only.
    raw=load(folder/'metric.json')
    surf=raw['surface']
    im=Image.new('RGB',(1440,2520),'#f2efe6')
    d=ImageDraw.Draw(im)
    def xy(x,y,*_):
        return (x+120)*6,(42-y)*6
    colors=['#c8d6c0','#d5dfbc','#e9e1d4','#f1ebdc','#fffaf0','#fffaf0','#a2c6c3']
    points=[xy(*pt)for pt in surf['vertices']]
    for face,j in zip(surf['faces'],surf['index']):
        d.polygon([points[i] for i in face],colors[j])
    leaves=raw['trees']
    for change in load(folder/'grove.json')['moved']:
        leaves[change['index']][:2]=change['new']
    for x,y,i,k in leaves:
        d.circle(xy(x,y),12*k,'#abbfa5')
    for item in raw['buildings']:
        key=item['asset']
        d.polygon([xy(*p) for p in item['ring']],'#497366' if key else '#c7c5b7')
    def text(x,y,t,size=34,fill='#163a32'):
        f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size,index=2)
        d.text(xy(x,y),t,font=f,fill=fill,anchor='mm',stroke_width=6,stroke_fill='#f7f3e9')
    for x,y,t in [(0,19,'北大楼'),(-42,-51,'西大楼'),(60,-37,'东大楼'),
                  (-36,-105,'大礼堂'),(87,-151,'东南楼'),(42,-260,'校史博物馆'),
                  (13,-344,'汉口路门'),(30,-366,'汉口路'),(-90,-175,'林带')]:
        text(x,y,t)
    d.line([xy(55,-308),xy(105,-308)],'#244c41',width=7)
    for x in [55,80,105]:d.line([xy(x,-305),xy(x,-311)],'#244c41',width=6)
    text(80,-317,'50 m')
    text(-99,22,'N')
    d.polygon([xy(-99,15),xy(-103,-1),xy(-99,4),xy(-95,-1)],'#173b30')
    return im.resize((840,1470),Image.Resampling.LANCZOS)

def main(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    image=map_image(folder)
    with (out/'route.png').open('xb') as f:image.save(f,format='PNG')
    shot=load(folder/'shot.json')
    pts=[]
    start=shot['poses'][0][:3];length=0
    for x,y,z,yaw,pitch,lens in shot['poses']:
        length+=math.dist(start,(x,y,z))
        start=x,y,z
        pts.append([round(j,3)for j in (x+120,42-y,z,-yaw,length,lens)])
    html=(HERE/'journey.html').read_text().replace('__POINTS__',json.dumps(pts,separators=(',',':')))
    html=html.replace('__BASE__',base64.b64encode((out/'route.png').read_bytes()).decode())
    with (out/'Gulou.html').open('x') as f:f.write(html)
    p=ImageDraw.Draw(image)
    path=[(q[0]*3.5,q[1]*3.5) for q in pts]
    for w,c in [(14,'#fffbeb'),(7,'#aa4325')]:p.line(path,c,width=w,joint='curve')
    for i in [0,78,216,384,484,613,682,911]:
        p.circle(path[i],10,'#a33217','#fffce0',3)
    with (out/'course.png').open('xb') as f:image.save(f,format='PNG')
    print('Camera travel',pts[-1][4],'m. Camera peak z',max(p[2] for p in pts))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('out',type=Path)
    main(**vars(ap.parse_args()))
