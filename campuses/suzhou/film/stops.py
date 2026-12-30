"""Build the 59-view illustrated index and a metric point table.

Use the same campus.json and frame.py output as the interactive map. The JPEGs
and CSV are derived reports. Fonts are read from the local installation.
"""
import argparse
import csv
import hashlib
import json
from math import atan2,degrees
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw,ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import PLACES,mapped

W,H=432,243
PAD,GAP,CAP=32,16,68
WINE='#76213a'
DARK='#252832'
MUTED='#59636a'
PAGE='#faf9f5'


def face(name,size):
    loc=subprocess.check_output(['fc-match','-f','%{file}\n%{index}',name],text=True)
    path,k=loc.splitlines()
    return ImageFont.truetype(path,size,index=int(k))


def entries(data):
    for i,p in PLACES.items():
        r=data['meta']['arrivals'][str(i)]
        key=r['key']
        c=data['cameras'][key]
        x,y,h=c['eye']
        a,b,_=c['target']
        u,v=mapped(i)
        yield dict(id=f'{i:02d}',name=p['name'],camera=key,view=r['title'],
                   x_m=round(x,4),y_m=round(y,4),eye_z_m=round(h,4),
                   bearing_deg=round(degrees(atan2(a-x,b-y))%360.,3)%360.,
                   ground_z_m=r['level'],support=r['base'],
                   map_x_m=round(u,4),map_y_m=round(v,4),map_source=p['reference'],
                   map_confidence=p['confidence'])


def index(model,views,dest):
    data=json.loads((model/'campus.json').read_text())
    run=json.loads((views/'run.json').read_text())
    assert run['source_sha256']==hashlib.sha256((model/'campus.json').read_bytes()).hexdigest()
    rows=list(entries(data))
    assert len(rows)==59 and all(u['camera'] in run['frames'] for u in rows)
    dest.mkdir(exist_ok=False,parents=True)
    with (dest/'positions.csv').open('x') as f:
        table=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    h1=face('Noto Serif CJK SC:style=Bold',35)
    sc=face('Noto Sans CJK SC:style=Bold',20)
    small=face('Noto Sans CJK SC',16)
    right=2*GAP+W*3+PAD
    for page in range(4):
        thumb=Image.new('RGB',(right+PAD,144+5*(H+CAP+GAP)),PAGE)
        d=ImageDraw.Draw(thumb)
        section=rows[page*15:page*15+15]
        d.text((PAD,40),'南京大学苏州校区   /   步行起点',font=h1,fill=DARK,anchor='lm')
        d.text((right,40),section[0]['id']+' – '+section[-1]['id'],font=h1,fill=WINE,anchor='rm')
        d.line([PAD,88,right,88],fill=WINE,width=2)
        for j,r in enumerate(section):
            x=PAD+(j%3)*(W+GAP)
            y=112+(j//3)*(H+CAP+GAP)
            pic=views/(r['camera']+'.'+run['stills'])
            with Image.open(pic.resolve()) as im:
                assert abs(im.width/im.height-16/9)<.01
                thumb.paste(im.resize((W,H),Image.Resampling.LANCZOS),(x,y))
            d.text((x,y+H+20),r['id'],font=sc,fill=WINE,anchor='lm')
            d.text((x+39,y+H+20),r['name'],font=sc,fill=DARK,anchor='lm')
            d.text((x+W,y+H+20),r['view'],font=small,fill=MUTED,anchor='rm')
            spec=f"{r['camera']}     方向 {r['bearing_deg']:05.1f}°     地面 {r['ground_z_m']:+.2f} m"
            d.text((x,y+H+49),spec,font=small,fill=MUTED,anchor='lm')
        if page==3:
            x,y=right-W,112+4*(H+CAP+GAP)
            d.line([x,y+32,right,y+32],fill=WINE,width=2)
            for j,s in enumerate(['如何找到同一视角','在「地点」选「步行起点」，输入两位编号。',
                                  '按 G 键可在校图与步行视角之间往返。',
                                  '眼高 1.63 米，方位角从格网北顺时针起算。',
                                  '相对高程零点取南雍楼北门门槛。',
                                  '通行检查仅适用于模型。']):
                d.text((x,y+61+j*40),s,font=small if j else sc,
                       fill=DARK if j else WINE,anchor='lm')
        d.text((PAD,thumb.height-24),'三维模型实渲     /     道路与水系基础数据 © OpenStreetMap contributors · ODbL 1.0',
               font=small,fill=MUTED,anchor='lm')
        with (dest/f'starts-{page+1}.jpg').open('xb') as fp:
            thumb.save(fp,format='JPEG',quality=90,subsampling=2,optimize=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('model','views','dest'):
        ap.add_argument(k,type=Path)
    index(**vars(ap.parse_args()))
