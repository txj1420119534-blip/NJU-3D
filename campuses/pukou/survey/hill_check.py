"""Physical stairs, inclined flagstone seams and diagonal passage.

The downward tests use upper faces from meshes.npz, including the rocks
and terrain, not the eye curve or a collision proxy. Dimensions refer to
the design coordinates. No claim to as-built accuracy is intended.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import solid
from plaza_check import sample
from dining_check import opened
import century as c
import hill as h


def floor(t,xy,expected,name,limit=.009):
    z=sample(t,xy,expected,name,limit)
    return dict(samples=len(xy),maximum_error_m=round(float(np.max(abs(z-expected))),6))


def stairs(t,f):
    xy=[]
    goal=[]
    for i,start in enumerate(h.edge(f)[:-1]):
        for dt in (-.075,.075):
            for offset in np.linspace(-f[6]+.119,f[6]-.119,53):
                xy.append(h.point(f,start+dt,offset))
                goal.append(f[2]+(i+(dt>0))*f[4])
    xy=np.array(xy)
    z=sample(t,xy,goal,"stair")
    dz=np.diff(z.reshape(-1,2,53),axis=1)
    if max(abs(dz.ravel()-f[4]))>.011:raise ValueError("Review the stone nosings")
    return dict(risers=len(f[5]),samples=len(xy),min_m=round(float(dz.min()),6),
                max_m=round(float(dz.max()),6),side_margin_m=.119)


def paving(t):
    stats={}
    for key,(width,_) in h.TRACKS.items():
        pts,right=h.ribbon(key)
        # Test the tread width on every interior cross section.
        xy=np.array([a[:2]+u*r for a,r in zip(pts[1:-1],right[1:-1])
                                for u in np.linspace(-width*.423,width*.423,19)])
        target=[h.height(x,y) for x,y in xy]
        if any(z is None for z in target):raise ValueError("Missing path surface "+key)
        stats[key]=floor(t,xy,np.asarray(target),key,.014)
    xy=np.array([(x,y) for x in np.linspace(-295.7,-292.24,60)
                       for y in np.linspace(-215.61,-211.59,70) if h.join_height(x,y) is not None])
    goal=np.array([h.join_height(*a) for a in xy])
    stats["junction"]=floor(t,xy,goal,"junction")
    x,y=h.JOIN[:2]
    edge=h.junction()
    a,b=edge[:,:2]-[x,y],np.roll(edge[:,:2],-1,axis=0)-[x,y]
    normal=np.cross(edge-h.JOIN,np.roll(edge,-1,axis=0)-h.JOIN)
    if np.min(a[:,0]*b[:,1]-a[:,1]*b[:,0])<=0:raise ValueError("Folded junction")
    grade=np.linalg.norm(normal[:,:2],axis=1)/normal[:,2]
    if grade.max()>.324:raise ValueError(("Excess crossfall at fork",grade))
    stats["max_junction_gradient"]=round(float(grade.max()),5)
    return stats


def clearance(f,t):
    # A 0.69 m channel from inside the return into the second pavilion.
    diagonal=np.array([c.place(u+v,-u+v) for u in np.linspace(.316,2.731,193)
                       for v in np.linspace(-.244,.244,31)])
    entrance=np.array([c.place(u,v) for u in np.linspace(.367,c.R+.083,96)
                       for v in np.linspace(-.067,.975,50)])
    report={}
    for name,xy in (("diagonal",diagonal),("return",entrance)):
        r=floor(f,xy,c.DECK,name,.003)
        r.update(opened(t,xy,c.DECK,name,2.37))
        report[name]=r
    return report


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    meta=scene["metadata"]["hill"]
    if any(meta[k]!=v for k,v in json.loads(json.dumps(h.guide())).items()):
        raise ValueError("Out-of-date hill or motion surface")
    stats=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    crop=[]
    building=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"] not in ("hill","century","land") or p["instances"]:continue
            k=p["key"]
            v=src[k+"v"].astype(float)
            f=src[k+"f"]
            if p["name"] in ("hill_steps","hill_trail"):
                stats[p["name"]]=solid(p["name"],v,f)
            t=v[f]
            if p["group"]=="century":
                building.append(t)
                # The masonry above the platform is checked for headroom.
                t=t[t[:,:,2].max(1)<c.DECK+.017]
            keep=((t[:,:,0].min(1)<-284.)&(t[:,:,0].max(1)>-317.)&
                  (t[:,:,1].min(1)<-192.)&(t[:,:,1].max(1)>-225.))
            crop.append(t[keep])
    near=np.concatenate(crop)
    stats.update(stairs={k:stairs(near,f) for k,f in zip(("west","east","porch"),h.FLIGHTS)},
                 flags=paving(near),opening=clearance(near,np.concatenate(building)))
    return stats


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    record=check(args.model)
    dump(args.report,record)
    print(record)
