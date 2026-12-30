"""West lawn of the dormitory ring. Pixel readings from NJU panoramas.

Keep the higher aerial crops separate from the ground-level imagery.
Tie observations use the upper_fit solution, with no additional camera
adjustment here. Distance signs and thresholds are inferred.
"""
from math import sin,cos,radians
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project,backproject
from backcourt_fit import crop
import gables as g
import upper as u
import lixing as l
from upper_fit import rigs,triangulate,stats

# The six palms are indexed from the small stone in the south-east
# towards the far bend of the lane. The last one is most obvious on
# the 3-13 view, whereas the first two appear in full in 3-06.
FOOT={
    "J":[(219,1048),(277,1001),(363,958),(434,930),(505,904),(571,878)],
    "R":[(441,527),(251,519),(132,501),(91,493),(68,487),(44,482)],
    "T":[(1447,461),(1405,472),(1342,456),None,None,None],
    "B":[(362,506),(400,505),(435,505),(469,504),(507,506),None]}
HEAD={
    "J":[(219,993),(277,945),(363,910),(434,882),(505,850),(571,825)],
    "M":[None,None,None,(824,945),(777,833),(724,730)],
    "T":[(1447,411),(1405,421),(1341,411),None,None,None],
    "B":[(362,468),(400,465),(435,457),(469,449),(507,447),(553,440)]}

# Ground views are weak in the vertical direction. Keep them out of
# the aerial solution of the utility building. 0..3 are SW, SE, NE, NW.
SUBSTATION=[
    ("H",0,(945,89)),("H",1,(1286,210)),
    ("U",1,(559,496)),("U",2,(394,361)),
    ("N",2,(869,539)),("N",3,(565,464))]
# End of wall at grade. Some of the ends are behind foliage.
GROUND=[("I",3,(394,304)),("I",0,(521,326)),
        ("K",3,(680,671)),("K",2,(244,655)),("U",1,(562,577))]
# Grass edge in the bottom of the 3-01 back face, and in 3-13.
EDGE={"B":[(1,687),(229,686),(554,682),(857,673),(921,672)],
      "M":[(932,396),(1010,409),(1206,439),(1281,457)]}
# Field notes for the planting plan. Start with a single estimated
# crown height per cluster, then check against the opposing obliques.
BEDS={
    "small_n":("M",2.82,[(957,652),(994,618),(1019,585),(1023,534)]),
    "small_s":("M",2.82,[(898,812),(903,851),(894,892),(858,951)]),
    "center":("M",2.58,[(1117,560),(1104,589),(1074,632),(1026,687),(1013,761),
                        (993,804),(982,859),(998,959),(1009,970),(1066,876),
                        (1094,830),(1115,784),(1139,691)]),
    "purple":("M",2.81,[(1030,722),(1099,743)]),
    "east":("T",2.705,[(1258,268),(1272,296),(1295,309),(1335,341),(1393,390),
                       (1331,365),(1372,406),(1238,273),(1249,285),(1281,294)]),
    "west":("M",3.777,[(931,471),(896,554),(861,593),(818,708),(932,705)]),
    "bump":("M",3.98,[(615,625),(692,644),(721,623)])}


def photos():
    views=rigs(u.AIR,u.WEST)
    views.update(R=crop(u.DRIVE,"right",2688,0,512,.62),
                 E=crop(l.EYE,"right",2560,0,0,.38),
                 V=crop(l.EYE,"left",2560,0,0,.38),
                 N=crop(u.AIR,"front",8704,5120,7168,.66),
                 H=crop(u.AIR,"floor",8704,4608,0,.68),
                 U=crop(g.BAMBOO,"back",8704,4608,6144,.79),
                 I=crop(u.DRIVE,"right",2688,1024,1024,1.),
                 K=crop(l.EYE,"right",5120,4096,2048,.92))
    return views


def grove(cameras):
    palms=[]
    fit=[]
    check=[]
    for j in range(6):
        def rays(d):return {k:v[j] for k,v in d.items() if v[j]}
        trunks=rays(FOOT)
        heads=rays(HEAD)
        a=triangulate(cameras,{k:v for k,v in trunks.items() if k!="B"})
        b=triangulate(cameras,heads)
        # A vertical trunk and seasonal movement of the crown.
        def err(t):
            return np.array([project(cameras[k],t[[0,1,i+2]])-uv
                             for i,s in enumerate((trunks,heads))
                             for k,uv in s.items() if not (k=="B" and i==0)])
        t=least_squares(lambda v:err(v).ravel(),[*a,b[2]],loss="soft_l1",f_scale=3.).x
        fit.extend(err(t))
        if "B" in trunks:check.append(project(cameras["B"],t[:3])-trunks["B"])
        palms.append(dict(trunk=t.tolist(),inclined=np.linalg.norm(b[:2]-a[:2]),
                          height=float(t[3]-t[2])))
    return dict(palms=palms,fit=stats(fit),held=stats(check),deltas=np.array(check).tolist())


def station(p):
    x,y,w,d,z,a=p
    c,s=cos(radians(a)),sin(radians(a))
    return np.array([(x+c*m-s*n,y+s*m+c*n,z)
                     for m,n in ((0,0),(w,0),(w,d),(0,d))])


def substation(cameras):
    def error(x,readings=SUBSTATION):
        xyz=station(x)
        return np.array([project(cameras[k],xyz[j])-uv for k,j,uv in readings])
    q=least_squares(lambda t:error(t).ravel(),[-381.,9.,8.,19.,7.7,-2.8],
                    loss="soft_l1",f_scale=4.).x
    base=q.copy()
    base[4]=2.42
    d=error(base,GROUND)
    return dict(size=q.tolist(),corners=station(q).tolist(),fit=stats(error(q)),ground=stats(d),
                grade=base[4],errors=error(q).tolist(),foot=d.tolist())


def edge(views):
    data={}
    for k,points in EDGE.items():
        xyz=backproject(*views[k],points,2,l.LOWER)
        pts=np.column_stack(l.local(xyz[:,0],xyz[:,1]))
        data[k]=dict(points=pts.tolist(),median=float(np.median(pts[:,1])))
    return data


def run():
    views=photos()
    cameras={k:camera_matrix(*r) for k,r in views.items()}
    beds={name:backproject(*views[k],pts,2,z).tolist() for name,(k,z,pts) in BEDS.items()}
    return dict(palms=grove(cameras),station=substation(cameras),edge=edge(views),beds=beds)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    res=run()
    dump(parser.parse_args().output,res)
    print("Palm bases and heads",res["palms"]["fit"],res["palms"]["held"])
    print("Roof",res["station"]["fit"],"base",res["station"]["ground"])
    print("Terrace",[(k,v["median"]) for k,v in res["edge"].items()])
