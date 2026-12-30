"""Read back the crown outlines, sight points, pit centres and roof gaps."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
from math import cos,sin
import sys

import numpy as np
import shapely as sh
from scipy.spatial import ConvexHull
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import project
from poly_fit import MAT,errors
import poly_site as a
import poly_green as g


def place(p,x,y,z,t,s):
    v=p*s
    v[:,:2]=v[:,:2]@np.array([[cos(t),sin(t)],[-sin(t),cos(t)]])
    return v+[x,y,z]


def envelope(vertices):
    out=[]
    for k in "ZG":
        xy=project(MAT[k],vertices)
        out.append([(xy[:,0].min()+xy[:,0].max())/2.,xy[:,1].min()])
    return np.array(out)


def fit(i,vertices,reference):
    p=vertices/vertices[:,2].max()
    hull=p[ConvexHull(p).vertices]
    # Use the left/right extents instead of an assumed vertical trunk
    # through the highest point. Weak priors on the front of the apron.
    def loss(v):
        u,w,h,t=v
        seen=envelope(place(hull,*a.world(u,w,2.15),t,h))
        return np.r_[(seen-reference).ravel()/3.,(v-g.PRIOR[i])/[.813,.464,.528,1.046]]
    return least_squares(loss,g.PRIOR[i]).x


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    data=np.load(model/"meshes.npz")
    parts={p["name"]:p for p in scene["parts"]}
    def solid(name):
        k=parts[name]["key"]
        v=data[k+"v"].astype(float)
        t=v[data[k+"f"]]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        return sh.union_all(sh.polygons(t[n[:,2]>1.e-7,:,:2]))
    roofs=solid("northCourt_tiles").union(solid("northCourt_porch")).union(solid("northWorks_roof"))
    trees={tuple(np.round(a.world(u,v),3)):(u,v) for _,u,v,h in g.SIDE}
    for u,v,h,t,i in g.REAR:trees[tuple(np.round(a.world(u,v),3))]=(u,v)
    errors_xy=[]
    optics=[]
    reference=np.stack([g.Z,g.G],axis=1)
    gaps=[]
    shaded=[]
    for name,p in parts.items():
        if p["group"]!="northWood":continue
        k=p["key"]
        for obj in p["instances"]:
            tag=tuple(np.round(obj[:2],3))
            if tag not in trees:continue
            u,v=trees.pop(tag)
            verts=data[k+"v"].astype(float)
            xyz=place(verts,*obj)
            if name.startswith("northWood_yard"):
                i=int(name[-1])
                optics.append((i,envelope(xyz)-reference[i]))
                q=fit(i,verts,reference[i])
                errors_xy.append(float(np.linalg.norm(q[:3]-g.REAR[i][:3])))
            # Deliberately include the parts of the tree above the roof.
            hull=sh.MultiPoint(xyz[ConvexHull(xyz).vertices,:2]).convex_hull
            gaps.append([hull.distance(roofs),u,v,hull.intersection(roofs).area])
            t=xyz[data[k+"f"]]
            shaded.append(t[t[:,:,2].min(1)<9.])
    if trees:raise ValueError(("Missing trees",trees))
    points=[]
    for x,w,z in a.RANGES:
        for u in np.arange(x-w+.341,x+w-.324,.147):
            for v in np.arange(a.limit(u)+.02,a.FOOT if x==0 else a.CROSS-.004,.112):
                points.append(a.world(u,v,a.top(u,v)))
    for u in np.arange(-29.53,28.99,.144):
        for v in np.arange(26.464,30.719,.111):points.append(a.world(u,v,a.YARD))
    points=np.array(points)
    clearance=profile(np.concatenate(shaded),points[:,:2],True)-points[:,2]
    vectors=np.array([v for k,v in sorted(optics)])
    result=dict(model_sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
                Z=errors(vectors[:,0,:]),G=errors(vectors[:,1,:]),
                roots=len(gaps),gaps=sorted(gaps),refit_m=errors_xy,
                samples=len(points),covered=int(np.isfinite(clearance).sum()),
                minimum_m=float(clearance.min()))
    print("Plans",sorted(gaps)[:6],"Canopy",result["minimum_m"],points[clearance.argmin()])
    print("Optical",result["Z"]["rms"],result["G"]["rms"],errors_xy)
    if min(gaps)[0]<.077 or result["minimum_m"]<2.534 or max(errors_xy)>.012:
        raise ValueError("Check courtyard foliage")
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    dump(opt.out,check(opt.model))
