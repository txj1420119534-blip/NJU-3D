"""Editable control net for the south garden, in Nanyong coordinates.

Parameters use (x,d) where d grows south. Mesh and polygon output use
(x,-d). All elevations are in metres. The measured part of the walk
covers about d=94..128, with a less certain continuation to 83.
"""
from math import atan2
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicSpline
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import ridge
from geometry import rect
from stair_replay import require

# Centres and radii of tangent arcs. Then rim altitude at their mean,
# rate toward the track, and transverse gradient. The glass has a small
# step and a separate black rebate. These values remain estimates.
SKY=[
    (-4.382,104.661,1.494, -3.424,107.619,1.607, -4.693,108.815,1.556,
     6.693,-.126,.048),
    (1.040,113.607,1.517, 2.351,115.571,1.608, .418,118.163,1.246,
     5.917,-.002,.022),
]

# Crown of the turf between the drainage edges. The original deck
# profile stays below it. From 102 m the valley is filled with soil.
CROWN={102:6.978,104:6.656,106:6.366,108:6.107,110:5.913,
       112:5.773,114:5.666,116:5.619,118:5.573,120:5.545,
       122:5.505,124:5.463,126:5.427,128:5.454,130:ridge.height(130)}
# Planter tips, centre of tree and height above centre. The last
# raised bed by the entrance has shrubs and no tree.
BEDS=[
    ((.24,63.18,1.06),(.99,63.82,1.03),(.04,64.42,1.01),.46,63.64,.31),
    ((.52,70.21,1.16),(1.55,72.06,1.12),(.42,73.37,1.14),1.04,71.72,.29),
    ((-1.13,81.92,.86),(.06,82.34,1.10),(-.48,84.68,.89),-.47,83.22,.29),
    ((-.12,97.73,.94),(1.54,100.58,.71),(.03,99.63,.82),.395,98.27,.283),
    ((-7.25,120.31,.73),(-5.28,123.94,.65),(-6.45,124.09,.84),None,122.78,.198),
]
PLANTS={125:0,76:1,91:2,110:3}
SLOPES=(.065,.111,.098,.081,.0)
JOIN=64.
# Top-level stations at which adjacent mortar joints are aligned.
# Explicit centres retain the variable cadence at the change of grade.
CENTRES=[
 (93.47,-2.18),(94.21,-2.35),(94.88,-2.55),(95.54,-2.71),
 (96.27,-2.84),(96.97,-2.95),(97.70,-3.02),(98.43,-2.97),
 (99.15,-2.90),(99.87,-2.74),(100.57,-2.55),(101.27,-2.265),
 (101.96,-1.947),(102.59,-1.543),(103.25,-1.119),(103.92,-.665),
 (104.64,-.274),(105.39,.027),(106.17,.196),(106.98,.298),
 (107.77,.334),(108.56,.317),(109.38,.201),(110.18,-.029),
 (110.94,-.414),(111.55,-.786),(112.13,-1.164),(112.70,-1.548),
 (113.34,-1.934),(114.05,-2.310),(114.81,-2.594),(115.58,-2.839),
 (116.41,-2.998),(117.23,-3.088),(118.06,-3.122),(118.86,-3.079),
 (119.65,-2.964),(120.47,-2.74),(121.30,-2.445),(122.10,-2.097),
 (122.96,-1.728),(123.76,-1.445),(124.64,-1.188),(125.52,-.992),
 (126.39,-.858),(127.27,-.772),(128.20,-.709),(129.12,-.653)]
# North of the bend the line in F runs to the right of the tree island.
# Behind it interpolate to the preserved northern route with C1 continuity.
LINE=[(JOIN,ridge.trail(JOIN)),(67.,-4.32),(70.,-3.58),(73.,-2.69),
      (76.,-.55),(79.,1.97),(82.,2.79),(84.,2.828),(86.,2.603),
      (88.,1.898),(90.,.352),(92.,-1.504)]+CENTRES+[(130.,-.467)]
PATH=CubicSpline(*zip(*LINE),bc_type=((1,(ridge.trail(JOIN+.001)-ridge.trail(JOIN-.001))*500),
                                       (1,.255)))


def trail(d):
    return ridge.trail(d) if d<JOIN else float(PATH(min(130.,d)))


def crown(d):
    return CROWN.get(d,ridge.height(d))


def grade(d):
    a=int(d//2)*2
    t=(d-a)*.5
    return crown(a)*(1-t)+crown(a+2)*t


def floor(d):
    a=int(d//2)*2
    return ridge.height(a)+(ridge.height(a+2)-ridge.height(a))*(d-a)*.5


def step(d):
    return grade(d)+(.055 if d<97.7 else float(np.interp(
        d,[97.7,116.,128.1,129.3,130.],[.055,.047,.038,.035,.024])))


def arcs(p,offset=0.,count=18):
    """External tangents to three non-concentric circular fillets."""
    c=np.asarray(p[:9],float).reshape(3,3)
    v,r=c[:,:2],c[:,2]
    delta=np.roll(v,-1,axis=0)-v
    lengths=np.linalg.norm(delta,axis=1)
    require(min(r)>offset and np.all(abs(r-np.roll(r,-1))<lengths),'tangent arc')
    alpha=np.arctan2(delta[:,1],delta[:,0])-np.arccos((r-np.roll(r,-1))/lengths)
    start=np.roll(alpha,1)
    sweep=(alpha-start)%(2*np.pi)
    require(abs(sweep.sum()-2*np.pi)<1e-8 and np.all(sweep<np.pi),'convex arcs')
    theta=start[:,None]+sweep[:,None]*np.linspace(0.,1.,count)
    xy=v[:,None,:]+(r[:,None,None]-offset)*np.stack([np.cos(theta),np.sin(theta)],axis=2)
    return xy.reshape(-1,2)[::-1]*[1.,-1.]


def ceiling(p,x,y):
    c=np.asarray(p[:9],float).reshape(3,3)
    u,d=c.mean(0)[:2]
    return p[9]+(-y-d)*p[10]+(x-u)*p[11]


def island(bed,offset=0.):
    return arcs(np.ravel(bed[:3]),offset,14)


def tops():
    return [grade(row[-2])+row[-1] for row in BEDS]


def rim(j,y):
    bed=BEDS[j]
    return grade(bed[-2])+bed[-1]+(y+bed[-2])*SLOPES[j]


def stations():
    # Integral of speed in plan. Keep the first point clear of the last
    # original step, whose centre is 63.601 m and south edge is 63.868 m.
    d=np.linspace(JOIN,CENTRES[0][0],2001)
    x=PATH(d)
    dist=np.r_[0.,np.cumsum(np.hypot(np.diff(d),np.diff(x)))]
    size=round((dist[-1]-.41)/.729)
    lead=np.interp(np.linspace(.41,dist[-1],size+1)[:-1],dist,d)
    return np.r_[lead,[k[0] for k in CENTRES]]


def path_stones():
    centres=stations()
    blocks=[]
    for d in centres:
        x=trail(d)
        a=atan2(float(PATH(d,1)),1.)
        w=float(np.interp(d,[64,67,92,102,108,116,128],[1.954,1.66,1.53,1.58,1.62,1.69,1.73]))
        l=float(np.interp(d,[64,92,98,105,109,116,126],[.50,.423,.433,.53,.597,.641,.661]))
        # Align the long edge with the normal to the walking line.
        left=blocks[-1][3] if blocks else None
        for _ in range(60):
            xy=rect(x,-d,w,l,a)
            p=sh.Polygon(xy)
            if (left is None or left.distance(p)>.072) and p.bounds[2]<3.793:break
            if p.bounds[2]>=3.793:w-=.018
            elif left is not None:
                # Shorten the slab at tight joints. Keep the
                # measured centre and avoid interpenetration at turns.
                l-=.009
        require(l>.257 and w>1.28 and (left is None or left.distance(p)>.071),
                ('stone overlap',d,w,l))
        blocks.append((d,w,l,p))
    return blocks
