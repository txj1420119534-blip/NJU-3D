"""Physical checks against serialized Siyuan geometry, in metres.

Only the designated aperture or passage is exempted from wall / ceiling
coverage. A ray must intersect its intended structural layer, not a prop.
"""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import sys
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import profile,solid
import siyuan as s


def local(v):
    q=np.asarray(v,dtype=float)-[s.X,s.Y,s.Z]
    return q@np.array([[s.C,-s.S,0.],[s.S,s.C,0.],[0.,0.,1.]])


def coverage(tri,points,name):
    a=profile(tri,points,True)
    b=profile(tri,points,False)
    hit=np.isfinite(a)|np.isfinite(b)
    if not hit.all():
        raise ValueError(f"{name} missed {np.count_nonzero(~hit)} at {points[~hit][0]}")
    return len(points)


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    if scene["metadata"]["siyuan"]!=json.loads(json.dumps(s.META)):
        raise ValueError("viewer and model use different stairs")
    parts={p["name"][7:]:p for p in scene["parts"] if p["group"]=="siyuan"}
    report={}
    solids={}
    furniture={}
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        tris={}
        for name,p in parts.items():
            k=p["key"]
            v=src[k+"v"].astype(float)
            f=src[k+"f"]
            if p["instances"]:
                height=local(np.array(p["instances"])[:,:3])[:,2]+min(v[:,2])
                if max(abs(height-s.LEVEL-.012))>.001:
                    raise ValueError(f"{name} on wrong floor")
                furniture[name]=len(height)
                continue
            q=local(v)
            tris[name]=q[f]
            if name in ("stairs","slot_band","arcade","sections"):
                solids[name]=solid(name,q,f)
    report["floor_instances"]=furniture
    report["closed_pieces"]=solids
    roof=tris["sections"]
    steps=tris["stairs"]
    # Column and parapet faces are excluded, not their tread surrounds.
    t=steps[steps[:,:,2].max(axis=1)<=s.LEVEL+.001]
    count=0
    tread=[]
    for y,base,n in s.FLIGHTS:
        for j in range(n):
            rays=np.array([(x,y+(j+frac)*s.GO) for frac in (.21,.55,.88)
                           for x in np.linspace(s.LEFT+.286,-s.EAST-.213,121)])
            level=(base+j+1)*s.RISE
            foot=profile(t,rays,False)
            if not np.isfinite(foot).all() or max(abs(foot-level))>.001:
                raise ValueError(f"tread {base+j+1} broken at {rays[np.argmax(abs(foot-level))]}")
            count+=len(foot)
            tread.append(round(float(np.median(foot)),5))
    landing=[]
    for (y,base,n),end in zip(s.FLIGHTS,(s.FLIGHTS[1][0],s.FLIGHTS[2][0],s.DOOR)):
        rays=np.array([(x,v)for x in np.linspace(s.LEFT+.16,-s.EAST-.16,103)
                       for v in np.linspace(y+n*s.GO+.022,end-.09,17)])
        level=(base+n)*s.RISE
        h=profile(t,rays,False)
        if not np.isfinite(h).all() or max(abs(h-level))>.001:
            raise ValueError("discontinuous landing")
        landing.append(dict(level=round(float(h.mean()),5),samples=len(h)))
    report.update(tread_samples=count,steps=tread,landings=landing)
    # Actual corners either side of the 48 window lights plus the 32 lower
    # bays, four levels. Both sets are outer reveals, not glass centres.
    for mesh,controls in (
        ("slot_band",[(*s.facade(v+dx),h) for v in s.SLOTS for dx in (-.209,.209)for h in (s.LOW,s.TOP)]),
        ("arcade",[(*s.reading(j+k),h)for j in range(s.BAYS)for k in (-.238,.238)
                   for h in (.76,5.26,6.,9.56,10.35,13.69,14.57,s.LINTEL)])):
        delta=cKDTree(tris[mesh].reshape(-1,3)).query(controls)[0]
        if max(delta)>.00012:raise ValueError(f"{mesh} missing outer corners")
        report[mesh]=dict(corners=len(delta),max_error_mm=round(float(max(delta))*1000,6))
    channel=np.array([(x,y)for x in np.linspace(-45.81,-13.67,103)
                      for y in np.linspace(9.66,14.66,21)])
    # Probe between the lintel and glazing. The treads lie below the source.
    cover=roof[roof[:,:,2].min(axis=1)>s.LINTEL-.05]
    hit=np.isfinite(profile(cover,channel,True))
    if hit.any():raise ValueError(f"blocked light shaft at {channel[hit][0]}")
    # Occupied surfaces, including translucent glass, independent of frames.
    light=np.concatenate([f for name,f in tris.items()if name.startswith("skylights")])
    report["lightwell"]=coverage(light,channel,"skylight")
    walls=np.concatenate([f for name,f in tris.items()if name.startswith("elevations")])
    side=walls[abs(walls[:,:,0]).max(axis=1)<.75][:,:,(1,2,0)]
    back=walls[np.abs(walls[:,:,1]-s.DEPTH).max(axis=1)<.79][:,:,(0,2,1)]
    report["east"]=coverage(side,np.array([(u,z)for u in np.arange(.12,s.DEPTH-.15,.169)
                           for z in np.arange(.18,s.H-.12,.219)]),"east")
    report["rear"]=coverage(back,np.array([(u,z)for u in np.arange(-95.73,-.073,.193)
                           for z in np.arange(.118,s.H-.1,.211)]),"north")
    # Test inside the portal at shoulder and head height. Aim along the
    # entry, through all glass, opaque wall, trim and open leaves.
    section=np.concatenate([f for name,f in tris.items()
                            if name.startswith(("interior","fitout","sections","elevations"))])
    mask=(section[:,:,1].min(axis=1)<s.DOOR+1.9)&(section[:,:,1].max(axis=1)>s.DOOR-.63)
    strip=section[mask][:,:,(0,2,1)]
    q=np.array([(x,z)for x in np.linspace(s.AISLE-1.47,s.AISLE+1.47,53)
                for z in np.linspace(s.LEVEL+.136,s.LEVEL+2.55,37)])
    hit=np.isfinite(profile(strip,q,False))|np.isfinite(profile(strip,q,True))
    if hit.any():raise ValueError(f"portal blocked at {q[hit][0]}")
    report["open_entry"]=len(q)
    report["sha256"]=sha256((model/"meshes.npz").read_bytes()).hexdigest()
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    doc=check(args.model)
    with args.out.open("x") as fp:json.dump(doc,fp,indent=2)
    print({k:v for k,v in doc.items()if k not in ("steps","sha256","closed_pieces")})
