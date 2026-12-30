"""Solve the back of the well from two crops which see the upper windows.

Use lower edge heights only where leaves obscure the sides. The corner
column obscures most of the lower right hand frame. Fix both camera
extrinsics. Keep the disagreement between views in the reported errors.
"""
from pathlib import Path
import argparse
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from yuhui_fit import Observation,fit
from platform_fit import camera_matrix,project,backproject
from frame import dump
import well_fit as f
import twin as t

OD=np.array([0,960])
OF=np.array([306,38])
# Local x grows to the right from the street.
# Index of the opening, side, vertical edge, pixel in each crop.
TOP=[(1,-1,1,276,675),(0,1,1,293,701),(0,-1,1,458,973),(-1,1,1,481,1000),
     (0,1,0,356,603),(0,-1,0,517,861),(1,-1,0,341,575),
     (-1,1,0,548,878),(-1,-1,0,704,1146)]
BOTTOM=[(1,-1,1,431,458),(0,1,1,439,479),(-1,1,1,624,747),(-1,-1,1,775,1007),
        (1,-1,0,487,367),(-1,1,0,678,684),(-1,-1,0,815,891)]
CENTRE=[(-1,1,1,467,25),(0,-1,1,486,24),(0,1,1,677,30),(1,-1,1,696,31)]
FRONT=[(294,248),(393,251),(848,262)]
SILL=[(307,132),(403,132)]
RIM=[(18,477),(116,646),(172,741),(255,887),(383,1080)]
LEFT=[(441,447),(503,314),(588,266),(537,393),(603,349),(656,226)]
NAMES="plane origin pitch opening upper_top upper_height lower_top lower_height crown".split()


def corner(v,row,base=4):
    y,x,p,w=v[:4]
    a,s,k,i,j=row
    return t.station(x+p*a+w*s*.5,y,v[base]-(1-k)*v[base+1])


def line(cam,anchor,pixels,level,plane):
    a,b=project(camera_matrix(*cam),[t.station(x,plane,level) for x in (-5.4,5.14)])
    pts=anchor+np.array(pixels)
    # Signed line distance in the original crop pixels.
    normal=np.array([a[1]-b[1],b[0]-a[0]])
    return (pts-a)@normal/np.linalg.norm(normal)


def residual(v):
    obs=Observation()
    for key,cam,corners,cut,base,spread,held in [
        ("upper_air",f.D,TOP,OD,4,7.3,[5,8]),
        ("lower_air",f.D,BOTTOM,OD,6,10.9,[1,5]),
        ("upper_eye",f.F,CENTRE,OF,4,3.6,[0])]:
        p=[corner(v,row,base) for row in corners]
        xy=np.array([r[3:] for r in corners])+cut
        err=project(camera_matrix(*cam),p)-xy
        keep=~np.isin(np.arange(len(err)),held)
        obs.add(key+"_px",err[keep],spread)
        obs.add(key+"_held_px",err[~keep],spread,True)
    obs.add("lower_eye_px",line(f.F,OF,FRONT,v[6],v[0]),3.14)
    obs.add("sill_eye_px",line(f.F,OF,SILL,v[4]-v[5],v[0]),6.99,True)
    obs.add("rim_px",line(f.D,OD,RIM,v[8],v[0]),4.12)
    return obs


def solve():
    seed=[33.,0.,3.43,3.067,12.6,1.6,8.83,1.53,14.27]
    v,report=fit(residual,NAMES,seed,
        [30.5,-.7,2.8,2.38,11.8,1.,8.1,1.,13.1],
        [35.,.7,4.,3.6,13.4,2.2,9.66,2.1,15.2])
    # Independent ray intersections with the side wall at x=-5.501.
    px=np.array(LEFT)+[370,1716]
    eye=np.array(f.D[0][:3])*[1.,-1.,1.]
    ray=backproject(*f.D,px,2,6.5)-eye
    n=np.array([t.C,t.S,0.])
    xyz=eye+ray*(((np.array(t.station(-5.501,0.,0.))-eye)@n)/(ray@n))[:,None]
    _,y=t.local(*xyz[:,:2].T)
    report["side_m"]=np.round(np.c_[y,xyz[:,2]],4).tolist()
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    result=solve()
    dump(p.parse_args().out,result)
    print(result)
