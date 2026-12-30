"""The south service wing, stair tower and canopy of Shuangtingyuan.

Each pose is frozen at its independently fitted value. The gap between
stations remains visible in the held errors. All inputs are point readings.
"""
from pathlib import Path
from math import sin,cos,radians
import argparse
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
from yuhui_fit import Observation,fit
from frame import dump
import orchard as o
import orchard_fit as of
import century as c
import twin as t


def crop(pose,face,w,x,y,scale):
    return pose,face,((w*.5-x)*scale,(w*.5-y)*scale,w*.5*scale)


N=crop(o.GARDEN,"floor",4224,2048,0,.57)
F=crop(o.GARDEN,"front",4224,1536,1536,.44)
W=crop(of.HILL,"left",8704,512,6144,.65)
S=crop(o.ORCHARD,"front",8448,4096,4096,.47)
B=crop(c.COMMERCIAL,"back",8448,4608,6656,.52)
A=crop(c.COMMERCIAL,"floor",4224,0,1536,.38)
L=crop(c.COMMERCIAL,"left",4224,0,2048,.51)
NAMES=("x y yaw width length top west_x west_y west_length west_height "
       "tower_x tower_y tower_width tower_depth cap "
       "garage_x garage_y garage_angle garage_length garage_width garage_top "
       "service_ground sky_x sky_y sky_width sky_depth sky_shift sky_high").split()
INIT=np.array([-323.87,-194.21,1.27,19.28,21.68,12.15,
    -353.32,-164.61,21.393,11.69,1.98,44.127,6.15,7.67,18.91,
    -341.97,-181.94,-44.92,20.91,4.94,9.5,6.331,
    -304.761,-170.42,6.167,3.378,8.685,13.127])
SCALE=np.array([1.651,1.6,1.706,1.147,1.876,1.12,2.07,2.,1.315,1.21,
    .827,1.328,.791,1.309,1.284,2.53,2.15,5.823,1.989,.629,1.221,.791,
    .934,1.381,.958,.732,.721,.689])


def xy(x,y,theta,u,v):
    a=radians(theta)
    return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)


def landmarks(d):
    (x,y,yaw,w,l,z,xw,yw,lw,h,u,v,r,b,cap,gx,gy,a,long,wide,gz,grade,
     sx,sy,span,depth,offset,sky)=d
    south=[(*xy(x,y,yaw,i,j),z) for i,j in ((0,0),(w,0),(0,l))]
    west=[(*xy(xw,yw,yaw,i,0.),h) for i in (0,lw)]
    tower=[(*t.place(u-i,v-j),cap) for i,j in ((0,0),(r,0),(r,b),(0,b))]
    shed=[(*xy(gx,gy,a,i,j),gz) for i,j in ((0,0),(0,wide),(long,0),(long,wide))]
    glass=[(*xy(sx,sy,yaw,-i,-j-k),sky) for k in (0,offset)
           for i,j in ((0,0),(span,0),(span,depth),(0,depth))]
    base=[(a,b,grade) for a,b,q in south+west]
    return np.array(south+west+tower+shed+glass+base)


def readings(d):
    a=Observation()
    xyz=landmarks(d)
    def seen(key,cam,ii,obs,sigma,held=False):
        a.points(key,camera_matrix(*cam),xyz[list(ii)],obs,sigma,held)
    # South and west service wings and feet.
    seen("south.2",N,(0,1,2),[(659,849),(1064,930),(760,402)],5.129)
    seen("south.2-08",B,(0,1),[(962,136),(255,53)],4.832)
    seen("south.hill",W,(0,1),[(1475,592),(1444,451)],4.861)
    seen("south.hill.corner",W,(2,),[(1124,665)],8.124,True)
    seen("south.lawn",S,(0,1,2),[(688,478),(1287,505),(628,389)],12.94,True)
    seen("west.2",N,(3,4),[(187,104),(635,199)],4.449)
    seen("west.lawn",S,(3,4),[(38,346),(447,358)],5.116)
    seen("west.hill",W,(4,),[(973,798)],7.12,True)
    seen("west.2-08",L,(3,),[(579,813)],4.991,True)
    seen("base.2",N,(21,22,24,25),[(613,877),(986,954),(165,192),(586,278)],8.123)
    seen("base.south",S,(25,),[(445,451)],6.578,True)
    seen("base.west",W,(21,23),[(1454,660),(1127,758)],7.621,True)
    # Tower between the wings. Local x runs NW, the maximum is on the left.
    seen("tower.2",N,(5,6),[(858,42),(930,157)],5.61)
    seen("tower.2.hold",N,(7,),[(1091,61)],9.,True)
    seen("tower.hill",W,(5,6,7,8),[(951,630),(1031,575),(948,562),(868,610)],9.216)
    seen("tower.lawn",S,(5,6),[(560,218),(651,227)],4.469)
    seen("tower.lawn.hold",S,(7,),[(742,227)],5.67,True)
    # Long canopy. The southwest eave falls behind a parked vehicle.
    seen("canopy.2",N,(9,10,11),[(322,565),(420,490),(545,908)],6.175)
    seen("canopy.check",N,(12,),[(632,852)],7.,True)
    seen("canopy.hill",W,(10,11,12),[(1231,828),(1524,651),(1461,629)],5.852)
    seen("canopy.hill.tail",W,(9,),[(1297,859)],7.242,True)
    seen("canopy.2-08",B,(11,),[(1072,210)],8.32)
    # Two parallel rectangular rooftop lanterns.
    seen("lantern.A",B,range(13,17),[(202,701),(536,765),(521,606),(207,550)],7.312)
    seen("lantern.B",B,range(17,21),[(223,375),(497,413),(483,305),(232,276)],7.312)
    seen("lantern.hill",W,(14,15,18,19),[(1093,570),(1148,560),(1232,537),(1282,524)],5.449)
    seen("lantern.hold",N,(14,15,18,19),[(1053,397),(1026,484),(1013,578),(986,662)],10.6,True)
    a.add("tower.width",d[12]-6.,.418)
    a.add("canopy.clearance",d[20]-d[21]-3.081,.493)
    # A shed end abuts the western face of the service wing. Permit a
    # few decimetres of uncertain flashing but no occupied overlap.
    line=xyz[2,:2]-xyz[0,:2]
    right=np.array([line[1],-line[0]])/np.linalg.norm(line)
    a.add("joint",(xyz[12,:2]-xyz[0,:2])@right+.217,.082)
    a.add("grade",d[21]-6.539,.521)
    a.add("height",d[27]-d[5]-1.026,.364)
    a.add("prior",(d-INIT)/SCALE,1.)
    return a


def solve():
    return fit(readings,NAMES,INIT,INIT-SCALE*3.5,INIT+SCALE*3.5)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    options=parser.parse_args()
    q,report=solve()
    report["landmarks"]=landmarks(q).round(6).tolist()
    dump(options.out,report)
    print(report["values"])
