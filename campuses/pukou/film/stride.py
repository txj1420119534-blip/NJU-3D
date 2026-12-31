"""Check eye height against three strips of tread and a sampled body volume.

A close sphere query on the actual mesh tests people-sized clearance. This is
an inspection of specified routes, not a guarantee of accessible circulation.
"""
import argparse
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from align import write_cases

STEP=.05
LIMITS = dict(max_abs_support_m=.205, max_rise_m=.215, min_headroom_m=1.98,
              min_body_radius_m=.25, min_abs_support_normal_z=.72)


def sample(path):
    """Subdivide every segment, retaining ALL the original frame positions."""
    points=np.asarray(path)[:,:3]
    d=np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1)
    if not np.all(np.isfinite(d)) or np.max(d)>2:
        raise ValueError("invalid walk or a gap in a continuous shot")
    cuts=np.ceil(np.maximum(d,.001)/STEP).astype(int)
    a=np.repeat(np.arange(len(cuts)),cuts)
    t=np.arange(len(a))-np.repeat(cuts.cumsum()-cuts,cuts)
    pts=points[a]+(t/cuts[a])[:,None]*(points[a+1]-points[a])
    pts=np.vstack((pts,points[-1]))
    direction=np.gradient(pts[:,:2],axis=0)
    norm=np.linalg.norm(direction,axis=1)
    use=norm>1.e-8
    if not np.any(use):
        raise ValueError("stationary camera")
    for axis in range(2):
        direction[:,axis]=np.interp(np.arange(len(pts)),np.where(use)[0],direction[use,axis]/norm[use])
    return pts,np.c_[pts[:,:2]+direction,pts[:,2]],np.r_[a,len(points)-1]


def compact(values):
    return np.asarray(values).round(5).tolist()


def measure(engine,model,route,output,*,inline=False,assess_plinth=False):
    scene=json.loads((model/"scene.json").read_text())
    names=[m["name"] for m in scene["materials"]]
    def material(i):
        return names[int(i)] if i>=0 else None
    source=model/"scene.pk4"
    data=json.loads(route.read_text())
    rig=[]
    meta=[]
    for shot in data["shots"]:
        first=shot["first"]
        pts,aim,frames=sample(data["frames"][first:first+shot["count"]])
        meta.append((shot["key"],pts,first+frames,len(rig)))
        rig.extend((None,None,p,q,18) for p,q in zip(pts,aim))
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        # Keep the full model in place. Only a 28-byte pose per sample
        # needs to travel to the profile query with a current renderer.
        dense=Path(tmp)/("foot.pk4" if inline else "foot.pkv")
        write_cases(source,dense,rig,compact=not inline)
        inputs=[dense] if inline else [source,"--rig",dense]
        text=subprocess.check_output([str(engine),"--profile",*inputs],text=True)
    raw=np.loadtxt(StringIO(text))
    if raw.shape!=(len(rig),14) or not np.array_equal(raw[:,0],np.arange(len(rig))):
        raise ValueError("unexpected profile output")
    if not np.isfinite(raw).all():
        raise ValueError("non-finite profile")
    summary=[]
    failed=[]
    ledges={}
    for key,pts,frames,start in meta:
        subset=raw[start:start+len(pts)]
        feet=subset[:,[1,4,7]]
        mats=subset[:,[2,5,8]]
        normals=subset[:,[3,6,9]]
        floor=pts[:,2:3]-1.66-feet
        jump=np.abs(np.diff(floor,axis=0,prepend=floor[:1]))
        dz=np.abs(feet).max(axis=1)
        body=np.sqrt(np.maximum(0,subset[:,10]**2-.06**2))
        overhead=subset[:,13]+1.66+feet[:,1]
        solid=np.array([i for i,v in enumerate(names) if v not in {"water","foam"}])
        checks={"support":(dz>LIMITS["max_abs_support_m"])|(~np.isin(mats,solid)).any(axis=1),
                "rise":jump.max(axis=1)>LIMITS["max_rise_m"],
                "normal":np.abs(normals).min(axis=1)<LIMITS["min_abs_support_normal_z"],
                "clearance":body<LIMITS["min_body_radius_m"],
                "head":overhead<LIMITS["min_headroom_m"]}
        if key in ("BankEightRing","BankEightLoop"):
            # The gravel circuit and its two flush seams have no steps.
            checks["gravel"]=(dz>.027)|(jump.max(axis=1)>.021)
        if key=="BankGap":
            # Flat cross-passage. A tree pit cap can be as low as
            # 205 mm, just within the allowance for full stairs.
            caps=[i for i,v in enumerate(names) if v in ("ash2","cap_warm")]
            checks["pit"]=(dz>=.017)|np.isin(mats,caps).any(axis=1)
        issues=[]
        for kind,bad in checks.items():
            idx=np.flatnonzero(bad)
            if not len(idx):
                continue
            for section in np.split(idx,np.where(np.diff(idx)>1)[0]+1):
                a,b=section[0],section[-1]
                i=section[len(section)//2]
                issues.append(dict(reason=kind,frames=[int(frames[a]),int(frames[b])],
                    near=compact(pts[i]),left_center_right_m=compact(feet[i]),
                    floor=[material(m) for m in mats[i]],nearby=material(subset[i,11]),
                    clearance_at_m=round(float(subset[i,12]),3)))
        worst=int(np.argmax(dz))
        report=dict(key=key,samples=len(pts),max_abs_support_m=compact(dz[worst]),
                    peak_support=dict(frame=int(frames[worst]),near=compact(pts[worst]),
                        left_center_right_m=compact(feet[worst]),
                        floor=[material(m) for m in mats[worst]]),
                    p98_abs_support_m=compact(np.quantile(dz,.98)),
                    high_m=compact(-feet.min()),low_m=compact(feet.max()),max_rise_m=compact(jump.max()),
                    min_headroom_m=compact(overhead.min()),min_body_radius_m=compact(body.min()),
                    min_abs_support_normal_z=compact(np.abs(normals).min()),
                    max_gap_m=compact(np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1).max()),
                    floor_materials=sorted(str(material(m)) for m in np.unique(mats)),issues=issues)
        print(key, "dz, rise, clearance, head",*(report[k] for k in (
              "max_abs_support_m","max_rise_m","min_body_radius_m","min_headroom_m")), len(issues))
        if issues:
            failed.append(key)
        if assess_plinth and key=="StarWalk":
            import ledge
            # Preserve every ordinary issue above. A plinth inspection
            # can only account for two specified raised stone courses.
            aim=np.asarray([row[3] for row in rig[start:start+len(pts)]])
            surface=np.array([[material(v) for v in row] for row in mats])
            if key in ledges:raise ValueError("Duplicate plinth traverse")
            ledges[key]=ledge.inspect(scene["metadata"]["star"],pts,aim,frames,
                                      floor,surface,LIMITS["max_rise_m"])
            print("Plinth inspection only, outside ordinary walking limits:",key)
        summary.append(report)
    result=dict(source_sha256=sha256(source.read_bytes()).hexdigest(),
                route_sha256=sha256(route.read_bytes()).hexdigest(),limits=LIMITS,
                offsets_m=[-.19,0,.19],height_m=1.66,interval_m=STEP,body_centerline_m=[.5,1.7],
                body_vertical_step_m=.12,body_query_limit_m=.70,eye_up_limit_m=4,
                samples=len(raw),review=failed,shots=summary)
    pending=[row["key"] for row in summary
             if any(q["reason"]!="rise" or row["key"] not in ledges for q in row["issues"])]
    if assess_plinth:
        result.update(plinth=ledges,unclassified=pending)
    with output.open("x") as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
    if pending:
        raise SystemExit("Review foot and body geometry for "+", ".join(pending))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for field in ("engine","model","route","output"):
        ap.add_argument(field,type=Path)
    ap.add_argument("--inline",action="store_true",help="Copy mesh for a pre-P39 renderer")
    ap.add_argument("--assess-plinth",action="store_true",
                    help="Separately verify two high stone ledges, retaining ordinary alerts")
    opt=ap.parse_args()
    measure(opt.engine,opt.model,opt.route,opt.output,inline=opt.inline,assess_plinth=opt.assess_plinth)
