"""Inspect evaluated teaching-wing triangles at the 109 door and stair runs.

Also reject foreign glazing, props or adjoining walls that enter the clear
region of the hall. A barrier footprint alone could miss a high canopy.
"""
import argparse
from hashlib import sha256
import json
from math import sin,cos
from pathlib import Path
import sys
import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lecture_site as s
from monument_check import profile


def nearby(scene,src,groups,anchor,angle,box):
    """Do the local rotation in double precision, after instancing."""
    c,d=cos(angle),sin(angle)
    rotation=np.array([[c,-d,0.],[d,c,0.],[0.,0.,1.]])
    lo,hi=np.asarray(box)
    for p in scene["parts"]:
        if p["group"] not in groups:continue
        k=p["key"]
        points=src[k+"v"].astype(float)
        faces=src[k+"f"]
        for x,y,z,yaw,scale in (p["instances"] or [(0.,0.,0.,0.,1.)]):
            a,b=cos(yaw),sin(yaw)
            xyz=points@np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])*scale
            xyz=(xyz+[x,y,z]-anchor)@rotation
            if np.any(xyz.max(axis=0)<lo) or np.any(xyz.min(axis=0)>hi):continue
            tri=xyz[faces]
            keep=(np.all(tri.max(axis=1)>=lo,axis=1)&np.all(tri.min(axis=1)<=hi,axis=1))
            if np.any(keep):yield p["name"],tri[keep]


def clear(tri,plan,low,high):
    mask=(tri[:,:,2].max(axis=1)>=low)&(tri[:,:,2].min(axis=1)<=high)
    a=tri[mask]
    if not len(a):return a
    # A projected vertical or degenerate face is still an obstruction.
    flat=sh.convex_hull(sh.multipoints(a[:,:,:2]))
    return a[sh.intersects(plan,flat)]


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    plan=sh.Polygon(s.OUTLINE).buffer(-.06,join_style="mitre")
    issues={}
    foreign=0
    local=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for name,t in nearby(scene,src,{"room109","teaching"},[s.X,s.Y,s.Z],s.ANGLE,
                             ((-9.5,-10.,-.35),(9.5,10.5,7.3))):
            if name.startswith("teaching_"):
                foreign+=len(t)
                hit=clear(t,plan,.08,s.CEILING-.08)
                if len(hit):
                    issues[name]=(len(hit),np.round(hit[0],4).tolist())
            local.append(t)
    if not foreign:raise ValueError("Missing adjoining block")
    if issues:raise ValueError(f"Review foreign triangles {issues}")
    tri=np.concatenate(local)
    steps=[]
    end=s.STEP_Y+s.TREAD*s.FLIGHT
    xy=[];z=[]
    for side in (-1.,1.):
        for j in range(s.FLIGHT):
            y=s.STEP_Y+s.TREAD*j
            for u in np.linspace(7.61,8.57,35):
                for k in (0,1):
                    xy.append((u*side,y+(k-.5)*.046))
                    z.append((j+k)*s.RISE)
            steps.append((side,j))
    # Exclude overhead trays and the short independent landing over the
    # first few treads, where its soffit is well above the sampled feet.
    tri_a=tri[(tri[:,:,2].max(axis=1)<=s.TOP+.024)&
              ((tri[:,:,1].min(axis=1)>-1.709)|(tri[:,:,2].max(axis=1)<3.791))]
    levels=profile(tri_a,np.array(xy),False)
    error=np.abs(levels-z)
    rise=np.diff(levels.reshape((-1,2)),axis=1)
    if error.max()>.009 or np.max(abs(rise-s.RISE))>.009:
        i=np.argmax(error)
        raise ValueError(f"Stair {xy[i]} delta {error[i]}")
    # Check the floor through both jambs independently of the spline.
    floor=tri[tri[:,:,2].max(axis=1)<.114]
    approach=np.array([(side*u,s.DOOR+d) for side in (-1.,1.)
                       for u in np.linspace(8.577,9.386,101) for d in np.linspace(-.476,.476,27)])
    z=profile(floor,approach,False)
    if np.max(abs(z))>.009:raise ValueError(f"Threshold {approach[np.argmax(abs(z))]} {z.min()}")
    return dict(treads=len(steps),points=len(z)+len(xy),max_tread_error_mm=error.max()*1000,
                max_rise_error_mm=np.max(abs(rise-s.RISE))*1000,max_threshold_mm=np.max(abs(z))*1000,
                foreign_candidates=foreign,intrusions=issues,
                scene_sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    report=check(args.model)
    with args.output.open("x") as f:json.dump(report,f,indent=2)
    print(report)
