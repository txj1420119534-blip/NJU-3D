"""Replant both pot interiors and the exposed lawn on the recovered arc."""
from math import sin,cos,pi
from pathlib import Path
from random import Random
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from orchard import BEDS,NEW,updated,island,roots,rim,require,trail
from hill_beds import hedge
from hill_shell import C,join,trim,blank,extract

KEY='ridge_grass'


def footprint(beds,margin):
    return sh.union_all([sh.Polygon(island(beds[j],margin)) for j in NEW])


def cut(row):
    v,f,m,_=row
    keep=np.ones(len(m),bool)
    erase=sh.union_all([footprint(b,-.105) for b in (BEDS,NEW)])
    def inside(xy):return sh.contains_xy(erase,xy[:,0],xy[:,1])
    blades=np.flatnonzero((f[:,2]==f[:,3])&(m!=C['bark']))
    take=blades[inside(v[f[blades,:2]].mean(1))]
    require(np.isin(m[take],[C[k] for k in ('box','flax','grass_dark','spring','gan')]).all(),
            'unrelated triangles')
    keep[take]=False
    # A sprig is one closed tube, then eleven leaves. Its independent
    # leaves can extend past the outline. Keep or remove the whole shoot.
    stems=np.flatnonzero(m==C['bark']).reshape(-1,8)
    require(len(stems)==1413 and np.all(np.diff(stems,axis=1)==1),'stem count')
    groups=stems[inside(v[f[stems[:,:4],0]].mean(1)),0,None]+np.arange(19)
    require(len(groups)>65 and np.all(f[groups[:,8:],2]!=f[groups[:,8:],3]) and
            np.isin(m[groups[:,8:]],[C[k] for k in ('fir','box','gan','grass_dark')]).all(),
            'incomplete cluster')
    keep[groups]=False
    return trim(row,keep),dict(dropped_leaves=len(take),dropped_sprigs=len(groups))


def plant(row):
    retained,info=cut(row)
    part=blank(KEY)
    rng=Random(39037)
    def tuft(x,y,z,h,n,width):
        for _ in range(n):
            a=rng.uniform(-pi,pi)
            u=x+rng.uniform(-.038,.038)
            v=y+rng.uniform(-.038,.038)
            l=rng.uniform(.52,1.12)*width
            dx,dy=cos(a)*l,sin(a)*l
            H=rng.uniform(.41,1.2)*h
            key=rng.choice(('grass_dark','spring','box','gan','flax'))
            part.poly(key,[(u-dx,v-dy,z-.018),(u+dx,v+dy,z-.018),
                           (u+H*.164-dy*3.,v+dx*3.,z+H)])
    pots={}
    with updated():
        for j,b in NEW.items():
            outline=sh.Polygon(island(b,.281))
            sh.prepare(outline)
            clumps=sprigs=0
            for i in range(318):
                x,y=[rng.uniform(a,c) for a,c in zip(outline.bounds[:2],outline.bounds[2:])]
                if not sh.contains_xy(outline,x,y):continue
                z=rim(j,y)-.077
                tuft(x,y,z,rng.uniform(.13,.32),7,.022)
                clumps+=1
                if i%3==0:
                    hedge(part,rng,x,y,z,rng.uniform(.159,.34))
                    sprigs+=1
            pots[str(j)]=dict(leaf_clumps=clumps,sprigs=sprigs)
    bare=sh.difference(footprint(BEDS,-.109),footprint(NEW,-.106))
    pts=[]
    for area in sh.get_parts(bare):
        if area.area<.025:continue
        sh.prepare(area)
        a,b,u,v=area.bounds
        for _ in range(round((u-a)*(v-b)*16.)):
            x,y=rng.uniform(a,u),rng.uniform(b,v)
            if sh.contains_xy(area,x,y) and abs(x-trail(-y))>1.02:pts.append((x,y))
    z=roots(pts)
    require(len(pts)>55 and np.isfinite(z).all(),'exposed bed')
    for (x,y),a in zip(pts,z,strict=True):tuft(x,y,a,rng.uniform(.063,.131),5,.014)
    info.update(clumps=len(pts),exposed_m2=float(bare.area),refill=pots)
    return join(retained,extract(part)),info
