"""Read back the lane and the concrete apron at the basketball hill."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import sentry_site as q


def roadway(earth,road,edge,yard):
    yy=np.arange(90.,q.TURN[1]-.095,.05)
    xx=np.interp(yy,*np.array(q.WAY).T[::-1])
    tracks=[]
    for w in [-2.94,-1.472,0.,1.472,2.94]:
        xy=np.c_[xx+w,yy]
        road_z=profile(road,xy,False)
        dirt_z=profile(earth,xy,False)
        trim=profile(edge,xy,False)
        if not np.isfinite([road_z,dirt_z]).all():raise ValueError("Break in road")
        if abs(road_z-dirt_z-q.APRON).max()>.001:raise ValueError(("Road relief",w))
        if np.any(trim>road_z+.009):raise ValueError(("Curb across road",w,xy[trim>road_z+.009][:2]))
        slope=abs(np.diff(road_z)/np.diff(yy))
        if max(slope)>.105:raise ValueError(("Longitudinal grade",w,max(slope)))
        start=yy>136.
        if np.diff(road_z[start]).max()>.00015:raise ValueError("Hollow on forecourt approach")
        tracks.append(dict(offset=w,peak=float(max(slope)),north=float(max(slope[start[:-1]])),
                           at=float(yy[np.argmax(slope)])))
    offsets=q.THROAT+np.linspace(-3.31,3.31,333)
    def near(d):return np.column_stack(q.world(offsets,q.MOUTH+d))
    from_south=profile(road,near(-.004),False)
    from_yard=profile(yard,near(.004),False)
    joint=abs(from_south-from_yard)
    if not np.isfinite(joint).all() or max(joint)>.0003:raise ValueError(("Joint",max(joint)))
    # Sample the ground below the slab, including the plateau corners.
    u,v=np.mgrid[-30.69:-.62:.153,-9.821:24.72:.148]
    xy=np.column_stack(q.world(u.ravel(),v.ravel()))
    surface=profile(yard,xy,False)
    valid=np.isfinite(surface)
    if valid.sum()<39000:raise ValueError("Insufficient paving")
    residual=abs(surface[valid]-q.patio(v.ravel()[valid]))
    clear=surface[valid]-profile(earth,xy[valid],False)
    if residual.max()>.0002 or clear.min()<.021 or not np.isfinite(clear).all():
        raise ValueError(("Apron",clear.min(),residual.max()))
    print("Xishan",len(yy)*len(tracks),max(r["peak"] for r in tracks),
          "last",max(r["north"] for r in tracks),"joint",max(joint),"yard",sum(valid),min(clear))
    return dict(samples=len(yy)*len(tracks),tracks=tracks,seam_samples=len(joint),
                seam_m=float(max(joint)),patio_samples=int(sum(valid)),min_clearance_m=float(min(clear)),
                levelling_m=float(residual.max()))


def audit(model):
    scene=json.loads((model/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    data=np.load(model/"meshes.npz")
    def solid(name):
        k=parts[name]["key"]
        t=data[k+"v"].astype(float)[data[k+"f"]]
        if name.startswith("land_"):
            x,y,z=t.transpose(2,0,1)
            t=t[(x.min(1)<-455)&(x.max(1)>-530)&(y.max(1)>82)&(y.min(1)<276)]
        return t
    arms=[a for a in scene["lanes"] if a["name"]=="西山路"]
    if len(arms)!=1 or not np.allclose(arms[0]["points"],q.WAY,rtol=0.,atol=.0001):
        raise ValueError("Missing road geometry")
    earth=solid("land_terrain")
    road=solid("land_tracks")
    marks=solid("land_marks")
    patio=solid("xishan_yard")
    report=dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest())
    report["road"]=roadway(earth,road,marks,patio)
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    dump(a.out,audit(a.model))
