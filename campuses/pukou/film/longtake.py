"""Re-time one continuous eye-level path without cutting the 3D trajectory."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route import audit
import aster


def normalize(q):
    return q/np.linalg.norm(q,axis=-1)[:,None]


def author(walking,fps=24):
    source=next(i for i in walking["shots"] if i["key"]=="AvenueWalk")
    i=source["first"]
    original=np.asarray(walking["frames"][i:i+source["count"]])
    eye=original[:,:3]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(eye[:,:2],axis=0),axis=1))]
    # Walking is preserved in the guide. This film compresses straight runs.
    # Speeds are horizontal camera speed in m/s along the same arc.
    plan=np.array([(0,1.43),(7,2.36),(19,3.92),(37,4.74),(65,7.83),(95,9.9),
                   (132,10.92),(151,8.23),(175,7.5),(202,8.21),(260,11.67),
                   (296,9.88),(332,7.27),(358,4.33),(368,2.63),(378,2.19),
                   (394,5.19),(417,4.57),(429,2.13),(443,1.95),(453,1.79),
                   (463,1.39),(478,1.37),(486,1.93),(s[-1],1.041)])
    velocity=PchipInterpolator(*plan.T)(s)
    time=np.r_[0,np.cumsum(2*np.diff(s)/(velocity[:-1]+velocity[1:]))]
    count=int(round(time[-1]*fps))+1
    t=np.arange(count)/fps
    u=PchipInterpolator(time,s)(np.minimum(time[-1],t))
    place=CubicSpline(s,eye,bc_type="natural")(u)
    axis=normalize(original[:,3:6]-eye)
    yaw=np.degrees(np.unwrap(np.arctan2(axis[:,0],axis[:,1])))
    pitch=np.degrees(np.arcsin(axis[:,2]))
    # Settle on the name stone, look back down the avenue, glance across
    # the pond, teaching platform and experiment building from the same path.
    yaw+=PchipInterpolator(*np.array([(0,35),(4,29),(9,15),(17,0),(58,0),
            (74,-19),(91,-22),(117,-2),(134,1),(161,-35),(178,-14),
            (201,33),(215,29),(244,0),(320,0),(349,0),(363,0),(371,-3),
            (378,-3),(388,0),(402,0),(s[-1],0)]).T)(s)
    pitch+=PchipInterpolator(*np.array([(0,1.3),(19,.3),(35,5),(51,1.8),(117,1.5),
            (160,4.5),(191,4),(209,5.1),(238,.3),(321,.3),(346,1),(363,3),
            (375,2.6),(388,2.3),(399,4.1),(416,6),(430,.31),(445,-2.26),(453,1.02),
            (465,.57),(480,0),(s[-1],2.7)]).T)(s)
    # Preserve the face of the star as a deliberate focal point rather
    # than leading the view into the adjoining lawn after the turn.
    def window(a,b,t):
        u=np.clip((t-a)/(b-a),0.,1.)
        return u*u*(3-2*u)
    x,y=eye[:,:2].T
    blend=window(-132,-99,y)*window(aster.Y+19,aster.Y+3,y)
    aim=np.degrees(np.arctan2(aster.X-x,np.maximum(1.,aster.Y-y)))
    yaw=(1-blend)*yaw+blend*aim
    pitch=(1-blend)*pitch+blend*np.degrees(np.arctan2(
        aster.Z+5.84-eye[:,2],np.hypot(x-aster.X,aster.Y-y)))
    def smooth(degrees):
        return np.radians(gaussian_filter1d(CubicSpline(s,degrees)(u),.43*fps,mode="nearest"))
    a,b=smooth(yaw),smooth(pitch)
    head=np.stack((np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)),axis=1)
    aim=place+head*12.
    speed=np.linalg.norm(np.diff(place,axis=0),axis=1)*fps
    turn=np.degrees(np.arccos(np.clip((head[1:]*head[:-1]).sum(axis=1),-1,1)))*fps
    frames=np.c_[place,aim,np.full(count,20.26)].round(6).tolist()
    labels=[(0,"学府路 · 南一门"),(53,"中央大道与明湖"),(128,"教学楼大平台与玉辉楼群"),
            (248,"中央大道 · 北段"),(319,"南京大学星 · 3901"),(390,"科学会堂与广场"),
            (440,"入口与前厅 · 室内推定"),(473,"科学会堂观众席 · 室内推定")]
    breaks=[int(np.searchsorted(u,station)) for station,_ in labels]+[count]
    captions=[dict(title=title,first=breaks[i],count=breaks[i+1]-breaks[i]) for i,(_,title) in enumerate(labels)]
    meta=dict(source="AvenueWalk",plan_m=round(s[-1],3),max_speed_mps=round(speed.max(),3),
              max_turn_dps=round(turn.max(),3),source_duration_s=source["duration"],
              retimed=True,eye_height_m=1.66)
    return dict(fps=fps,frames=frames,metadata=meta,captions=captions,shots=[
            dict(key="Arrival",title="南一门至科学会堂 · 变速长镜头",first=0,count=count)])


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("walk",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--fps",type=int,default=24)
    args=ap.parse_args()
    result=author(json.loads(args.walk.read_text()),args.fps)
    issues=audit(args.root,json.loads((args.root/"scene.json").read_text()),result)
    result["obstacleCheck"]=issues
    with args.out.open("x") as f:json.dump(result,f,ensure_ascii=False,separators=(",",":"))
    print(result["metadata"],result["shots"],len(issues),"issues")
    if issues:raise ValueError(issues)
