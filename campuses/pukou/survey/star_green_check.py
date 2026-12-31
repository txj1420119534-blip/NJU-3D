"""P73 planting cross-check. Only camera annotations and geometry are required."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/"survey"),str(HERE/"models"),str(HERE)]
from star_lane_fit import station,light,pairs,readable
from star_lane_check import place
from walks import terrain
from route import terrain_height
from star_verge import surfaces
import aster
import star_lane as a


def observations(grid):
    # Top centres are unstable in an oblique or occluded crown.
    # Keep the residual of the hypothetical vertical segment.
    def measurements(params,readings):
        return [light(grid,params,[marks[:2],marks[2:]]) for marks in readings]
    air=measurements(station(aster.DRONE,(1470,1534),.26),[
        (1149,412,1148,357),(1114,348,1113,303),(1137,308,1130,279),
        (1255,351,1248,55),(894,411,907,143),(466,449,464,399),(528,395,535,229)])
    ramp=measurements(station(aster.AVENUE,(4648,4417),.48),[
        (479,338,477,288),(462,290,460,253),(495,267,495,231),
        (607,293,610,19),(228,326,227,130)])
    lawn=measurements(station(aster.AVENUE,(2580,4924),.47),[
        (792,98,792,56),(850,67,849,0),(793,633,752,465),(670,429,670,403),
        (634,507,635,478),(539,710,539,677),(1003,484,1004,462)])
    x,y=[np.asarray([o["foot"] for o in group]) for group in (air,ramp)]
    return dict(air=air,ramp=ramp,lawn=lawn,pairwise=pairs(x[:5],y))


def verify(root):
    data=json.loads((root/"scene.json").read_text())
    grid=terrain(root,data)
    trace=data["metadata"]["star_crossing"]
    east,west,paths=surfaces()
    # Below eye level also check the actual extent of the leaf sprays,
    # and the ends of the hedges next to the diagonal strip.
    shape=sh.union_all([east,west,*paths,sh.box(-7.28,-83.28,12.28,-65.96),
                        sh.box(-2.61,-95.255,7.609,-83.28),sh.Polygon(trace["walk"]),
                        sh.box(a.CROSS[0],a.CROSS[2],a.CROSS[1],a.CROSS[3])])
    sh.prepare(shape)
    roots=[]
    errors=[]
    total=0
    hits=0
    intrusions=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as source:
        for row in data["parts"]:
            if row["group"]!=a.GARDEN and row["name"]!=a.KEY+"_short_light":continue
            v=source[row["key"]+"v"].astype(float)
            reach=np.linalg.norm(v[:,:2],axis=1).max()
            for instance in row["instances"]:
                x,y,z,angle,s=instance
                gap=sh.Point(x,y).distance(shape)
                roots.append((row["name"],gap,x,y))
                errors.append(abs(terrain_height(grid,x,y)-z))
                if gap>s*reach:continue
                pts=place(v,instance)
                pts=pts[(pts[:,2]-z>.15)&(pts[:,2]-z<2.03)]
                total+=len(pts)
                inside=sh.contains_xy(shape,*pts[:,:2].T)
                if not np.any(inside):continue
                q=pts[inside,:2]
                hits+=len(q)
                depth=sh.distance(sh.points(q),shape.boundary).max()
                intrusions.append((row["name"],x,y,len(q),depth))
    if not roots or not total:raise ValueError("Missing plants or leaves")
    return readable(dict(observations=observations(grid),bases=len(roots),
                         max_ground_error_m=max(errors),closest=min(roots,key=lambda r:r[1]),
                         samples=total,inside=hits,intrusions=intrusions))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    result=verify(args.model)
    with args.out.open("x") as f:json.dump(result,f,allow_nan=False,indent=2)
    print(result.pop("observations")["pairwise"])
    print(result)
    if result["inside"] or result["max_ground_error_m"]>.001 or result["closest"][1]<=0.:
        raise SystemExit("Inspect the planting near the crosswalk")
