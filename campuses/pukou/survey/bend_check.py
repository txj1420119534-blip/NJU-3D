"""Continuity and wheel checks on the actual Yuying Road mesh."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bend_site as b
import laneway as l
import verge
from frame import dump
from monument_check import profile
from poly_green_check import place
from plaza_check import sample


def strips(line,width,ds=.173,n=19):
    s=np.linspace(.046,line.length-.046,int(line.length/ds)+1)
    def station(d):return sh.get_coordinates(sh.line_interpolate_point(line,s+d))
    center=station(0.)
    d=station(.038)-station(-.038)
    left=d[:,[1,0]]*[-1,1]/np.linalg.norm(d,axis=1)[:,None]
    w=np.linspace(-width,width,n)
    return s,w,center[:,None,:]+w[None,:,None]*left[:,None,:]


def check(model):
    scene=json.loads((model/"scene.json").read_bytes())
    names=[m["name"] for m in scene["materials"]]
    asphalt=[]
    paint=[]
    tyres=[]
    trees=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            k,name=p["key"],p["name"]
            if name=="bendParking_tyre":
                for pose in p["instances"]:
                    v=place(src[k+"v"].astype(float),*pose)
                    tyres.append(v[v[:,2]<v[:,2].min()+.0001].mean(0))
            if name.startswith(("bendGrove_canopy","rowgarden_crown","woodway_crown","lighting_lamp")):
                trees.extend([pose[:2] for pose in p["instances"] if -275.<pose[0]<-199.])
            if name==b.KEY+"_steps":
                steps=src[k+"v"].astype(float)[src[k+"f"]]
            if name not in ("land_terrain","land_tracks","land_marks","land_walkways"):continue
            tri=src[k+"v"].astype(float)[src[k+"f"]]
            lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
            hit=(lo[:,0]<-189.)&(hi[:,0]>-283.)&(lo[:,1]<-123.)&(hi[:,1]>-177.)
            if name=="land_terrain":terrain=tri[hit]
            elif name=="land_marks":
                paint.append(tri[hit&(src[k+"m"]==names.index("paint"))])
            elif name=="land_walkways":
                walk=tri[hit&(src[k+"m"]==names.index("walk"))]
            else:asphalt.append(tri[hit&(src[k+"m"]==names.index("asphalt"))])
    asphalt=np.concatenate(asphalt)
    paint=np.concatenate(paint)
    report=dict(step=scene["metadata"]["terrain_step"])
    corridor=sh.LineString([*l.roadway().coords,*b.TURN[1:]])
    road=corridor.intersection(sh.box(-275.,-167.,-196.2,-125.))
    if road.geom_type!="LineString":raise ValueError(road)
    s,w,xy=strips(road,4.208)
    q=xy.reshape(-1,2)
    expected=profile(terrain,q,False)+np.where(q[:,0]<=l.END,verge.HEIGHT,.097)
    h=sample(asphalt,q,expected,"road",.0032).reshape(xy.shape[:2])
    length=np.linalg.norm(xy[1:]-xy[:-1],axis=2)
    along=np.abs(np.diff(h,axis=0)/np.maximum(.08,length))
    across=np.abs(np.diff(h,axis=1)/np.diff(w))
    center=along[:,len(w)//2]
    prism=sh.Polygon([b.xy(x,y) for x,y in [(-4.226,-.281),(4.226,-.281),
                                                    (4.226,1.343),(-4.226,1.343)]])
    gap=road.distance(prism)-5.
    stems=min(road.distance(sh.Point(p)) for p in trees)-5.
    report["street"]=dict(samples=len(q),axis_m=road.length,
         max_axis_slope=float(center.max()),max_strip_slope=float(along.max()),
         max_cross_slope=float(across.max()),display_gap_m=gap,tree_gap_m=stems,
         west_east_z=[float(h[0,len(w)//2]),float(h[-1,len(w)//2])])
    line=sh.LineString(b.WHITE)
    s,w,xy=strips(line,.037,.052,3)
    q=xy.reshape(-1,2)
    expected=profile(asphalt,q,False)+.0036
    sample(paint,q,expected,"extension",.00015)
    report["line_positions"]=len(q)
    # Probe the full stair width before, on and after every riser. Exclude
    # edges, where adjacent stone caps could give two legal elevations.
    u=np.r_[np.arange(-3.576,-.006,.037),np.arange(.012,b.TOP-.007,.031)]
    u=u[(u<0)|(u>b.HOLD)|((u%b.DT>.006)&(u%b.DT<b.DT-.006))]
    x,y=b.stair(u[:,None],np.linspace(-1.785,1.785,23))
    q=np.c_[x.ravel(),y.ravel()]
    ground=profile(terrain,q,False)
    expected=np.array([b.level(*row,z+.073) for row,z in zip(q,ground)])
    h=sample(np.concatenate([asphalt,steps]),q,expected,"stairs",.00018)
    diff=np.diff(h.reshape(len(u),-1),axis=0)
    if not np.all((diff>.09).sum(0)==b.N) or diff.max()>.17:
        raise ValueError(("bottom lip or step",diff.min(),diff.max()))
    report["landing"]=dict(samples=len(q),high_step_m=float(diff.max()),
              min_riser_m=float(diff[diff>.09].min()),max_error_m=float(max(abs(h-expected))),
              cross_lanes=23)
    q=np.array([b.xy(x,y) for x in np.linspace(-4.13,4.13,86)
                for y in np.linspace(-.376,-3.148,21)])
    sample(asphalt,q,profile(terrain,q,False)+.097,"screen border",.00015)
    report["turnout"]=len(q)
    q=np.array(tyres)
    h=sample(asphalt,q[:,:2],q[:,2],"tyres",.001)
    if len(tyres)!=4:raise ValueError(len(tyres))
    report["wheel_error_mm"]=(1000*(h-q[:,2])).tolist()
    s,w,xy=strips(sh.LineString([*b.EXIT,*b.ELBOW]),1.33,.095,13)
    q=xy.reshape(-1,2)
    z=profile(terrain,q,False)
    h=profile(np.concatenate((walk,asphalt)),q,False)
    dh=h-z
    if not np.isfinite(dh).all() or min(dh)<.087 or max(dh)>.099:
        raise ValueError(("exit",q[np.argmin(dh)],dh.min(),dh.max()))
    report["exit"]=dict(samples=len(q),max_axis_slope=float(
                 np.max(abs(np.diff(h.reshape(xy.shape[:2])[:,6])/np.diff(s)))))
    print(json.dumps(report,indent=2))
    if not (gap>.28 and stems>.4 and center.max()<.167 and along.max()<.234
            and across.max()<.177 and report["exit"]["max_axis_slope"]<.146):
        raise ValueError("Inspect the screen or roadway")
    report["sha256"]=hashlib.sha256((model/"meshes.npz").read_bytes()).hexdigest()
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    dump(args.out,check(args.model))
