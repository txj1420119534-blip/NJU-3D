"""Expose soil around the trunk and extend the low hedge to the new south tip."""
from math import cos,sin,pi
from pathlib import Path
from random import Random
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from basin_form import BED,FOOT,fit,current,island,trail,rim,require,C
import orchard
from hill_shell import blank,extract,trim,join,surface
from canopy import tuft,spray
from geometry import wing
from check import apply

KEY='ridge_grass'
COLORS=('fir','box','gan','grass_dark')
ROOTS=((-0.573,98.965),(.122,99.584),(.795,99.196),(-.262,100.335),
       (.811,100.839),(1.021,101.364))


def ground(x,y):
    return rim(3,y)-.079


def shrubs(get,attrs):
    plants=[p for p in attrs['hill']['trees'] if p['bed']==3]
    main,=[p for p in plants if p['key'].startswith('leaf_')]
    key,index=main['key'],main['index']
    v,_,_,t=get(key)
    require((key,index)==('leaf_bridge_lspec',0) and
            t[0].tolist()==attrs['hill']['specimen']['world'],'keep front tree')
    bushes=[p for p in plants if p is not main]
    groups={}
    depths=[]
    shape=sh.Polygon(island(BED,.246))
    with current():
        soil=ground(fit.U,-fit.D)
        pts=apply(v,t[index])@orchard.AXES
        h=soil-pts[:,2].min()
        require(.15<h<.36,'trunk retained')
        for j,(p,(x,d)) in enumerate(zip(bushes,ROOTS,strict=True)):
            k,i=p['key'],p['index']
            row=get(k)
            require(k.startswith('shrub_') and shape.contains(sh.Point(x,-d)),
                    ('shrub position',j))
            if k not in groups:groups[k]=row[-1].copy()
            u=groups[k][i]
            z=ground(x,-d)
            u[:3]=[*wing(x,-d),z]
            u[4]*=(.60 if j==5 else .728 if j==4 else .812)
            p['position']=[x,-d,z]
            crown=apply(row[0],u)@orchard.AXES
            depths.append(float(z-crown[:,2].min()))
        require(len(depths)==6 and min(depths)>.024 and max(depths)<.068,'shrub embed')
    for k,t in groups.items():
        ids=sorted(p['index'] for p in bushes if p['key']==k)
        require(np.flatnonzero((t!=get(k)[-1]).any(1)).tolist()==ids,'unmoved shrubs')
    return {k:(*get(k)[:3],t) for k,t in groups.items()},dict(tree_m=h,shrubs_m=depths)


def cut(row):
    # One stem has two rings of four points, four end triangles and eleven leaves.
    v,f,m,t=row
    shape=sh.union_all([sh.Polygon(island(b,-.087)) for b in (BED,orchard.CURRENT[3])])
    sh.prepare(shape)
    def inside(xy):return sh.contains_xy(shape,xy[:,0],xy[:,1])
    keep=np.ones(len(f),bool)
    blades=np.flatnonzero((f[:,2]==f[:,3])&(m!=C['bark']))
    old=blades[inside(v[f[blades,:2]].mean(1))]
    require(np.isin(m[old],[C[k] for k in ('box','flax','grass_dark','spring','gan')]).all(),
            'blade groups')
    keep[old]=False
    stems=np.flatnonzero(m==C['bark']).reshape(-1,8)
    require(len(stems)==1417 and np.all(np.diff(stems,axis=1)==1),'branch count')
    ids=stems[inside(v[f[stems[:,:4],0]].mean(1)),0,None]+np.arange(19)
    require(len(ids)>15 and np.all(f[ids[:,8:],2]!=f[ids[:,8:],3]) and
            np.isin(m[ids[:,8:]],[C[k] for k in COLORS]).all(),'complete sprigs')
    keep[ids]=False
    return trim(row,keep),dict(removed_blades=len(old),removed_sprigs=len(ids))


def fill(row):
    before,record=cut(row)
    part=blank(KEY)
    r=Random(520031)
    inside=sh.Polygon(island(BED,.315))
    shade=sh.Point(fit.U,-fit.D).buffer(.53)
    lamp=sh.Point(FOOT).buffer(.24)
    area=inside.difference(shade.union(lamp))
    sh.prepare(area)
    count=0
    with current():
        for _ in range(738):
            x,y=(r.uniform(a,b) for a,b in zip(area.bounds[:2],area.bounds[2:]))
            if not sh.contains_xy(area,x,y):continue
            z=ground(x,y)
            phase=r.uniform(0.,2.*pi)
            height=r.uniform(.091,.212)*(.87+.17*sin(y*4.9)+.1*sin(x*13))
            dx,dy=.053*cos(phase),.053*sin(phase)
            tip=(x+dx,y+dy,z+height)
            part.tube('bark',(x,y,z-.039),tip,.006,.0025,n=4)
            tuft(part,tip,COLORS,r.uniform(.063,.123),r,12)
            for a in (phase,phase+2.5):
                spray(part,tip,a,r.uniform(.13,.55),.086,.059,COLORS,r,7,True)
            count+=1
    require(170<count<550,'groundcover')
    # Return the crescent exposed by the narrower end to the surrounding turf.
    zone=sh.Polygon(island(orchard.CURRENT[3],-.09)).difference(sh.Polygon(island(BED,-.075)))
    sh.prepare(zone)
    new=0
    for _ in range(970):
        x,y=(r.uniform(a,b) for a,b in zip(zone.bounds[:2],zone.bounds[2:]))
        if not sh.contains_xy(zone,x,y) or abs(x-trail(-y))<1.028:continue
        z=surface(x,y)
        for j in range(5):
            a=r.uniform(-pi,pi)
            u,v=.013*cos(a),.013*sin(a)
            part.poly(r.choice(['box','grass_dark','spring','flax']),[
                      (x-u,y-v,z-.014),(x+u,y+v,z-.014),
                      (x-v*2.,y+u*2.,z+r.uniform(.056,.138))])
        new+=1
    require(new>39,'restored grass')
    return join(before,extract(part)),dict(record,shoots=count,clumps=new,area_m2=zone.area)
