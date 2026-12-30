"""Test the built paving under the centre and both feet of every lawn track."""
from pathlib import Path
from hashlib import sha256
import argparse
import sys
import json
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile,solid
from plaza_check import sample
import meadow as m


def check(model,walks):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    camera=json.loads(walks.read_text())
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),
                walks_sha256=sha256(walks.read_bytes()).hexdigest())
    data={}
    tiles=[]
    material=[p["name"] for p in scene["materials"]]
    with np.load(model/"meshes.npz",allow_pickle=False) as store:
        for p in scene["parts"]:
            name,key=p["name"],p["key"]
            if name not in ("land_terrain","land_walkways","land_tracks") and p["group"]!="meadow":continue
            verts=store[key+"v"].astype(float)
            faces=store[key+"f"]
            if name in ("meadow_planters","meadow_seating"):
                report[name]=solid(name,verts,faces)
            t=verts[faces]
            lo,hi=t[:,:,:2].min(1),t[:,:,:2].max(1)
            near=(hi[:,0]>-424.)&(lo[:,0]<-277.)&(hi[:,1]>-321.)&(lo[:,1]<-188.)
            if not near.any():continue
            data[name]=t[near]
            if name=="land_walkways":
                data["fill"]=t[near&(store[key+"m"]==material.index("hex_fill"))]
            if name.endswith(("_hex","_flowers")):
                tiles.append(t)
                if name.endswith("_flowers"):
                    mat=store[key+"m"]
                    data[name+"_core"]=t[mat==material.index("hex_key")]
    paving=np.concatenate([data[k] for k in ("fill","land_tracks","land_walkways")])
    support=data["land_terrain"]
    all_tiles=np.concatenate(tiles)
    # Use centroids rather than nominal hex vertices. The edge of a
    # terrain triangle can pass beneath the middle of a single brick.
    centres=all_tiles.mean(1)
    base=profile(data["fill"],centres[:,:2],False)
    err=centres[:,2]-base
    if not np.isfinite(err).all():
        raise ValueError(("Unsupported paver",centres[np.argmax(err)],sum(~np.isfinite(err))))
    report["paver"]=dict(faces=len(all_tiles),min_mm=round(float(min(err))*1e3,4),
        max_mm=round(float(max(err))*1e3,4),buried=int(sum(err<=0)),
        highest_xy=centres[err.argmax(),:2].round(3).tolist(),
        lowest_xy=centres[err.argmin(),:2].round(3).tolist())
    for tag,M,keys in [("west",m.WEST_GRID_ROW,m.WEST_GRID),("south",m.SOUTH_GRID_ROW,m.SOUTH_GRID)]:
        xy=np.c_[keys,np.ones(len(keys))]@M
        base=profile(data["fill"],xy,False)
        tile=data["meadow_"+tag+"_flowers_core"]
        z=sample(tile,xy,base+.005,tag+" centre",.006)
        report[tag]=dict(cores=len(z),min_lift_mm=round(float(min(z-base))*1e3,4))
    checks={}
    for row in camera["shots"]:
        k,i,n=row["key"],row["first"],row["count"]
        if not k.startswith("Meadow"):continue
        a=np.array(camera["frames"][i:i+n])[:,:2]
        d=np.gradient(a,axis=0)
        side=d[:,::-1]*[-1.,1.]/np.linalg.norm(d,axis=1)[:,None]
        xy=(a[:,None,:]+side[:,None,:]*np.linspace(-.344,.344,5)[None,:,None]).reshape(-1,2)
        z=profile(paving,xy,False)
        grade=profile(support,xy,False)
        delta=z-grade
        step=abs(np.diff(z.reshape(n,-1),axis=0))
        checks[k]=dict(samples=len(z),distance_m=row["distance"],missing=int(sum(~np.isfinite(delta))),
                       min_lift_mm=round(float(min(delta))*1e3,4),
                       largest_step_mm=round(float(step.max())*1e3,4))
        if not np.isfinite(delta).all() or min(delta)<.034:
            print(k,"inspect",xy[delta<.034][::5][:6],checks[k])
    if len(checks)!=4:raise ValueError("Four lawn tracks required")
    report["paving"]=checks
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("walks",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    results=check(args.model,args.walks)
    print(results)
    q=results["paver"]
    if (q["buried"] or q["min_mm"]<4.95 or q["max_mm"]>5.05 or
            any(row["missing"] or row["min_lift_mm"]<34. for row in results["paving"].values())):
        raise SystemExit("Review hexagons and path coverage")
    dump(args.output,results)
