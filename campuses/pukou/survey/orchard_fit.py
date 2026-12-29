"""Fit four staggered residential wings to three public NJU panoramas.

Metres from the campus origin along the avenue axes. Measurements are
numeric hand annotations only. Keep the existing campus registration of
2-17 and 2-20 fixed. Independently resect 2-04 against the near buildings.
"""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
from yuhui_fit import Observation,station,fit
from atelier_fit import AIR29,afit
from frame import dump
import atelier
import dining
import residence

HILL=dining.campus(dining.HILL)
WEST=dining.campus(residence.WINTER)
# top-left origins in the *resized* face. All coordinates below are
# relative to these crops. 2-17 half of 4352, 2-04 half of 4224,
# 2-20 half of 8704. Down is aligned with the front view at the top.
D=(1088.,1088.,1088.)
L=(320.,-448.,1088.)
A=(1056.,32.,1056.)
W=(1664.,-384.,2176.)
# Corners from SE to NE, then SW to NW. Duplicate centre points
# distinguish the two returns at each recessed gable.
CORNERS={
 "d13":{4:(117,126),5:(151,200),6:(128,210),7:(158,277)},
 "d14":{4:(283,482),5:(317,554),6:(292,565),7:(324,631)},
 "d15":{4:(422,842),5:(450,907),6:(479,897),7:(514,967),3:(15,1206)},
 "l12":{0:(531,117),1:(499,126),2:(505,135),3:(476,144),
        4:(755,285),5:(709,304),6:(695,290),7:(659,301)},
 "l13":{0:(861,364),1:(810,390),2:(838,405),3:(803,426)},
 "l14":{0:(627,466),1:(566,494),2:(583,530),3:(544,546)},
 "l15":{0:(353,633),2:(284,620)},
 "a12":{1:(204,248),2:(305,234),3:(540,243),7:(984,108)},
 "a13":{0:(879,87),1:(984,87),3:(1050,87),7:(1112,67)},
 "a14":{0:(1296,77),3:(1496,78),4:(1282,60)},
 "a15":{0:(1786,70),1:(1865,68),2:(1894,70),3:(2031,71),4:(1602,54)},
 "w12":{0:(1505,48),3:(1455,44),4:(1311,125),5:(1267,117),7:(1229,111)},
 "w13":{0:(1234,155),3:(1185,149),4:(951,272),5:(917,277),7:(822,253)},
 "w14":{0:(973,117),3:(918,112),4:(657,218),5:(622,222),7:(542,205)},
 "w15":{0:(727,92),3:(686,78),4:(396,174),6:(328,169),7:(283,165)}}
# Keep the first readings above, including the points on the *front*
# plane of the plaques, not the wall turns behind them. Separately
# read just the outer parapet corners from the full-resolution face.
# These second readings are diagnostics and have been seen in context.
PARAPETS={
 12:{0:(1505,48),4:(1311,125),7:(1229,111)},
 13:{0:(1234,155),3:(1116,154),4:(917,277),7:(822,253)},
 14:{0:(973,117),3:(863,116),4:(621,222),7:(542,205)},
 15:{0:(727,92),3:(654,77),4:(396,174),7:(283,165)}}
HOLD={"d13":(6,),"d14":(5,),"d15":(4,),"l12":(2,6),"l13":(2,),"l14":(2,),
      "l15":(0,2),"a12":(2,),"a13":(0,),"a14":(4,),"a15":(1,)}
X0=[(-382.2,-294.56,20.96),(-454.9,-294.63,21.62),
    (-454.38,-255.73,21.76),(-454.15,-217.3,22.04)]
NAMES=station("orchard")+["length","half","return_e","return_w","rotate"]+[
 f"{axis}{i}" for i in range(12,16) for axis in "xyz"]
NAMES+=["east12","west12","east13_15","west13_15"]
SEED=[*atelier.AIR,54.63,7.713,4.191,2.68,.0,*np.ravel(X0),0.,1.,1.,0.]
RANGE=[13,10,9,9,4,4,5,1.51,2.74,2.31,2.82]+[7,8,5]*4+[2.74]*4


def corners(t,i):
    length,half,e,w,az=t[6:11]
    x,y,z=t[11+3*i:14+3*i]
    s,c=np.sin(np.deg2rad(az)),np.cos(np.deg2rad(az))
    result=[]
    for end,offset,step in [(1,e,t[23 if i==0 else 25]),(-1,w,t[24 if i==0 else 26])]:
        for row,edge in [(-1,-1),(-1,0),(1,0),(1,1)]:
            short=row==(-1 if i==3 else 1)
            a=end*(length*.5-offset*short)
            b=edge*half if edge else step*(-1 if i==3 else 1)
            result.append((x+a*c-b*s,y+a*s+b*c,z))
    return np.array(result)


def observations(t):
    o=Observation()
    mats=dict(d=camera_matrix(HILL,"floor",D),l=camera_matrix(HILL,"left",L),
              a=camera_matrix(t[:6],"left",A),w=camera_matrix(WEST,"right",W))
    pts=[corners(t,i) for i in range(4)]
    for key,marks in CORNERS.items():
        f=key[0]
        block=pts[int(key[1:])-12]
        for hold in (False,True):
            k=[j for j in marks if (f=="w" or j in HOLD.get(key,()))==hold]
            if k:
                o.points(("held." if hold else "")+key,mats[f],block[k],
                         [marks[j] for j in k],dict(d=2.3,l=2.9,a=3.2,w=4.)[f],hold)
    o.add("held.arts",afit(t[:6],AIR29),1.,True)
    for i,marks in PARAPETS.items():
        o.points("recheck.r"+str(i),mats["w"],pts[i-12][list(marks)],list(marks.values()),1.,True)
    o.add("nearTilt",t[4:6],.51)
    o.add("prior.parapets",t[13:23:3]-21.69,1.42)
    o.add("prior.return",t[23:],1.314)
    o.add("prior.angle",t[10],.61)
    return o


# 2_l and 2_b from the aerial near the centenary pavilion. Half of
# 4224 faces, relative origins (0,1368) and (1340,1620).
GARDEN=((1056.,-312.,1056.),(-284.,-564.,1056.))
CHECKS={
 "b12":{0:(27,47),1:(34,109),2:(80,114),3:(95,188)},
 "l12":{4:(101,331),5:(204,349),6:(145,389),7:(216,400)},
 "l13":{0:(314,216),1:(404,226),2:(434,208),3:(496,215),4:(655,27),7:(754,40)},
 "l14":{0:(721,256),1:(828,270),2:(846,247),3:(918,255),4:(937,37),7:(1044,56)},
 "l15":{0:(1201,278),1:(1281,286),2:(1280,311),3:(1432,304),4:(1233,64),7:(1359,63)}}


def garden(t):
    def residual(cam):
        o=Observation()
        for k,m in CHECKS.items():
            j=k[0]=="b"
            camera=camera_matrix(cam,("left","back")[j],GARDEN[j])
            hold=k in ("l14","l15")
            block=corners(t,int(k[1:])-12)
            o.points(k,camera,block[list(m)],list(m.values()),4.5,hold)
        o.add("tilt",cam[4:],.4)
        return o
    seed=np.array([-325.,224.,60.,-7.,.08,-1.])
    span=np.array([55.,55.,40.,25.,5.,5.])
    cam,details=fit(residual,station("garden"),seed,seed-span,seed+span)
    details["pixel_errors"]={k:a.reshape(-1,2).round(2).tolist()
             for k,(a,w,held) in residual(cam).items.items() if k!="tilt"}
    return cam,details


def solve():
    x,r=np.array(SEED),np.array(RANGE)
    t,res=fit(observations,NAMES,x,x-r,x+r)
    obs=observations(t)
    for f in "dlawr":
        for held,prefix in enumerate(("","recheck." if f=="r" else "held.")):
            sets=[v[0] for key,v in obs.items.items() if key.startswith(prefix+f)
                  and key[len(prefix)+1:].isdigit() and v[2]==bool(held)]
            if not sets:continue
            err=np.concatenate(sets).reshape(-1,2)
            res.setdefault("faces",{})[prefix+f]=dict(
                points=len(err),component_rms_px=float(np.mean(err**2)**.5),
                max_px=float(np.linalg.norm(err,axis=1).max()))
    cam,res["garden"]=garden(t)
    return t,res


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    model,report=solve()
    dump(args.out,report)
    print(report["values"])
    print(report["faces"])
