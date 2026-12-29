"""Second survey reel. Author real 3D positions from the current site and walks.

All times here are cuts between independently continuous camera tracks.
The audience and stage studies have no surveyed interior plan.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route import audit
import siyuan


def route(scene,walks,fps=24):
    out=[]
    shots=[]

    def shot(key,title,duration,eye,goal,lens):
        n=round(fps*duration)
        u=np.arange(n,dtype=float)/n
        # A mild deceleration at each cut, without stopping in frame.
        t=.69*u+.31*u*u*(3.-2.*u)
        def curve(points):
            return CubicSpline(np.linspace(0,1,len(points)),points,bc_type="natural")(t)
        position=eye(t) if callable(eye) else curve(eye)
        look=curve(goal)
        shots.append(dict(key=key,title=title,first=len(out),count=n,duration=n/fps))
        out.extend(np.c_[position,look,np.full(n,lens)].round(6).tolist())

    def walking(key,start,end):
        found=next(s for s in walks["shots"] if s["key"]==key)
        i=found["first"]
        eye=np.array(walks["frames"][i:i+found["count"]])[:,:3]
        dist=np.r_[0.,np.linalg.norm(np.diff(eye[:,:2],axis=0),axis=1).cumsum()]
        if not 0.<=start<end<=dist[-1]:raise ValueError(key)
        # Interpolate physical eye positions along the horizontal route.
        path=PchipInterpolator(dist,eye)
        return lambda t:path(start+(end-start)*t)

    shot("Region","邻里与浦口校区 · 西南鸟瞰",4.25,
         [(-752,-1196,754),(-681,-1161,711),(-612,-1122,671)],
         [(-295,-39,0),(-292,-42,0),(-285,-44,0)],38)
    shot("Moon","艺术楼东庭 · 月洞门",3.25,
         [(-240.64,-356.26,-.288),(-240.88,-353.31,-.282),(-241.05,-350.56,-.285)],
         [(-240.87,-339.15,1.08),(-240.97,-339.4,.961),(-241,-339.54,.772)],21)
    shot("Gallery","原道为美 · 穿廊",4,
         [(-240.51,-354.83,-.261),(-244.72,-354.43,-.264),(-248.39,-354.27,-.257)],
         [(-254.6,-354.25,1.407),(-254.61,-354.25,.844),(-254.63,-354.25,.294)],21)
    shot("Trail","竹山石径",4,walking("BambooWalk",0.,7.61),
         [(-535.08,-41.05,7.46),(-534.71,-36.8,7.71),(-534.25,-32.8,8.21)],21.42)
    shot("Fieldhouse","左涤江体育馆 · 绿岛",3.25,
         [(-400.83,171.23,1.11),(-398.62,171.22,1.19),(-396.31,171.183,1.19)],
         [(-397.04,212,5.904),(-396.73,212,5.71),(-396.02,212.12,5.569)],23)
    shot("Colonnade","思源图书馆 · 柱廊",3.5,walking("BookWalk",0.,7.21),
         [siyuan.world(u,1.38,h)for u,h in ((-21.26,11.17),(-21.74,10.1),(-22.19,9.13))],18.68)
    shot("Dais","科学会堂 · 登台推定",3.75,walking("StageWalk",10.04,17.924),
         [(7.4,64.2,1.124),(7.17,65.31,1.296),(6.78,66.29,1.49)],21)
    shot("Audience","科学会堂 · 回望观众席推定",3.75,
         [(2.23,61.42,.713),(4.719,61.26,.716),(7.19,61.471,.71)],
         [(6.41,27.73,2.64),(7,27.11,2.53),(7.43,26.64,2.49)],20.64)
    return dict(fps=fps,shots=shots,frames=out,
                evidence="survey/README.md, interior circulation is a provisional study")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("walking",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    scene=json.loads((args.root/"scene.json").read_text())
    data=route(scene,json.loads(args.walking.read_text()))
    conflicts=audit(args.root,scene,data)
    with args.out.open("x",encoding="utf8") as f:json.dump(data,f,ensure_ascii=False,separators=(",",":"))
    print("Shots",len(data["shots"]),"frames",len(data["frames"]),"conflicts",conflicts)
    if conflicts:raise SystemExit("Review 3D sight lines")


if __name__=="__main__":
    main()
