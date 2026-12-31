"""Cross-check the eastern stair with the two VR obliques.

Measure the centre of each riser band on a line across 2-17_d. Neighbouring
bands count as consecutive risers only within the same flight. No profile
readings or images are used as model textures.
"""
import argparse
from pathlib import Path
import sys
from math import cos,sin,radians
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project
import seven as b
import orchard

# 2-17_d in a crop at (614,6570) scaled to 105 percent. px distances
# from (682,226), unit vector close to (-.646,.763).
T=np.array([1.,18.,35.,52.,69.,86.,103.,120.,137.,154.,171.,
            264.,281.,298.,317.,334.,353.,370.,388.,406.,423.,441.,
            535.,553.,571.,589.,608.,626.,644.,663.,681.,699.,716.])
LINE=np.array([-.646,.763])
LINE/=np.linalg.norm(LINE)
ORIGIN=np.array([682.,226.])
# Side of flight, first or last edge, x, y.
HIGH=((-1,0,73.,888.),(-1,10,203.,833.),(-1,11,275.,808.),
      (-1,21,412.,742.),(-1,22,475.,724.),(-1,32,611.,653.),
      (1,0,128.,785.),(1,10,242.,735.),(1,11,304.,730.))
LOW=((1,0,345.,434.),(1,10,469.,374.),(-1,10,594.,370.),(-1,11,671.,368.),
     (-1,21,792.,307.),(-1,32,961.,253.))
SEED=np.array([-414.21,-147.98,26.8,3.14,.354,.139,2.486,4.24,.91])
SIGMA=np.array([.293,.326,1.17,.134,.025,.018,.19,.327,.124])


def mesh(v):
    x,y,az,z,go,rise,landing,width,h=v
    axis=np.array([cos(radians(az)),sin(radians(az)),0.])
    normal=np.array([-axis[1],axis[0],0.])
    i=np.arange(33)
    length=i*go+(i//11)*(landing-go)
    pts=length[:,None]*axis+[x,y,z]
    pts[:,2]+=(i+.5)*rise
    return pts,normal


def cameras():
    eye=orchard.GARDEN
    adjusted=eye[:3]+tuple(np.array(eye[3:])+b.ANCHORS[8:11])
    return [camera_matrix(cam,face,((a-u)*k,(a-v)*k,a*k)) for cam,face,a,u,v,k in (
        (b.air()[0],"floor",4352,614,6570,1.05),(adjusted,"front",4224,1536,6196,.59),
        (b.EYE,"front",2816,3072,2234,.82))]


def delta(v):
    pt,normal=mesh(v)
    m,u,g=cameras()
    def rail(view,obs):
        p=np.array([pt[i]+k*normal*(v[7]/2-.144)+[0,0,v[-1]+v[5]/2] for k,i,_,_ in obs])
        return project(view,p)-np.array([o[2:] for o in obs])
    d=project(m,pt)-(ORIGIN+T[:,None]*LINE)
    return d@LINE,d@np.array([LINE[1],-LINE[0]]),rail(u,HIGH),rail(g,LOW)


def loss(v):
    d,l,a,c=delta(v)
    return np.r_[d/1.25,l/14.,a.ravel()/11.,c.ravel()/17.,(v-SEED)/SIGMA]


def solve():
    answer=least_squares(loss,SEED,loss="soft_l1",f_scale=1.6)
    if not answer.success:raise ValueError(answer.message)
    return answer.x


def check():
    import seven_rise as r
    v=solve()
    gap=float(np.max(abs(v-r.BEFORE)))
    if gap>.00005:raise ValueError(("Stair fit changed",gap))
    d,l,a,c=delta(v)
    def rms(x):return round(float(np.mean(x*x)**.5),4)
    return dict(centre_readings=len(d),along_px=rms(d),lateral_px=rms(l),
                high_rail_px=rms(a),low_rail_px=rms(c),max_rail_px=float(max(np.linalg.norm(x,axis=1).max() for x in (a,c))),
                dimensions=v.round(8).tolist(),rise_height_m=round(float(33*v[5]),5),
                start_m=v[:2].tolist(),end_m=mesh(v)[0][-1,:2].tolist(),max_change=gap)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    cfg=ap.parse_args()
    result=check()
    dump(cfg.out,result)
    print(result)
