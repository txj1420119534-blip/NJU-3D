"""Side-by-side title check from two browser runs of the same scene."""
from argparse import ArgumentParser
from pathlib import Path
import sys

from PIL import Image,ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from paired import read,digest,require,text,plate,PAGE,WINE,TEAL,MUTED


def compare(old,new,path):
    a,b=[read(HERE.parent/'evidence'/name) for name in
         ('level-viewer.json','level-viewer-narrow.json')]
    require(all(a[k]==b[k] for k in ('model','proof','control','scan','strides','metres')),
            'journeys differ')
    im=Image.new('RGB',(888,610),PAGE)
    g=ImageDraw.Draw(im)
    text(g,38,48,'苏州校区     /     无台阶路线     /     触屏宽度 390 px',23,WINE,True)
    text(g,38,109,'从东园到国际学术交流中心',34,bold=True)
    for col,(doc,batch) in enumerate([(a,old),(b,new)]):
        item=doc['devices']['touch']
        image=batch/'touch/linked.png'
        require(item['shots']['linked']==digest(image),'touch screenshot')
        with Image.open(image) as raw:
            require(raw.size==(390,813),'mobile size')
            frame=raw.convert('RGB')
        x=38+422*col
        text(g,x,179,'旧版   /   终点编号被截断' if not col else '修订   /   保留起点与终点',
             22,WINE if not col else TEAL,True)
        im.paste(frame.crop((0,0,390,318)),(x,211))
        if not col:
            first=np.array(frame)
        else:
            mask=(first!=np.array(frame)).any(2)
            require(mask[58:151].any() and not mask[151:].any(),'unexpected view changes')
    text(g,38,568,'同一机位，原始像素比例。缩短顶栏文字后，当前站名仍可在路线面板查阅。',18,MUTED)
    print(plate(im,path))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('old','new','path'):
        cli.add_argument(arg,type=Path)
    compare(**vars(cli.parse_args()))
