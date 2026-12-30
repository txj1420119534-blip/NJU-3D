"""Test shelter headroom, loading gate and tyre contacts on actual triangles."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from orchard_check import meshes
from dining_check import grid
from monument_check import profile
from frame import dump
import backcourt as b
import twin as t


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    items=scene["parts"]
    out=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    from shapely import Point
    building=b.footprint().buffer(.361)
    for part in items:
        if part["group"]=="twin":continue
        for x,y,*_ in part["instances"]:
            if -325<x<-302 and -195<y<-161 and building.contains(Point(x,y)):
                raise ValueError(("Instance in service wing",part["name"],x,y))
    with np.load(model/"meshes.npz",allow_pickle=False) as file:
        parts,_=meshes(items,file,"twin")
        terrain=[]
        roads=[]
        hedges=[]
        for part in items:
            if part["name"] not in ("land_tracks","land_terrain","land_marks","verge_hedges","verge_shoots"):continue
            k=part["key"]
            tri=file[k+"v"].astype(float)[file[k+"f"]]
            lo,hi=tri.min(1),tri.max(1)
            near=tri[(lo[:,0]<-296.)&(hi[:,0]>-357.)&(lo[:,1]<-138.)&(hi[:,1]>-201.)]
            if part["name"].startswith("verge_"):
                hedges.append(near)
            else:
                terrain.append(near)
                if part["name"]=="land_tracks":roads.append(near)
    paving=parts["twin_service_paving"]
    for key,(x,y,a,w,d,h),n in (("car",b.GARAGE,7),("cycle",b.LEAN,4)):
        tri=parts["twin_"+key+"_port"]
        q=[]
        for i in range(n):
            step=(w-.44)/n
            u=.22+i*step
            q.extend(grid(np.linspace(u+.249,u+step-.249,23),np.linspace(.15,d-.15,53)))
        xy=np.array([b.at(x,y,a,*p) for p in q])
        foot=profile(paving,xy,False)
        ceiling=profile(tri,xy,True)
        height=ceiling-foot
        if not np.isfinite(height).all() or min(height)<2.03:
            i=np.argmin(np.where(np.isfinite(height),height,-100.))
            raise ValueError((key,xy[i],foot[i],ceiling[i]))
        out[key]=dict(bays=n,samples=len(xy),clearance_m=round(float(height.min()),5))
    # Check the lowest tip of every individual tyre, independent of the
    # nominal axle offsets and fitted slope of its parent body.
    wheels=next(p for p in items if p["name"]=="twin_tyre")
    tri=parts["twin_tyre"].reshape(len(wheels["instances"]),-1,3)
    if len(tri)!=20:raise ValueError("Expected five sets of car wheels")
    mid=np.array([points[points[:,2]<points[:,2].min()+.0001].mean(0) for points in tri])
    delta=mid[:,2]-profile(paving,mid[:,:2],False)
    if not np.isfinite(delta).all() or max(abs(delta))>.002:
        raise ValueError(("wheel gap",delta))
    out["tyres"]=dict(n=len(mid),error_mm=round(float(1000*max(abs(delta))),4))

    # Test the gate across more than the width of one car. Include the
    # diagonal asphalt border and the small drain in the level test.
    uv=grid(np.linspace(-1.189,1.189,39),np.linspace(1.21,10.418,118))
    xy=np.array([b.entry(*q) for q in uv])
    apron=np.concatenate([paving,parts["twin_drainage"],*terrain])
    floor=profile(apron,xy,False)
    stone=profile(np.concatenate([paving,*roads]),xy,False)
    if not np.isfinite(stone).all() or abs(floor-stone).max()>.046:raise ValueError("No gate support")
    # With blocking foliage and all vertical components, test the full
    # approach in a projected box, not only the walk's centre line.
    from shapely import Polygon,intersects,polygons
    region=Polygon([b.entry(u,d) for u,d in ((-1.189,1.21),(1.189,1.21),
                                              (1.189,10.418),(-1.189,10.418))])
    objects=np.concatenate([*hedges,*[q for name,q in parts.items()
                   if name not in ("twin_service_paving","twin_drainage")]])
    lo,hi=objects.min(1),objects.max(1)
    x0,y0,x1,y1=region.bounds
    near=objects[(lo[:,0]<=x1)&(hi[:,0]>=x0)&(lo[:,1]<=y1)&(hi[:,1]>=y0)
                 &(lo[:,2]<floor.max()+2.)&(hi[:,2]>floor.min()+.068)]
    if len(near) and intersects(region,polygons(near[:,:,:2])).any():
        raise ValueError("Service access obstructed")
    rise=np.diff(floor.reshape(118,-1),axis=0)
    if abs(rise).max()>.054:raise ValueError(("Gate step",abs(rise).max()))
    out["gate"]=dict(width_m=2.378,samples=len(xy),max_step_m=round(float(abs(rise).max()),5))
    # Direct coverage up to the diagonally recessed east facade.
    u,v=grid(np.linspace(-5.466,5.235,129),np.linspace(20.624,34.871,123)).T
    xy=np.c_[*t.place(u,v)]
    plaza=profile(np.concatenate([parts["twin_court"],parts["twin_ceiling"]]),xy,False)
    soil=profile(np.concatenate(terrain),xy,False)
    if min(plaza)<t.DECK-.008 or np.max(soil-plaza)>-.015:
        raise ValueError(("Inner court",min(plaza),np.max(soil-plaza)))
    out["inner"]=dict(samples=len(plaza),cover_m=round(float(min(plaza-soil)),5))
    # An open well must have a low floor even though the annex roof
    # above its surroundings is only about one storey above the yard.
    x,y,w,d=b.LIGHT
    q=grid(np.linspace(-w*.32,w*.32,19),np.linspace(-d*.31,d*.31,11))
    xy=np.array([b.at(x,y,b.A,*p) for p in q])
    well=profile(np.concatenate([parts["twin_kitchen"],parts["twin_roof_tiles"]]),xy,False)
    if not np.isfinite(well).all() or min(well)<b.LEVEL or max(well)>b.LEVEL+.387:
        raise ValueError(("Well blocked",min(well),max(well)))
    out["light_well"]=dict(samples=len(well),min_depth_m=round(b.TOP-float(max(well)),5))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("model","out"):parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)
