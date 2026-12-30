"""Two fan palms on the gym island. Fit three optical readings per tree.

Both photographs of the aisle see the same pair. Solve in the survey
frame with the old cameras fixed. The crown centroid is an estimate
on the stem axis and the crop magnifications affect the uncertainties.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(1,str(Path(__file__).resolve().parents[1]/"models"))
from backcourt_fit import crop
from platform_fit import camera_matrix,project,backproject
from banks_fit import stats
from frame import dump
from press_fit import EYES
import fieldgarden
import gables
import press

AIR=crop(gables.GYM,"front",8448,5632,6656,1.)
EYE=crop(fieldgarden.EYE,"front",2560,1244/.68,1024,.68*2.07)
G=camera_matrix(*AIR)
R=camera_matrix(*EYE)
SOIL=fieldgarden.SOIL
TOP=fieldgarden.RIM
# At west and east, the stones at the south end are clear. The
# north-east return is hidden in 3_f. Do not fit that point.
BED=np.array([(416,744),(614,1155),(919,1161)])
# Rows south then north. Scale multiplies the whole palm.
LEGACY=np.array([[-369.429308,200.34408,1.],[-369.429308,204.07085,.86]])


# Use the actual extremal leaf on each view. A vertical line to the
# highest vertex biases the nadir view. Convex vertices suffice for a
# positive-depth projection, and leave the fitting cost small.
def foliage(legacy):
    from scipy.spatial import ConvexHull
    from ridge_green_check import world
    from forms import Part
    from gym_planter import tree
    from training import fan
    p=Part("gym","palm",0)
    (fan if legacy else tree)(p)
    a=np.array(p.vertices)
    v=a[ConvexHull(a).vertices]
    return [world(v,(0.,0.,0.,yaw,1.)) for yaw in (0.,.81)]


def readings(positions,height,crowns):
    uv=np.array([(x,y,height+s*h) for x,y,s in positions for h in (0.,3.593)])
    a=project(G,uv)
    r=project(R,uv)
    b=project(EYES[1],uv)-press.BIAS[:2]
    points=[c*s+[x,y,height] for (x,y,s),c in zip(positions,crowns)]
    def hi(cam):
        return np.array([project(cam,p)[:,1].min() for p in points])
    return dict(air_crown=a[[1,3]]-[(601,746),(545,558)],
                air_top=hi(G)-[647,453],
                rear_crown=b[[1,3]]-[(550,303),(444,283)],
                rear_top=hi(EYES[1])-press.BIAS[1]-[257,238],
                roots=r[[0,2]]-[(232,345),(254,345)],
                high=hi(R)-[76,53],
                centre=r[[1,3],0]-[245,255])


def cost(v,crowns):
    # Different original resolutions and different occlusions. The two
    # visible bottom segments constrain the trunk separation much better
    # than the height at which grass hides the base.
    err=readings(v.reshape(-1,3),SOIL,crowns)
    x,y,_,u,w,_=v
    return np.concatenate([*[a.ravel()/s for a,s in zip(err.values(),(25,25,17,18,22,17,22))],
                           err["roots"][:,0]/4.,
                           [(x-u)*1.7,(x+369.626)*1.6,(u+369.626)*1.6,
                            (y-201.32)*1.3,(w-204.42)*1.6]])


def fit():
    crowns=foliage(False)
    res=least_squares(cost,LEGACY.ravel(),args=(crowns,))
    if not res.success:raise ValueError(res.message)
    v=res.x.reshape(-1,3)
    if np.max(abs(v-np.array(fieldgarden.PAIR)))>.0002:raise ValueError(("Palm position",v))
    def report(a,z,cloud):
        data=readings(a,z,cloud)
        return {k:stats(np.linalg.norm(d,axis=1) if d.ndim==2 else d) for k,d in data.items()}
    pts=backproject(*AIR,BED,2,TOP)
    u,y,w,b=fieldgarden.FLOWER
    verts=[(u,b,TOP),(u,y,TOP),(w,y,TOP)]
    d=project(G,verts)-BED
    return dict(rim_m=pts.tolist(),rim_error_px=d.tolist(),solution=v.tolist(),
                before_px=report(LEGACY,3.591,foliage(True)),after_px=report(fieldgarden.PAIR,SOIL,crowns))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    a=fit()
    print(a)
    dump(ap.parse_args().out,a)
