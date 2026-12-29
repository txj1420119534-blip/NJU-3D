"""Triangulate the double green roof and reconcile the two lawn views.

Measurements in the Pukou avenue frame. No source pixels are stored.
"""
import argparse
from pathlib import Path
import sys
from math import sin,cos,radians
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from yuhui_fit import Observation,station,fit
from platform_fit import camera_matrix,project,backproject
from frame import dump
import orchard
from orchard_fit import HILL

# Tuple of station, face, projection principal point and focal length.
# Source 2-04_r 8448 at 65%, origin (0,4096) before scale, remove 447 rows.
A=(orchard.ORCHARD,"right",(2745.6,-363.8,2745.6))
# 2_r 8448 at 60%, origin (4608,7168), remove (184,326) at study scale.
B=(orchard.GARDEN,"right",(-414.4,-2092.4,2534.4))
# 2-17_l 8704 origin (3072,6384), full resolution.
H=(HILL,"left",(1280.,-2032.,4352.))
# 2_d 8448 at 56%, origin (6656,4096), remove (334,322).
D=(orchard.GARDEN,"floor",(-1695.92,-250.32,2365.44))
# 2-09_f 5120 at 80%, origin (512,1536), remove (628,266).
STREET=(1010.4,553.2,2048.)
FLOOR=(orchard.GARDEN,"floor",(420.,420.,420.))
FRONT=(orchard.ORCHARD,"front",(512.,-23.,512.))
NAMES=["x","y","deck","cap","beam","half","shift","yaw"]+station("road")
BASE=np.array([-295.9,-219.61,11.88,18.49,15.32,1.745,2.327,0.,
               -329.,197.,8.16,143.,2.,-.17])
SCOPE=np.array([5,5,4.,4.,4.,.84,.95,9.,18.,18.,5.,16.,8.,5.])
PEAKS=[[(240,148),(509,110)],[(280,399),(394,306)],[(171,129),(207,99)]]
# Pairs on the same feature in the 840 px nadir and in 2-04_f 1024 with
# 535 rows removed from above. Includes curved joins, utility covers and
# the two tips of the planted outline.
POINTS=[((241,259),(284,124)),((297,537),(120,329)),((393,520),(366,267)),
         ((381,591),(281,414)),((414,564),(396,337)),((490,626),(659,461)),
         ((572,566),(766,313)),((615,620),(1004,427)),((232,410),(167,192))]


def point(first,xy,other,uv):
    mats=[]
    for camera,p in ((first,xy),(other,uv)):
        m=camera_matrix(*camera)
        mats.extend([m[i]-p[i]*m[2] for i in (0,1)])
    u=np.array(mats)
    return np.linalg.lstsq(u[:,:3],-u[:,3],rcond=None)[0]


def supports(p):
    x,y,z,cap,frame,r,b,deg=p[:8]
    c,s=cos(radians(deg)),sin(radians(deg))
    def w(u,v,g):
        return (x+u*c-v*s,y+u*s+v*c,g)
    # Clockwise offset squares, sharing both inner corners and the valley.
    ring=[(-r,r),(-r,-r),(b-r,-r),(b-r,-b-r),(b+r,-b-r),(b+r,-b+r),(r,r-b),(r,r)]
    return np.array([w(0,0,cap),w(b,-b,cap)]+[w(u,v,g) for g in (z,frame) for u,v in ring])


def readings(t):
    q=supports(t)
    m,n,h,d,f=[camera_matrix(*v) for v in (A,B,H,D,(t[8:],"front",STREET))]
    o=Observation()
    o.points("A.cap",m,q[:2],PEAKS[0],3.12)
    o.points("B.cap",n,q[:2],PEAKS[1],5.37)
    o.points("H.cap",h,q[:2],PEAKS[2],3.8,True)
    o.points("A.deck",m,q[[2,3,5]],[(46,577),(217,613),(487,582)],6.1)
    o.points("A.inside",m,q[[4]],[(366,566)],4.,True)
    o.points("A.lintel",m,q[[10,11,13]],[(46,401),(217,395),(487,357)],9.6)
    o.points("H.deck",h,q[2:6],[(139,268),(211,252),(204,232),(246,220)],5.44)
    o.points("D.deck",d,q[2:6],[(354,249),(325,379),(409,409),(399,489)],9.,True)
    o.points("R.cap",f,q[[0,1]],[(336,108),(372,140)],3.44)
    o.points("R.deck",f,q[[2,3]],[(305,414),(439,426)],4.1)
    o.points("R.head",f,q[[10,11]],[(305,258),(439,267)],5.)
    o.points("R.side",f,q[[9,17]],[(228,401),(228,274)],5.,True)
    o.add("angle",t[7],.9)
    o.add("pitch",t[12],4.1)
    o.add("bank",t[13],.49)
    o.add("height",t[4]-t[2]-3.25,.468)
    return o


def solve():
    t,report=fit(readings,NAMES,BASE,BASE-SCOPE,BASE+SCOPE)
    cams=[A,B,H]
    report["peaks"]={f"{i}-{j}":[point(cams[i],a,cams[j],b).round(4).tolist()
                       for a,b in zip(PEAKS[i],PEAKS[j])] for i,j in [(0,1),(0,2),(1,2)]}
    report["lawn"]=[]
    for xy,uv in POINTS:
        p=point(FLOOR,xy,FRONT,uv)
        res=[np.linalg.norm(project(camera_matrix(*cam),p)-mark)
             for cam,mark in ((FLOOR,xy),(FRONT,uv))]
        report["lawn"].append(dict(xy=xy,uv=uv,xyz=p.round(4).tolist(),
                                    error_px=np.array(res).round(2).tolist()))
    return t,report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    t,record=solve()
    dump(args.out,record)
    print(record["values"])
