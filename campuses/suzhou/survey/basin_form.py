"""Regrade the long curb, fit the small point of light and reuse the three stakes."""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np
import shapely as sh
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import orchard
import hill_plan as plan
import hill_beds as pots
import basin_fit as fit
from hill_plan import grade,island,rim,trail
from hill_shell import surface,C,join,blank,extract
from hill_solve import proj,samples
from check import tri,shaft
from revision import require

BED=(*map(tuple,fit.SHAPE[:9].reshape(3,3)),fit.U,fit.D,float(fit.SHAPE[9]))
LAYOUT=orchard.CURRENT.copy()
LAYOUT[3]=BED
TILT=(*plan.SLOPES[:3],float(fit.SHAPE[10]),plan.SLOPES[4])
# Bright yellow pixels on the rear side of the trunk. These may include
# foliage lit by the fixture. Its axis and housing are visual estimates.
SPOT=[(62,601.,371.2),(63,605.2,373.8),(64,608.7,377.7),(65,612.1,380.1),
      (66,616.2,383.7),(67,624.3,391.1),(70,631.8,404.5),(71,639.3,409.3),
      (72,650.8,419.4),(73,658.3,425.2),(74,663.5,431.9),(75,671.4,438.2)]
HEAD=np.array([.329,-97.757,8.074])
FOOT=(.229,-97.987)
WALL=.775


@contextmanager
def current():
    with patch.object(plan,'SLOPES',TILT),patch.object(plan,'BEDS',LAYOUT), \
         patch.object(pots,'BEDS',LAYOUT):
        yield


def fixture(part):
    frame,u,v=np.array(SPOT).T
    cam=samples()[frame.astype(int)]
    def gap(x):return proj(cam,x[None])[:,0]-np.c_[u,v]
    opt=least_squares(lambda x:gap(x).ravel(),[.22,-97.72,8.06],loss='soft_l1',f_scale=1.2)
    distance=np.linalg.norm(gap(HEAD),axis=1)
    require(opt.success and np.linalg.norm(opt.x-HEAD)<.068 and
            np.median(distance)<4.,'light position')
    floor=rim(3,FOOT[1])-.079
    near=np.array([*FOOT,floor-.039])
    orient=np.array([-.192,-.713,.674])
    orient/=np.linalg.norm(orient)
    end=HEAD-.104*orient
    part.tube('iron',near,end,.018,.017,n=9)
    # Use a dark metal cup. The slate sleeves are reserved for the stake feet.
    part.tube('charcoal',end,HEAD-.012*orient,.047,.061,n=16)
    part.tube('anodized',HEAD-.014*orient,HEAD-.003*orient,.063,.065,n=16)
    part.tube('light',HEAD-.005*orient,HEAD,.054,n=16)
    return dict(frames=len(frame),fit=opt.x.tolist(),centre=HEAD.tolist(),
                median_px=float(np.median(distance)),max_px=float(max(distance)),
                foot=near.tolist(),axis=orient.tolist(),photometric=False)


def basins():
    core=pots.ring
    bedding=pots.xyz
    edited=[]
    def ring(part,key,outer,inner,low,high):
        if key=='cloud' and -102.<outer[0,1]<-97.:
            # The south face projects above the lawn more than in the
            # northern beds. Extend the wall down into the slope.
            low=lambda x,y:rim(3,y)-WALL
            edited.append('wall')
        core(part,key,outer,inner,low,high)
    def soil(part,key,poly,low,high):
        if -102.<poly.centroid.y<-97.:
            low=lambda x,y:rim(3,y)-WALL-.034
            key='earth'
            edited.append('earth')
        bedding(part,key,poly,low,high)
    with current(),patch.object(pots,'ring',ring),patch.object(pots,'xyz',soil):
        beds=pots.basins()
        part=blank(orchard.KEY)
        light=fixture(part)
    require(edited==['wall','earth'],'long planter')
    return join(beds,extract(part)),light


def gaps(row):
    v,f,m,t=row
    sel=(m==C['white'])&(v[f,1].max(1)<-96.)&(v[f,1].min(1)>-104.)
    points=v[np.unique(f[sel])].astype(float)
    edge=fit.vertices(fit.SHAPE)
    delta=np.linalg.norm(edge[:,None]-points[None],axis=2)
    ids=delta.argmin(1)
    require(len(set(ids))==len(edge)==42 and delta.min(1).max()<.00001,'white cap mesh')
    xy=points[ids,:2]
    loop=sh.Polygon(xy)
    require(loop.is_valid and loop.exterior.is_ccw,'outline')
    curtain=points[ids,2]-[surface(x,y) for x,y in xy]
    path=sh.LineString([(trail(d),-d) for d in np.arange(94,105.001,.0125)])
    result=dict(above_m=[min(curtain),max(curtain)],centre_m=path.distance(loop),
                room_m=sh.Point(fit.U,-fit.D).distance(loop.boundary),
                rim=fit.Survey().evaluate(points[ids]))
    require(min(curtain)>.121 and max(curtain)<WALL-.12 and
            result['room_m']>.599 and result['centre_m']>1.58,'curb clearances')
    return result


def contacts(row):
    v,f,m,t=row
    def hits(key):
        faces=f[m==C[key]]
        return shaft(v[tri(faces)].astype(float),(-1.2,-102.2,1.7,-97.1))
    soil,feet,brass,cap=map(hits,['earth','slate','bark','light'])
    legs=[]
    with current():
        for x,y,z in pots.triples(3):
            h=soil(x,y)
            sleeve=feet(x,y)
            require(len(h)>=2 and len(sleeve)>=2 and min(h)<min(sleeve)<max(h)<max(sleeve)
                    and min(sleeve)<z<max(sleeve),'brace in earth')
            legs.append(float(max(h)-min(sleeve)))
    r=brass(fit.U,-fit.D)
    require(len(r)>=2 and abs(np.ptp(r)-.104)<.00001,'collar')
    emit=cap(*HEAD[:2])
    require(len(soil(*FOOT))>=2 and len(emit)>0 and abs(max(emit)-HEAD[2])<.00001,
            'garden spot')
    return dict(shoes_m=legs,lens_m=float(max(emit)),collar_m=float(max(r)-min(r)))
