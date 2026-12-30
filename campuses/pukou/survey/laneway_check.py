"""Check contacts and street evidence on the actual exported surface."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orchard_check import meshes
from monument_check import profile
from frame import dump
import laneway as l
import laneway_fit as f


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    items=scene["parts"]
    out=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        parts,mat=meshes(items,data,"yuying")
        surface=[]
        for p in items:
            if p["name"] not in ("land_tracks","land_marks","land_terrain"):continue
            k=p["key"]
            tri=data[k+"v"].astype(float)[data[k+"f"]]
            lo,hi=tri.min(1),tri.max(1)
            if p["name"]=="land_tracks":
                paved=tri[(lo[:,0]<-242)&(hi[:,0]>-397)&(lo[:,1]<-108)&(hi[:,1]>-172)]
            surface.append(tri[(lo[:,0]<-285)&(hi[:,0]>-397)&(lo[:,1]<-106)&(hi[:,1]>-141)])
        road=np.concatenate([*surface,parts["yuying_cycle_bay"]])
    from shapely import get_coordinates,line_interpolate_point
    curve=l.roadway()
    stations=np.linspace(3.5,curve.length+.851,1291)
    def along(d):
        xy=get_coordinates(line_interpolate_point(curve,d))
        xy[:,0]+=np.maximum(0.,d-curve.length)
        return xy
    delta=along(stations+.08)-along(stations-.08)
    norm=np.c_[-delta[:,1],delta[:,0]]/np.linalg.norm(delta,axis=1)[:,None]
    centre=along(stations)
    x=centre[:,0]
    reach=np.full(len(x),4.59)
    pick=x<l.BOTH[-1][0]
    n,s=l.sides(x[pick])
    reach[pick]=np.minimum(n-centre[pick,1],centre[pick,1]-s)-.387
    if min(reach)<2.3:raise ValueError(("Insufficient width",min(reach)))
    xy=centre[:,None,:]+norm[:,None,:]*(reach[:,None]*np.linspace(-1.,1.,31)[None,:])[:,:,None]
    z=profile(paved,xy.reshape(-1,2),False).reshape(xy.shape[:2])
    if not np.isfinite(z).all():
        gaps=xy[~np.isfinite(z)]
        raise ValueError(("Gap in Yuying Road",len(gaps),gaps[0],gaps[-1]))
    out["paving"]=dict(samples=z.size,narrowest_test_m=round(2*float(min(reach)),4),max_along_m=round(float(abs(np.diff(z,axis=0)).max()),5))
    materials=[a["name"] for a in scene["materials"]]
    # The wheel check uses the two low regions of the rotated tyre mesh.
    # Exclude the kickstand and pedals by material.
    tyre=[]
    for p in items:
        key=p["name"]
        if not key.startswith("yuying_cycle_") or not key[-1].isdigit():continue
        wheels=parts[key][mat[key]==materials.index("tread")].reshape(len(p["instances"]),2,-1,3)
        for pts in wheels.reshape(-1,wheels.shape[2],3):
            tyre.append(pts[pts[:,2]<pts[:,2].min()+.00012].mean(axis=0))
    q=np.array(tyre)
    dz=q[:,2]-profile(road,q[:,:2],False)
    if len(dz)!=46 or not np.isfinite(dz).all() or max(abs(dz))>.002:
        raise ValueError(("Tyre contact",len(dz),dz.min(),dz.max(),q[np.argmax(abs(dz))]))
    out["tyres"]=dict(n=len(q),max_error_mm=round(float(1000*max(abs(dz))),4))
    key="yuying_granite_orbs"
    orbs=parts[key][mat[key]==materials.index("granite")].reshape(10,-1,3)
    low=orbs[np.arange(10),orbs[:,:,2].argmin(1)]
    high=orbs[np.arange(10),orbs[:,:,2].argmax(1)]
    centres=.5*(low+high)
    feet=parts[key][mat[key]==materials.index("flag_hint")].reshape(10,-1,3)
    if np.max(np.abs(centres[:,:2]-np.array(l.WEST+l.EAST)))>.0002:
        raise ValueError("Stone position changed")
    # Cast a ring under the bevel, where the feet overlap both paving and paint.
    a=np.arange(20)*np.pi/10
    q=centres[:,None,:2]+.193*np.c_[np.cos(a),np.sin(a)]
    ground=profile(road,q.reshape(-1,2),False).reshape(10,-1)
    gap=ground-feet[:,:,2].min(1)[:,None]
    depth=low[:,2,None]-ground
    if not np.isfinite(gap).all() or gap.min()<.001 or depth.min()<.022:
        raise ValueError(("Bollard base",gap.min(1),depth.min(1)))
    out["base"]=dict(n=10,samples=gap.size,min_overlap_m=round(float(gap.min()),5),
                     min_pedestal_m=round(float(depth.min()),5))
    # Even the free-point fit is 4.68 px from the most oblique 2-08 pick.
    # Only the ground mesh can move a sphere vertically at this stage.
    for name,cam,points,pixels,limit in [("2-10",f.junction(l.JUNCTION),centres[:5],f.STONES,11.5),
                                         ("2-02",f.XR,centres[5:],f.RIGHT,2.4),
                                         ("2-08",f.A,centres[5:],f.DOWN,5.12)]:
        diff=np.linalg.norm(f.pix(cam,points)-pixels,axis=1)
        if max(diff)>limit:raise ValueError((name,diff))
        out[name]=dict(n=len(points),rms_px=round(float(np.mean(diff**2)**.5),4),
                       max_px=round(float(diff.max()),4))
    # Measure the full hump separating the west group from the single stone.
    q=parts["yuying_hump"]
    xyz=q[q[:,:,2].min(1)>6.65].reshape(-1,3)
    nearest=profile(road,xyz[:,:2],False)
    up=xyz[:,2]-nearest
    if not np.isfinite(up).all() or up.max()>.063 or up.max()<.029:raise ValueError(("Hump",up.max()))
    out["hump"]=dict(max_m=round(float(up.max()),5))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("model","out"):parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)
