"""Check the former refectory in the serialized campus.
Project all triangles at the requested x and y, retaining both the
nearest walkable support and the next surface overhead. Metres.
"""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import upper as a
from frame import dump
from monument_check import solid


class Columns:
    def __init__(self,triangles):
        t=np.asarray(triangles,dtype=float)
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        good=abs(n[:,2])>1.e-8
        self.n=n[good]
        self.p=t[good,0]
        self.index=sh.STRtree(sh.polygons(t[good,:,:2]))

    def limits(self,xy,level):
        i,k=self.index.query(sh.points(xy),predicate="intersects")
        p=self.p[k]
        n=self.n[k]
        z=p[:,2]-np.sum((xy[i]-p[:,:2])*n[:,:2],axis=1)/n[:,2]
        lower=np.full(len(level),-np.inf)
        upper=np.full(len(level),np.inf)
        low=z<=level[i]+.043
        face=low&(n[:,2]>0.)
        np.maximum.at(lower,i[face],z[face])
        np.minimum.at(upper,i[~low],z[~low])
        return lower,upper


def anchors(xyz,corners):
    names=dict(blue_sw=-1,blue_nw=-2,blue_ne=2,blue_se=0,hall_s=3,hall_n=4,side_e=7,
               side_n=8,side_w=9,north_n=10,north_w=11,back_n=13,back_w=14,
               south_s=19,south_w=18)
    expected={k:a.world(*(a.BLUE[2] if k=="blue_ne" else a.OUTLINE[j]),a.CAP)
              for k,j in names.items()}
    left,right,b,t,h=a.TOWER
    for i,(u,v) in enumerate(((left,t),(left,b),(right,b),(right,t))):
        expected["tower"+str(i+1)]=a.world(u,v,h)
    nodes=cKDTree(xyz)
    report={}
    for name,pt in expected.items():
        d,i=nodes.query(pt)
        diff=float(np.linalg.norm(xyz[i]-corners[name]["xyz"]))
        if d>(.371 if name=="blue_ne" else .003) or diff>.95:
            raise ValueError(("roof",name,d,diff,pt,xyz[i]))
        report[name]=dict(node_m=float(d),estimate_m=diff)
    return report


def inspect(root,markers):
    path=root/"scene.json"
    scene=json.loads(path.read_text())
    wanted=a.KEY+"_"
    pieces=[]
    nodes=[]
    solids={}
    with np.load(root/"meshes.npz",allow_pickle=False) as mesh:
        for p in scene["parts"]:
            name=p["name"]
            ours=name.startswith(wanted)
            if not ours and name not in ("land_terrain","land_walkways","land_tracks","land_marks"):continue
            if p["instances"]:continue
            k=p["key"]
            v=mesh[k+"v"].astype(float)
            f=mesh[k+"f"]
            t=v[f]
            if ours:
                nodes.append(v)
                label=name[len(wanted):]
                if label in ("shell","walkplate","tower","roofs","sideflight"):
                    solids[label]=solid(label,v-(a.X,a.Y,0.),f)
            else:
                x,y=t[:,:,:2].transpose(2,0,1)
                t=t[(x.max(1)>-484)&(x.min(1)<-384)&(y.max(1)>-62)&(y.min(1)<24)]
            pieces.append(t)
    stat=anchors(np.concatenate(nodes),markers)
    geom=Columns(np.concatenate(pieces))
    report={}
    def strip(name,u,v,h):
        u,v,h=[x.ravel() for x in np.broadcast_arrays(u,v,h)]
        xy=np.array(a.world(u,v)).T
        floor,roof=geom.limits(xy,h)
        error=np.abs(floor-h)
        head=roof-floor
        bad=(error>.006)|(head<2.)
        if np.any(bad):
            i=np.flatnonzero(bad)[0]
            raise ValueError(("support",name,int(bad.sum()),u[i],v[i],h[i],floor[i],roof[i]))
        clear=float(head.min())
        report[name]=dict(count=len(h),error_m=round(float(error.max()),6),
                          min_clearance_m=round(clear,4) if np.isfinite(clear) else None)

    def treads(name,x,n,delta,rise,start,h,shift=0.):
        k=np.arange(n)[:,None]*delta+np.linspace(.008,delta-.031,11)
        k=k.ravel()[:,None]
        strip(name,np.linspace(-x,x,107),start+k-shift,h+rise*(1+np.floor(k/delta)))
    treads("entry",a.HALF-.016,4,a.STEP,a.RISE,a.TOE,a.BASE)
    treads("flight",a.WIDTH*.5-.179,a.FLIGHT,a.TREAD,a.LIFT,a.FOOT,a.FLOOR,.019)
    strip("apron",np.linspace(-5.99,5.99,91),np.linspace(a.TOE-1.608,a.TOE-.005,49)[:,None],a.BASE)
    strip("flat",np.linspace(-3.683,3.683,111),np.linspace(-2.38,a.FOOT-.024,197)[:,None],a.FLOOR)
    strip("top",np.linspace(-1.598,1.598,97),np.linspace(a.LAND+.022,a.RETURN-.167,45)[:,None],a.UP)
    for side in (-1,1):
        d=np.linspace(.021,.922,11)[:,None]+np.arange(7)
        strip("return"+str(side),side*np.linspace(2.054,3.423,49),
              a.LAND-d.reshape(-1,1)*(a.LAND-9.152)/7.,a.UP+(1+np.floor(d.reshape(-1,1)))*.153)
        strip("door"+str(side),side*np.linspace(2.132,3.382,46),
              np.linspace(8.252,9.142,48)[:,None],a.UP+7*.153)
    for d in (-1,1):
        strip("bypass"+str(d),np.linspace(2.04,3.122,46)*d,np.linspace(4.097,15.347,241)[:,None],a.FLOOR)
    strip("court",np.linspace(-4.891,4.911,191),np.linspace(14.459,16.762,57)[:,None],a.FLOOR)
    v=np.linspace(-3.907,-.063,107)[:,None]
    strip("incline",np.linspace(-9.436,-8.541,24),v,a.BASE+(v+3.948)*(a.FLOOR-a.BASE)/3.962)
    # Both flights outside the building have twelve freestanding treads.
    # The first step onto each landing accounts for the thirteenth rise.
    mid=(a.BASE+a.BACK)*.5
    for j in (0,1):
        pos=np.arange(12)[:,None]+np.linspace(.011,.975,13)
        x=1.417+(12*j+(1-2*j)*pos.ravel()[:,None])*.314
        y=np.linspace(-8.017,-6.464,67)+1.963*j
        strip("dogleg"+str(j),*a.service(x,y),(mid if j else a.BASE)+
              (1+np.floor(pos.ravel()[:,None]))*(a.BACK-a.BASE)/26.)
    strip("doglegMid",*a.service(np.linspace(5.223,6.927,57),
          np.linspace(-8.009,-4.51,103)[:,None]),mid)
    strip("doglegHigh",*a.service(np.linspace(.277,1.398,49),
          np.linspace(-6.081,-4.479,61)[:,None]),a.BACK)
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),solids=solids,surfaces=report,
                markers=stat,points=sum(x["count"] for x in report.values()))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for arg in ("model","fit","out"):ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    markers=json.loads(args.fit.read_text())["corners"]["markers"]
    r=inspect(args.model,markers)
    dump(args.out,r)
    print("Up slope",r["points"],"locations. Minimum clearance",
          min(k["min_clearance_m"] for k in r["surfaces"].values() if k["min_clearance_m"]),
          "m. Worst model / stereo",round(max(k["estimate_m"] for k in r["markers"].values()),4))
