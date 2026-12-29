"""Continuous, eye-level ground tours. Each track is a single uninterrupted shot."""
import argparse
from pathlib import Path
import json
import sys
from math import hypot
import numpy as np
from scipy.interpolate import CubicSpline

sys.path.insert(0,str(Path(__file__).resolve().parent))
from route import terrain_height, threshold, audit

# Plan controls are in working metres. Each route has a well-defined finish.
# Do not join distinct walks across buildings in a single cubic spline.
WALKS=[
 ("AvenueWalk","南一门至科学会堂观众席",1.83,[
   (-5.5,-441),(-8.45,-435),(-9.14,-428.5),(-7.81,-421),
   (-4.04,-411.2),(-2.21,-402.2),(-1.94,-393),(-1.86,-373),
   (-1.46,-338),(-1.12,-299),(-1.49,-256),(-1.27,-213),(-.35,-173),
   (.8,-141),(1.19,-114),(1.12,-93),(2.31,-83),(6.04,-76),
   (7.42,-71),(6.98,-67.74),(3.27,-62.87),(1.51,-56.01),
   (.84,-42.2),(.68,-29.23),(.45,-20.4),(.21,-11.07),(.2,-1.77),
   (-.31,6.32),(-1.86,10.6),(-2.29,14.31),(-2.15,16.85),
   (-.38,19.19),(2.37,19.68),(5.57,19.88),(7.29,21.16),(7.5,23.45),
   (7.51,27.1),(7.49,33.1),(7.5,42.31)]),
 ("CourtWalk","教学楼大平台至内院",1.54,[
   (-24.35,-272),(-36.1,-272),(-53.39,-272),(-63,-272),(-71,-272),
   (-78.3,-272),(-85,-272),(-92,-272),(-105,-272),(-118.6,-272)]),
 ("BookWalk","思源图书馆三柱门廊",1.49,[
   (-174.2,-32.3),(-173.61,-22),(-173.95,-12),(-175.06,-5),
   (-175.33,2.5),(-176.2,8.8),(-178.3,13.51),(-182.32,15.04)]),
 ("BambooWalk","竹山石径",1.29,[
   (-535,-57.8),(-534.75,-51),(-534.28,-41),(-534.01,-34),
   (-534,-27),(-534,-19),(-534,-13.75)]),
 ("DiningWalk","金陵大道至第十五食堂",1.42,[
   (-652.64,-147),(-645,-147.14),(-637.24,-147.22),
   (-629.56,-147.1),(-624.5,-147),(-619.9,-147),(-617,-147)]),
 ("GymWalk","体育馆前路与绿岛",1.63,[
   (-400,171.07),(-392,171.12),(-384,171.3),(-379,171.92),
   (-376.37,174.68),(-375.36,179.4),(-375.12,188.6),(-375.91,196.4),
   (-379.4,199.6),(-385,202.91),(-391.6,205.46),(-394,207.5)]),
]


def terrain(root,scene):
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        land=next(p["key"] for p in scene["parts"] if p["name"]=="land_terrain")
        v=file[land+"v"]
        x,y,_=v[0];step=v[1,0]-x
        return dict(x=float(x),y=float(y),step=float(step),z=v[:,2].reshape((-1,len(np.unique(v[:,0])))))


def elevation(grid,key,x,y):
    def ramp(x,a,b):
        return float(np.clip((x-a)/(b-a),0,1))
    base=terrain_height(grid,x,y)+.073
    if key=="AvenueWalk":
        if -18.34<=y<0:return threshold(y)
        if y>=0:return -.12*float(np.clip((y-22.88)/1.57,0,18))
        if -84<y<-58:return max(base,-3.074)
    if key=="CourtWalk":
        return -3.38+2.98*min(ramp(-x,64.31,70.4),ramp(x,-88.9,-83.1))
    if key=="BookWalk" and y>-10.88:return -2.83+2.19*ramp(y,-10.88,-5.49)
    if key=="BambooWalk":return base+.05
    if key=="DiningWalk" and x>-624.7:
        return 2.673+.09*ramp(x,-624.7,-623.9)+1.48*ramp(x,-623.87,-619.99)
    if key=="GymWalk" and y>194:return -.746
    return base


def compose(scene,root,fps=8):
    grid=terrain(root,scene)
    records=[];cuts=[]
    for key,title,speed,control in WALKS:
        control=np.asarray(control)
        knots=np.r_[0,np.linalg.norm(np.diff(control,axis=0),axis=1).cumsum()]
        path=CubicSpline(knots,control,bc_type="natural")
        u=np.linspace(0,knots[-1],int(knots[-1]*21)+1)
        length=np.r_[0,np.linalg.norm(np.diff(path(u),axis=0),axis=1).cumsum()]
        n=round(fps*length[-1]/speed)+1
        cuts.append(dict(key=key,title=title,first=len(records),count=n,
                         distance=round(float(length[-1]),2),duration=round(n/fps,3)))
        s=np.linspace(0,length[-1],n)
        u=np.interp(s,length,u)
        pos=path(u)
        forward=path(u,1)
        forward/=np.linalg.norm(forward,axis=1)[:,None]
        for j,(x,y) in enumerate(pos):
            # Look ahead along the travelled arc, transitioning to the endpoint
            # tangent at the end of the walk. Elevation follows actual grades.
            ahead=min(len(pos)-1,j+round(fps*3.5))
            ahead_xy=pos[ahead]+forward[-1]*max(0.,speed*3.5-(s[ahead]-s[j]))
            z=elevation(grid,key,x,y)+1.66
            u,v=ahead_xy
            h=elevation(grid,key,u,v)+1.89
            if key=="AvenueWalk":
                if -127<y<-86:h+=.33
                if -56<y<2:h+=.23
                if y>21:h+=.24
            if key=="CourtWalk" and x<-105:h+=.27
            if key=="BambooWalk":h-=.65
            if key=="GymWalk":u,v,h=-394,214,5.04
            records.append([round(float(i),5) for i in (x,y,z,u,v,h,22)])
    return dict(fps=fps,frames=records,shots=cuts)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    scene=json.loads((a.root/"scene.json").read_text())
    data=compose(scene,a.root)
    conflicts=audit(a.root,scene,data)
    print("walks",[(r["key"],r["distance"],r["duration"]) for r in data["shots"]],"conflicts",conflicts)
    data["obstacleCheck"]=conflicts
    with a.out.open("x") as f:json.dump(data,f,ensure_ascii=False,separators=(",",":"))
    if conflicts:raise SystemExit("Review obstacle report")
