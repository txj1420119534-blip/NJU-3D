"""Measure the triangles at the west service road, raised portals and junction."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
import plaza as p
import xingzhi as x
from monument_check import profile
from plaza_check import sample


def section(xyz):
    y=np.linspace(-318.,-174.,1441)
    coords=np.array(x.lane())
    mid=np.interp(y,coords[:,1],coords[:,0])
    # Keep the same 8 m east-west transects as in the previous model,
    # including two samples just outside the new pavement.
    def grid(s):
        a,b=np.broadcast_arrays(mid[:,None]+np.array(s),y[:,None])
        return np.stack((a,b),axis=2).reshape(-1,2)
    xy=grid(np.arange(-4.,4.01,.5))
    h=profile(xyz["terrain"],xy,False).reshape(len(y),-1)
    d=np.ptp(h,axis=1)
    i=int(np.argmax(d))
    if not np.isfinite(h).all() or d[i]>.1:raise ValueError(("Crossfall",y[i],d[i]))
    offsets=np.linspace(-3.8,3.8,17)
    xy=grid(offsets)
    ground=profile(xyz["terrain"],xy,False)
    road=sample(xyz["service"],xy,ground+x.LIP,"Xingzhi",.00018)
    values=road.reshape(len(y),-1)
    slope=np.abs(np.diff(values,axis=0)/.1)
    across=np.abs(np.diff(values,axis=1)/np.diff(offsets))
    if slope.max()>.102 or across.max()>.037:
        raise ValueError(("Gradient",slope.max(),across.max()))
    return dict(peak=float(d[i]),position=[mid[i],y[i]],edges=h[i,[0,-1]].tolist(),
                max_along=float(slope.max()),max_across=float(across.max()),
                mean_diff=float(d.mean()),rows=len(y),surface_samples=len(road),
                drape_error_mm=float(np.max(abs(road-ground-x.LIP))*1000))


def joins(parts):
    result={}
    for key,l,r,b,t,z in (
            ("raised",-16.7,-12.9,p.FAR+.286,x.SIDE,x.SOUTH),
            ("level",12.9,16.7,p.FAR+.286,x.SIDE,x.NORTH),
            ("west",37.69,40.01,66.404,x.SIDE,x.BASE)):
        # First and last pairs straddle the joints by 1 cm.
        turn=np.linspace(l,r,29)
        depths=np.r_[b-.01,np.linspace(b+.01,t-.01,151),t+.01]
        a,d=np.meshgrid(turn,depths,indexing="ij")
        points=np.column_stack(p.world(a.ravel(),d.ravel()))
        terrain=profile(parts["terrain"],points,False).reshape(a.shape)
        road=profile(parts["service"],points,False).reshape(a.shape)
        bend=profile(parts["concrete"],points,False).reshape(a.shape)
        inside=profile(parts["porch"],points,False).reshape(a.shape)
        if not np.isfinite(terrain).all():raise ValueError("Empty grid")
        h=np.column_stack((inside[:,0],bend[:,1:-1],road[:,-1]))
        if not np.isfinite(h).all():raise ValueError((key,np.argwhere(~np.isfinite(h))[:3]))
        gaps=np.max(abs(np.diff(h,axis=1)[:,[0,-1]]),axis=0)
        dz=np.abs(np.diff(h[:,1:-1],axis=1)/np.diff(depths[1:-1]))
        result[key]=dict(samples=int(h.size),height=np.mean(h[:,0]),max_jump_m=gaps.tolist(),
                         steepest=float(dz.max()),min_clear_m=float(np.min(h-terrain)))
        if (max(gaps)>.085 or np.max(abs(h[:,0]-z))>.003 or
            np.min(h-terrain)<.003 or dz.max()>.295):
            raise ValueError((key,result[key]))
    return result


def verge(scene,src):
    import shapely as sh
    from poly_green_check import place
    from atrium_garden_check import buildings
    footprint=sh.union_all([buildings(),sh.box(-34.31,0.,0.,p.FAR),
                            sh.box(76.38,-35.307,90.176,-7.948)])
    roads=sh.union_all([sh.LineString(x.lane()).buffer(x.WIDTH/2),
                        sh.LineString(x.NORTH_ROAD).buffer(5.)])
    road_clear=[]
    facade=[]
    trees=[]
    wheels=[]
    access=sh.union_all([sh.Polygon([p.world(i,j) for i,j in
              [(a,76.68),(a,79.415),(b,79.415),(b,76.68)]])
              for a,b in [(-p.INSIDE,-p.CENTER),(p.CENTER,p.INSIDE),
                          (37.517,40.176),(69.683,72.814)]])
    bays=sh.Polygon([x.bay(t,z) for t,z in [(0,0),(6,0),(6,x.DEPTH),(0,x.DEPTH)]])
    near=[]
    for rec in scene["parts"]:
        name=rec["name"]
        if name.startswith("lighting_lamp"):
            for X,Y,*_ in rec["instances"]:
                if -210.<X<-140. and -316.<Y<-132.:
                    q=sh.Point(X,Y)
                    near.append(min(access.distance(q),bays.distance(q)))
        if name.startswith("xingzhiTrees_row"):
            v=src[rec["key"]+"v"].astype(float)
            for pose in rec["instances"]:
                a,b,z=pose[:3]
                crown=place(v,*pose)
                u,w=p.local(crown[:,0],crown[:,1])
                hull=sh.convex_hull(sh.multipoints(np.column_stack([u,w])))
                facade.append(footprint.distance(hull))
                road_clear.append(roads.distance(sh.Point(a,b)))
                trees.append([a,b,z+.021])
        if name=="yuyingCars_tyre":
            v=src[rec["key"]+"v"].astype(float)
            for pose in rec["instances"]:
                a=place(v,*pose)
                bottom=a[a[:,2]<a[:,2].min()+.0001]
                wheels.append(bottom.mean(axis=0))
    if len(trees)!=52 or len(wheels)!=4 or min(road_clear)<.457 or min(facade)<.24:
        raise ValueError((len(trees),len(wheels),min(road_clear),min(facade)))
    if near and min(near)<.32:raise ValueError(("Lamp in passage or parking space",min(near)))
    return dict(trunks=len(trees),road=min(road_clear),building=min(facade),
                lamps=len(near),lamp_clearance=min(near,default=None)),trees,wheels


def parking(xyz,planted,trees,wheels):
    # Coordinates of every boundary and divider, on the cast asphalt.
    spokes=[x.bay(t+offset,d) for t in range(7) for offset in (-.007,0.,.007)
            for d in np.linspace(.068,x.DEPTH-.1,93)]
    spokes.extend(x.bay(t,.0) for t in np.linspace(.011,5.989,733))
    xy=np.array(spokes)
    height=profile(xyz["asphalt"],xy,False)
    line=sample(xyz["paint"],xy,height+.0036,"bay paint",.00016)
    for data,kind,eps in ((trees,"terrain",.00015),(wheels,"asphalt",.001)):
        a=np.array(data)
        h=sample(xyz[kind],a[:,:2],a[:,2],kind,eps)
        planted[kind+"_delta_mm"]=float(max(abs(h-a[:,2]))*1000.)
    planted.update(wheels=len(wheels),paint=len(line),maximum_lift_mm=float(1000.*max(line-height)))
    return planted


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    names=[m["name"] for m in scene["materials"]]
    parts={}
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        planted,trees,wheels=verge(scene,src)
        for rec in scene["parts"]:
            key,name=rec["key"],rec["name"]
            if name not in ("land_terrain","land_tracks","land_walkways","teaching_lawn",
                            "teaching_west_court","land_marks"):continue
            tri=src[key+"v"].astype(float)[src[key+"f"]]
            lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
            keep=(lo[:,0]<-80.)&(hi[:,0]>-221.)&(lo[:,1]<-132.)&(hi[:,1]>-329.)
            if name.startswith("teaching"):
                parts.setdefault("porch",[]).append(tri[keep])
            elif name=="land_terrain":
                parts["terrain"]=[tri[keep]]
            else:
                for kind in ("service","asphalt","paint","concrete","edge"):
                    filt=keep&(src[key+"m"]==names.index(kind))
                    if filt.any():parts.setdefault(kind,[]).append(tri[filt])
    xyz={k:np.concatenate(v) for k,v in parts.items()}
    step=scene["metadata"]["terrain_step"]
    summary=section(xyz)
    links=joins(xyz)
    green=parking(xyz,planted,trees,wheels)
    return dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
                step=step,road=summary,links=links,verge=green)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    a=ap.parse_args()
    result=check(a.model)
    with a.out.open("x") as f:json.dump(result,f,indent=2)
    print(result["road"],result["verge"])
    for k,d in result["links"].items():print(k,d)
