"""Local registration of the roofs north of the teaching plaza.

Images from NJU's multi-resolution VR. See notes/octagon.md for pixel
coordinates in the cropped views, controls, assumptions and withheld tests.
This local fit must not replace the dormitory camera in gables.py.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import gables
import octagon
import plaza as s
from platform_fit import backproject,project,camera_matrix

# Same 2-07 camera in three windows. Intrinsics cx,cy,f after crops.
EAST=(231.132,-685.7664,1756.3392)
WIDE=(230.4,640.,844.8)
DETAIL=(2+640*794/3584,)*2+(4224*794/3584,)
ROOF_LEVEL=6.4
# 1-11 front, controls independent of 2-07.
AIR=[(120,504),(511,524),(639,480),(573,450),(606,446),(600,405),
     (576,402),(641,373),(723,371),(755,393),(716,407),(858,469),
     (883,493),(907,498),(796,500),(498,594),(629,600)]
# 2-07 right, A block clockwise from its southeast corner.
FRONT=[(1106,76),(1231,222),(1116,216),(1168,283),(1030,269),(840,192),
       (775,224),(714,198),(488,188),(319,181),(124,121),(158,43),
       (343,46),(429,51),(713,63),(805,65),(828,113),(731,116)]
# 2-07 nadir. Southern wing, northern wing and the bridge ends.
SOUTH=[(457,1321),(1072,1385),(403,1354),(329,1346)]
NORTH=[(281,483),(872,545),(436,200),(1056,269),(299,356),(362,362)]
BRIDGES=[(435,520),(490,525),(416,1188),(470,1194)]
EDGE=33.821
SWING=17.879
NWING=14.65
TARGET=np.array([[s.NORTH_WALL,-56.82],[s.NORTH_WALL,-35.325],[26.45,-35.325],
                 [26.45,-28.73],[EDGE,-28.54],[42.01,-37.53],[48.54,-32.348],[50.,-35.35]])

ROOF=[(341,288),(291,224),(231,216),(166,267),(161,329),(209,393),(205,449),(265,455),(329,403),(392,353)]
NE=[(402,239),(468,185),(529,191),(579,253),(574,315),(503,367),(442,414),(392,353),(341,288)]
SE=[(441,413),(508,367),(565,375),(558,427),(610,491),(605,550),(542,602),(482,595),(430,529),(379,464)]
SW=[(329,403),(267,454),(200,502),(194,563),(244,630),(306,636),(369,579),(430,529),(379,464)]
SKY=[(329,403),(392,353),(442,414),(379,464)]
CELL=octagon.CELL
PICK=[
    (SKY,[(0,1),(1,0),(0,-1),(-1,0)]),
    (ROOF,CELL),
    (NE,[(3,0),(4,-1),(4,-2),(3,-3),(2,-3),(1,-2),(0,-1),(1,0),(2,1)]),
    (SE,[(0,-1),(1,-2),(1,-3),(0,-3),(-1,-4),(-2,-4),(-3,-3),(-3,-2),(-2,-1),(-1,0)]),
    (SW,[(0,1),(-1,2),(-2,3),(-3,3),(-4,2),(-4,1),(-3,0),(-2,-1),(-1,0)])]


def local(camera,dims,points,z,face="floor"):
    xyz=backproject(camera,face,dims,points,2,z+s.Z)
    return np.asarray([s.local(x,y) for x,y,_ in xyz])


def pose(x):
    return np.array(gables.OCTAGON)+np.asarray(x)*[1,-1,1,1,1,1]


def roof(x):
    cam=pose(x)
    front=local(cam,EAST,FRONT,8.136,"right")
    south=local(cam,WIDE,SOUTH,SWING)
    north=local(cam,WIDE,NORTH,NWING)
    bridge=local(cam,WIDE,BRIDGES,ROOF_LEVEL)
    return front,south,north,bridge


def residual(x):
    # All uncertainties are weights for the local solution. No geodetic datum
    # or external map is moved. Allow more error on the far return of A.
    a,b,t,yaw,p,r=x
    front,q,u,v=roof(x)
    errors=list(((front[:8]-TARGET)/[.42,.57]).ravel())
    errors.extend((front[11:16,1]+56.82)/.85)
    errors.extend((q[:2,0]-EDGE)/.435)
    errors.extend((u[[0,2],0]-u[[1,3],0])/.103)
    errors.extend([(q[0,0]-q[1,0])/.091,(v[3,0]-EDGE)/.45,(v[0,0]-u[0,0])/.74])
    errors.extend(np.array([yaw,p,r])/[1.2,.41,.31])
    errors.append((q[3,1]-74.21)/1.92)
    return np.asarray(errors)


def rms(values):
    return float(np.sqrt(np.mean(np.square(values))))


def lattice(cam,z):
    # Merge vertices observed more than once along common ridges. Exclude
    # the south-west eave from the reported predictive fit, then include
    # those corners when computing the complete model.
    unique={}
    for picks,code in PICK:
        for p,q in zip(picks,code,strict=True):
            unique.setdefault(q,[]).append(p)
    samples=np.array([np.mean(w,axis=0) for w in unique.values()])
    coords=local(cam,DETAIL,samples,z)
    codes=np.array(list(unique))
    def solve(use):
        c,w=codes[use],coords[use]
        delta=c-c.mean(axis=0)
        k=float(np.sum((w-w.mean(axis=0))*delta)/np.sum(delta**2))
        origin=(w-k*c).mean(axis=0)
        return origin,k,origin+k*codes
    leftout=np.array([v in PICK[-1][1][1:-2] for v in unique])
    _,_,q=solve(~leftout)
    o,k,p=solve(np.ones(len(coords),dtype=bool))
    projected=project(camera_matrix(cam,"floor",DETAIL),[s.world(*row,z) for row in p])
    return dict(plane=z,n=len(codes),origin=o.tolist(),step=k,
                plan_rms_m=rms(np.linalg.norm(coords-p,axis=1)),
                plan_max_m=float(np.max(np.linalg.norm(coords-p,axis=1))),
                pixel_rms=rms(np.linalg.norm(samples-projected,axis=1)),
                omitted_sw=int(leftout.sum()),
                omitted_sw_rms_m=rms(np.linalg.norm((coords-q)[leftout],axis=1)))


def report():
    result=least_squares(residual,np.zeros(6),loss="soft_l1",f_scale=2.)
    if not result.success:
        raise RuntimeError(result.message)
    x=result.x
    cam=pose(x)
    front,q,u,v=roof(x)
    air=backproject(s.AIR,"right",(528,272,528),AIR,2,8.136)[:,:2]
    fits=[lattice(cam,z) for z in (5.91,ROOF_LEVEL,7.14)]
    return dict(before=list(gables.OCTAGON),after=cam.tolist(),delta_xyz_degrees=x.tolist(),
                old_south_u=roof(np.zeros(6))[-1][2:,0].tolist(),
                entrance_rms_m=rms(np.linalg.norm(front[:8]-TARGET,axis=1)),
                east=front.tolist(),air=air.tolist(),south=q.tolist(),north=u.tolist(),
                bridges=v.tolist(),grid=fits)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    out=ap.parse_args().output
    data=report()
    with out.open("x") as f:
        json.dump(data,f,indent=2)
    grid=data["grid"][1]
    print("Local estimate",data["after"],grid)
    if (max(abs(np.array(data["after"])-octagon.AIR))>.001
        or max(abs(np.array(grid["origin"])-[octagon.U,octagon.V]))>.001
        or abs(grid["step"]-octagon.M)>.001 or grid["omitted_sw_rms_m"]>.26):
        raise SystemExit("Review local fit against the registered octagon")
