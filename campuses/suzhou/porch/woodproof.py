"""Paired tree renders and the measured display path relative to the curb."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
from woodcheck import Audit,audit,audit_drive,digest


FRAMES=[
    ('GardenWay','天枢楼向西    ·    看天际线与近路树列之间的冠丛'),
    ('At58','58 庄里山    ·    从林下步道看下坡一侧的树冠'),
    ('EastAir','东区鸟瞰    ·    画面左上可见山体，右侧为河岸树列')]


def render(sources,series,font):
    before,after=sources
    runs=[json.loads((src/'run.json').read_text()) for src in sources]
    fields='frames width height spp exposure sun ambient motion'.split()
    run=runs[0]
    if ([run[k] for k in fields]!=[runs[1][k] for k in fields] or
            (before/'camera.txt').read_bytes()!=(after/'camera.txt').read_bytes() or
            (run['width'],run['height'],run['frames'])!=(744,418,[k for k,_ in FRAMES])):
        raise ValueError('camera gate or light changed')
    page=Image.new('RGB',(1556,1910),'#f5f5f1')
    g=ImageDraw.Draw(page)
    ink='#193a36'
    rust='#943923'
    accent='#036a68'
    def label(x,y,s,n=19,c=ink,anchor='lt'):
        g.text((x,y),s,fill=c,anchor=anchor,font=ImageFont.truetype(font,n,index=2))
    label(26,25,'庄里山林缘与沿山路',39)
    label(913,38,'同机位实渲    /    左为原树冠，右为枝组与叶簇细化后',21,rust)
    for i,(key,title) in enumerate(FRAMES):
        y=96+470*i
        label(26,y,f'{i+1:02}',21,rust)
        label(74,y,title,21)
        for j,folder in enumerate(sources):
            with Image.open(folder/(key+'.png')) as im:
                if (im.size!=(744,418) or im.mode!='RGB' or
                        sha256(im.tobytes()).hexdigest()!=runs[j]['rgb24_sha256'][key]):
                    raise ValueError(key)
                page.paste(im,(26+j*760,y+32))
    g.line((26,1513,1530,1513),fill='#b4bebc',width=2)
    label(26,1538,'沿山路在小地图中的位置',27)
    label(26,1589,'每 0.25 米切一次沥青路面。')
    label(26,1625,'横轴为局部 y 坐标，单位米。')
    label(26,1661,'纵轴为相对断面中心的偏移，')
    label(26,1697,'向东为正，向西为负。')
    for j,(tone,title) in enumerate([('#c5d1c1','车道范围'),(rust,'原中心线'),(accent,'修正后')]):
        x=26+j*151
        g.line((x,1763,x+31,1763),fill=tone,width=11 if not j else 4)
        label(x+39,1752,title,18)
    xx=lambda v:539+(v+5.5)*6.46
    yy=lambda v:1619-v*17.1
    def path(v):
        return [(xx(x),yy(q)) for x,q in zip(series['m'],v,strict=True)]
    g.polygon(path(series['half'])+path(-series['half'])[::-1],fill='#d2ddcf')
    for j in (3,0,-3,-6,-8):
        v=yy(j)
        g.line((539,v,1510,v),fill='#b5c4bc',width=1)
        label(521,v,f'{j:+d}' if j else '0',17,ink,'rm')
    for j in range(0,141,20):
        x=xx(j)
        g.line((x,1554,x,1764),fill='#b5c4bc',width=1)
        label(x,1773,str(j),17,ink,'mt')
    for key,tone in [('previous',rust),('current',accent)]:
        g.line(path(series[key]),fill=tone,width=4)
    label(26,1822,'南京大学苏州校区    /    同一东区入口回装，调整 13 组树冠和一条图线。原有 5,393 处树位及对应树干不变。',20)
    label(26,1864,'底图与彩色线条为模型内部检查。道路数据 © OpenStreetMap 贡献者，ODbL 1.0。林木形态及密度为实景估算。',18)
    return page,dict(camera=digest(before/'camera.txt'),run={k:run[k] for k in fields},
                     rgb=[q['rgb24_sha256'] for q in runs],
                     catalogue=[q['source_sha256'] for q in runs])


def build(parent,model,before,after,out,font):
    doc=audit(parent,model)
    series={}
    if doc['road']!=audit_drive(Audit(parent),Audit(model),series):
        raise ValueError('road comparison')
    im,views=render([before,after],series,font)
    if views['catalogue']!=[doc['parent']['catalogue'],doc['catalogue']]:
        raise ValueError('obsolete frame')
    out.mkdir()
    jpg=out/'ridge-trees.jpg'
    im.save(jpg,quality=91,optimize=True,subsampling=0)
    summary=dict(doc,pairs=views,image=digest(jpg))
    with (out/'ridge-trees.json').open('x') as f:
        json.dump(summary,f,indent=1,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(summary['mesh'],summary['image'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('parent','model','before','after','out'):
        p.add_argument(arg,type=Path)
    p.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    build(**vars(p.parse_args()))
