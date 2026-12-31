"""Triangulate four approximate tree axes and summarise seasonal vegetation."""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project
import yun
import hillwood as a
import ridge_steps
import ridge_map
import sentinel


def camera(key):
    i,side,x,y,w,h,s=a.SHOTS[key]
    f=yun.VIEWS[i][2]/2
    return camera_matrix(yun.corrected(i,yun.stations()[i]),side,np.array([f-x,f-y,f])*s)


def points():
    b,f=camera("woodForks"),camera("woodStems")
    new=sh.LineString([*ridge_steps.TRAIL,ridge_steps.start()])
    row=sh.LineString(ridge_map.convert(ridge_map.ROAD))

    def locate(x,y,u):
        # Two intersecting projection planes locate a ray. Use a
        # third, nearly vertical plane through the second stem.
        A=np.array([b[0]-x*b[2],b[1]-y*b[2],f[0]-u*f[2]])
        return np.linalg.solve(A[:,:3],-A[:,3])

    out=[]
    for (x,y,u,h),xy in zip(a.PAIRS,a.TREES):
        q=locate(x,y,u)
        if np.linalg.norm(q[:2]-xy)>.011:raise ValueError(q)
        band=[locate(x+i,y,u+j) for i in (-5.,5.) for j in (-5.,5.)]
        pt=sh.Point(xy)
        out.append(dict(xyz_m=q.round(3).tolist(),range_5px_m=np.ptp(band,axis=0).round(3).tolist(),
                        other_y=round(float(project(f,q)[1]),1),
                        map_gap_m=round(float(pt.distance(row)),3),
                        path_gap_m=round(float(pt.distance(new)),3),tree_height_m=h))
    return out


def seasons(source):
    rows=[sentinel.measure(k,source,False,a.PATCHES) for k in sentinel.SERIES["items"]]
    def values(name,start):
        d=[q["windows"][name] for q in rows if int(q["utc"][5:7]) in start and name in q["windows"]]
        if not d:raise ValueError((name,start))
        return dict(dates=len(d),pixels=[min(v["n"] for v in d),max(v["n"] for v in d)],
                    median_ndvi=round(float(np.median([v["ndvi"] for v in d])),3),
                    shifted_5m=np.median([v["ndvi_shift"] for v in d],axis=0).round(3).tolist())
    return {name:dict(winter=values(name,{12,1,2}),summer=values(name,{6,7,8,9}))
            for name in a.PATCHES}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--sentinel",type=Path,help="Local P20/P28 source directory")
    args=parser.parse_args()
    data=dict(stems=points())
    if args.sentinel:data["seasons"]=seasons(args.sentinel)
    dump(args.output,data)
    print(data)
