"""Recover sports apparatus and residuals from completed geometry."""
from pathlib import Path
from hashlib import sha256
import sys
import argparse
import json

import numpy as np
import shapely as sh
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import banks
import banks_fit as fit
from frame import dump
from monument_check import profile
from platform_fit import project


def regularize():
    def error(v):
        u,du,y,dy,z=v
        xyz=np.array([(*banks.world(u+du*i,y+dy*i),banks.TREAD+z) for i in range(9,0,-1)])
        # Normalize by the two RMS values measured in P34 E. The view
        # through the branches has lower precision than the nadir.
        return np.vstack([project(fit.M["K"],xyz)-fit.BAR_K[1:],
                          (project(fit.M["J"],xyz)-fit.BAR_J[1:])*6.07/8.37]).ravel()
    r=least_squares(error,[-13.4,2.963,6.756,-.038,1.512],loss="soft_l1",f_scale=5.)
    if not r.success:raise ValueError(r.message)
    return r.x.tolist()


def audit(root):
    sc=json.loads((root/"scene.json").read_text())
    parts={p["name"].removeprefix("sportAnnex_"):p for p in sc["parts"] if p["group"]=="sportAnnex"}
    gold=next(i for i,v in enumerate(sc["materials"]) if v["name"]=="rig_yellow")
    counts=dict(bars_fixed=10,bars_mobile=10,climbing=5,overhead=3,pole=34,pullup=30)
    feet=[];rails=[];bar=[];tips=[];outlines=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        def load(name):
            k=parts[name]["key"]
            return src[k+"v"].astype(float),src[k+"f"],src[k+"m"]
        def points(name):
            v,f,_=load(name)
            return v[f]
        land=np.vstack([points("pad"),points("joints")])
        for name,n in counts.items():
            v,f,m=load(name)
            pos=parts[name]["instances"]
            if len(pos)!=n:raise ValueError((name,len(pos),n))
            for x,y,z,yaw,s in pos:
                a,b=np.cos(yaw)*s,np.sin(yaw)*s
                q=v@np.array([[a,b,0],[-b,a,0],[0,0,s]])+[x,y,z]
                if name=="pullup":
                    for i in (0,1):
                        local=q[v[:,0]==[v[:,0].min(),v[:,0].max()][i]]
                        tips.append(local.mean(axis=0))
                    continue
                feet.extend(q[v[:,2]<1.e-6])
                outlines.append(sh.convex_hull(sh.MultiPoint(q[:,:2])))
                if name=="pole":bar.append([x,y,q[:,2].max()])
                if name=="bars_fixed":
                    # The paired yellow grips are centered symmetrically
                    # about the frame. Recover the centre of their envelope.
                    p=q[f[m==gold].ravel()]
                    rails.append((p.max(0)+p.min(0))*.5)
    stems=np.array(bar)
    span=np.array(tips)[:,None,:]-stems[None,:,:]
    attached=(np.linalg.norm(span[:,:,:2],axis=2)<.001)&(span[:,:,2]<0.)&(span[:,:,2]>-.2)
    if not attached.any(axis=0).all() or not attached.any(axis=1).all():raise ValueError("Detached bars")
    feet=np.asarray(feet)
    diff=feet[:,2]-profile(land,feet[:,:2],False)
    if not np.isfinite(diff).all() or abs(diff).max()>.0041:raise ValueError(("Unsupported",diff.min(),diff.max()))
    i,j=np.triu_indices(len(outlines),1)
    shapes=np.array(outlines)
    gap=sh.distance(shapes[i],shapes[j])
    if gap.min()<.25:raise ValueError(("Frame spacing",gap.min()))
    pts=np.array(rails)[:0:-1]
    errors={k:fit.stats(project(fit.M[k],pts)-obs[1:]) for k,obs in (("K",fit.BAR_K),("J",fit.BAR_J))}
    for k,v in errors.items():
        if v["rms"]>10. or v["maximum"]>18.:raise ValueError((k,v))
    held=project(fit.M["K"],[rails[0]])[0]-[244.,764.]
    if np.linalg.norm(held)>16.:raise ValueError(("Unfitted west pair",held))
    return dict(mesh_sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                positions=counts,tips=int(len(tips)),feet=int(len(feet)),gap_m=float(gap.min()),
                support_m=[float(diff.min()),float(diff.max())],regularized=regularize(),
                bar_px=errors,west_K_px=held.tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    result=audit(args.root)
    print(result)
    dump(args.report,result)
