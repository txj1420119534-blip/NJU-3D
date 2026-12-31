"""Clip each bough to the common field of view and compare leaf occupancy.

Input photos are local-only. Record only count, error and provenance
statistics, including extra flight gates not used for the branch choices.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hill_canopy as base
from revision import require,read,write,digest,model
from pool_walk import AXES
from pool_tree import PARENT
from pool_site import verify
from check import apply,tri

EXTRA=(17,20,21,24,30,31,39,44,53,54,59,62,65,70,73,75)


def window(i,cam):
    if i==99:return (464,550,566,625)
    root=np.array([.395,-98.27,7.81])
    p=np.array([root+[x,y,h] for x in (-3.72,3.72)
                for y in (-1.,0.) for h in (3.26,9.)])
    a=base.proj(cam[None],p)[0]
    return tuple(np.rint([max(0,a[:,0].min()),max(0,a[:,1].min()),
                          min(960,a[:,0].max()),a[:,1].max()]).astype(int))


def leaves(src,box,i):
    x,y,X,Y=box
    with Image.open(src) as im:
        if i!=99:require(im.size==(960,540),'video')
        r,g,b=np.asarray(im.crop(box).convert('RGB'),int).transpose(2,0,1)
    green=(2*g>r+b+(13 if i!=99 else 7))&(g>r+1)&(g>b-3)&(g<218)
    k=max(1,round((X-x)*.0102))
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
    _,lab,stats,_=cv2.connectedComponentsWithStats(cv2.dilate(green.astype(np.uint8),kernel))
    return green&(lab==1+np.argmax(stats[1:,cv2.CC_STAT_AREA]))


def limits(mask,box,i):
    x,y=box[:2]
    yy,xx=np.where(mask)
    require(len(yy)>0,'no leaves')
    xy=np.column_stack([xx+x+.5,yy+y+.5])
    dots=xy@base.NORMAL
    return np.quantile(dots,.998,axis=0),xy[dots.argmax(0)]


def tree(pair):
    data,get=pair
    item,=[p for p in data['meta']['hill']['trees'] if p['bed']==3 and p['key'].startswith('leaf_')]
    v,f,m,t=get(item['key'])
    return apply(v,t[item['index']])@AXES,tri(f)


def draw(i,box,cam,shape):
    x,y,X,Y=box
    v,f=shape
    uv=base.project(cam,v) if i==99 else base.proj(cam[None],v)[0]
    xy=np.rint(uv-[x+.5,y+.5]).astype(np.int32)[f]
    use=(xy.min(1)[:,0]<X-x)&(xy.min(1)[:,1]<Y-y)&(xy.max(1)[:,0]>=0)&(xy.max(1)[:,1]>=0)
    out=np.zeros((Y-y,X-x),np.uint8)
    for face in xy[use]:cv2.fillConvexPoly(out,face,1)
    return out.astype(bool)


def check(mask,actual,box,target,i):
    extent,_=limits(mask,box,i)
    delta=np.abs(extent-target)
    return dict(count=int(np.isfinite(delta).sum()),mae=float(np.nanmean(delta)),
                max_px=float(np.nanmax(delta)),worst_angle=15*int(np.nanargmax(delta)),
                overlap=float(np.sum(actual&mask)/np.sum(actual|mask)),
                area=float(mask.sum()/actual.sum()))


def run(site,earlier,source,folder,frames,photo,out):
    cv2.setNumThreads(1)
    require(digest(earlier/'campus.json')==PARENT,'initial tree')
    before=model(site,earlier)
    middle=model(site,source)
    result=verify(site,folder)
    require(read(folder/'campus.json')['prior']==digest(source/'campus.json'),'fork source')
    subjects={k:tree(t) for k,t in zip(('first','linked','forks'),(before,middle,result),strict=True)}
    rec,bounds=base.observations()
    poses=base.samples()
    summary={}
    require(not set(EXTRA)&set(base.TIMES),'unused control')
    for i in base.TIMES+EXTRA:
        cam=rec['A19'] if i==99 else poses[i]
        box=window(i,cam)
        src=photo if i==99 else frames/f'F{i:02}.jpg'
        mask=leaves(src,box,i)
        r,ex=limits(mask,box,i)
        good=(ex[:,1]>5.45)&(ex[:,0]<954.55)
        if 61<=i<=75:good[2:11]=False
        if i>=74 and i!=99:good[:3]=False
        target=np.where(good,np.round(r,1),np.nan)
        if i in base.TIMES:
            require(np.array_equal(target,bounds[base.TIMES.index(i)],equal_nan=True),
                    ('different source',i))
        scores={k:check(draw(i,box,cam,t),mask,box,target,i) for k,t in subjects.items()}
        summary[i]=dict(scores,source=digest(src),selected=int(mask.sum()),pixels=sha256(mask).hexdigest())
        print('frame',i,[(k,round(v['overlap'],3),round(v['mae'],2),round(v['max_px'],2))
                         for k,v in scores.items()],flush=True)
    metrics={}
    for block,ids in [('initial',base.TIMES),('additional',EXTRA)]:
        def mean(k,field):
            return round(float(np.mean([summary[i][k][field] for i in ids])),6)
        metrics[block]={k:{field:mean(k,field) for field in ('mae','max_px','overlap','area')}
                        for k in subjects}
        print('scores',block,metrics[block],flush=True)
    write(out,dict(sources=[digest(v/'campus.json') for v in (earlier,source,folder)],
                   primary=base.TIMES,extra=EXTRA,metrics=metrics,views=summary,
                   code=digest(Path(__file__))))
    print('receipt',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in 'site earlier source folder frames photo out'.split():cli.add_argument(key,type=Path)
    run(**vars(cli.parse_args()))
