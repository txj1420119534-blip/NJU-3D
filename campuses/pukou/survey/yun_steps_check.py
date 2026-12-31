"""Compare the four entrances and ten walks to the exported triangles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from yun_check import meshes
from yun_edge_check import load
from monument_check import profile
import yun
import yun_steps as st


def support(tri,xy,limit):
    # Split the vertical line at knee height. Look for upward-facing
    # walking surfaces below and downward-facing surfaces above.
    a,b,c=tri.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    keep=abs(n[:,2])>1.e-8
    a,n=a[keep],n[keep]
    tree=sh.STRtree(sh.polygons(tri[keep,:,:2]))
    i,k=tree.query(sh.points(xy),predicate="intersects")
    z=a[k,2]-np.sum((xy[i]-a[k,:2])*n[k,:2],axis=1)/n[k,2]
    low=np.full(len(xy),-np.inf)
    head=np.full(len(xy),np.inf)
    use=(n[k,2]>0.)&(z<limit)
    np.maximum.at(low,i[use],z[use])
    use=(n[k,2]<0.)&(z>limit)
    np.minimum.at(head,i[use],z[use])
    return low,head


def entries(src,scene,street,nav):
    report={}
    probes=nav["yun"] if nav else None
    for n in yun.NUMBERS:
        extent=2.967 if n==st.OPEN else -.633
        ts=np.linspace(-4.17,extent,1+int((extent+4.17)/.011))
        # Include the exact neighbourhood of each nosing before any
        # camera smoothing. Keep 1 mm away from a float32 edge.
        ts=np.sort(np.r_[ts,st.TOE-.001,st.TOE+.001,st.HEAD-.001,st.HEAD+.001])
        xy=np.vstack([[st.world(n,q,t) for t in ts] for q in (-.608,-.309,.0,.309,.608)])
        target=np.tile(np.where(ts<st.TOE,st.PLINTH,
                         np.where(ts<st.HEAD,st.PLINTH+st.RISE,st.TOP)),5)
        house=[t for _,t in meshes(src,scene,f"home{n}")]
        lo,hi=xy.min(axis=0)-.32,xy.max(axis=0)+.32
        tri=np.concatenate([*house,street])
        tri=tri[(tri[:,:,:2].min(axis=1)<hi).all(1)&(tri[:,:,:2].max(axis=1)>lo).all(1)]
        floor,head=support(tri,xy,st.TOP+.456)
        under=np.isfinite(head)
        margin=head-floor
        error=np.abs(floor-target)
        if (not np.isfinite(error).all() or np.max(error)>.0036 or margin.min()<2.164
                or under.sum()<350):
            raise ValueError((n,"tread",ts[error.argmax()%len(ts)],np.max(error),margin.min(),under.sum()))
        dif=np.diff(floor.reshape(5,-1),axis=1)
        risers=dif[dif>.087]
        if len(risers)!=10 or max(abs(risers-st.RISE))>.004:
            raise ValueError((n,"rise",risers))
        web=None
        if probes:
            records=[k for k in probes["portals"] if k["n"]==n]
            if len(records)!=3 or len(probes["closed"])!=12:raise ValueError("Web viewer")
            web=max(v["max"] for v in records)
        report[str(n)]=dict(probes=len(xy),min_headroom_m=round(float(margin.min()),4),
                under_cover=int(under.sum()),risers_measured=len(risers),
                max_mm=round(float(1000.*error.max()),4),viewer_step_error_m=web)
    return report


def tours(src,scene,street,track):
    # Check the four routes touching doors against the whole building.
    # Other walks use the pavement, including the piece under the canopy.
    frames=np.array(track["frames"])
    houses=[]
    for n in yun.NUMBERS:
        for _,t in meshes(src,scene,"home"+str(n)):
            houses.append(t[t[:,:,2].min(axis=1)<6.31])
    houses=np.concatenate(houses)
    runs={}
    for segment in track["shots"]:
        key=segment["key"]
        if key not in st.KEYS:continue
        i=segment["first"]
        xy=frames[i:i+segment["count"],:2]
        path=sh.get_coordinates(sh.segmentize(sh.LineString(xy),.057))
        across=np.gradient(path,axis=0)[:,::-1]*[-1.,1.]
        across*=.227/np.linalg.norm(across,axis=1)[:,None]
        samples=np.vstack([path-across,path,path+across])
        lo,hi=samples.min(0)-.031,samples.max(0)+.031
        tri=street
        if key in st.KEYS[2:6]:tri=np.concatenate([tri,houses])
        tri=tri[(tri[:,:,:2].min(axis=1)<hi).all(1)&(tri[:,:,:2].max(axis=1)>lo).all(1)]
        if key in st.KEYS[2:6]:
            surface,_=support(tri,samples,st.TOP+.436)
        else:surface=profile(tri,samples,False)
        if not np.isfinite(surface).all():
            raise ValueError(("Unpaved",key,samples[~np.isfinite(surface)][:4]))
        jumps=np.abs(np.diff(surface.reshape(3,-1),axis=1))
        counts=(jumps>.092).sum(axis=1)
        runs[key]=dict(length=segment["distance"],samples=len(surface),
                changes=counts.tolist(),highest_step_m=round(float(jumps.max()),4))
        want=4 if key==st.KEYS[3] else 2 if key in st.KEYS[2:6] else 0
        if np.any(counts!=want) or runs[key]["highest_step_m"]>.12:
            raise ValueError((key,runs[key]))
    if len(runs)!=len(st.KEYS):raise ValueError("Missing tracks")
    return runs


def check(root,nav):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    parts=load(root,scene,east=-540.)
    street=np.concatenate([parts["land_tracks"],parts["land_walkways"]])
    walks=json.loads((root/"walks.json").read_bytes())
    if walks.get("obstacleCheck"):raise ValueError("Walks")
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        doors=entries(src,scene,street,json.loads(nav.read_bytes()) if nav else None)
        tests=tours(src,scene,street,walks)
    return dict(source_sha256=sha256(b).hexdigest(),doors=doors,walks=tests)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--nav",type=Path)
    args=ap.parse_args()
    result=check(args.root,args.nav)
    dump(args.out,result)
    print(result["doors"])
    print("positions",sum(t["samples"] for t in result["walks"].values()))
