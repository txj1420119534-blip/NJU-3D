"""Draw a public schematic directly from the generated terrain; no source images."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from review import font, PAPER, INK, RED, GREY, RULE

TEAL = '#087f77'
FADE = '#889597'
GOLD = '#ae6824'
STATIONS = [
    ('gate','汉口路门'), ('approach','门内'), ('museum','馆西'),
    ('avenue','林荫道'), ('junction','路口'), ('southern_road','南路'),
    ('south_lawn','南草坪'), ('crossing','横路'), ('quad_s','庭院南'),
    ('quad','庭院中'), ('quad_n','坎下'), ('north','北大楼'),
]


def profile(raw,report):
    size = (1980,1240)
    im = Image.new('RGB',size,PAPER)
    d = ImageDraw.Draw(im)
    def text(x,y,s,px=24,c=INK,a='lm',serif=False):
        d.text((x,y),s,font=font(px,serif),fill=c,anchor=a)
    def rule(x1,x2,y):
        d.line((x1,y,x2,y),fill=RULE,width=2)

    text(56,68,'鼓楼   /   汉口路至北大楼的地面高差',48,serif=True)
    text(1920,63,'NJU–3D     /     CAMPUS   04',24,RED,'rm')
    text(58,133,'按校方地形图估读相对标高。北大楼室外地坪取零，各点在两版地表三角网上原位插值。',25,GREY)
    rule(58,1922,175)
    text(60,220,'01    /    校园定位',28,RED,serif=True)
    text(636,220,'02    /    标高对照',28,RED,serif=True)
    text(1916,220,'单位  m     ·     横轴按测点等距排布',22,GREY,'rm')
    ctrl = report['control']

    # Clip at the frame by drawing to an intermediate image.
    terrain = Image.new('RGB',(510,842),'#e0e8d8')
    ink = ImageDraw.Draw(terrain)
    def project(xy):
        a = np.array(xy)[...,:2]
        return a * [2.12,-2.12] + [263,54]
    def path(coords):
        return list(map(tuple,project(coords)))
    s = raw['surface']
    v = project(s['vertices'])
    for face,material in zip(s['faces'],s['index']):
        shade = {'walk':'#fcfaf3','asphalt':'#cfcec3','rim':'#bec6b4'}.get(s['materials'][material])
        if not shade:
            continue
        tri = v[face]
        if np.any(tri.min(axis=0)>=[510,842]) or np.any(tri.max(axis=0)<0):
            continue
        ink.polygon(list(map(tuple,tri)),fill=shade)
    for b in raw['buildings']:
        ink.polygon(path(b['ring']),fill='#8b9e94' if b['asset'] else '#b5c3b9',outline='#6f837a')
    for key,label,x,y in [('west','西大楼',60,168),('east','东大楼',459,126),('hall','大礼堂',68,289),
                           ('museum','校史博物馆',393,650)]:
        xx,yy = project(raw['report']['alignments'][key])
        ink.line((xx,yy,x,y),fill=INK,width=1)
        ink.rounded_rectangle((x-len(label)*10-3,y-15,x+len(label)*10+3,y+15),4,fill=PAPER)
        ink.text((x,y),label,font=font(19,False),fill=INK,anchor='mm')
    for i,(key,_) in enumerate(STATIONS,1):
        x,y = project(ctrl[key]['xy'])
        ink.ellipse((x-13,y-13,x+13,y+13),fill=RED,outline=PAPER,width=2)
        ink.text((x,y-1),str(i),font=font(15,False),fill='white',anchor='mm')
    ink.line((34,812,140,812),fill=INK,width=3)
    for x in (34,140):
        ink.line((x,805,x,818),fill=INK,width=2)
    ink.text((87,791),'50 m',font=font(19,False),fill=INK,anchor='mm',stroke_width=3,stroke_fill=PAPER)
    ink.text((465,788),'↑ N',font=font(25,False),fill=INK,anchor='mm',stroke_width=3,stroke_fill=PAPER)
    im.paste(terrain,(60,266))

    for j,(title,color) in enumerate([('第三稿',FADE),('第四稿',TEAL),('地形图估读',RED)]):
        x = 684+j*209
        if j<2:
            d.line((x,286,x+35,286),fill=color,width=5)
        else:
            d.ellipse((x+9,278,x+25,294),fill=color)
        text(x+50,286,title,22,color)
    xs = np.linspace(718,1862,len(STATIONS))
    def row(z):
        return 347-z*36
    for z in range(0,-11,-2):
        y = row(z)
        rule(679,1916,y)
        text(661,y,str(z),20,GREY,'rm')
    for field,color in [('previous_m',FADE),('final_m',TEAL),('target_m',RED)]:
        points = [(x,row(ctrl[k][field])) for x,(k,_) in zip(xs,STATIONS)]
        if field!='target_m':
            d.line(points,fill=color,width=5,joint='curve')
        for x,y in points:
            d.ellipse((x-7,y-7,x+7,y+7),fill=color,outline=PAPER,width=2)
    for i,(x,(key,name)) in enumerate(zip(xs,STATIONS),1):
        text(x,751,f'{i:02}',17,RED,'mm')
        text(x,783,name,20,INK,'mm')
        text(x,828,f"{ctrl[key]['final_m']:.2f}",21,TEAL,'mm')
    rule(634,1920,875)
    data = report['route_errors_m']['check']
    text(636,926,'03   /   八处未参与拟合的同图位置',27,RED,serif=True)
    text(1916,926,'平均绝对差   %.2f  →  %.2f m'%(data['previous']['mean'],data['final']['mean']),28,TEAL,'rm')
    text(636,991,'规划图上约 2.88 像素代表 1 米。地面点按 0.5 米分档，另有树冠、道路改造与平面配准误差。',23,INK)
    text(636,1041,'草坪北端的台阶与挡墙尚未重建，前院保留连续顺坡。第 11 点与图示低侧仍相差约 1.84 米。',23,INK)
    text(636,1091,'图中折线仅连接示意测点。图面一致性不代表实地测量精度。',23,GREY)
    rule(60,1920,1146)
    text(60,1188,'高程参考   南京大学鼓楼校区保护与发展总体规划 · 规划大纲   p. 9    /    SRTM · USGS',19,GREY)
    text(1920,1188,'© OpenStreetMap contributors    /    openstreetmap.org/copyright    /    ODbL 1.0',18,GREY,'rm')
    return im


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    outputs = [json.loads((folder/(key+'.json')).read_text()) for key in ('metric','survey')]
    with (folder/'terrain.png').open('xb') as f:
        profile(*outputs).save(f,format='PNG')
