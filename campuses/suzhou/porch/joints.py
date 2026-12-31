"""Match small changes to the re-opened kerb and reading room meshes."""
import argparse
import json
import os
from pathlib import Path
import sys

from PIL import Image,ImageDraw,ImageFont
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from assemble import digest
from geometry import wing
from threshold import Audit,measure,support


# Keep a visible stair nosing or kerb in every shot, for context.
def cameras():
    def frame(x,y,z,u,v,w,span):
        return dict(eye=[*wing(x,y),z],target=[*wing(u,v),w],lens=50,ortho=span)
    result={'Kerb':frame(-67.10,53.53,1.45,-66.66,53.59,-.031,1.12)}
    for key,x in [('HeadW',-13.578),('HeadE',17.122)]:
        result[key]=frame(x-.03,124.44,6.2,x,125.126,4.62,1.34)
    return result


def prepare(parent,model,out):
    t=json.loads((model.parent/'threshold.json').read_text())
    out.mkdir()
    for target,site,version in [('before',parent,t['parent']),('after',model,t)]:
        if (digest(site/'mesh.bin')!=version['mesh']
                or digest(site/'campus.json')!=version['catalogue']):
            raise ValueError(site)
        scratch=out/target
        scratch.mkdir()
        data=json.loads((site/'campus.json').read_text())
        if data['cameras'].keys() & cameras().keys():
            raise ValueError('duplicate camera')
        os.link(site/'mesh.bin',scratch/'mesh.bin')
        data['cameras'].update(cameras())
        with (scratch/'campus.json').open('x') as f:
            json.dump(data,f,ensure_ascii=False,indent=1,allow_nan=False)
            f.write('\n')


def report(parent,model,out,font):
    t=json.loads((model.parent/'threshold.json').read_text())
    runs=[]
    walks=[]
    layouts=[]
    for k,site,version in [('before',parent,t['parent']),('after',model,t)]:
        a=Audit(site)
        if measure(a)!=t[k] or support(a)!=t['reading_landing'][k]:
            raise ValueError('mesh audit differs')
        w=json.loads((site.parent/'qa/toe1.json').read_text())
        if (w['model']!=version['mesh'] or w['model']!=digest(site/'mesh.bin')
                or len(w['crossings'])!=128 or w['count']!=128
                or w['failed']!=sum(q['failedAt'] is not None for q in w['crossings'])):
            raise ValueError('sweep')
        walks.append({a:b for a,b in w.items() if a!='crossings'})
        layouts.append([(q['y'],q['stride'],q['direction']) for q in w['crossings']])
        folder=out/(k+'-views')
        run=json.loads((folder/'run.json').read_text())
        if (run['frames']!=list(cameras()) or run['source_sha256']!=digest(out/k/'campus.json')
                or not os.path.samefile(site/'mesh.bin',out/k/'mesh.bin')):
            raise ValueError('different input')
        runs.append(run)
    if (layouts[0]!=layouts[1] or walks[0]['failed']!=48 or walks[1]['failed']
            or digest(out/'before-views/camera.txt')!=digest(out/'after-views/camera.txt')):
        raise ValueError('review grids')
    gate={k:runs[0][k] for k in 'width height spp motion sun ambient exposure'.split()}
    if any(runs[1][k]!=v for k,v in gate.items()) or (gate['width'],gate['height'])!=(712,376):
        raise ValueError('different lighting or gate')
    page=Image.new('RGB',(1504,1504),'#f5f5f1')
    g=ImageDraw.Draw(page)
    def label(x,y,s,n=22,colour='#153937'):
        g.text((x,y),s,font=ImageFont.truetype(font,n,index=2),fill=colour,anchor='lt')
    red='#973e20'
    label(30,25,'踏步与坡脚接缝',40)
    label(899,40,'同机位实渲     /     左侧为修整前，右侧为修整后',23,red)
    titles=['天枢楼西侧坡脚   ·   近看路缘石与坡面之间的黑缝',
            '文正楼西梯   ·   二层出口与板边相接，保留远侧踏步前缘',
            '文正楼东梯   ·   同样复核最高一级踏步，板顶仍为 4.62 米']
    changes=[]
    for i,key in enumerate(cameras()):
        y=97+437*i
        label(30,y,f'{i+1:02}',22,red)
        label(86,y,titles[i])
        a=[]
        for j,k in enumerate(['before','after']):
            p=out/(k+'-views')/(key+'.png')
            with Image.open(p) as im:
                if im.size!=(712,376):raise ValueError('image extent')
                page.paste(im,(30+j*732,y+40))
                a.append(np.asarray(im.convert('RGB'),dtype=np.int16))
        mask=np.max(abs(a[0]-a[1]),2)>9
        if mask.sum()<200:raise ValueError(('insufficient image change',key))
        changes.append(dict(key=key,pixels=int(mask.sum())))
    label(30,1425,'坡脚     128 次双向无台阶试走，受阻 48 → 0 次',23,red)
    label(760,1425,'楼梯     2,820 条竖直射线，支撑缺口 1,200 → 0 条',23,red)
    label(30,1467,'数值反映模型内部接缝。尺寸为推定，现场施工和无障碍验收需另行核实。',18)
    jpg=out/'joints.jpg'
    if jpg.exists():raise FileExistsError(jpg)
    page.save(jpg,quality=92,optimize=True,subsampling=0)
    data=dict(**t,walks=walks,settings=gate,cameras=cameras(),changes=changes,image=digest(jpg))
    with (out/'joints.json').open('x') as f:
        json.dump(data,f,indent=1,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(changes)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('step',choices=('prepare','report'))
    for arg in ('parent','model','out'):p.add_argument(arg,type=Path)
    p.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    q=p.parse_args()
    if q.step=='prepare':prepare(q.parent,q.model,q.out)
    else:report(q.parent,q.model,q.out,q.font)
