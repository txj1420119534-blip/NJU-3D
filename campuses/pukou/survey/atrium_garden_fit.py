"""Sight lines over the west teaching lawn, looking down and east in 2-07.
The image rays share the roof registration. Include grade and hedge-height
sensitivity because only the top of the planting remains visible at the edge.
"""
from pathlib import Path
import sys
import argparse
import json
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import octagon
import plaza as s
from platform_fit import backproject

DOWN=(-448*.67,576*.67,2112*.67)       # 4224 at (2560,1536), resized to 67%
RIGHT=(1088*.59,-1472*.59,2112*.59)   # 4224 at (1024,3584), resized to 59%
WEST=[(519,737),(515,826),(508,930),(501,1018),
      (504,1061),(522,1086),(553,1102),(578,1112),(668,1123),
      (770,1132),(895,1147),(990,1158),(1083,1169),
      (568,638),(634,634),(733,651),(838,663),(952,675),(1086,694),
      (550,654),(535,687)]
EAST=[(919,257),(969,257),(1077,267),(1185,275),(1241,282),
      (1271,293),(1291,306),(1309,329),(1323,356)]
# Path centre and approximate canopy centres, recorded separately from the fit.
PATH=[(161,394),(284,408),(436,399),(514,530),(488,724),(472,916),
      (568,1143),(708,1167),(937,1175),(1083,1199),(766,596),(960,626)]
CANOPY=[(802,752),(728,791),(705,859),(680,915),(703,989),(757,1047)]


def bank(v):
    return s.GROUND+(s.LANE-s.GROUND)*np.clip((s.RAMP_END-v)/(s.RAMP_END-3.011),0,1)


def locate(points,height=.0,east=False):
    v=np.full(len(points),37.65)
    face,dims=("right",RIGHT) if east else ("floor",DOWN)
    if east:v[:]=5.4
    for _ in range(15):
        q=backproject(octagon.AIR,face,dims,points,2,(s.Z+bank(v)+height)[:,None])
        uv=np.asarray([s.local(x,y) for x,y,_ in q])
        v=uv[:,1]
    return uv


def fit(height):
    a=locate(WEST,height)
    b=locate(EAST,height,True)
    pts=np.vstack((a,b))
    def gap(x):
        lo,hi,left,right,r=x
        delta=abs(pts-[(hi+lo)/2,(right+left)/2])-[(hi-lo)/2-r,(right-left)/2-r]
        return np.linalg.norm(np.maximum(delta,0),axis=1)+np.minimum(delta.max(axis=1),0)-r
    result=least_squares(gap,[40.38,62.54,5.47,39.26,2.63],
                         bounds=([37.,59.,2.,34.,1.1],[44.,66.,9.,44.,5.]))
    if not result.success:raise RuntimeError(result.message)
    offset=gap(result.x)
    def rms(err):return np.sqrt(np.mean(err**2))
    return dict(height_m=height,n=len(pts),bounds_radius=result.x.tolist(),
                rms_m=rms(offset),maximum_m=max(abs(offset)),down_m=rms(offset[:len(a)]),
                right_m=rms(offset[len(a):]),plan=pts.round(6).tolist(),
                errors=offset.tolist())


# Six eaves in 2-07_d, x=1536, y=512 at 4224, reduced to 40%.
HUT=[(326,164),(386,169),(445,244),(438,309),(373,299),(314,225)]
MODEL=[(96.613,77.579),(96.613,74.196),(92.924,70.507),
       (89.243,70.507),(89.243,74.109),(92.713,77.579)]


def top(z):
    from octagon_fit import local,WIDE
    plan=local(octagon.AIR,WIDE,HUT,z)
    error=np.linalg.norm(plan-np.array(MODEL),axis=1)
    return dict(level=z,plan=plan.round(5).tolist(),rms=np.sqrt(np.mean(error**2)),peak=error.max())


def report():
    return dict(points={"down":WEST,"right":EAST,"hut":HUT},
                room=[top(z) for z in (14.65,17.987,19.772,21.233)],
                solutions=[fit(h) for h in (.08,.36,.595,.82)],
                path=locate(PATH).round(5).tolist(),
                canopies={str(h):locate(CANOPY,h).round(5).tolist() for h in (4.,6.,8.)})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    data=report()
    with a.output.open("x") as f:json.dump(data,f,indent=2)
    for q in data["solutions"]:
        print(q["height_m"],np.round(q["bounds_radius"],4),round(q["rms_m"],5))
