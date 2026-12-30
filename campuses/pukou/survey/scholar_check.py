"""Image-space outline of the actual bronze and cross sections on the paths."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plaza as s
import scholar as b
from scholar_fit import fit,project,I
from monument_check import profile

# 1-02 front, local crop as in scholar_fit. Image row and outer edges.
LINES=np.array([(113,358,397),(134,358,398),(156,339,421),
                (170,322,434),(191,317,444),(222,309,451),
                (247,310,450),(272,317,444),(295,320,446),
                (322,314,451),(350,303,456),(364,310,453),
                (387,325,439),(410,323,441),(433,317,447),
                (449,309,453),(465,300,460)])


def outline(pieces):
    tri=np.concatenate(pieces)
    a=tri.reshape(-1,2)
    c=tri[:,[1,2,0]].reshape(-1,2)
    result=[]
    for y,l,r in LINES:
        mask=(a[:,1]<y)!=(c[:,1]<y)
        p=a[mask]
        d=c[mask]-p
        x=p[:,0]+d[:,0]*(y-p[:,1])/d[:,1]
        result.append([x.min()-l,x.max()-r])
    return np.asarray(result)


def framing(path,pts):
    # 16:9 full gate used by the native film camera. Measure every outer
    # vertex on every sample of the tour, excluding the pedestal and sign.
    walk=json.loads(path.read_text())
    shot=next(row for row in walk["shots"] if row["key"]=="CourtScholar")
    i=shot["first"]
    frames=np.asarray(walk["frames"][i:i+shot["count"]])
    margins=[]
    for row in frames:
        eye=row[:3]
        d=row[3:6]-eye
        d/=np.linalg.norm(d)
        t=np.cross(d,[0.,0.,1.])
        t/=np.linalg.norm(t)
        coords=(pts-eye)@np.array([t,np.cross(t,d),d]).T
        if coords[:,2].min()<.05:raise ValueError("Behind lens")
        x,y=(coords[:,:2]/coords[:,2,None]*row[6]/[36.,20.25]).T
        margins.append((.5-y.max(),.5+y.min(),.5-abs(x).max()))
    top,bottom,side=np.min(margins,axis=0)
    if min(top,bottom,side)<.072:
        raise ValueError(("Bronze border",top,bottom,side))
    return dict(poses=len(frames),upper=top,lower=bottom,sides=side)


def check(model,walks=None):
    scene=json.loads((model/"scene.json").read_text())
    figure=[]
    bronze=[]
    lawn=foot=None
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for part in scene["parts"]:
            k=part["key"]
            name=part["name"]
            if name=="teaching_lawn":
                lawn=src[k+"v"].astype(float)[src[k+"f"]]
            if part["group"]!=b.KEY:continue
            if part["instances"]:raise ValueError(name)
            v=src[k+"v"].astype(float)
            f=src[k+"f"]
            if name=="scholar_plinth":
                foot=v[f]
            elif name!="scholar_letters":
                figure.append(project(I,v)[f])
                bronze.append(v)
    if lawn is None or foot is None or len(figure)!=10:raise ValueError("Missing meshes")
    errors=outline(figure)
    tip=np.max(np.concatenate(bronze)[:,2])-s.Z
    rms=np.sqrt(np.mean(errors**2))
    peak=np.max(abs(errors))
    out=dict(survey=fit(),apex_m=tip,edges_px=errors.round(3).tolist(),
             rms_px=rms,max_px=peak)
    if abs(tip-b.TOP)>.008:raise ValueError(("Top",tip))
    z=s.Z+s.LAWN

    def plane(shape,uv,value):
        xy=np.asarray([s.world(*pt) for pt in uv])
        zz=profile(shape,xy,False)-z
        if np.max(abs(zz-value))>.00012:
            raise ValueError((value,uv[np.argmax(abs(zz-value))],zz.min(),zz.max()))
        return len(zz)
    # Check the five strips of each concrete path, including both edges.
    out["crossings"]=sum(plane(lawn,[(u,v+t) for u in np.linspace(-12.46,12.46,501)
                         for t in np.linspace(.018-w/2,w/2-.018,5)],.019)
                         for v,w in ((b.EAST,b.HITHER),(b.WEST,b.FARTHER)))
    out["turf"]=plane(lawn,[(k*u,b.V+t) for k in (-1,1)
                     for u in np.linspace(3.4,12.,92) for t in (-.6,0.,.6)],0.)
    out["track"]=plane(lawn,[(u,v) for u in (-.86,0.,.86)
                       for v in np.linspace(b.EAST+1.25,b.V-2.21,92)],.021)
    out["apron"]=plane(lawn,[(b.U+u,b.V+v) for u in np.linspace(-b.SX,b.SX,44)
                    for v in np.linspace(-b.SY,b.SY,39)],.023)
    out["plinth"]=plane(foot,[(b.U+u*t,b.V+v) for u in (1.1,1.5,1.674)
                      for t in (-1,1) for v in np.linspace(-1.449,1.449,47)],b.LIFT)
    if walks:out["border"]=framing(walks,np.concatenate(bronze))
    out["sha256"]=hashlib.sha256((model/"meshes.npz").read_bytes()).hexdigest()
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("--walks",type=Path)
    a=p.parse_args()
    result=check(a.model,a.walks)
    print(json.dumps(result,indent=2))
    if result["rms_px"]>4. or result["max_px"]>10.:
        raise ValueError("Check silhouette")
