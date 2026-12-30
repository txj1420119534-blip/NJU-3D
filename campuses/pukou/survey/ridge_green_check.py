"""Expanded tree vertices near the hill dormitories, not bounding sprites."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import palm
import terraces as a
from terrace_fit import cameras
from platform_fit import camera_matrix,project


def selected(part):
    if part["group"]==a.GREEN:return part["instances"]
    if part["group"]!=palm.GARDEN:return []
    return [row for row in part["instances"] if row[0]<-428. and 32.<row[1]<100.]


def world(v,instance):
    x,y,z,b,q=instance
    c,s=np.cos(b),np.sin(b)
    return v@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])*q+[x,y,z]


def audit(root):
    scene=root/"scene.json"
    d=json.loads(scene.read_text())
    parts={part["name"]:part for part in d["parts"]}
    rows=[]
    touched=[]
    count=0
    low=[]
    volume=0
    keys=a.COURT,"home09","home10","home11"
    blocks=[b for b in d["barriers"] if b[0] in keys]
    aprons={name:sh.box(l,f,h,a.center(i,(l+h)*.5)) for name,i,l,h,f,_ in a.links()}
    walks=sh.union_all([a.pavement(9),a.pavement(10),palm.road(),*aprons.values()])
    sh.prepare(walks)
    with np.load(root/"meshes.npz",allow_pickle=False) as bundle:
        def tri(name):
            k=parts[name]["key"]
            return bundle[k+"v"].astype(float)[bundle[k+"f"]]
        earth=tri("land_terrain")
        X,Y,_=earth.transpose(2,0,1)
        earth=earth[(X.max(1)>-513.)&(X.min(1)<-412.)&(Y.max(1)>18.)&(Y.min(1)<114.)]
        ground=np.vstack([earth,tri(a.GREEN+"_ground9"),tri(a.GREEN+"_ground10")])
        for name,part in parts.items():
            group=selected(part)
            if not group:continue
            v=bundle[part["key"]+"v"].astype(float)
            for position in group:
                x,y,h,yaw,q=position
                pts=world(v,position)
                count+=len(pts)
                if name==a.GREEN+"_winter":winter=pts
                rows.append((name,x,y,h))
                # Only test the low part of crowns in the road footprint.
                # Compare the contained vertices against the actual deck.
                take=pts[pts[:,2]<8.54]
                take=take[sh.contains_xy(walks,*take[:,:2].T)]
                if len(take):low.append(take)
                for key,ox,oy,w,t,z,rise,yaw in blocks:
                    if abs(x-ox)+abs(y-oy)>w+t+22.:continue
                    u,vv,wz=(pts-[ox,oy,z]).T
                    s,c=np.sin(yaw),np.cos(yaw)
                    distance=np.maximum.reduce([abs(u*c+vv*s)-w*.5,abs(-u*s+vv*c)-t*.5,
                                                -wz,wz-rise])
                    volume+=1
                    if distance.min()<0.:
                        touched.append((name,key,x,y,ox,oy,int((distance<0.).sum()),float(distance.min())))
        top=np.vstack([tri(k) for k in (a.KEY+"_lane9",a.KEY+"_lane10",palm.KEY+"_ridge",
                                        *(a.KEY+"_"+name for name in aprons))])
    bases=np.asarray([row[1:] for row in rows])
    error=abs(profile(ground,bases[:,:2],False)-bases[:,2])
    if max(error)>.001:raise ValueError(("Roots",rows[error.argmax()],max(error)))
    if touched:raise ValueError(("Occupied volume",touched[:4]))
    cloud=np.vstack(low)
    gap=cloud[:,2]-profile(top,cloud[:,:2],False)
    if gap.min()<2.15:raise ValueError(("Canopy",float(min(gap)),cloud[gap.argmin()]))
    if not np.isfinite(gap).all():raise ValueError(("Off deck",cloud[gap.argmax()]))
    uv=project(camera_matrix(*cameras()["V"]),(a.TREE,winter[winter[:,2].argmax()]))
    if abs(uv[0,0]-478)>4. or abs(uv[1,1]-288)>8.:
        raise ValueError(("Winter tree",uv))
    report=dict(scene_sha256=sha256(scene.read_bytes()).hexdigest(),plants=len(rows),
                root_error_m=float(error.max()),vertices=count,over_path=len(gap),
                min_clear_m=float(gap.min()),boxes_tested=volume,winter_px=uv.tolist())
    print("West planting",report)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    dump(args.report,audit(args.model))
