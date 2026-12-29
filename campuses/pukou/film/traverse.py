"""Follow consecutive indoor/outdoor walks without cuts or image retiming.

Require both ends to meet before combining the samples. Distance profiles
stay unchanged, the gaze is smoothed separately on the unit sphere.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from walks import compose
from route import audit

ROUTES={"ReadingDay":("思源图书馆 · 从广场到教室",("BookWalk","LibraryClass"))}


def make(scene,root,key,fps,pace,ease):
    title,legs=ROUTES[key]
    samples=[]
    joins=[]
    for leg in legs:
        data=compose(scene,root,fps,only=leg,pace=pace,ease=ease)
        if len(data["shots"])!=1:raise ValueError(leg)
        chunk=np.asarray(data["frames"])
        if len(samples):
            if np.linalg.norm(samples[-1][:3]-chunk[0,:3])>.004:
                raise ValueError("Unconnected walks")
            joins.append(dict(frame=len(samples)-1,key=leg))
            chunk=chunk[1:]
        samples.extend(chunk)
    frame=np.array(samples)
    eye=frame[:,:3]
    forward=frame[:,3:6]-eye
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(eye[:,:2],axis=0),axis=1))]
    yaw=np.unwrap(np.arctan2(forward[:,0],forward[:,1]))
    pitch=np.arctan2(forward[:,2],np.linalg.norm(forward[:,:2],axis=1))
    def weight(start,end):
        f=np.clip((s-start)/(end-start),0.,1.)
        return f*f*(3.-2.*f)
    if key=="ReadingDay":
        yaw+=np.radians(18.)*weight(14.5,1.7)
        pitch+=np.radians(6.5)*weight(15.,3.)
        pitch-=np.radians(7.8)*weight(13.1,19.)*weight(30.,24.)
        # Up to the transverse skylight, then down through the open door.
        pitch+=np.radians(18.)*weight(25.7,33.54)*weight(43.1,35.7)
        frame[:,6]=20.64
        labels=[(0.,"思源图书馆 · 广场与弧形西翼"),(22.5,"三柱门廊 · 15 + 10 + 10 级"),
                (47.,"正门与借阅区 · 室内推定"),(70.9,"阅览区 · 室内推定"),
                (115.4,"改造教室 · 位置与布置推定")]
    else:
        raise ValueError(key)
    yaw=gaussian_filter1d(yaw,.79*fps,mode="nearest")
    pitch=gaussian_filter1d(pitch,.48*fps,mode="nearest")
    frame[:,3:6]=eye+11.*np.c_[np.cos(pitch)*np.sin(yaw),np.cos(pitch)*np.cos(yaw),np.sin(pitch)]
    n=len(frame)
    bounds=[int(np.searchsorted(s,d)) for d,_ in labels]+[n]
    route=dict(fps=fps,frames=frame.round(6).tolist(),
               shots=[dict(key=key,title=title,first=0,count=n,distance=round(float(s[-1]),3),
                           duration=round(n/fps,4))],
               captions=[dict(first=i,count=j-i,title=t) for (_,t),i,j in zip(labels,bounds,bounds[1:])],
               metadata=dict(title=title,source=list(legs),joins=joins,retimed=False,
                             pace_mps=pace,ease_s=ease,eye_height_m=1.66))
    route["obstacleCheck"]=audit(root,scene,route)
    if route["obstacleCheck"]:raise ValueError(route["obstacleCheck"])
    return route


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("key",choices=ROUTES)
    ap.add_argument("output",type=Path)
    ap.add_argument("--pace",type=float,default=1.38)
    ap.add_argument("--fps",type=int,default=24)
    ap.add_argument("--ease",type=float,default=1.48)
    args=ap.parse_args()
    if not (8<=args.fps<=60 and .6<=args.pace<=2.1 and .2<=args.ease<=4.):
        ap.error("Use walking speed and 8 to 60 frames per second")
    model=json.loads((args.root/"scene.json").read_text())
    tr=make(model,args.root,args.key,args.fps,args.pace,args.ease)
    args.output.open("x",encoding="utf8").write(json.dumps(tr,ensure_ascii=False,separators=(",",":")))
    print(tr["shots"])
