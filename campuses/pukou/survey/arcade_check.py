"""Independent checks on the western outdoor stair and two shopping levels."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np
from shapely import Point,Polygon,points,contains
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orchard_check import meshes
from dining_check import grid
from monument_check import profile
from frame import dump
import arcade as a
import laneway as l


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    items=scene["parts"]
    out=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        parts,mat=meshes(items,data,"westmarket")
        # Include the same obstructions after reassigning the attached
        # storefronts and roof equipment to their load-bearing block.
        extra={"twin_"+s for s in ("lane_shops","upper_shops","barrel_roof","air_handling")}
        near,_=meshes([p for p in items if p["name"] in extra],data,"twin")
        if set(near)!=extra:raise ValueError(("Missing attached equipment",extra-set(near)))
        parts.update(near)
        ground=[]
        for part in items:
            if part["name"] not in ("land_terrain","land_tracks","land_marks"):continue
            k=part["key"]
            t=data[k+"v"].astype(float)[data[k+"f"]]
            lo,hi=t.min(1),t.max(1)
            ground.append(t[(lo[:,0]<-321)&(hi[:,0]>-390)&(lo[:,1]<-118)&(hi[:,1]>-163)])
    # A 1.18 m strip over each tread including the landing and lower edge.
    stairs=np.concatenate([*ground,*parts.values()])
    offsets=np.linspace(-.59,.59,39)
    records=[]
    for i in range(-1,a.N):
        lo=a.STEP*i+.035
        hi=lo+a.STEP-.064
        q=grid(np.linspace(lo,hi,12),offsets)
        xy=np.array([a.at(u,v) for u,v in q])
        z=profile(stairs,xy,False)
        expected=a.FLOOR-(i+1)*a.RISE
        if not np.isfinite(z).all() or abs(z-expected).max()>(.046 if i==a.N-1 else .003):
            j=np.argmax(abs(z-expected))
            raise ValueError(("Tread obstruction",i,xy[j],z[j],expected))
        records.append(z.reshape(len(offsets),-1))
    z=np.array(records)
    delta=z[:-1,:,-1]-z[1:,:,0]
    if delta.min()<.102 or delta.max()>.182:
        raise ValueError(("Outer flight",delta.min(),delta.max()))
    out["stairs"]=dict(risers=len(delta),samples=z.size,span_m=1.18,
                       rise_m=np.array([delta.min(),delta.max()]).round(6).tolist())
    # Restrict the check to the open core, not the recessed storefronts.
    q=grid(np.linspace(-354.061,-345.117,141),np.linspace(-143.264,-133.392,157))
    xy=q[contains(Polygon(a.deck()).buffer(-.563),points(q))]
    z=profile(stairs,xy,False)
    if len(z)<12000 or np.max(abs(z-a.FLOOR))>.005:
        j=np.argmax(abs(z-a.FLOOR))
        raise ValueError(("Court blocked",len(z),xy[j],z[j]))
    out["court"]=dict(n=len(z),highest_m=round(float(z.max()),5))
    # From the road-to-concrete joint through the unobstructed lower street.
    strip=grid(np.linspace(-337.188,-331.218,85),np.linspace(-142.968,-125.214,208))
    base=profile(np.concatenate(ground),strip,False)
    low=profile(np.concatenate([*ground,parts["westmarket_alley"]]),strip,False)
    if not np.isfinite(low).all() or min(low-base)<-.001 or max(low-base)>.122:
        raise ValueError(("Lane support",min(low-base),max(low-base)))
    floor=profile(stairs,strip,False)
    change=abs(np.diff(floor.reshape(208,-1),axis=0))
    if abs(floor-low).max()>.021 or change.max()>.044:
        raise ValueError(("Lane obstructed",strip[np.argmax(abs(floor-low))],change.max()))
    out["lower"]=dict(n=len(strip),peak_delta_m=round(float(change.max()),5))
    # From behind the red stall to the service wing. A triangular gap had
    # been visible from the end of the approach, outside the body test.
    strip=grid(np.linspace(-343.771,-338.942,63),np.linspace(-144.328,-142.874,38))
    z=profile(parts["westmarket_alley"],strip,False)
    if not np.isfinite(z).all():raise ValueError(("Unpaved corner",len(z)-np.isfinite(z).sum()))
    out["corner"]=dict(n=len(strip))
    # Top plane, ridge and side of the blue bent canopy are separate
    # from the flat roof it stands on.
    x,y,w,d,h=l.BLUE
    u,v=grid(np.linspace(-.485*w,.485*w,104),np.linspace(-.492*d,.492*d,81)).T
    z=profile(parts["twin_barrel_roof"],np.c_[u+x,v+y],False)
    fit=z-h-.494*(1.-(u/(w*.5))**2)
    if not np.isfinite(fit).all() or min(fit)<-.004 or max(fit)>.041:
        raise ValueError(("Sheet",min(fit),max(fit)))
    out["sheet"]=dict(n=len(z),eave_m=h,peak_m=round(float(z.max()),5))
    # Unrelated campus planting and street life may be instanced in
    # other groups even when omitted from a local block build.
    solid=Polygon(a.deck()).buffer(-.467)
    for part in items:
        if part["group"]=="westmarket":continue
        for x,y,*_ in part["instances"]:
            if -358<x<-343 and -146<y<-130 and solid.contains(Point(x,y)):
                raise ValueError(("Unexpected instance",part["name"],x,y))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("model","out"):parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)
