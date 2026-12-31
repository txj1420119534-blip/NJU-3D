"""Photographic registration of the north returns and roof boxes.

Retain the accepted lower station and campus transformation from seven.
Use the absolute corners of the rims only. Image sizes and crop origins
are native pixels before the stated scale reductions.
"""
from pathlib import Path
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seven as b
from frame import dump
from platform_fit import camera_matrix,project

BAMBOO,EAST,WINTER,UPPER=b.air()
VIEWS={
    15:(BAMBOO,"floor",8704,1551,5957,.74),
    16:(EAST,"left",8448,4096,5120,.86),
    17:(WINTER,"left",8704,2560,5632,.86),
    18:(UPPER,"floor",8704,0,6656,.61),
    19:(UPPER,"floor",8704,202,6656,.89),
    20:(WINTER,"left",8704,3221,6144,1.61),
    22:(BAMBOO,"floor",8704,1073,7203,.53),
    24:(BAMBOO,"floor",8704,2644,7168,.54),
    25:(UPPER,"floor",8704,640,6144,.65),
    27:(WINTER,"left",8704,3584,5228,.63),
    28:(UPPER,"left",8704,2051,6696,.52),
    29:(UPPER,"left",8704,3761,6771,.70)}
CAM={i:camera_matrix(p,face,((n*.5-x)*scale,(n*.5-y)*scale,n*.5*scale))
     for i,(p,face,n,x,y,scale) in VIEWS.items()}

# Each row follows the perimeter in the same order regardless of the
# camera. The last two points at the north-west end jog back into the roof.
OBS={
 "copper":{
    15:[[676,215],[746,185],[767,233],[699,264]],
    16:[[446,124],[455,107],[505,110],[496,126]],
    17:[[448,169],[484,148],[521,151],[487,171]]},
 "metal":{
    15:[[758,429],[831,393],[847,435],[776,473]],
    16:[[639,106],[645,94],[692,96],[684,111]],
    17:[[608,160],[640,144],[675,146],[642,164]]},
 "lean":{
    15:[[382,1277],[457,1280],[449,1334],[380,1327]],
    16:[[1232,341],[1268,324],[1320,338],[1285,356]],
    17:[[759,453],[820,437],[849,454],[785,470]]},
 "north":{
    24:[[199,397],[304,610],[821,370],[754,229],[694,264],[648,184]],
    27:[[329,428],[519,449],[647,296],[541,288],[527,303],[460,298]],
    28:[[249,752],[626,854],[1003,217],[825,185],[792,233],[683,214]]}}
# Held apart during dimension estimation. 3-13 downwards, independent of
# the left face used for the return. This frame is registered less well.
REVIEW={"lean":{18:[[466,736],[390,648],[458,590],[536,676]]}}
# Lower planted terrace. Measurements refer to the parapet, rather than
# the floor of the allotment. The low run around the corner is obscured.
LEDGE=[{24:[556,530],28:[942,713]},
       {24:[694,521],29:[260,748]},
       {24:[889,444],29:[402,427]}]
# Window/door readings facing uphill. The last two are the open leaf of
# the blue door and do not necessarily describe the original wall plane.
OPENINGS={19:[[923,966],[852,894],[826,868],[754,798],[874,687],[609,655],[645,686],[567,514],[661,421]],
          20:[[279,264],[353,239],[375,229],[448,204],[448,335],[564,167],[542,171],[674,172],[675,290]]}
START={"copper":[32.1,24.94,2.84,1.97,13.847],
       "metal":[32.11,33.1,2.95,1.78,15.07],
       "lean":[5.77,55.182,2.69,1.905,14.68],
       "north":[27.55,70.36,28.24,11.91,16.87,3.562,4.35,.814]}


def view(i,points):
    return project(CAM[i],b.transform(b.MODEL,points))


def lift(measurements):
    def errors(q):
        return np.hstack([view(i,[q])[0]-p for i,p in measurements.items()])
    res=least_squares(errors,[13.,49.,12.])
    return [*res.x.round(5),round(float(np.mean(res.fun**2)**.5),4)]


def points(key,q):
    u,v,l,d,z=q[:5]
    if key=="north":
        a,h,t=q[5:]
        pts=[[0,0],[0,d],[l,d],[l,h],[l-a,h],[l-a,0]]
    else:
        pts=[[0,0],[l,0],[l,d],[0,d]]
        t=np.degrees(np.arctan2(68.871-b.SETBACK[2],26.623-b.SETBACK[0])) if key=="lean" else 0.
    a=np.radians(t)
    return np.c_[np.array(pts)@[[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]+[u,v],
                 np.full(len(pts),z)]


def errors(key,pts,reference=OBS):
    return np.vstack([view(i,pts)-px for i,px in reference[key].items()])


def stats(key,pts,reference=OBS):
    d=errors(key,pts,reference)
    return dict(n=len(d),rms_px=round(float(np.mean(d*d)**.5),5),
                max_px=round(float(np.linalg.norm(d,axis=1).max()),4))


def solve():
    result={}
    for key,start in START.items():
        r=least_squares(lambda q:errors(key,points(key,q)).ravel(),start)
        model=points(key,r.x)
        row=dict(params=r.x.round(8).tolist(),fit=stats(key,model))
        if key in REVIEW:row["review"]=stats(key,model,REVIEW)
        if not r.success:raise ValueError(r.message)
        result[key]=row
    result["low_edge"]=[lift(d) for d in LEDGE]
    result["windows"]=[lift(dict(zip(OPENINGS,q))) for q in zip(*OPENINGS.values())]
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    report=solve()
    dump(args.out,report)
    print(report)
