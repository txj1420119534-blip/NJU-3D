"""Continuous level-eye camera paths for the 3D renderer and Blender."""
import argparse
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from walks import WALKS,compose
from route import audit


def direct(path):
    """Give the gaze breathing room. Never interpolate the film from images."""
    frame=np.asarray(path["frames"])
    shot=path["shots"][0]
    eye=frame[:,:3]
    forward=frame[:,3:6]-eye
    norm=np.linalg.norm(forward,axis=1)
    yaw=np.unwrap(np.arctan2(forward[:,0],forward[:,1]))
    pitch=np.arcsin(forward[:,2]/norm)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(eye[:,:2],axis=0),axis=1))]
    def weight(start,end):
        x=np.clip((s-start)/(end-start),0,1)
        return x*x*(3-2*x)
    if shot["key"]=="StarWalk":
        # See the courses and the underside of the first rib on the ascent.
        pitch+=np.radians(26.4)*weight(11.35,18.2)*weight(24.3,18.4)
        pitch-=np.radians(4.7)*weight(24.4,27.2)*weight(32.8,28.3)
        yaw-=np.radians(22.)*weight(12.1,17.3)*weight(21.1,17.8)
        yaw+=np.radians(46.)*weight(29.72,36.08)
        frame[:,6]=20.05
    elif shot["key"]=="AvenueWalk":
        yaw+=np.radians(33.)*weight(13,0)
        # The path is nearly straight, but looking straight ahead misses
        # the whole lake and crops the five bays of the platform. Look
        # along the water, then return to the axis between the two wings.
        pool=weight(43,78)*weight(125,97)
        yaw-=np.radians(83.)*pool
        yaw-=np.radians(81.)*weight(126,155)*weight(196,174)
        lab=weight(183,205)*weight(246,213)
        yaw+=np.radians(96.)*lab
        pitch+=np.radians(5.2)*weight(17,31)*weight(62,49)
        pitch-=np.radians(7.95)*pool
        pitch+=np.radians(3.45)*weight(131,151)*weight(236,215)
        pitch+=np.radians(5.1)*weight(324,347)*weight(391,376)+np.radians(5.2)*lab
        pitch+=np.radians(6.1)*weight(392,416)*weight(434,417)
        # Keep the top of the star in frame while passing close to the
        # eastern edge. The hall is offset from the path to the doors.
        x,y,z=eye.T
        from walks import aster
        focus=weight(342,364)*weight(390,371)
        hall=weight(388,410)*weight(441,427)
        for influence,cx,cy,cz in [(focus,aster.X,aster.Y,3.03),(hall,9.64,0.,5.84)]:
            dy=np.maximum(.63,cy-y)
            angle=np.arctan2(cx-x,dy)
            yaw+=influence*np.arctan2(np.sin(angle-yaw),np.cos(angle-yaw))
            pitch+=influence*(np.arctan2(cz-z,np.hypot(cx-x,dy))-pitch)
        frame[:,6]=20.26-5.69*focus-2.91*hall-2.16*lab
        # Smooth the changes of direction at the two doors. The position
        # samples stay byte-for-byte identical, including the stair profile.
        n=max(2,round(.97*path["fps"]))
        w=np.exp(-.5*(np.arange(-n,n+1)/(.318*path["fps"]))**2)
        def smooth(a):return np.convolve(np.pad(a,(n,n),mode="edge"),w/w.sum(),"valid")
        yaw,pitch=smooth(yaw),smooth(pitch)
    head=np.c_[np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)]
    frame[:,3:6]=eye+head*12.
    path["frames"]=frame.round(6).tolist()
    if shot["key"]=="AvenueWalk":
        labels=[(0,"南一门 · 学府路"),(56,"中央大道 · 明湖"),(129,"教学楼 · 大平台"),
            (188,"玉辉楼 · 实验楼"),(239,"中央大道北段"),(312,"南京大学星 · 3901"),
            (392,"科学会堂 · 周亦卿楼"),(445,"前厅 · 室内推定"),(473,"观众席 · 室内推定")]
        bounds=[int(np.searchsorted(s,d)) for d,_ in labels]+[len(s)]
        path["captions"]=[dict(first=i,count=j-i,title=label) for (_,label),i,j in zip(labels,bounds,bounds[1:])]
    return path


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("shot",choices=[s[0] for s in WALKS])
    parser.add_argument("output",type=Path)
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--pace",type=float,help="Normal cruising speed, metres per second")
    parser.add_argument("--ease",type=float,default=1.35,help="Acceleration and braking seconds each")
    a=parser.parse_args()
    if not 8<=a.fps<=60 or a.pace is not None and not .6<=a.pace<=2.1:
        parser.error("Use 8–60 fps and walking speeds from 0.6 to 2.1 m/s")
    scene=json.loads((a.root/"scene.json").read_text())
    data=direct(compose(scene,a.root,a.fps,only=a.shot,pace=a.pace,ease=a.ease))
    data["metadata"]=dict(title=data["shots"][0]["title"],retimed=False,eye_height_m=1.66,
                          pace_mps=a.pace or next(s[2] for s in WALKS if s[0]==a.shot),
                          ease_s=a.ease,source=a.shot)
    data["obstacleCheck"]=audit(a.root,scene,data)
    if data["obstacleCheck"]:raise ValueError(data["obstacleCheck"])
    with a.output.open("x") as out:json.dump(data,out,ensure_ascii=False,separators=(",",":"))
    print(data["shots"])
