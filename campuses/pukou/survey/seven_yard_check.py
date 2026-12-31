"""Probe mesh support at the elevated court, both gates and the low yard."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seven as b
import seven_yard as y
from frame import dump
from monument_check import profile

KEY=y.KEY+"_"
SURF=(KEY+"upper_slab",KEY+"lower_slab",KEY+"drives","land_tracks",
      "land_walkways","land_marks","sevenRise_court")


def read(root,scene):
    mesh={}
    instances={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for m in scene["parts"]:
            name=m["name"]
            if name not in (*SURF,"land_terrain") and m["group"]!=y.KEY:continue
            k=m["key"]
            v=src[k+"v"].astype(float)
            if m["instances"]:
                data=np.asarray(m["instances"],dtype=float)
                data[:,2]+=v[:,2].min()*data[:,4]
                instances[name]=data
                continue
            tri=v[src[k+"f"]]
            lo,hi=tri[:,:,:2].min(axis=1),tri[:,:,:2].max(axis=1)
            active=np.all(lo<(-444.,-62.),axis=1)&np.all(hi>(-502.,-192.),axis=1)
            if np.any(active):mesh[name]=tri[active]
    return mesh,instances


def plane(u,v):
    return np.stack(b.world(np.asarray(u),np.asarray(v)),axis=-1).reshape(-1,2)


def top(mesh):
    # Include the road edge and the terrain in the check for bumps.
    # Check continuity separately without allowing grass as a fallback.
    return np.vstack(list(mesh.values()))


def paved(mesh):
    return np.vstack([m for k,m in mesh.items() if k in SURF])


def paths(mesh,scene):
    gates=[]
    full=top(mesh)
    floor=paved(mesh)
    for v,span in [(y.WEST_V,1.479)]:
        d=np.linspace(-span,span,31)
        u=np.arange(53.811,64.45,.029)
        xy=plane(*np.meshgrid(u,d+v))
        cover=profile(floor,xy,False)
        crest=profile(full,xy,False)
        z=crest.reshape(len(d),-1)
        delta=abs(np.diff(z,axis=1))
        if not np.isfinite(cover).all() or delta.max()>.014 or (crest-cover).max()>.0061:
            i,j=np.unravel_index(delta.argmax(),delta.shape)
            raise ValueError(("Gate",v,d[i],u[j],delta.max(),z[i,j:j+2],
                              np.count_nonzero(~np.isfinite(cover)),(crest-cover).max()))
        gates.append(dict(v=v,width_m=span*2,samples=len(xy),
                          peak_change_m=round(float(delta.max()),6),
                          range_m=np.round([z.min(),z.max()],6).tolist()))
    views={}
    for tag in ("WestGate","Low","Supply","Behind","Corner","Notch","NOut","NNotch","WestRise","NGrass","Canvas","Van"):
        x,n,z=scene["cameras"]["D7"+tag]["eye"]
        q=profile(floor,np.array([[x,n]]),False)[0]
        if not np.isfinite(q) or abs(q+1.66-z)>.027:
            raise ValueError(("Support",tag,b.uv(x,n),q,z-1.66))
        views[tag]=round(float(q+1.66-z),6)
    return dict(gates=gates,eye_offset_m=views)


def yards(mesh,instances):
    floor=paved(mesh)
    wheel=instances[KEY+"tyre"]
    contact=wheel[:,2]-profile(floor,wheel[:,:2],False)
    if len(wheel)!=36 or not np.isfinite(contact).all() or abs(contact).max()>.0012:
        raise ValueError(("Wheel support",contact))
    u,v=np.meshgrid(np.arange(26.611,56.,.207),np.arange(35.,103.,.193))
    mask=sh.contains_xy(sh.Polygon(y.APRON).buffer(-.037),u,v)
    xy=plane(u[mask],v[mask])
    z=profile(mesh[KEY+"upper_slab"],xy,False)
    hills=profile(mesh["land_terrain"],xy,False)
    margin=z-hills
    if (not np.isfinite(z+hills).all() or np.max(abs(z-y.DRIVE_Z))>.0001
            or margin.min()<.018):
        i=margin.argmin()
        raise ValueError(("Upper slab",b.uv(*xy[i]),z[i],hills[i],margin.min()))
    return dict(wheels=len(wheel),wheel_error_mm=round(1000.*float(abs(contact).max()),5),
                apron_samples=len(z),minimum_terrain_clearance_m=round(float(margin.min()),6))


def street(mesh,navigation):
    # Include the small screw caps on the physical modules.
    full=np.vstack([mesh["land_tracks"],mesh[KEY+"slow"]])
    v,half,h,w=y.BUMP
    a,d=np.meshgrid(np.linspace(-w+.041,w-.041,133),v+np.linspace(-half,half,71))
    pts=plane(y.center(d)+a,d)
    track=profile(mesh["land_tracks"],pts,False)
    rise=profile(full,pts,False)-track
    error=abs(rise-y.hump(d).ravel())
    if not np.isfinite(error).all() or error.max()>.0038:
        i=error.argmax()
        raise ValueError(("Speed hump",b.uv(*pts[i]),rise[i],error[i]))
    result=dict(road_probes=len(pts),peak_m=round(float(rise.max()),6),
                max_hump_error_mm=round(float(error.max()*1000.),5))
    if navigation:
        source=json.loads(navigation.read_bytes())
        cloud=np.asarray(source["sevenBump"])
        support=profile(full,cloud[:,:2],False)
        delta=abs(cloud[:,2]-support)
        if len(cloud)!=441 or not np.isfinite(delta).all() or delta.max()>.0018:
            raise ValueError(("Web ground",len(cloud),delta.max(),cloud[delta.argmax()]))
        result.update(web_probes=len(cloud),web_ground_error_mm=round(float(delta.max()*1000.),5),
                      guide_sha256=source["sha256"])
    return result


def check(root,navigation=None):
    source=root/"scene.json"
    scene=json.loads(source.read_bytes())
    mesh,instances=read(root,scene)
    h=sha256()
    for k,tri in sorted({**mesh,**instances}.items()):
        h.update(k.encode())
        h.update(tri.astype("<f4").tobytes())
    return dict(scene_sha256=sha256(source.read_bytes()).hexdigest(),
                local_sha256=h.hexdigest(),paths=paths(mesh,scene),supports=yards(mesh,instances),
                street=street(mesh,navigation))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--nav",type=Path)
    args=ap.parse_args()
    result=check(args.root,args.nav)
    dump(args.out,result)
    print(result)
