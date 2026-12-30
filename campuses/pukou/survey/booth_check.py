"""Inspect actual roof and window meshes, the two doorways and view position.

Pixels refer to the western view B of press_fit. These additional readings
give local dimensions only. Both passes share the same camera correction.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from banks_fit import stats
from banks_check import normal
from platform_fit import backproject,project
from press_fit import B,EYES
import press as r

# From the north end (image left). Centre of housing is read separately.
TOP=np.array([(306,162),(369,164),(389,164),(501,169),(523,169),(592,171)])
BOTTOM=np.array([(306,184),(501,191),(592,194)])
BIAS=np.array(r.BIAS[:2])


def uv(a):
    u,v=r.local(a[...,0],a[...,1])
    return np.stack((u,v,a[...,2]),axis=-1)


def unproject(pixels,plane):
    # Intersect the optical rays with a vertical plane parallel to v,
    # rather than with the façade of an axis-aligned building.
    a,b=[uv(backproject(*B,np.asarray(pixels)+BIAS,0,z)) for z in (-360.,-350.)]
    return a+(b-a)*((plane-a[:,0])/(b[:,0]-a[:,0]))[:,None]


def rear(t):
    a=uv(t)
    a=a[np.abs(a[:,:,0].mean(axis=1)-(r.BACK+.091))<.003]
    if len(a)!=6:raise ValueError(("Rear windows",len(a)))
    quads=np.array([np.unique(f.reshape(-1,3),axis=0) for f in
                    np.split(a[np.argsort(a[:,:,1].mean(axis=1))],3)])
    lo=quads.min(axis=1)
    hi=quads.max(axis=1)
    if not np.allclose(lo[:,2],r.SILL) or not np.allclose(hi[:,2],r.LINTEL):
        raise ValueError(("Window height",lo,hi))
    # Select the actual four corners of each pane in elevation.
    h=[row for q in quads[::-1] for row in sorted([p for p in q if p[2]>5.9],key=lambda a:-a[1])]
    k=[row for q in quads[::-1] for row in sorted([p for p in q if p[2]<5.4],key=lambda a:-a[1])]
    points=np.array([r.world(*v) for v in h+[k[i] for i in (0,3,5)]])
    pixels=np.vstack([TOP,BOTTOM])
    dims=unproject(pixels,r.BACK)
    err=project(EYES[1],points)-BIAS-pixels
    check=stats(np.linalg.norm(err,axis=1))
    if check["maximum"]>3.7:raise ValueError(("Rear projection",check,err))
    return dict(widths_m=(hi[:,1]-lo[:,1]).tolist(),readings_m=dims.tolist(),
                housing_m=unproject([(376,213)],r.BACK).tolist(),window_px=check,
                residuals_px=err.tolist())


def canopy(t):
    a=uv(t)
    z=np.array([r.eave(u)-.049 for u in a[:,:,0].flat]).reshape(-1,3)
    if (len(t)!=12 or abs(z-a[:,:,2]).max()>.00005 or
            abs(a[:,:,0]-r.GUTTER).min()>.00005 or normal(a)[:,2].min()<1.):
        raise ValueError("Roof planes")
    glass=sh.union_all(sh.polygons(a[:,:,:2]))
    area=(r.FRONT-.182-r.BACK-r.THICK)*(2*r.ROOM-.37)
    if abs(glass.area-area)>.00035:raise ValueError(("Skylight",glass.area,area))
    return dict(aperture_m2=glass.area,sheets=len(t)//2,
                low_z=float(a[:,:,2].min()),high_z=float(a[:,:,2].max()))


def doors(parts,eye):
    # A 1.14 m wide inspection strip through both doors and the room.
    u,v=np.meshgrid(np.linspace(-2.644,-1.504,73),np.linspace(-8.663,8.663,593))
    p=np.array([r.world(x,y) for x,y in zip(u.ravel(),v.ravel())])
    h=profile(parts["press_levels"],p,False)
    if not np.isfinite(h).all() or abs(h-r.YARD).max()>.001:
        raise ValueError(("Floor",h.min(),h.max()))
    other=np.vstack([a for k,a in parts.items() if k!="press_levels"])
    # The 14.8 mm granite thresholds stand on the slab. Include their
    # top faces in the walking surface and exclude buried undersides.
    step=other[other[:,:,2].max(1)<r.YARD+.026]
    h=np.maximum(h,profile(step,p,False))
    roof=profile(other[other[:,:,2].max(1)>=r.YARD+.026],p,True)
    # Skylights are double-sided single sheets in a separate batch.
    for k,tri in parts.items():
        if k.startswith("press_canopy_") and k.endswith("_glazing"):
            roof=np.minimum(roof,profile(tri[:,::-1],p,True))
    gap=roof-h
    if not np.isfinite(gap).all() or gap.min()<2.31:raise ValueError(("Head",gap.min()))
    # Test for narrow obstacles along the full length, including vertical
    # faces normal to the corridor, which are missed by floor rays.
    t=uv(other)
    t=t[(t[:,:,2].min(1)<r.YARD+2.21)&(t[:,:,2].max(1)>r.YARD+.026)]
    band=sh.box(u.min(),v.min(),u.max(),v.max())
    patches=sh.convex_hull(sh.multipoints(t[:,:,:2]))
    hit=sh.intersects(patches,band)
    if hit.any():raise ValueError(("In door",t[hit][0]))
    pos=np.array(eye)
    height=float(pos[2]-profile(parts["press_levels"],pos[None,:2],False)[0])
    if abs(height-1.66)>.0001:raise ValueError(("Bleacher",height))
    return dict(headroom_min_m=float(gap.min()),strip_m=[float(np.ptp(u)),float(np.ptp(v))],
                points=len(p),triangles=len(t),eye_m=height)


def supports(vertices,parts):
    # End rings of each 62 mm upright. Inspect where they meet the
    # support surfaces rather than measuring the rail's bounding box.
    v=np.lib.stride_tricks.sliding_window_view(vertices,20,axis=0).transpose(0,2,1)
    cap=v[:,:10,:]
    mask=((np.ptp(cap[:,:,2],1)<.00005)&(np.ptp(v[:,10:,2],1)<.00005)&
          (abs(v[:,10,2]-v[:,0,2])>.35)&(abs(np.ptp(cap[:,:,0],1)-.062)<.00005))
    rings=v[mask]
    rings=rings[np.max(abs(rings[:,10:,:2]-rings[:,:10,:2]),axis=(1,2))<.00005]
    if len(rings)!=149:
        raise ValueError(("Railing posts",len(rings)))
    points=rings[:,:10,:].mean(axis=1)
    top=np.concatenate([parts["press_"+k] for k in ("levels","joints","parapets")])
    z=profile(top,points[:,:2],False)
    seated=z-points[:,2]
    if not np.isfinite(seated).all() or seated.min()<.012 or seated.max()>.434:
        raise ValueError(("Unseated post",points[seated.argmin()],seated.min(),seated.max()))
    return dict(posts=len(rings),embedded_m=[float(seated.min()),float(seated.max())])


def audit(root):
    scene=json.loads((root/"scene.json").read_text())
    with np.load(root/"meshes.npz",allow_pickle=False) as data:
        parts={p["name"]:data[p["key"]+"v"].astype(float)[data[p["key"]+"f"]]
               for p in scene["parts"] if p["group"]==r.KEY}
        key=next(p["key"] for p in scene["parts"] if p["name"]=="press_balustrades")
        feet=supports(data[key+"v"].astype(float),parts)
    def panes(name):
        return np.concatenate([v for k,v in parts.items()
                               if k.startswith("press_"+name+"_") and k.endswith("_glazing")])
    return dict(arrays=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                rear=rear(panes("booth")),skylight=canopy(panes("canopy")),
                feet=feet,doors=doors(parts,scene["cameras"]["Bleacher"]["eye"]))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("report",type=Path)
    opts=cli.parse_args()
    results=audit(opts.root)
    dump(opts.report,results)
    print(results["rear"]["window_px"],results["skylight"],results["feet"],results["doors"])
