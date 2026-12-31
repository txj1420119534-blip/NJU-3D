"""Compare the campus and lake outlines against fixed Nanjing University views.

Wall feet are back-projected onto nominal heights. These are distances
to a polyline, not a 3-D point accuracy statement. Use --bands for a
second, completely separate check of vegetation cover.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump,shapes
from district import context,LOCAL
from platform_fit import backproject
from sentinel import SERIES,measure
import lanshan
import yun
import yun_edge as e

# These are pixel readings, in the crops defined in yun.OUTER before
# the final integer rounding of crop extents. No image files required.
WALL={
    "yunWest":[(80,321),(206,297),(311,272),(388,258),(479,235),
               (535,223),(689,192),(766,177),(843,160),(921,146)],
    "yunField":[(949,138),(981,145),(1022,162),(1090,199),(1154,231)],
    "yunNorth":[(853,230),(928,231),(1022,236),(1109,238)],
    "yunWinterField":[(758,214),(837,222),(925,239),(1006,259),
                      (1181,298),(1375,342),(1545,385)]}
NORTH=[(813,223),(850,231),(886,244),(944,264),(1028,295),
       (1102,326),(1144,335),(1232,368),(1283,388),(1353,419)]
REFLECTION=[(342,362),(322,436),(435,483),(562,545),(722,469),(733,390)]
WINDOWS={
    "nursery":(-785,-723,228,274),
    "grass":(-715,-672,280,318),
    "wood":(-704,-629,228,275),
    "road":(-780,-639,349,361)}


def read(name,picks,z):
    i,x,y,w,h,s=yun.OUTER[name]
    _,face,side,*_=yun.VIEWS[i]
    camera=yun.corrected(i,yun.stations()[i])
    a=side*.5
    return backproject(camera,face,np.array([a-x,a-y,a])*s,picks,2,z)[:,:2]


def stats(v):
    v=np.array(v,dtype=float)
    if not np.isfinite(v).all():raise ValueError("Non-finite distances")
    return dict(n=len(v),rms_m=round(float(np.mean(v*v)**.5),4),
                median_m=round(float(np.median(v)),4),max_m=round(float(np.max(v)),4))


def compare(name,picks,z,old,new):
    pts=read(name,picks,z)
    initial=sh.distance(old,sh.points(pts))
    d=sh.distance(new,sh.points(pts))
    delta=np.linalg.norm(read(name,picks,z+1.)-pts,axis=1)
    return dict(before=stats(initial),after=stats(d),sensitivity_m_per_m=stats(delta),
                plane_m=z,observations_m=np.round(pts,3).tolist())


def vegetation(folder,retrieve):
    # Sentinel-2, native 10 m pixel centres, same SCL and offsets as
    # survey/sentinel.py. Preserve sparse observations in the output.
    rows=[measure(i,folder,retrieve,WINDOWS) for i in SERIES["items"]]
    summary={}
    for name in WINDOWS:
        valid=[v["windows"][name] for v in rows
               if v["windows"].get(name,{}).get("n",0)>=10]
        a=np.array([v["ndvi"] for v in valid])
        lo,hi=np.array([v["ndvi_shift"] for v in valid]).T
        summary[name]=dict(count=len(a),p10_median_p90=np.round(np.percentile(a,[10,50,90]),3).tolist(),
                           median_shift_span=round(float(np.median(hi-lo)),3))
    return dict(credit=SERIES["credit"],rectangles=WINDOWS,summary=summary,rows=rows)


def check():
    vec=shapes()
    base=lanshan.perimeter(vec[89782182][1])
    after=e.perimeter(base)
    before_lake=vec[89782243][1].intersection(base.buffer(-1.3)).buffer(0)
    lake=e.bank()
    ring=list(after.exterior.coords)
    section=sh.union_all([sh.LineString([a,b]) for a,b in zip(ring,ring[1:])
                          if e.replaced(a,b)])
    gap={str(i):round(g.distance(section)-.5*LOCAL[t["name"]],4)
         for i,t,g in context() if i in (361525066,582799600)}
    if len(gap)!=2 or min(gap.values())<.7:raise ValueError(("Check verge",gap))
    wall={key:compare(key,px,2.8 if key=="yunWest" else 3.,
                      base.boundary,after.boundary) for key,px in WALL.items()}
    if any(wall[k]["after"]["rms_m"]>=wall[k]["before"]["rms_m"] for k in wall):
        raise ValueError("Recheck wall fit")
    bank=compare("yunWest",NORTH,e.WATER,before_lake.boundary,lake.boundary)
    sample=read("yunMirror",REFLECTION,e.WATER)
    # Bright reflections seen in open water. Interior, not shore, points.
    depths=sh.distance(lake.boundary,sh.points(sample))
    depths[~sh.contains_xy(lake,*sample.T)]*=-1
    if min(depths)<0. or bank["after"]["rms_m"]>1.64:
        raise ValueError(("Recheck shoreline",depths,bank["after"]))
    return dict(wall=wall,street_m=gap,visual_delta_m2=round(after.area-base.area,2),
                water_before_m2=round(before_lake.area,3),water_m2=round(lake.area,3),
                to_fence_m=round(lake.distance(after.boundary),4),north_bank=bank,
                reflection_inset_m=np.round(depths,4).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out",type=Path)
    ap.add_argument("--bands",type=Path)
    ap.add_argument("--retrieve",action="store_true")
    opt=ap.parse_args()
    result=check()
    if opt.bands:
        result["vegetation"]=vegetation(opt.bands,opt.retrieve)
        print(result["vegetation"]["summary"])
    for label,r in result["wall"].items():
        print(label,r["before"]["rms_m"],r["after"]["rms_m"])
    print("North bank",result["north_bank"]["before"],result["north_bank"]["after"])
    dump(opt.out,result)
