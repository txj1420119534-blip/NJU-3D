"""Two northern pots and their guards, calibrated in the F and A20 cameras.

Bed numbers start at zero. F74..75 are the nearest views of no. 2
with no. 1 behind it. The overlapping foliage is not a survey of species.
All geometry stays in the local east campus coordinate frame.
"""
from contextlib import contextmanager
from math import cos,sin,radians
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np
import shapely as sh
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hill_beds as pots
import hill_plan as plan
from hill_plan import grade,trail,island,rim,BEDS,require
from hill_solve import proj,samples
from turn_gate import GATE
from bend_inner import roots
from bend_shape import centre
from hill_shell import geom
from pool_walk import AXES
from check import apply

NEW={1:((2.39,69.93,1.02),(3.27,71.65,.936),(2.36,72.89,1.07),3.039,71.42,.29),
     2:((-.663,80.924,.922),(.332,81.38,.981),(-.081,83.517,1.012),.035,82.14,.29)}
CURRENT=[NEW.get(i,b) for i,b in enumerate(BEDS)]
KEY='ridge_planters'
TREE='leaf_2_lspec'
OLD='leaf_3_lspec'
HEIGHT=(None,7.48,8.70)
ANGLE=(None,-28,-16)
# Crown left, right, high. The first tree is mostly hidden by the second
# in F. Include generous ranges for this and the overlapped edge in A20.
BOX={1:([467,546,325,525,585,209],[5,13,9,12,12,29]),
     2:([494,587,270,475,593,153],[6,6,4,5,6,6])}
WEST={1:(506.5,437.5),2:(536.,440.5)}
STEMS={
    1:[[62,549,280],[65,550,280],[68,551,280],[70,552,281],[74,553,281],[75,554,281]],
    2:[[25,520,286],[33,522,287],[46,524,290],[50,525,290.5],[55,526.5,292],
       [59,528.5,293],[65,530.5,294],[68,531,295],[70,532,295],[74,534,296],[75,534,296]]}


@contextmanager
def updated():
    # rim() and the wall builder must both see the new centres.
    with patch.object(plan,'BEDS',CURRENT),patch.object(pots,'BEDS',CURRENT):
        yield


def west(p):
    x,y,z,a,f,u,v=GATE
    a=radians(a)
    mat=np.array([[sin(a),-cos(a),0],[0,0,-1],[cos(a),sin(a),0]])
    r=(p-[x,y,z])@mat.T
    return np.array([u,v])+f*r[:,:2]/r[:,2:]


def sight(k,cam):
    row=np.array(STEMS[k])
    i=row[:,0].astype(int)
    def errors(w):
        x,d=w
        pos=np.array([[x,-d,grade(d)+BEDS[k][-1]-.052]])
        return proj(cam[i],pos)[:,0]-row[:,1:],west(pos)[0]-WEST[k]
    prior=BEDS[k][-3:-1]
    def loss(w):
        a,b=errors(w)
        return np.r_[a.ravel()/2.,b/1.55,(w[1]-prior[1])/1.8]
    opt=least_squares(loss,prior)
    require(opt.success,'trunk fit')
    def describe(w):
        a,b=errors(w)
        return dict(xd=list(w),count=len(a),F=float(np.linalg.norm(a,axis=1).mean()),
                    A20=float(np.linalg.norm(b)),offset_px=b.tolist())
    old,fit,now=map(describe,(prior,opt.x,NEW[k][-3:-1]))
    require(now['F']<old['F'] and now['A20']<old['A20'],'projected stem')
    return dict(old=old,fit=fit,now=now)


def crown(v,cam):
    a=west(v)
    b=proj(cam[[75]],v)[0]
    return np.array([a[:,0].min(),a[:,0].max(),a[:,1].min(),
                     b[:,0].min(),b[:,0].max(),b[:,1].min()])


def selection(v,k,cam,base):
    # Only convex hull vertices can be extreme in either pinhole view.
    w=v[ConvexHull(v).vertices].astype(float)
    box,spread=map(np.array,BOX[k])
    def candidate(angle,height):
        c,s=cos(radians(angle)),sin(radians(angle))
        p=base+(w@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]]))*(height/v[:,2].max())
        return np.linalg.norm((crown(p,cam)-box)/spread)
    a,b=(693,814) if k==1 else (850,930)
    choices=[(candidate(j,h/100.),j,h/100.) for h in range(a,b,5) for j in range(-180,180,4)]
    score,j,h=min(choices)
    require(j==ANGLE[k] and h==HEIGHT[k],('silhouette',j,h))
    return dict(candidates=len(choices),angle=j,height=h,weighted=float(score))


def beds(get,attrs):
    old=get(KEY)
    require(all(np.array_equal(x,y) for x,y in zip(old,pots.basins(),strict=True)),
            'inherited planters')
    ds=np.linspace(67,87,2561)
    path=sh.LineString([(trail(d),-d) for d in ds])
    guard=sh.LineString([(centre(d),-d) for d in ds])
    tests={}
    with updated():
        cur=pots.basins()
        for k,b in NEW.items():
            xy=island(b)
            outline=sh.Polygon(xy)
            height=rim(k,xy[:,1])-roots(xy)
            gap=min(sh.Point(x,-d).distance(outline) for x,d,h in attrs['hill']['lights'])
            result=dict(path_m=path.distance(outline),rail_m=guard.distance(outline),
                        seam_m=4.35-outline.bounds[2],lamp_m=gap,
                        rim_m=[min(height),max(height)],anchors=pots.triples(k))
            require(result['path_m']>1.35 and result['rail_m']>1.5 and
                    result['seam_m']>.13 and gap>1.2 and min(height)>.127 and
                    max(height)<.475,'planter edge')
            tests[str(k)]=result
    return cur,tests


def place(get,attrs):
    loc=attrs['hill']['trees']
    groups={}
    cam=samples()
    def placement(key):
        if key not in groups:groups[key]=get(key)[3].copy()
        return groups[key]
    log={}
    for k,b in NEW.items():
        u,d,H=b[-3:]
        top=grade(d)+H-.077
        base=np.array([u,-d,top-.019])
        source,=[it for it in loc if it['bed']==k and it['key'].startswith('leaf_')]
        shrubs=[it for it in loc if it['bed']==k and it['key'].startswith('shrub_')]
        require(len(shrubs)==6,'bush inventory')
        key,index=source['key'],source['index']
        src=get(key)
        old=apply(src[0],src[3][index])@AXES
        # Reuse the same tall mesh at two different angles. Preserve the
        # positions of every tree outside the pots, including the former
        # last instance of the smaller prototype.
        tab=placement(TREE)
        require((key,index)==((TREE,7) if k==1 else (OLD,3)),'old specimen')
        if k==2:
            prev=placement(OLD)
            require(len(prev)==13 and len(tab)==12,'instance counts')
            prev[index]=prev[-1]
            groups[OLD]=prev[:-1].copy()
            index=len(tab)
            tab=np.vstack((tab,np.zeros_like(tab[:1])))
            groups[TREE]=tab
        v=get(TREE)[0]
        tab[index]=[*geom.wing(u,-d),base[2],geom.AXIS+radians(ANGLE[k]),HEIGHT[k]/v[:,2].max()]
        new=apply(v,tab[index])@AXES
        a=crown(old,cam)
        c=crown(new,cam)
        err=lambda r:float(np.abs(r-np.array(BOX[k][0])).mean())
        require(err(c)<err(a)*.31,'crown error')
        keyrow=attrs['roof_trees'][k+1]
        require(np.linalg.norm(np.array(keyrow[:2])-source['position'][:2])<.0001,'trunk record')
        attrs['roof_trees'][k+1]=[u,-d,top,d]
        source.update(index=index,key=TREE,position=base.tolist())
        outline=sh.Polygon(island(b,.37))
        with updated():
            for j,row in enumerate(shrubs):
                a0=j*np.pi/3.
                x,y=next((u+r*cos(a0),-d+1.19*r*sin(a0)) for r in np.arange(.89,.10,-.034)
                         if outline.contains(sh.Point(u+r*cos(a0),-d+1.19*r*sin(a0))))
                z=rim(k,y)-.073
                row['position']=[x,y,z]
                placement(row['key'])[row['index'],:3]=[*geom.wing(x,y),z]
        log[str(k)]=dict(trunk=sight(k,cam),selection=selection(v,k,cam,base),
                         before=a.tolist(),after=c.tolist(),mean_px=[err(a),err(c)],
                         pose=tab[index].tolist(),
                         east_m=float(new[:,0].max()))
    attrs['hill']['planted']=CURRENT
    attrs['hill']['north_trees']=dict(specimen=TREE,backfill=[OLD,12,3],
                                     index=[7,12],heights=list(HEIGHT[1:]),
                                     angles=list(ANGLE[1:]),estimated=True)
    require(attrs['assets_count']['tree']==3494 and
            len(groups[TREE])+len(groups[OLD])==25 and
            groups[TREE][11].tolist()==attrs['lower_court']['tree']['frame'] and
            np.array_equal(np.delete(groups[TREE][:-1],7,0),np.delete(get(TREE)[3],7,0)) and
            np.array_equal(np.delete(groups[OLD],3,0),np.delete(get(OLD)[3][:-1],3,0)) and
            np.array_equal(groups[OLD][3],get(OLD)[3][-1]),'unrelated trees')
    return {k:(*get(k)[:3],v) for k,v in groups.items()},log
