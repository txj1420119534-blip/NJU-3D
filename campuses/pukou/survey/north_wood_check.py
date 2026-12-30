"""Root contact, low branches, crown controls and the Lanshan Road sign."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from banks_check import normal
from banks_fit import stats
from frame import dump
from monument_check import profile
import lanshan
import lanshan_row as q
from oval_check import footprint


def opening(turn,parts,pave):
    import banks
    a,b=np.asarray(turn)
    t=np.linspace(.013,.987,26)
    u,v,w,e,h=(a+t[:,None]*(b-a)).T
    # Leave less than 3 cm at each curb. Continue onto the upper
    # walk and west to both wheel paths of Xishan Road.
    f=np.linspace(-.392,1.213,202)
    xx=v[:,None]+(e-v)[:,None]*f
    crossing=np.c_[xx.ravel(),np.repeat(u,len(f))]
    path=sh.LineString([banks.OUTLET,*lanshan.WALK])
    axis=sh.get_coordinates(sh.line_interpolate_point(path,np.linspace(.25,41.6,563)))
    g=np.gradient(axis,axis=0)
    side=np.c_[-g[:,1],g[:,0]]/np.linalg.norm(g,axis=1)[:,None]
    lane=(axis[:,None,:]+side[:,None,:]*np.linspace(-2.131,2.131,51)[None,:,None]).reshape(-1,2)
    pts=np.concatenate([crossing,lane])
    floor=profile(pave,pts,False)
    if not np.isfinite(floor).all():raise ValueError(("Return pavement",pts[~np.isfinite(floor)][0]))
    cloud=np.concatenate(parts)
    x,y,_=cloud.transpose(2,0,1)
    cut=cloud[(x.min(1)<-349.)&(x.max(1)>-368.)&(y.min(1)<321.)]
    # Include both normals of single-sided foliage.
    top=profile(np.concatenate([cut,cut[:,::-1]]),pts,True)
    gap=top-floor
    if gap.min()<2.52:raise ValueError(("Return overhead",gap.min(),pts[gap.argmin()]))
    def meter(a):
        return dict(rays=len(a),hits=int(np.isfinite(a).sum()),
                    least_m=float(min(a)) if np.isfinite(a).any() else None)
    return dict(crossing=meter(gap[:len(xx.ravel())]),road=meter(gap[len(xx.ravel()):]))


def audit(root):
    scene=json.loads((root/"scene.json").read_text())
    parts={item["name"]:item for item in scene["parts"]}
    data=np.load(root/"meshes.npz",allow_pickle=False)
    names=[m["name"] for m in scene["materials"]]
    def top(name,*mats):
        k=parts[name]["key"]
        t=data[k+"v"].astype(float)[data[k+"f"]]
        if mats:t=t[np.isin(data[k+"m"],[names.index(m) for m in mats])]
        x,y,z=t.transpose(2,0,1)
        keep=(x.min(1)<-148.)&(x.max(1)>-445.)&(y.max(1)>124.)&(y.min(1)<429.)
        t=t[keep]
        return t[normal(t)[:,2]>1.e-8]
    soil=np.vstack((top("land_terrain"),top("track_embankment"),top("lanDetails_verge","clay")))
    pave=np.vstack([top(n) for n in ("land_tracks","land_walkways","track_arena",
                                    "track_stands","northGate_wall","westwalk_lane",
                                    "polyRoad_paving","northCourt_body","northWorks_body") if n in parts])
    roots=[]
    lower=[]
    counts=Counter()
    evaluated=0
    for name,p in parts.items():
        if p["group"]!=q.KEY:continue
        k=p["key"]
        xyz=data[k+"v"].astype(float)
        faces=data[k+"f"]
        h=xyz[:,2].max()
        stem=name.split("_",1)[1].rstrip("0123")
        for x,y,z,a,s in p["instances"]:
            counts[stem]+=1
            v=xyz*s
            radius=np.max(np.linalg.norm(v[(v[:,2]>0)&(v[:,2]<.8),:2],axis=1),initial=.0)
            roots.append([x,y,z,h*s+z,v[:,2].min()+z,radius])
            evaluated+=len(faces)
            if x< -390. or y<283. or y>368. or x> -185.:continue
            c,d=np.cos(a),np.sin(a)
            v[:,:2]=v[:,:2]@np.array([[c,d],[-d,c]])
            v+=[x,y,z]
            t=v[faces]
            lower.append(t[t[:,:,2].min(1)<13.])
    roots=np.array(roots)
    xy=roots[:,:2]
    support=profile(soil,xy,False)
    under=roots[:,4]-support
    embed=support-roots[:,2]
    road=footprint(pave)
    separation=sh.distance(road,sh.points(xy))-roots[:,5]
    issues=np.nonzero((~np.isfinite(support))|(under>-.08)|(abs(embed)>.164)|(separation<.061))[0]
    if len(issues):
        raise ValueError(("Planting",np.c_[roots[issues],embed[issues],separation[issues]].round(4).tolist()))
    pts=np.array(q.high())
    ix=np.linalg.norm(xy[:,None]-pts[None,:,:2],axis=2).argmin(0)
    residual=np.linalg.norm(roots[ix][:,[0,1,3]]-pts,axis=1)
    if residual.max()>.001:raise ValueError(("Crown envelope",residual))
    # Ground mode uses the same gate approach as the 3D guide. Shoot
    # vertical rays across both sides, stopping just before the road.
    line=sh.LineString(lanshan.LANE)
    axis=sh.get_coordinates(sh.line_interpolate_point(line,np.arange(0.,line.length-.8,.13)))
    d=np.gradient(axis,axis=0)
    d/=np.linalg.norm(d,axis=1)[:,None]
    xys=(axis[:,None,:]+d[:,None,::-1]*[1.,-1.]*np.linspace(-2.959,2.959,31)[None,:,None])
    xys=xys.reshape(-1,2)
    ceiling=profile(np.concatenate(lower),xys,True)
    floor=profile(pave,xys,False)
    height=ceiling-floor
    if not np.isfinite(floor).all() or height.min()<2.58:
        raise ValueError(("Limb",height.min(),xys[height.argmin()]))
    # Derive the sign-board and mounting clearance from the blue metal.
    k=parts["lanDetails_sign"]["key"]
    t=data[k+"v"].astype(float)[data[k+"f"][data[k+"m"]==names.index("lanshan_blue")]]
    v=t.reshape(-1,3)
    centre=(v.max(0)+v.min(0))*.5
    shift=centre-[0.,-.073,0.]-q.SIGN
    outer=np.ptp(v,axis=0)
    if np.linalg.norm(shift)>.001 or abs(outer[[0,2]]-q.PANEL+[.096,.11]).max()>.001:
        raise ValueError(("Panel",shift,outer))
    ground=profile(soil,v[:,:2],False)
    clearance=float(v[:,2].min()-ground.max()-.116-.055)
    if clearance<4.56:raise ValueError(("Low sign",clearance))
    return dict(sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                trees=len(xy),by_type=counts,triangles=evaluated,control_m=stats(residual),
                turn=opening(scene["metadata"]["banks"]["turn"],lower,pave),
                soil_delta_m=[float(embed.min()),float(embed.max())],
                least_depth_m=float(-under.max()),road_gap_m=float(separation.min()),
                overhead_rays=len(xys),below_limit=int(np.isfinite(height).sum()),
                minimum_clear_m=float(height.min()),sign_m=centre.tolist(),sign_clear_m=clearance)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    record=audit(args.model)
    print(record)
    dump(args.report,record)
