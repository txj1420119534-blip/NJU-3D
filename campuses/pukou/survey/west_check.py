"""Read the meshes, independent of camera placement and HTML quantization."""
from pathlib import Path
import argparse
import json
import sys
from hashlib import sha256

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import frame,grid,opened
from monument_check import solid,profile
from plaza_check import sample
import xiping as x


def require(ok,note):
    if not ok:raise ValueError(note)


def data(root):
    path=root/"scene.json"
    scene=json.loads(path.read_text())
    require(scene["metadata"].get("xiping")==json.loads(json.dumps(x.META)),"step metadata")
    era=scene["metadata"]["west_era"]
    require(era in ("review","vr"),"unknown era")
    keys=["xiping","services","south2","ballpark"]
    totals={k:0 for k in keys}
    copies={}
    tri={}
    solids={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for part in scene["parts"]:
            group=part["group"]
            if group not in totals:continue
            k=part["key"]
            name=part["name"].removeprefix(group+"_")
            f=src[k+"f"]
            n=len(part["instances"])
            totals[group]+=len(f)*max(1,n)
            if n:
                copies[group+"_"+name]=n
                continue
            v=frame(src[k+"v"])
            if name in ("east_steps","west_pier","east_pier","concourse","diamond","ground"):
                solids[name]=solid(name,v,f)
            tri[group+"_"+name]=v[f]
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),era=era,
                groups=totals,triangles=sum(totals.values()),closed=solids)
    return report,copies,tri


def steps(t):
    east,toe,w,going,rise,count=x.FLIGHT
    stones=t["xiping_east_steps"]
    all_steps=np.concatenate([stones,t["xiping_east_step_trim"]])
    line=np.linspace(east-w+.182,east-.173,43)
    for k in range(count):
        for side in (-1,1):
            xy=grid(line,[toe-going*k+side*.024])
            z=x.BASE_STEP+rise*(k+(side<0))
            sample(stones,xy,z,f"nosing {k} side {side}",.001)
            sample(all_steps,xy,z,f"trim {k} side {side}",.008)
    bottom=grid(line,np.linspace(toe+.1,toe+2.132,17))
    top=grid(line,np.linspace(x.END+.14,toe-(count-1)*going-.202,17))
    sample(stones,bottom,x.BASE_STEP,"lower landing",.001)
    sample(stones,top,x.HIGH,"upper landing",.001)
    return dict(risers=count,edges=2*count*len(line),landings=len(bottom)+len(top),
                going_m=going,rise_m=rise,height_m=round(count*rise,5))


def check(root):
    report,instances,t=data(root)
    report["flight"]=steps(t)
    peaks={}
    for index,spec in enumerate((x.SOUTH,x.NORTH,x.EAST,x.WEST)):
        label=("south","north","east","west_hall")[index]
        for side in ((0,1) if index!=3 else (None,)):
            if side is not None:
                start,perp,w,gap,r,h,e=spec
                a=start+side*(w+gap)
                name=label+str(side)
            else:
                a,perp,w,r,h,e=spec
                name=label
            points=grid(np.linspace(a+.35,a+w-.35,71),[perp])
            if index>=2:points=points[:,::-1]
            peak=sample(t["xiping_"+name],points,h+.102,name,.0003)
            peaks[name]=round(float(np.mean(peak)),5)
    report["ridges_m"]=peaks
    portico=t["xiping_street_portico"]
    xy=grid(np.linspace(-80.07,-58.214,133),np.linspace(-83.198,-80.41,21))
    sample(portico[portico[:,:,2].max(1)<.49],xy,.041,"throughway",.001)
    report["portico"]=opened(portico,xy,.041,"portico",3.29)
    mid=x.POSTS
    centres=[]
    for name,u in zip(("west_pier","east_pier"),mid):
        xyz=t["south2_"+name].reshape(-1,3)
        peak=xyz[abs(xyz[:,2]-(x.BASE+mid[3]))<.001]
        centre=(peak.min(0)+peak.max(0))/2
        np.testing.assert_allclose(centre,(u,mid[2],x.BASE+mid[3]),atol=.0001)
        centres.append(centre[0])
    report["pier_spacing_m"]=round(float(centres[1]-centres[0]),5)
    gate=t["south2_concourse"]
    u=np.linspace(-46.709,-45.72,23)
    outer=grid(u,np.linspace(-289.01,-253.171,167))
    inner=grid(u,np.linspace(-253.054,-243.051,53))
    sample(gate,outer,x.BASE+.007,"pedestrian lane",.001)
    sample(gate,inner,x.BASE+.018,"gate passage",.001)
    report["gate_surface"]=len(outer)+len(inner)
    canopy=grid(u,np.linspace(-252.423,-243.23,57))
    report["awning"]=opened(t["south2_awning"],canopy,x.BASE+.018,"awning",2.38)
    def copies(prefix):
        return sum(n for k,n in instances.items() if k.startswith(prefix))
    report.update(bicycles=copies("south2_parked_"),racks=copies("ballpark_linen_"),
                  markings="ballpark_chalk" in t,tent="south2_temporary_violet" in t)
    old=report["era"]=="vr"
    require(report["bicycles"]==36,"cycle count")
    require(report["markings"]==report["tent"]==old and report["racks"]==(33 if old else 0),"era elements")
    grass=grid(np.linspace(-108.,-69.,61),np.linspace(-227.,-191.,61))
    sample(t["ballpark_diamond"],grass,x.DIRT,"field",.009)
    report["ballpark_surface"]=len(grass)
    clearing=grid(np.linspace(-131.,-55.,77),np.linspace(-175.,-147.,29))
    sample(t["ballpark_ground"],clearing,x.DIRT+.019,"drying",.001)
    report["clearing_surface"]=len(clearing)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    result=check(opt.root)
    with opt.out.open("x") as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
