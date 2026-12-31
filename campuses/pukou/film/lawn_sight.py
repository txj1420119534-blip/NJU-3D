"""Check the same rays from 1-05 before and after replanting the lawn."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"film"),str(root)]
from framing import probes,HEIGHT,WIDTH
from platform_fit import backproject
from monument_check import profile
import yu
import yu_drive as d
import yu_lawn as t


def paint(engine,model,s):
    # Sample the row in the direction of the seats, excluding the clear
    # roadway. For each position count early foliage on the actual ray.
    eye=yu.campus(yu.PARK)
    eye=(eye[0],-eye[1],eye[2])
    def points():
        for u,v,j in d.BICYCLES:
            if j:continue
            for du in (-.197,0.,.197):
                for dv in (-.606,0.,.615):
                    for h in (.44,.89):
                        x,y=yu.world(u+du,v+dv)
                        yield ("bay","seat",eye,(x,y,d.ROAD+h),22.)
    rows=list(points())
    if len(rows)!=216:raise ValueError("Missing cycle positions")
    with tempfile.TemporaryDirectory() as tmp:
        _,depth,indices=probes(engine,model/"scene.pk4",rows,Path(tmp))
    distance=np.linalg.norm(np.array([q[3] for q in rows])-eye,axis=1)
    ids=indices[:,HEIGHT//2,WIDTH//2]
    plants=np.array([q["style"]=="leaf" or q["name"].startswith("trunk_") or
                     q["name"] in ("bark","whitewash") for q in s["materials"]]+[False])
    early=depth[:,HEIGHT//2,WIDTH//2]<distance-1.35
    return dict(rays=len(ids),foliage=int((early&plants[ids]).sum()),
                other=int((early&~plants[ids]).sum()))


def verify(engine,model):
    raw=(model/"scene.json").read_bytes()
    s=json.loads(raw)
    parts={p["name"]:p for p in s["parts"]}
    before=t.KEY not in s["assets"]
    with np.load(model/"meshes.npz",allow_pickle=False) as packed:
        def xyz(name):
            key=parts[name]["key"]
            return packed[key+"v"][packed[key+"f"]].astype(float)
        g=xyz("land_terrain")
        a,b=g.min(1),g.max(1)
        g=g[(a[:,0]<120.)&(b[:,0]>30.)&(a[:,1]<-298.)&(b[:,1]>-390.)]
        def ground(xy):
            z=profile(g,xy,False)
            if not np.isfinite(z).all():raise ValueError("Outside terrain")
            return z
        uv=np.array([p[:2] for p in t.TOPS])
        xy=np.array([p[3:5] for p in t.TOPS])
        dz=np.array([p[2] for p in t.TOPS])
        def pick(top):
            z=np.full(len(uv),-4.9)
            for _ in range(10):
                q=backproject(yu.PARK,"floor",(256.,256.,256.),uv,2,
                              (z+top-yu.Z)[:,None])
                k=np.array([yu.world(u,v) for u,v,_ in q])
                z=ground(k)
            return k
        observed=pick(dz)
        error=np.linalg.norm(observed-xy,axis=1)
        sensitive=np.linalg.norm(pick(dz+2.)-observed,axis=1)
        # Preserve image observations separately from the inferred stems.
        report=dict(scene_sha256=sha256(raw).hexdigest(),before=before,
                    inferred_xy_m=observed.round(3).tolist(),
                    model_offset_m=error.round(3).tolist(),
                    max_displacement_for_two_m=round(float(max(sensitive)),3))
        if not before:
            if s["metadata"]["terrain_step"]==4 and max(error)>.11:
                raise ValueError(("Check crown locations",error))
            stock=np.array([q[:3] for k,p in parts.items() if p["group"]==t.KEY
                            for q in p["instances"]],float)
            count=sum(int(p[5]>0) for p in t.TOPS)+len(t.EDGES)
            if len(stock)!=count:raise ValueError(("Plant count",len(stock)))
            z=ground(stock[:,:2])
            diff=max(abs(stock[:,2]-z))
            if diff>.0003:raise ValueError(("Bases",diff))
            leftover=[q for p in parts.values() for q in p["instances"]
                      if p["group"] in ("grove","garden","copse") and t.within(*q[:2])]
            if leftover:raise ValueError(("Grove remains",leftover[:3]))
            stripe=xyz(t.KEY+"_sward")
            c=stripe.mean(axis=1)
            lifts=c[:,2]-ground(c[:,:2])
            if max(np.minimum(abs(lifts-.009),abs(lifts-.005)))>.0001:
                raise ValueError(("Sward",lifts.min(),lifts.max()))
            tops=xyz(t.KEY+"_plates")
            pts=xy[dz==0.]
            lids=profile(tops,pts,False)-ground(pts)
            if not np.isfinite(lids).all() or max(abs(lids-.062))>.0001:
                raise ValueError(("Lids",lids))
            report.update(stems=len(z),base_error_mm=round(1000*float(diff),5),
                          triangles=len(c),lids_m=lids.round(6).tolist())
    report.update(paint(engine,model,s))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("engine","model","out"):p.add_argument(k,type=Path)
    a=p.parse_args()
    data=verify(a.engine,a.model)
    with a.out.open("x") as f:json.dump(data,f,indent=2,allow_nan=False)
    print({k:v for k,v in data.items() if k!="inferred_xy_m"})
