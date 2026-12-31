"""Probe the two No.25 links on the serialized pavement and house mesh."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from yun_check import meshes
from yun_edge_check import load,range_on
from yun_lane_check import road
from yun_steps_check import support
import end_path as a


def steps(street,house,ground,nav):
    # Probe above and below each lip, leaving 1 mm for stored float32
    # coordinates. Preserve the actual sill, the drip edge and fittings.
    nosings=a.TOE+np.arange(a.COUNT)*a.GO
    ts=np.sort(np.r_[np.linspace(a.TOE-.828,a.STOP,363),nosings-.001,nosings+.001])
    xy=np.array([a.world(u,t) for u in (-.878,-.606,.0,.606,.878) for t in ts])
    target=np.tile([a.height(.0,t) or a.BASE for t in ts],5)
    step=house["west_step"]
    floor,head=support(np.concatenate([street,*house.values()]),xy,a.TOP+.422)
    error=abs(floor-target)
    margin=head-floor
    under=np.isfinite(head)
    if not np.isfinite(error).all() or error.max()>.003 or margin.min()<2.26 or under.sum()<717:
        raise ValueError(("Treads",ts[error.argmax()%len(ts)],error.max(),margin.min(),under.sum()))
    changes=np.diff(floor.reshape(5,-1),axis=1)
    rises=changes[changes>.091]
    if len(rises)!=5*a.COUNT or max(abs(rises-a.RISE))>.003:
        raise ValueError(("Risers",rises))
    base=step[:,:,2].min()
    bottom=step[(step[:,:,2]<base+.001).all(1)]
    footprint=sh.MultiPoint(bottom[:,:,:2].reshape(-1,2)).convex_hull
    low,_,n=range_on(ground,footprint)
    if low-base<.1 or footprint.area<9.5:raise ValueError(("Underside",low,base))
    web=None
    if nav:
        rows=nav["end_path"]["flight"]
        if nav["issues"] or len(rows)!=3 or len(nav["end_path"]["closed"])!=3:
            raise ValueError("Web viewer")
        web=max(row["max"] for row in rows)
    return dict(samples=len(xy),risers=len(rises),under=int(under.sum()),
                cover_m=round(float(low-base),4),base_samples=n,
                headroom_m=round(float(margin.min()),4),max_mm=round(float(error.max()*1000.),5),
                viewer_step_error_m=web)


def tours(scene,walks,street,house):
    if walks.get("obstacleCheck"):raise ValueError("Walks")
    frames=np.array(walks["frames"])
    out={}
    for row in walks["shots"]:
        key=row["key"]
        if key not in a.KEYS:continue
        i=row["first"]
        pts=frames[i:i+row["count"],:2]
        line=sh.get_coordinates(sh.segmentize(sh.LineString(pts),.053))
        across=np.gradient(line,axis=0)[:,::-1]*[-1.,1.]
        across*=.239/np.linalg.norm(across,axis=1)[:,None]
        xy=np.vstack([line-across,line,line+across])
        floor,head=support(np.concatenate([street,*house.values()]),xy,a.TOP+.437)
        if not np.isfinite(floor).all() or (head-floor).min()<2.216:
            raise ValueError(("Gap",key,xy[~np.isfinite(floor)][:4],(head-floor).min()))
        changes=np.diff(floor.reshape(3,-1),axis=1)
        walk=changes*(1 if key==a.KEYS[0] else -1)
        count=(walk>.091).sum(1)
        if np.any(count!=a.COUNT) or walk.min()<-.041 or walk.max()>a.RISE+.004:
            raise ValueError(("Route",key,count,walk.min(),walk.max()))
        out[key]=dict(samples=len(floor),m=row["distance"],risers=count.tolist(),
                      highest_m=round(float(walk.max()),5),largest_drop_m=round(float(-walk.min()),5))
    if len(out)!=2:raise ValueError("Walk count")
    return out


def check(root,nav):
    data=(root/"scene.json").read_bytes()
    scene=json.loads(data)
    parts=load(root,scene)
    ground=parts["land_terrain"]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        house={name:t for name,t in meshes(src,scene,"home25") if name.startswith("west_")}
        lane=[t for name,t in meshes(src,scene,"jinling") if name in {"avenue","road_drain"}]
    street=np.concatenate([parts["land_tracks"],parts["land_walkways"],*lane])
    test=np.array([(-751.,y) for y in np.linspace(62.,66.3,431)])
    z=profile(street,test,False)
    if not np.isfinite(z).all():raise ValueError(("North lane",test[~np.isfinite(z)][:5]))
    routes=json.loads((root/"walks.json").read_bytes())
    return dict(source_sha256=sha256(data).hexdigest(),tie=len(z),
                west=road("west",sh.LineString(a.WEST),a.BAND,ground,street),
                south=road("south",sh.LineString(a.TIE),a.WIDTH,ground,street),
                door=steps(street,house,ground,json.loads(nav.read_bytes()) if nav else None),
                tours=tours(scene,routes,street,house))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--nav",type=Path)
    args=ap.parse_args()
    result=check(args.root,args.nav)
    dump(args.out,result)
    print(result)
