"""Inspect the actual mesh at and between two fitted camera positions."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import solid,profile
from plaza_check import sample
from frame import dump
import kongzi as k
import orchard


def grid(ts,ws):
    frames=np.stack([np.stack(k.frame(t)) for t in ts])
    return (frames[:,0,None,:]+np.array(ws)[None,:,None]*frames[:,2,None,:]).reshape(-1,2)


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    ans=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    names=[m["name"] for m in scene["materials"]]
    data={}
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for part in scene["parts"]:
            tag,u=part["name"],part["key"]
            if tag in ("kongzi_stone","kongzi_rockwork"):
                ans[tag]=solid(tag,src[u+"v"].astype(float),src[u+"f"])
            if tag not in ("land_tracks","land_terrain","land_marks","land_walkways"):continue
            a=src[u+"v"].astype(float)[src[u+"f"]]
            lo,hi=a[:,:,:2].min(1),a[:,:,:2].max(1)
            keep=(lo[:,0]<-180.)&(hi[:,0]>-416.)&(hi[:,1]>-335.)&(lo[:,1]<-297.)
            data[tag]=a[keep]
            for m in ("asphalt","yellow","paint"):
                m0=keep&(src[u+"m"]==names.index(m))
                if m0.any():data[m]=a[m0]
    pavement=data["asphalt"]
    times=np.linspace(-120.,101.,2369)
    pos=grid(times,[-3.38,-2.,-.451,0.,1.621,2.932,3.436])
    base=profile(data["land_terrain"],pos,False)
    road=sample(pavement,pos,base+k.THICK,"carriageway",.0002)
    axis=road[3::7]
    ans["road"]=dict(samples=len(road),max_error_mm=round(float(np.max(abs(road-base-k.THICK)))*1e3,4),
                     max_slope=round(float(max(abs(np.diff(axis)/np.diff(times)))),4))
    for mat,px in [
        ("yellow",grid(np.ravel([k.FIRST+i*k.PITCH+np.linspace(-k.DASH+.03,-.03,50)
                                 for i in k.STROKES]),[-.047,0.,.047])),
        ("paint",np.vstack((grid(np.linspace(-24.,10.,371),[-3.488,3.488]),
                            grid(np.linspace(26.,75.,411),[-3.488,3.488]))))]:
        base=profile(pavement,px,False)
        top=sample(data[mat],px,base+.0036,mat,.0001)
        ans[mat]=dict(samples=len(px),range_mm=np.round([min(top-base)*1e3,max(top-base)*1e3],4).tolist())
    x,y,z=orchard.KONGZI[:3]
    height=z-profile(pavement,np.array([[x,-y]]),False)[0]
    if abs(height-1.595)>.012:raise ValueError(("height at 2-14",height))
    ans["eye_m"]=round(float(height),4)
    # Trace the actual transition between the art path and the road.
    y=np.linspace(-332.,-318.123,318)
    xy=np.column_stack([-.0111*(-y-318.124)-325.44,y])
    dz=profile(np.concatenate([pavement,data["land_walkways"]]),xy,False)
    if not np.isfinite(dz).all() or max(abs(np.diff(dz)))>.052:
        raise ValueError("ArtNorth pavement discontinuity")
    ans["art_north"]=dict(samples=len(dz),max_jump_mm=round(float(max(abs(np.diff(dz))))*1e3,4))
    return ans


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    report=check(args.model)
    dump(args.output,report)
    print(report)
