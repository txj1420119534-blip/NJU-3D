"""Shared film and viewer path. All points are working metres in the 3D scene."""
from math import floor, degrees, atan2, hypot
import json
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicSpline

sys.path.insert(0,str(Path(__file__).resolve().parent/"survey"))
from forecourt import threshold
import siyuan
import plaza
import yu
import minghu

# Segment, title, duration in seconds, control points of the eye and the
# point of interest, focal length on a 36 mm horizontal sensor.
SHOTS=[
 ("Wide","全校鸟瞰",5,[(-729,-1086,732),(-665,-1038,689),(-597,-997,637)],
    [(-290,-18,-2),(-291,-15,1),(-287,-28,0)],38),
 ("Stela","学府路 · 南一门",4,[(-7.8,-441.5,-3.44),(-4.6,-440.4,-3.43),(-1.46,-439.76,-3.43)],
    [(0,-418,-2.77),(.62,-417,-2.67),(.9,-416,-2.56)],21),
 ("Rooftop","中央大道 · 向北",5.5,[(2.9,-362,36),(3.54,-326,32),(4.48,-286,26),(4.16,-253,20.1)],
    [(-4,-205,5),(-3,-178,4),(0,-141,4),(0,-107,4)],28),
 ("Terrace","教学楼 · 大平台",4,[plaza.world(u,v,1.66) for u,v in [(-2.63,-38.126),(-1.23,-35.11),(0.,-32.13)]],
    [plaza.world(u,0.,h) for u,h in [(-.41,5.82),(-.14,5.596),(0.,5.34)]],19.2),
 ("East","玉辉楼 · 架空层",4,[yu.world(q,v,-.44) for q,v in [(86.73,-1.86),(90.05,-.68),(93.29,.56)]],
    [yu.world(yu.BRIDGE,v,h) for v,h in [(1.34,5.89),(1.027,5.257),(.885,4.578)]],20.1),
 ("Pond","明湖 · 荷塘",3.5,[(-101,-378,0),(-97,-378.25,0),(-91,-378.42,0)],
    [(-123,-330,.81),(-114,-332,1.1),(-108,-334,1.09)],30),
 ("HallOfBooks","思源图书馆",3.5,[siyuan.world(x,-30.74,1.66) for x in (-27.,-24.,-21.)],
    [siyuan.world(x,0.,10.547) for x in (-22.,-20.7,-19.4)],20),
 ("Courts","田径场与左涤江体育馆",4.5,[(-228,83,59),(-237,101,53),(-254,117,45)],
    [(-322,222,3.3),(-332,231,4.26),(-341,242,5.05)],29),
 ("Homes","金陵大道 · 宿舍",3.5,[(-647,-71,12.41),(-646,-64,11.7),(-645,-57,11.1)],
    [(-683,-62,9.85),(-684,-61,8.47),(-685,-60,7.9)],23),
 ("Aster","南京大学星 · 3901",5.5,[(-1.71,-95,-1.88),(.47,-93,-1.88),(2.71,-91.6,-1.88),(5.34,-90.5,-1.88)],
    [(2.5,-73.9,3.11),(2.5,-73.9,3.41),(2.5,-73.9,3.66),(2.5,-73.9,3.73)],21),
 ("Auditorium","科学会堂 · 周亦卿楼",4.5,[(-4,-40.72,4.71),(-1,-39.36,4.37),(2,-38,4.02)],
    [(5,-.7,5.43),(6,-.7,5.39),(7,-.6,5.34)],24),
 ("Entrance","两段台阶 · 门厅",8,[(.72,-19.35,0),(.48,-13.91,0),(.19,-8.38,0),(.05,-3.37,0),(.13,2.03,0)],
    [(1.4,.3,3.65),(.7,2,3.44),(.2,5.22,2.87),(-.8,10.6,2.45),(-1.7,14.29,2.11)],22),
 ("Foyer","会堂内景 · 方案推定",4,[(-.19,2.51,1.66),(-.94,6.86,1.66),(-1.86,11.58,1.66)],
    [(-2.9,15.87,2.9),(-2.5,16.08,2.49),(-1.6,20.5,2.28)],22),
 ("AuditoriumInside","观众席 · 方案推定",3.5,[(2.1,19.25,1.9),(4.81,20.15,1.91),(7.39,21.19,1.94)],
    [(7.5,60,3.5),(7.5,63,3.58),(7.5,67,3.74)],23),
 ("Return","从科学会堂回望",5.5,[(8.63,-99,14.21),(10.11,-107,22.9),(14.81,-119,36.1)],
    [(0,-59,3.21),(1,-51,2.13),(3,-49,1.21)],25),
]


def terrain_height(grid,x,y):
    u=(x-grid["x"])/grid["step"];v=(y-grid["y"])/grid["step"]
    i=int(u);j=int(v);a=u-i;b=v-j
    z=grid["z"]
    if a>=b:return z[j,i]*(1-a)+z[j,i+1]*(a-b)+z[j+1,i+1]*b
    return z[j,i]*(1-b)+z[j+1,i]*(b-a)+z[j+1,i+1]*a


def path(root,scene,fps):
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        land=next(p["key"] for p in scene["parts"] if p["name"]=="land_terrain")
        v=file[land+"v"][:scene["metadata"].get("terrain_nodes")]
        x,y,_=v[0];step=v[1,0]-v[0,0]
        grid=dict(x=float(x),y=float(y),step=float(step),z=v[:,2].reshape((-1,len(np.unique(v[:,0])))))
    result=[];cuts=[]
    for key,title,duration,eye,target,lens in SHOTS:
        floating=key=="Pond" and scene["metadata"].get("minghu")
        if floating:
            eye=[(-130.884,-338.216,0.),(-128.624,-339.178,0.),(-126.335,-338.714,0.)]
            target=[(-120.75,-356.66,-4.716),(-114.24,-353.16,-4.636),(-109.92,-350.7,-4.281)]
            lens=24.5
        n=round(fps*duration)
        u=np.arange(n)/n
        eyes=CubicSpline(np.linspace(0,1,len(eye)),eye,bc_type="natural")(u)
        look=CubicSpline(np.linspace(0,1,len(target)),target,bc_type="natural")(u)
        cuts.append(dict(key=key,title=title,first=len(result),count=n,duration=duration))
        for p,q in zip(eyes,look):
            x,y,z=p
            if key=="Entrance":p[2]=threshold(y)+1.665
            if key=="Pond":p[2]=(minghu.LANDING if floating else terrain_height(grid,x,y))+1.67
            result.append([round(float(k),5) for k in (*p,*q,lens)])
    return dict(fps=fps,frames=result,shots=cuts)


def audit(root,scene,route):
    conflicts=[]
    source=np.array(route["frames"])
    barriers=scene["barriers"]
    # Broad phase per continuous shot. The sum of the padded half-sides
    # bounds either axis at any yaw. Retain the original order and do the
    # full rotated-box test on every candidate, including tangencies.
    if barriers:
        x,y,w,d,z,h=np.array([b[1:7] for b in barriers],dtype=float).T
        r=(w+d)*.5+.16+1.e-6
        left,right,bottom,top=x-r,x+r,y-r,y+r
        lower,upper=z-.040001,z+h+.040001
    for sh in route["shots"]:
        seg=source[sh["first"]:sh["first"]+sh["count"],:3]
        if not barriers or not len(seg):continue
        xmin,ymin,zmin=seg.min(axis=0)
        xmax,ymax,zmax=seg.max(axis=0)
        keep=(right>=xmin)&(left<=xmax)&(top>=ymin)&(bottom<=ymax)&(upper>=zmin)&(lower<=zmax)
        for i in np.flatnonzero(keep):
            k,x,y,w,d,z,h,a=barriers[i]
            u,v,t=(seg-(x,y,z)).T
            c=np.cos(a);s=np.sin(a)
            inside=(np.abs(u*c+v*s)<=w/2+.08)&(np.abs(-u*s+v*c)<=d/2+.08)&(t>=-.04)&(t<=h+.04)
            if np.any(inside):
                conflicts.append(dict(key=sh["key"],object=k,frames=int(inside.sum()),first=sh["first"]+int(np.argmax(inside))))
    # Camera checks include people and vehicle silhouettes. Bare structural boxes
    # do not catch a passer-by that appears directly in front of the lens.
    for part in scene["parts"]:
        if part["group"] not in ("walkers","bikes","cars"):continue
        radius,h={"walkers":(.68,2.01),"bikes":(.94,1.36),"cars":(2.43,1.77)}[part["group"]]
        for x,y,z,a,s in part["instances"]:
            distance=np.hypot(source[:,0]-x,source[:,1]-y)
            q=(distance<=radius*s)&(source[:,2]>=z-.1)&(source[:,2]<=z+h*s)
            if np.any(q):
                conflicts.append(dict(object=part["name"],first=int(np.argmax(q)),minimum_m=round(float(distance.min()),3)))
    return conflicts


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--fps",type=int,default=24)
    a=ap.parse_args();scene=json.loads((a.root/"scene.json").read_text())
    route=path(a.root,scene,a.fps)
    hit=audit(a.root,scene,route)
    print("frames",len(route["frames"]),"seconds",len(route["frames"])/a.fps,"camera conflicts",hit)
    with a.out.open("x") as f:json.dump(route,f,separators=(",",":"),ensure_ascii=False)
    if hit:raise SystemExit(1)
