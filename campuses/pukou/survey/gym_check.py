"""Inspect the actual roof, apron, playing floor and instances in the NPZ."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import profile
from vault import (X,Y,Z,FLOOR,FIRST,LAND,GOING,RAMP,WIDTH,N,INSIDE,BACK,SCALE,place,
                   CROWN,SPAN,INSET,corner,SPORTS_BASE,PILLAR,PORCH,PILLAR_OFFSET,arc)


def gable_test(skin):
    """Probe both ends through the wall, including the separated glass.

    Furniture, wall mats, wing enclosures and distant geometry cannot
    count as a wall. Only the open passage is omitted on the south.
    """
    limit=SPAN-INSET
    x=np.linspace(-limit+.12,limit-.12,319)
    z=np.arange(.077,CROWN,.173)
    pts=np.array([(u,w) for u in x for w in z if w<arc(u/limit,True)[2]-.096])
    out={}
    for target,front in (("south",True),("north",False)):
        ray=pts
        if front:ray=pts[(abs(pts[:,0])>1.387)|(pts[:,1]<FLOOR)|(pts[:,1]>2.949)]
        tri=skin.copy()
        if not front:tri[:,:,1]-=BACK
        tri=tri[np.max(np.abs(tri[:,:,1]),axis=1)<1.19][:,:,(0,2,1)]
        hit=np.isfinite(profile(tri,ray,True))|np.isfinite(profile(tri,ray,False))
        if not hit.all():
            gap=ray[~hit]
            raise ValueError(f"{target} gable has {len(gap)} missed rays, first at {gap[0]}")
        out[target]=len(hit)
    return out


def review(model):
    info=json.loads((model/"scene.json").read_text())
    parts={p["name"].split("_",1)[1]:p for p in info["parts"] if p["group"]=="gym"}
    if tuple(info["metadata"]["gym"])!=SPORTS_BASE:raise ValueError("inconsistent viewer data")
    if info["metadata"]["gym_scale"]!=SCALE:raise ValueError("fieldhouse scale")
    era=info["metadata"]["gym_era"]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        def triangles(name):
            k=parts[name]["key"]
            return (src[k+"v"].astype(float)[src[k+"f"]]-place(X,Y,Z))/SCALE
        roof=triangles("vault")
        mat=src[parts["vault"]["key"]+"m"]
        seen={info["materials"][int(i)]["name"] for i in np.unique(mat)}
        if ("shell" in seen)!=(era=="review") or ("roof_rust" in seen)!=(era=="vr"):
            raise ValueError("roof selection")
        ar=np.linspace(-1.027,1.027,61)
        corners=[corner(float(np.sin(a)/np.sin(1.027)),inside,north)
                 for a in ar for inside in (False,True) for north in (False,True)]
        distance=cKDTree(roof.reshape(-1,3)).query(corners)[0]
        if max(distance)>.0001:raise ValueError("roof controls not present")
        if abs(roof[:,:,2].max()-CROWN)>.001:raise ValueError("crown")
        x=np.linspace(-SPAN+INSET+.48,SPAN-INSET-.48,91)
        xy=np.array([(u,v)for u in x for v in np.linspace(.36,BACK-.36,37)])
        top=profile(roof,xy,False)
        underside=profile(roof,xy,True)
        if not np.all(np.isfinite([top,underside])) or min(top-underside)<.8:
            raise ValueError("gap, inverted face or inconsistent soffit")
        floor=triangles("gym_floor")
        heights=profile(floor,xy,False)
        if not np.isfinite(heights).all() or max(abs(heights-FLOOR))>.001:
            raise ValueError("playing surface not flush")
        # Keep the exposed tread samples away from the nosing.
        skin=triangles("forecourt")
        t=skin[skin[:,:,2].max(axis=1)<FLOOR+.001]
        x=[u for u in np.linspace(-INSIDE+.39,INSIDE-.39,201) if abs(u-RAMP)>WIDTH*.5+.05]
        steps=[]
        for i in range(N):
            y=FIRST+(i+.5)*GOING
            z=profile(t,np.array([(u,y)for u in x]),False)
            if not np.isfinite(z).all() or max(abs(z-(i+1)*FLOOR/N))>.001:
                raise ValueError("missing tread")
            steps.append(round(float(z.mean())*SCALE,5))
        ramp=np.array([(u,v) for v in np.linspace(FIRST+.035,LAND-.04,43)
                       for u in np.linspace(RAMP-WIDTH*.45,RAMP+WIDTH*.45,19)])
        err=profile(t,ramp,False)-FLOOR*(ramp[:,1]-FIRST)/(LAND-FIRST)
        if not np.isfinite(err).all() or max(abs(err))>.001:raise ValueError("ramp mismatch")
        # Obtain the underside of each foot from the actual serialised
        # cylinder. Comparing only the proposed disk to a tread could
        # validate a proposal against a stale scene.
        p=skin.reshape(-1,3)
        foot=p[np.abs(p[:,2]-FLOOR)<.0001,:2]
        rows=[]
        for sign in (-1,1):
            expected=np.array((sign*PILLAR,-PORCH+PILLAR_OFFSET))
            pts=np.unique(foot[np.linalg.norm(foot-expected,axis=1)<.718],axis=0)
            if len(pts)!=48:raise ValueError("incomplete column rings")
            center=pts.mean(axis=0)
            radius=np.linalg.norm(pts-center,axis=1)
            outer=pts[radius>.44]
            if len(outer)!=24 or max(abs(radius[radius>.44]-.459))>.0001:
                raise ValueError("column base diameter")
            angles=np.arctan2(*(outer-center)[:,::-1].T)
            rim=outer[np.argsort(angles)]
            rows.extend(rim*t+np.roll(rim,1,axis=0)*(1.-t) for t in (0.,1./3,2./3))
            if max(abs(center-expected))>.0001:raise ValueError("column origin differs from controls")
        base=np.vstack(rows)
        levels=profile(t,base,False)
        if not np.allclose(levels,FLOOR,atol=.001):raise ValueError("column overhang")
        sets=("badminton","mesh","pingpong","ac","benches","weight_rack")
        counts={k:len(parts[k]["instances"]) for k in sets}
        if parts["mesh"]["instances"]!=parts["badminton"]["instances"]:
            raise ValueError("nets not registered with the mats")
        if min(counts.values())<1:raise ValueError("missing equipment")
        walls=gable_test(np.concatenate([triangles(k) for k in parts
                                         if k=="walls" or k.startswith("walls_")]))
        for k in sets:
            for u,v,h,angle,scale in parts[k]["instances"]:
                if abs(h-place(X,Y,Z)[2]-SCALE*FLOOR)>.0001 or scale!=1:raise ValueError("support or scale")
    return dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),era=era,
                surface_materials=sorted(seen),controls=len(corners),
                scale=SCALE,max_error_mm=round(float(max(distance)*1000*SCALE),5),
                sections=len(xy),shell_gap_min_m=round(float(min(top-underside))*SCALE,5),
                roof_clearance_min_m=round(float(min(underside-heights))*SCALE,5),
                step_heights_m=steps,step_samples=N*len(x),ramp_samples=len(ramp),column_samples=len(base),
                ramp_max_error_mm=round(float(max(abs(err))*1000*SCALE),5),instances=counts,
                wall_rays=walls)


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("model",type=Path)
    cmd.add_argument("out",type=Path)
    args=cmd.parse_args()
    report=review(args.model)
    with args.out.open("x") as f:json.dump(report,f,indent=2)
    print(report)
