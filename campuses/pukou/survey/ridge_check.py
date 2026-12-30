"""On-mesh check of both downhill runs and three continuous landings."""
from pathlib import Path
from hashlib import sha256
import argparse
import sys
import json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import solid,profile
from hill_check import stairs,floor
from frame import dump
import ridge as r


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    report=dict(sha256=sha256(path.read_bytes()).hexdigest())
    body=[]
    earth=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for part in scene["parts"]:
            name=part["name"]
            if part["group"] not in ("land","woodway","hill","verge") or part["instances"]:continue
            k=part["key"]
            v=data[k+"v"].astype(float)
            f=data[k+"f"]
            if name in ("woodway_walk","woodway_flight"):
                report[name]=solid(name,v,f)
            t=v[f]
            lo,hi=t[:,:,:2].min(axis=1),t[:,:,:2].max(axis=1)
            t=t[(lo[:,0]<-247.)&(hi[:,0]>-287.)&(lo[:,1]<-150.)&(hi[:,1]>-199.)]
            body.append(t)
            if name in ("land_terrain","hill_rise","woodway_bank"):earth.append(t)
    tri=np.concatenate(body)
    soil=np.concatenate(earth)
    report["runs"]=[stairs(tri,f) for f in r.FLIGHTS]
    decks={}
    probe=[]
    for label in r.DECKS:
        xyz,right=r.strip(label)
        xy=np.array([p[:2]+w*d for p,d in zip(xyz[1:-1],right[1:-1])
                               for w in np.linspace(-.907,.907,49)])
        z=np.array([r.height(x,y) for x,y in xy])
        if not np.isfinite(z).all():raise ValueError("Missing deck "+label)
        # The first row meets the top paving at an angle and the bottom
        # deck intersects the road proper. Include both in the check.
        decks[label]=floor(tri,xy,z,label,.017)
        probe.extend(xy)
    report["decks"]=decks
    for f in r.FLIGHTS:
        for t in np.arange(.008,sum(f[5]),.049):
            for w in np.linspace(-1.51,1.51,23):
                probe.append(np.array(f[:2])+[t*r.S+w*r.C,t*r.C-w*r.S])
    xy=np.array(probe)
    z=np.array([r.height(*p) for p in xy])
    dz=z-profile(soil,xy,False)
    report["soil"]=dict(samples=len(xy),min_m=round(float(min(dz)),5),max_m=round(float(max(dz)),5))
    if min(dz)<.018 or max(dz)>.86:
        raise ValueError(("Subgrade",report["soil"],xy[dz.argmin()],xy[dz.argmax()]))
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    data=check(args.model)
    dump(args.output,data)
    print(data)
