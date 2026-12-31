"""Test actual slopes, daylight stacks and module placement on house 25."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from dining_check import frame
from monument_check import profile
from yun_check import meshes
from yun_edge_check import load,range_on
import end_house as e
import end_house_fit as fit
import dining as d
import shapely as sh


def roof(t):
    x,y,l,w,h,top,split,drop,bias,fall=e.ROOF
    count=0
    error=[]
    for low,high,z0,z1 in ((y+e.STEP,e.high(),h-e.SET,top),
                            (y+w-.846,e.high()+split,h-fall-e.SET,top-drop)):
        f=np.linspace(.043,.939,73)
        a=low+f*(high-low)
        expected=z0+f*(z1-z0)
        pts=np.array([(t,b) for t in np.linspace(x-l+.168,x-.172,39) for b in a])
        z=profile(t,pts,False)
        error.extend(abs(z.reshape(-1,len(f))-expected).ravel())
        count+=len(pts)
    if not np.isfinite(error).all() or max(error)>.00015:
        raise ValueError(("Tiled slopes",max(error)))
    return dict(samples=count,max_mm=round(float(max(error)*1000),5))


def modules(scene):
    x,y,l,w,h,*_=e.ROOF
    step=(l-2*e.EDGE)/e.BAYS
    rows={"south":[],"north":[]}
    for p in scene["parts"]:
        if p["group"]!="home25":continue
        name=p["name"][7:]
        if not name.startswith(("south_","north_","strip")):continue
        pts=frame(np.array(p["instances"])[:,:3])
        for a,b,z in pts:
            i=int(round((x-e.EDGE-a)/step-.5))
            j=int(round((z-e.FLOOR)/((h-e.FLOOR)/6)))
            side="north" if b>y+w*.5 else "south"
            if abs(b-(y+w if side=="north" else y))>.0001:raise ValueError(("Wall",a,b))
            if name.startswith("strip")!=(i in (0,15)):raise ValueError(("End bay",a,b))
            rows[side].append((i,j))
    for key,pairs in rows.items():
        if sorted(pairs)!=[(i,j) for i in range(e.BAYS) for j in range(6)]:
            raise ValueError(("Incorrect or duplicate light",key))
    return {k:len(v) for k,v in rows.items()}


def glass(sets):
    x,y,l,w,*_=e.ROOF
    sorted_lights=[]
    heads=[]
    for name,t in sets:
        if name!="stair_light":continue
        v=t.reshape(-1,3)
        low=v.min(0)
        high=v.max(0)
        dx=high[0]-x if high[0]>x else x-l-low[0]
        if not .612<dx<.684 or high[1]-low[1]<2.5:raise ValueError(("Stair glazing",dx))
        sorted_lights.append((dx,high[0]>x,high[2]))
        if high[0]>x:
            q=v[v[:,2]>high[2]-.001]
            heads.append((high[2],[(q[:,0].max(),v0,high[2]) for v0 in
                         (q[:,1].min(),q[:,1].max())]))
    if len(sorted_lights)!=12 or len(heads)!=6:raise ValueError("Incomplete return")
    uv={}
    for i,marks in ((5,[(436,328),(487,338)]),(2,[(1151,545),(1182,537)])):
        p=fit.project(fit.camera(i,e.DELTA[i]),[d.world(*q) for q in max(heads)[1]])
        uv[str(i)]=dict(corners=p.round(3).tolist(),**fit.stats(p-marks))
    return dict(stacks=len(sorted_lights),min_depth_m=round(float(min(sorted_lights)[0]),4),
                head_projections=uv)


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    parts=load(root,scene)
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        items=[(k,frame(t)) for k,t in meshes(src,scene,"home25")]
    top=roof(next(t for k,t in items if k=="roof_25"))
    base=next(t for k,t in items if k=="plinth")
    bottom=base[base[:,:,2].max(1)<-.664]
    area=sh.MultiPoint(bottom[:,:,:2].reshape(-1,2)).convex_hull
    low,high,n=range_on(frame(parts["land_terrain"]),area)
    cover=low-float(bottom[:,:,2].min())
    if cover<.12 or high>e.FLOOR-.09:raise ValueError(("Plinth",cover,high))
    return dict(sha256=sha256(b).hexdigest(),slopes=top,lights=modules(scene),side=glass(items),
                foot=dict(cover_m=round(cover,4),samples=n))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=check(args.root)
    dump(args.out,data)
    print(data)
