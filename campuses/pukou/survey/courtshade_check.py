"""Read back the planting, double lamps and occupied tree pits at 3-11."""
from hashlib import sha256
from pathlib import Path
import argparse
import sys
import json

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import camera_matrix,project
from ridge_green_check import world
from banks_check import normal
import banks_fit as fit
import courtshade as q


def sightings(roots,heads,edge):
    tree=cKDTree(roots[:,:2])
    def bases(xy):
        d,i=tree.query(np.array(xy)[:,:2])
        if np.max(d)>.0002:raise ValueError(("Unrecorded base",xy[np.argmax(d)]))
        return roots[i]
    h=project(fit.M["H"],bases([r[:2] for r in q.SOUTH]))
    dh=h-[(276,257),(314,211),(579,96),(675,117),(980,192),(1344,304),(1640,311)]
    d=project(fit.M["D"],bases(q.EAST))*(1040/1480)
    dd=d-[(827,1021),(838,950),(858,798),(867,716),(881,578),(902,413),(919,325)]
    u=camera_matrix(*fit.crop(fit.g.COURTS,"front",2176,0,1536,.76))
    du=project(u,bases(q.NORTH+q.LAMPS))-[(639,258),(666,201),(730,79),(585,374),(722,99)]
    # The far crossbar is cropped. Compare corners of the near pair
    # by the common support centre at the top of the mast.
    peak=project(u,[heads[np.argmin(np.asarray(heads)[:,1])]])[0]
    stats={k:fit.stats(a) for k,a in (("H",dh),("D1040",dd),("U",du))}
    if any(r["maximum"]>9. for r in stats.values()) or max(abs(peak-[585.,157.]))>6.:
        raise ValueError(("Reprojection",stats,peak))
    import west_runoff as w
    primary=np.array([*w.BASES,w.LIGHT,w.OTHER])
    gap,indices=cKDTree(roots[:,:2]).query(primary)
    new=np.asarray(heads)[np.argmin(np.asarray(heads)[:,0])]
    east=np.asarray(heads)[np.argmin(np.linalg.norm(np.asarray(heads)[:,:2]-q.LAMPS[-1],axis=1))]
    if max(gap)>.0002 or np.linalg.norm(new[:2]-w.LIGHT)>.0002:
        raise ValueError("Missing western lamp or tree row")
    west=w.check_frame(roots[indices],new,edge,east)
    sample=camera_matrix(*fit.crop(fit.g.COURTS,"front",8704,1536+268/.37,5120+454/.37,.37*1.4))
    offsets=project(sample,bases(w.BELOW))-np.array(w.BELOW)[:,3:]
    if np.max(abs(offsets))>.84:raise ValueError(("Southern plantings",offsets))
    west["south"]=fit.stats(offsets)
    return dict(components=stats,peak=peak.tolist(),west=west)


def survey(root):
    sc=json.loads((root/"scene.json").read_text())
    parts={p["name"]:p for p in sc["parts"]}
    colors=[m["name"] for m in sc["materials"]]
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        def top(name,*mats):
            k=parts[name]["key"]
            t=file[k+"v"].astype(float)[file[k+"f"]]
            if mats:t=t[np.isin(file[k+"m"],[colors.index(m) for m in mats])]
            x,y,_=t.transpose(2,0,1)
            t=t[(x.min(1)<-409.)&(x.max(1)>-515.)&(y.min(1)<285.)&(y.max(1)>119.)]
            return t[normal(t)[:,2]>1.e-8]
        edge=float(top("ball_surfaces","surf_rim")[:,:,0].min())
        runoff=top("ball_runoff")
        if abs(runoff[:,:,0].min()-edge)>.0001:raise ValueError("Inconsistent west rim")
        soil=top("ball_passage","soil")
        empty=top("ball_passage","turf_straw")
        centres=np.vstack([soil,empty]).reshape(5,6,3).mean(axis=1)
        bed=np.vstack([top("land_terrain"),top("ball_westbank"),top("ball_eastbank"),soil])
        paving=np.vstack([top(k) for k in ("land_walkways","land_tracks","ball_landing",
                          "ball_surfaces","ball_passage","ball_pavers","ball_retaining")])
        paving=np.vstack([paving,runoff])
        roots=[]
        heads=[]
        over=[]
        count=0
        for name,part in parts.items():
            if part["group"]!=q.KEY:continue
            k=part["key"]
            v=file[k+"v"].astype(float)
            for pos in part["instances"]:
                xyz=world(v,pos)
                if xyz[:,2].min()>pos[2]-.073:raise ValueError(("Floating",name,pos))
                roots.append(pos[:3])
                if name.endswith("_flood"):
                    heads.append([*pos[:2],xyz[:,2].max()])
                # Probe the complete tree. For the tiled walk, remove
                # only the inside of the three occupied pits.
                count+=len(xyz)
                take=xyz[xyz[:,2]<8.412]
                over.append(take)
    roots=np.array(roots)
    if len(heads)!=3 or len(roots)!=len(list(q.court(centres[:,:2]))):
        raise ValueError(("Count",len(roots),len(heads)))
    dist=cKDTree(roots[:,:2]).query(centres[:,:2])[0]
    if max(dist[:3])>.0001 or min(dist[3:])<1.4:raise ValueError(("Occupied pits",dist))
    err=np.abs(roots[:,2]-profile(bed,roots[:,:2],False))
    if not np.isfinite(err).all() or max(err)>.0005:raise ValueError(("Soil",max(err)))
    pts=np.vstack(over)
    pit=cKDTree(centres[:3,:2]).query(pts[:,:2],p=np.inf)[0]
    pts=pts[pit>.482]
    gap=pts[:,2]-profile(paving,pts[:,:2],False)
    if not np.isfinite(gap).any() or min(gap)<2.34:
        raise ValueError(("Clearance",min(gap),pts[gap.argmin()]))
    return dict(scene=sha256((root/"scene.json").read_bytes()).hexdigest(),
                arrays=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                observations=sightings(roots,heads,edge),root_error_m=float(max(err)),stems=len(roots)-len(heads),
                lights=len(heads),vertices=count,over=int(np.isfinite(gap).sum()),
                below_m=float(gap.min()),at=pts[gap.argmin()].tolist(),pits=dist.tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    result=survey(args.model)
    print(result)
    dump(args.report,result)
