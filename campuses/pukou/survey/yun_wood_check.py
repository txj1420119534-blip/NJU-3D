"""Check the planted margin against serialized landscape and house parts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from collections import defaultdict

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import backproject
from yun_check import meshes
from yun_edge_check import load,extent,range_on,up
from yun_tree_check import space
from yun_tree_fit import overlay
import yun
import yun_wood as w
import yun_edge


def peaks(row):
    """Displace the assumed row depth, keeping the same image targets."""
    i,x,y,width,h,s=w.CROP
    _,face,n,*_=yun.VIEWS[i]
    camera=yun.corrected(i,yun.stations()[i])
    params=np.array([n*.5-x,n*.5-y,n*.5])*s
    def line(d):
        return np.array([backproject(camera,face,params,[uv],1,station[1]+d)[0]
                         for uv,station in zip(w.MARKS,w.ROW)])
    nominal=line(.0)
    values=np.array([row[(x,y)] for x,y,_ in w.ROW])
    points=values[:,:3]
    error=overlay(w.NAME,points)-w.MARKS
    planar=np.linalg.norm(error,axis=1)
    if not np.isfinite(planar).all() or planar.max()>.5:
        raise ValueError(("Tree tip",planar))
    change=line(-3.)-nominal
    return dict(count=len(points),infill=len(w.EXTRA),max_px=round(float(planar.max()),4),
                mean_change_m=change.mean(axis=0).round(5).tolist(),
                xz_change_range_m=np.array([change.min(axis=0),change.max(axis=0)]).round(4).tolist(),
                height_m=[round(float(f(points[:,2]-values[:,3])),3) for f in (np.min,np.max)])


def targets(src,scene):
    """Conservative 2D silhouette tests for the nearby built objects."""
    shapes={}
    for key in ("home24","home25","home26","home27","yunBlue","yunSaloon",
                "yunStore","yunShuttle"):
        pts=np.vstack([t[:,:,:2].reshape(-1,2) for _,t in meshes(src,scene,key)])
        shapes[key]=sh.MultiPoint(np.unique(pts,axis=0)).convex_hull
    return shapes


def below(ground,footprint):
    l,b,r,t=footprint.bounds
    keep=((ground[:,:,0].min(axis=1)<r)&(ground[:,:,1].min(axis=1)<t)&
          (ground[:,:,0].max(axis=1)>l)&(ground[:,:,1].max(axis=1)>b))
    return range_on(ground[keep],footprint)


def small_plots(src,scene,ground,street,roots):
    name="yunPlot"
    parts={p["name"].removeprefix(name+"_"):p for p in scene["parts"] if p["group"]==name}
    def fixed(key):
        if parts[key]["instances"]:raise ValueError(("Plot origin",key))
        k=parts[key]["key"]
        return src[k+"v"].astype(float)[src[k+"f"]]
    soil=up(fixed("beds"))
    area=sh.area(sh.polygons(soil[:,:,:2])).sum()
    plan=extent(soil)
    bounds=sh.bounds(sh.get_parts(plan))
    if (len(bounds)!=25 or np.max(abs(bounds[:,2]-bounds[:,0]-.916))>.0002
            or abs(plan.area-area)>.001 or not 231.<area<266.):
        raise ValueError(("Soil strips",len(bounds),area,plan.area))
    # Sample every corner and centroid of the soil, plus all crop bases.
    points=np.vstack([soil.reshape(-1,3),soil.mean(axis=1)])
    lift=points[:,2]-profile(ground,points[:,:2],False)
    err=float(np.max(abs(lift-.066)))
    plants=np.asarray(parts["sprout"]["instances"])
    delta=float(np.max(abs(profile(soil,plants[:,:2],False)-plants[:,2])))
    stems=np.asarray(parts["stems"]["instances"])
    depth=float(np.max(abs(profile(ground,stems[:,:2],False)-stems[:,2])))
    bank=yun_edge.bank()
    reed=sh.points(stems[:,:2])
    back=float(np.max(abs(sh.distance(reed,bank)-1.414)))
    if (err>.00025 or delta>.00025 or depth>.00025 or back>.009 or
            len(stems)!=22 or not 400<len(plants)<800):
        raise ValueError(("Cropping",err,delta,depth,back,len(stems),len(plants)))
    gaps={k:mask.distance(plan) for k,mask in (
        ("water",bank),("fence",sh.LineString(yun_edge.SIDE)),("trees",sh.union_all(roots)),
        ("streets",extent(street)))}
    if min(gaps.values())<.09:raise ValueError(("Plots",gaps))
    # Ribs and fabric must be enclosed within the four walking barriers.
    cloth=fixed("cloth").reshape(-1,3)
    obstacles=[q[1:] for q in scene["barriers"] if q[0]==name]
    inside=np.zeros(len(cloth),dtype=int)
    for x,y,width,d,z,h,yaw in obstacles:
        if yaw:raise ValueError("Plot rotation")
        ok=(abs(cloth[:,0]-x)<=width*.5)&(abs(cloth[:,1]-y)<=d*.5)
        if not ok.any() or not np.all((cloth[ok,2]>=z)&(cloth[ok,2]<=z+h)):
            raise ValueError(("Cloth height",x,y))
        inside+=ok
    if len(obstacles)!=4 or not np.all(inside==1):raise ValueError("Cloth outline")
    return dict(beds=len(bounds),area_m2=round(float(area),4),samples=len(lift),
                cloth=len(obstacles),plants=len(plants),stems=len(stems),
                max_error_m=[round(v,7) for v in (err,delta,depth,back)],
                gaps_m={k:round(v,4) for k,v in gaps.items()})


def margin(src,scene,ground,street):
    edge=yun_edge.bank()
    wall=sh.LineString(yun_edge.SIDE)
    paving=extent(street)
    sh.prepare(paving)
    upper=up(street)
    paved=sh.STRtree(sh.polygons(upper[:,:,:2]))
    aims=targets(src,scene)
    specs=defaultdict(list)
    for x,y,k,h,az in w.stations():specs[k].append((x,y))
    deck={}
    for item in scene["parts"]:
        if item["group"]!=w.KEY:continue
        for x,y,z,*_ in item["instances"]:deck[round(x,3),round(y,3)]=z
    tests=defaultdict(list)
    groups=defaultdict(int)
    row={}
    roots=[]
    for name,t in meshes(src,scene,w.KEY):
        xy=specs[name][groups[name]]
        groups[name]+=1
        z=deck[xy]
        # Use all vertices of the buried basal ring. On a tilted bole the
        # ring spans several heights. Flared models have an open underside.
        start=t[t[:,:,2]<z-.106]
        if not len(start):raise ValueError(("Unburied base",xy))
        root=sh.MultiPoint(start[:,:2]).convex_hull
        roots.append(root)
        centre=sh.Point(*xy)
        if root.area<.006 or not root.contains(centre):raise ValueError(("Root",xy,root.area))
        under,_,_=below(ground,root)
        tests["cover"].append((float(under-start[:,2].max()),xy))
        tests["edge"].append((edge.distance(root),xy))
        tests["wall"].append((wall.distance(root),xy))
        tests["street"].append((paving.distance(root),xy))
        full=sh.MultiPoint(np.unique(t[:,:,:2].reshape(-1,2),axis=0)).convex_hull
        for key,mask in aims.items():
            tests[key].append((full.distance(mask),xy))
        if sh.intersects(paving,full):
            # A conservative bound. Use the highest of all pavement
            # triangles touching the crown hull, even on sloping ground.
            ids=paved.query(full,predicate="intersects")
            clearance=space(t,paving,float(upper[ids,:,2].max()))
            if clearance is not None:tests["overhead"].append((clearance,xy))
        if name in ("spire","sparse"):
            v=t.reshape(-1,3)
            high=v[np.argmax(v[:,2])]
            row[xy]=(*high,z)
    if set(groups)!=set(specs) or any(groups[k]!=len(v) for k,v in specs.items()):
        raise ValueError(("Missing pieces",groups))
    nearest={k:min(v) for k,v in tests.items()}
    print("Minimum clearances",nearest,flush=True)
    need=dict(edge=1.11,cover=.069,street=.182,wall=2.011,overhead=2.252)
    for k,(distance,xy) in nearest.items():
        if distance<need.get(k,.06):raise ValueError((k,distance,xy))
    return dict(counts=dict(groups),min_m={k:round(v[0],5) for k,v in nearest.items()},
                tips=peaks(row),plots=small_plots(src,scene,ground,street,roots))


def check(root):
    data=(root/"scene.json").read_bytes()
    scene=json.loads(data)
    parts=load(root,scene)
    ground=parts["land_terrain"]
    street=np.concatenate([parts["land_tracks"],parts["land_walkways"]])
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        readings=margin(src,scene,ground,street)
    return dict(source_sha256=sha256(data).hexdigest(),**readings)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.root)
    dump(args.out,result)
    print(result)
