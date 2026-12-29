"""Telephoto sightlines across the Suzhou eastern district (V195).

A fit to the science complex alone leaves a very long range/yaw valley.
Anchor the same gate to two distant roofs and one Nanyong gable. Reserve
a third dormitory, upper-storey headers and several returns for checks.
All angles and roof positions are estimates, not survey ground control.
"""
import argparse
import json
from math import atan,cos,degrees,radians,sin
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from geometry import wing,rotate,GRID,mapxy
from ren import YONG,site
from photogates import assess
from tech_frame import CENTER,PLAN,TELE,LEAN
from south_front import RIMS,GABLES

# Four corners of D and C, plus red jambs on D's east elevation.
CORNERS=[(3234.5,999.),(2700.,990.),(3455.,983.),(2634.5,969.)]
WINDOWS=[
    (0,0,3244.,1009.),(5,0,3304.,1005.),(10,0,3363.,1000.),(15,0,3422.,995.),
    (0,1,3250.,1058.),(5,1,3311.,1055.),(10,1,3371.,1051.),(15,1,3428.,1046.),
    (0,2,3244.,1111.),(5,2,3304.,1107.),(10,2,3364.,1102.),(16,2,3434.,1096.),
    (1,3,3262.,1164.),(6,3,3324.,1158.),(12,3,3393.,1153.),
    (6,4,3316.,1212.),(13,4,3399.,1205.),(17,4,3445.,1202.),
    (7,5,3334.,1264.),(13,5,3405.,1257.)]
Y_ROOF=[[(674.,803.),(956.,804.)],[(1037.,802.),(1331.,801.)],[(1394.,804.),(1641.,802.)]]
# Range, azimuth, lens elevation above model ground, centre-plane scale,
# approximate position of the origin on the undistorted gate, roll.
START=[1650.,112.,92.,10.34,2492.,1470.,.0025]
DEV=[961.,8.1,51.3,.76,170.,90.,.011]


def camera(p):
    R,a,z,s,u,v,r=p
    b=radians(a)
    T=(1920-u)/s
    return np.array([-R*cos(b)+T*sin(b),-R*sin(b)-T*cos(b),z,a,
                     degrees(atan((v-1080)/(R*s))-atan(z/R)),R*s,1920.,1080.])


def to_local(pos,z):
    a,b=mapxy(*CENTER)
    return (*rotate(pos[0]-a,pos[1]-b,-GRID),z)


def marks():
    w,d,g,y,b,h,t,a,k,*_=PLAN
    H=b+8*h
    X=w+g*.5
    corners=[(X,y,H),(g*.5,y,H),(X,y+d,H),(-g*.5,y+d,H)]
    near=[('roof.'+str(j),'tech_c' if j==3 else 'tech_d',p,q,2.33)
          for j,(p,q) in enumerate(zip(corners,CORNERS,strict=True))]
    check=[]
    for j,r,x1,y1 in WINDOWS:
        point=(X,y+(j+a+(r%2)*k)*d/19,H-r*h-t)
        target=check if r==3 else near
        target.append((f'east.{r}.{j}','tech_d',point,(x1,y1),3.157))
    wide=[]
    for idx,row in enumerate(YONG):
        _,x,y,width,depth,deg,_,_,top=row
        # Outer edges of the metal cap on the south wall.
        angle=radians(deg)
        for j,side in enumerate((-1,1)):
            u,v=rotate((width-.133)*.5*side,-depth*.5-.0655,angle)
            feature=to_local(site(x+u,y+v),top+.02)
            target=check if idx==1 else wide
            target.append((f'yong.{idx}.{j}',f'dorm_24_{chr(97+idx)}_roof',
                           feature,Y_ROOF[idx][j],(24.,12.)))
    x0,x1,D,start,pitch,count=GABLES[1]
    for x,z in ((x0,(1377.,1070.)),(x1,(1670.,1070.))):
        wide.append((f'rim.{x}','nanyong_windows',to_local(wing(x,-D-.446),RIMS[1]),z,(12.,6.)))
    for j,x in [(0,1409.),(1,1434.),(3,1485.),(4,1511.),(6,1562.),(8,1612.),(9,1637.)]:
        corner=to_local(wing(start+pitch*j,-D-.403),22.118)
        check.append((f'south.{j}','south_headers',corner,(x,1084.),10.))
    return near,wide,check


def residual(p,marks):
    xy=project(camera(p),[q[2] for q in marks],trial=True,roll=p[6])
    return xy-[q[3] for q in marks]


def solve(data):
    weights=np.asarray([np.broadcast_to(q[4],2) for q in data])
    def cost(p):
        return np.r_[(p-START)/DEV,(residual(p,data)/weights).ravel()]
    return least_squares(cost,START).x


def rms(p,marks):
    d=residual(p,marks)
    return round(float(np.sqrt((d*d).sum()/len(d))),3)


def fit():
    near,wide,other=marks()
    local=solve(near)
    joint=solve(near+wide)
    return joint,dict(local=list(local),joint=list(joint),samples=[len(v) for v in (near,wide,other)],
                      local_rms=[rms(local,v) for v in (near,wide,other)],
                      joint_rms=[rms(joint,v) for v in (near,wide,other)])


def run(model):
    p,report=fit()
    assert np.max(abs(camera(p)-TELE))<.0002
    assert abs(p[-1]-LEAN)<.000001
    near,wide,other=marks()
    gate=[('V195','TechV195',(3840,2160),TELE)]
    report['photo']=assess(model,gate,np.asarray(TELE),[near+wide],[other],CENTER,
                           pad=.154,rolls=[LEAN])['V195']
    return report


def validate(r):
    assert r['joint_rms'][2]<14. and r['local_rms'][2]>100.
    assert max(v['snap_m'] for v in r['photo']['rows'])<.022
    assert r['photo']['fit']['rms_px']<11.
    assert r['photo']['other']['rms_px']<14.


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(report['local_rms'],report['joint_rms'])
    if args.strict:validate(report)
