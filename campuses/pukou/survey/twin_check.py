"""Physical riser, landing, clearance and finish audit on the exported mesh."""
from math import sin,cos,pi
import json
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import grid
from orchard_check import meshes
from yu_check import sameplane
from monument_check import profile
from frame import dump
import twin as t


def tests():
    yield "bottom",t.LOW,0.
    yield "centre",t.HIGH,0.
    for side in (-1,1):
        yield f"diagonal{side}",(*t.cross(side),t.PAD,12,t.SIDE_WIDTH,*t.HIGH[5:]),side*pi/4
    yield "inner",t.INNER,0.
    for side in (-1,1):
        yield f"return{side}",(side*t.TURN_X,t.TURN_FIRST+t.TURN_WIDTH/2,
                               t.MID,8,t.TURN_WIDTH,*t.RETURN[1:]),-side*pi/2
    yield "storefront",t.SHOP1,pi
    yield "store",t.SHOP2,pi


def frame(v):
    return (v-[t.X,t.Y,0.])@np.array([[t.C,-t.S,0.],[t.S,t.C,0.],[0.,0.,1.]])


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    if scene["metadata"]["twin"]!=json.loads(json.dumps(t.guide())):
        raise ValueError("Inconsistent Shuangtingyuan data")
    items=scene["parts"]
    with np.load(model/"meshes.npz") as data:
        raw,mats=meshes(items,data,"twin")
        street=[]
        for part in items:
            if part["group"]!="land":continue
            k=part["key"]
            f=data[k+"f"]
            xyz=data[k+"v"].astype(float)[f]
            lo,hi=xyz.min(1),xyz.max(1)
            street.append(xyz[(lo[:,0]<-272.)&(hi[:,0]>-315.)&(lo[:,1]<-119.)&(hi[:,1]>-158.)])
    structure={p["name"] for p in items if not p["instances"] and p["group"]=="twin"}
    support=np.concatenate(list(raw.values())+street)
    lo=support.min(1)
    hi=support.max(1)
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),tests={},risers=0,samples=0)

    def walk(name,xy,height,limit=.019):
        # Include trim, furniture and overhead geometry at the point,
        # independent of scene obstacle boxes and nominal navigation Z.
        use=(lo[:,0]<xy[:,0].max())&(hi[:,0]>xy[:,0].min())&(
             lo[:,1]<xy[:,1].max())&(hi[:,1]>xy[:,1].min())
        near=support[use]
        floor=profile(near[near[:,:,2].max(1)<height+.034],xy,False)
        delta=abs(floor-height)
        if not np.isfinite(delta).all() or delta.max()>limit:
            i=delta.argmax()
            raise ValueError((name,xy[i],height,floor[i]))
        above=near[near[:,:,2].min(1)>height+.034]
        head=profile(above,xy,True)-floor if len(above) else np.full(len(xy),np.inf)
        if np.min(head)<1.98:
            j=head.argmin()
            raise ValueError((name,"head",xy[j],floor[j],head[j]))
        report["samples"]+=len(xy)
        return float(delta.max()),min(4.,float(head.min()))

    for name,(u,v,z,n,w,run,rise),yaw in tests():
        margin=.36 if name.startswith("diagonal") else .291
        width=np.linspace(-w*.5+margin,w*.5-margin,71)
        results=[]
        for i in range(n):
            for on in (0,1):
                d=run*i+.061*(1 if on else -1)
                a,b=u+cos(yaw)*width-sin(yaw)*d,v+sin(yaw)*width+cos(yaw)*d
                xy=np.c_[a,b] if name.startswith("store") else np.c_[*t.place(a,b)]
                results.append(walk(f"{name} {i} {on}",xy,z+rise*(i+on)))
        report["risers"]+=n
        report["tests"][name]=dict(risers=n,max_error_m=round(max(e for e,h in results),6),
                    minimum_headroom_up_to_4m=round(min(h for e,h in results),5))
    for name,us,vs,z in [("tiles",(-3.637,3.617),(1.594,6.347),t.PAD),
                          ("under",(-1.937,1.937),(9.274,14.247),t.DECK),
                          ("landing",(-1.407,1.407),(18.332,19.642),t.MID)]:
        q=grid(np.linspace(*us,87),np.linspace(*vs,96))
        e,h=walk(name,np.c_[*t.place(*q.T)],z)
        report["tests"][name]=dict(samples=len(q),max_error_m=round(e,6),
                  minimum_headroom_up_to_4m=round(h,5))
    report["planes"]={}
    for key,conv in [("court",frame),("campus",lambda x:x)]:
        count,hits=sameplane({k:conv(q) for k,q in raw.items() if k in structure},mats)
        report["planes"][key]=count
        if hits:raise ValueError(("coplanar",len(hits),hits[:2]))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for x in ("model","out"):parser.add_argument(x,type=Path)
    args=parser.parse_args()
    report=check(args.model)
    dump(args.out,report)
    print(report)
