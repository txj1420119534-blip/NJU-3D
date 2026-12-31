"""Compare linked crown silhouettes in the original garden cameras.

measure() needs local authorised photography. fit() uses only subpixel
support coordinates, without the source imagery or image cutouts.
"""
from argparse import ArgumentParser
from math import cos,sin
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import digest,require,read,write,model
from hill_views import samples
from stair_measure import proj
from forumfit import project
from geometry import AXIS,wing
from check import apply

OBS=HERE/'hill_canopy.json'
SHA='a08073dc6fe69e0202ac53343ab7e844250bbcb70eb71f7942c962f95bdeb1cc'
TIMES=(16,18,22,25,29,34,35,38,42,47,50,52,56,60,63,68,71,74,99)
TRAIN=(16,25,35,47,56,60,68)
BASE=np.array([.395,-98.27,7.809794])
ANG=np.deg2rad(np.arange(0,181,15))
NORMAL=np.array([np.cos(ANG),-np.sin(ANG)])
FROM='leaf_0_lspec'
TO='leaf_2_lspec'
INDEX=12
SIZE=.80189668
ANGLE=-2.43011320


def observations():
    require(digest(OBS)==SHA,'changed supports')
    rec=read(OBS)
    obs=np.array(list(rec['extent'].values()),float)
    require(tuple(map(int,rec['extent']))==TIMES and obs.shape==(19,13)
            and np.isfinite(obs).sum()==209,'support count')
    return rec,obs


def measure(frames,photo):
    import cv2
    from PIL import Image
    cv2.setNumThreads(1)
    rec,_=observations()
    poses=samples()
    base=np.round(BASE,2)
    base[0]=.395
    corners=np.array([base+[x,y,h] for x in (-3.72,3.72) for y in (-1.,0.)
                      for h in (3.26,9.)])
    for i in TIMES:
        if i==99:
            path=photo
            x,y,X,Y=464,550,566,625
        else:
            path=frames/f'F{i:02}.jpg'
            a=proj(poses[i:i+1],corners)[0]
            x,y,X,Y=np.rint([max(0,a[:,0].min()),max(0,a[:,1].min()),
                            min(960,a[:,0].max()),a[:,1].max()]).astype(int)
        with Image.open(path) as image:
            if i!=99:require(image.size==(960,540),'raster')
            r,g,b=np.asarray(image.crop((x,y,X,Y)).convert('RGB'),int).transpose(2,0,1)
        green=(2*g>r+b+(13 if i!=99 else 7))&(g>r+1)&(g>b-3)&(g<218)
        k=max(1,round((X-x)*.0102))
        ker=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
        # Joining a few gaps selects one crown. Support points must still
        # be actual pre-dilation pixels and exclude the reflected foliage.
        _,lab,stats,_=cv2.connectedComponentsWithStats(cv2.dilate(green.astype(np.uint8),ker))
        yy,xx=np.where(green&(lab==1+np.argmax(stats[1:,cv2.CC_STAT_AREA])))
        xy=np.column_stack([xx+x+.5,yy+y+.5])
        ab=xy@NORMAL
        edge=np.quantile(ab,.998,axis=0)
        ex=xy[ab.argmax(0)]
        valid=(ex[:,1]>5.45)&(ex[:,0]<954.55)
        if 61<=i<=75:valid[2:11]=False
        if i==74:valid[:3]=False
        row=[round(v,1) if ok else None for v,ok in zip(edge,valid,strict=True)]
        require(rec['extent'][str(i)]==row,('silhouette',i,row))
        print('remeasured',i,sum(valid),flush=True)


class Survey:
    def __init__(self):
        rec,self.target=observations()
        self.still=rec['A19']
        self.cams=samples()[list(TIMES[:-1])]
        self.fit=np.isin(TIMES,TRAIN)
        self.motion=np.array(TIMES)!=99
        ref=proj(self.cams,BASE[None]+[[0.,0.,0.],[0.,0.,1.]])[:,:,1]
        self.scale=np.r_[ref[:,0]-ref[:,1],14.2][:,None]

    def delta(self,p):
        # The cropped directions of the approaching flight have no vote.
        # The backlit still never participates in the fit.
        a=proj(self.cams,p)
        b=project(self.still,p)
        table=np.concatenate([a,b[None]],axis=0)
        return (table@NORMAL).max(axis=1)-self.target

    def stats(self,p):
        d=self.delta(p)
        def group(mask):
            v=np.abs(d[mask])
            return dict(count=int(np.isfinite(v).sum()),mae=round(float(np.nanmean(v)),4),
                        p90=round(float(np.nanquantile(v,.90)),4),maximum=round(float(np.nanmax(v)),4))
        return dict(train=group(self.fit),motion=group(self.motion&~self.fit),
                    A19=group(~self.motion),other=group(~self.fit),
                    height=round(float(p[:,2].max()-BASE[2]),5))

    def solve(self,v):
        def world(pair):
            size,a=pair
            return v*size@np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])+BASE
        def loss(pair):
            err=self.delta(world(pair))/self.scale
            return np.nan_to_num(err[self.fit].ravel())
        sd=7.26/v[:,2].max()
        choices=[[sd*s,t] for s in (.95,1.,1.05) for t in np.deg2rad(np.arange(-180,180,5))]
        start=min(choices,key=lambda t:np.linalg.norm(loss(t)))
        choice=least_squares(loss,start,loss='soft_l1',f_scale=.16)
        require(choice.success and .5<choice.x[0]<1.5,'fit')
        return dict(size=float(choice.x[0]),angle=float(choice.x[1]),cost=float(choice.cost),
                    **self.stats(world(choice.x)))


def hull(v):
    return v[ConvexHull(v).vertices].astype(float)


def rooted(v,t):
    x,y,z,a,s=t
    require(np.linalg.norm(np.asarray([*wing(*BASE[:2]),BASE[2]])-[x,y,z])<.00001,'root')
    return apply(hull(v),[*BASE,a-AXIS,s])


def fit(site,folder,out):
    _,get=model(site,folder)
    survey=Survey()
    v,_,_,t=get(FROM)
    before=survey.stats(rooted(v,t[INDEX]))
    choices={}
    for family in ('lspec','lsapling'):
        for i in range(4):
            name=f'leaf_{i}_{family}'
            choices[name]=survey.solve(hull(get(name)[0]))
            row=choices[name]
            print(name,'cost',row['cost'],'hold',row['other']['mae'],flush=True)
    best=min(choices,key=lambda k:choices[k]['cost'])
    chosen=choices[best]
    require(best==TO and abs(chosen['size']-SIZE)<.0001 and
            abs(chosen['angle']-ANGLE)<.0001,'tree choice')
    report=dict(packet=digest(folder/'campus.json'),gates=SHA,indices=TIMES,train=TRAIN,
                before=before,types=choices,selection=best,script=digest(Path(__file__)))
    write(out,report)
    print('before',before,'choice',chosen,'receipt',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    mode=cli.add_subparsers(dest='mode',required=True)
    for k,args in [('measure','frames photo'),('fit','site folder out')]:
        sub=mode.add_parser(k)
        for name in args.split():sub.add_argument(name,type=Path)
    args=vars(cli.parse_args())
    {'measure':measure,'fit':fit}[args.pop('mode')](**args)
