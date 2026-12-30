"""The tree well behind the stairs. Fit a common centre on the landing plane.

2-08_d 8448 px, cut at 2048,5120 and resized to 95%, then (357,476).
2-02_f 5184 px, cut at 1536,2048 and resized to 88%, then (477,64).
The radial readings are in ground metres. Two thin trunk lines have
uncertain depth. The projected canopies are only broad position priors.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from yuhui_fit import Observation,fit
from platform_fit import camera_matrix,project,backproject
from backcourt_fit import crop
import century as c
import twin as t
from frame import dump

D=crop(c.COMMERCIAL,"floor",8448,2048,5120,.95)
F=crop(t.EYE,"front",5184,1536,2048,.88)
OD=np.array([357.,476.])
OF=np.array([477.,64.])
OUTER=np.array([(766,357),(805,358),(882,381),(929,413),(972,467),(1001,523),
                (1022,585),(1027,636),(1025,685),(1010,744),(976,806),(930,859),
                (862,897),(796,930),(760,939)])
INNER=np.array([(760,425),(824,440),(883,473),(926,526),(951,608),(952,684),(925,754),
                (876,816),(819,853)])
BOLES=np.array([[(99,249),(112,205),(110,156),(101,91)],
                [(705,259),(704,211),(704,149),(709,81)]])
AIR=np.array([[1001,1107],[622,450]])


def circle(v,z):
    x,y,outer,inner=v
    obs=Observation()
    for key,px,r in [("outer",OUTER,outer),("inner",INNER,inner)]:
        q=backproject(*D,px+OD,2,z)
        a,b=t.local(q[:,0],q[:,1])
        e=np.hypot(a-x,b-y)-r
        held=np.arange(len(e))%4==2
        obs.add(key+"_m",e[~held],.042)
        obs.add(key+"_held_m",e[held],.042,True)
    return obs


def trees(v,height):
    xyz=np.array(v).reshape(2,2)
    obs=Observation()
    # At two heights on each stem, intersect its projected centreline
    # with the rows of the four trunk readings.
    for i,(x,y) in enumerate(xyz):
        a,b=project(camera_matrix(*F),[t.station(x,y,z) for z in (7.32,10.92)])-OF
        px=BOLES[i]
        e=a[0]+(b[0]-a[0])*(px[:,1]-a[1])/(b[1]-a[1])-px[:,0]
        obs.add("tree_"+str(i)+"_px",e[:3],6.34)
        obs.add("fork_"+str(i)+"_px",e[3:],6.34,True)
    obs.points("approx_crowns_px",camera_matrix(*D),[t.station(x,y,height) for x,y in xyz],
               AIR+OD,61.)
    # The uncertain soil position can move in the passage behind the
    # two return flights. Do not force the depths to match each other.
    obs.add("front_depth_m",xyz[:,1]-23.88,1.783)
    return obs


def solve():
    results=dict(ring=[],stems=[])
    for z in (t.DECK+.014,t.DECK+.378,t.MID,t.UPPER):
        v,item=fit(lambda u:circle(u,z),["x","y","outer","inner"],
                   [0.,26.,3.,2.5],[-3,20,1.7,1.1],[4,31,4.5,4])
        results["ring"].append(dict(level_m=round(z,5),**item))
    for z in (11.17,12.13,13.07):
        v,item=fit(lambda u:trees(u,z),["left_x","left_y","right_x","right_y"],
                   [-3.6,23.,3.5,23.],[-5,20.4,2,20.4],[-2,29.,5,29.])
        results["stems"].append(dict(crown_height_m=z,**item))
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    out=solve()
    dump(args.out,out)
    for group in out.values():
        for row in group:print(row["cost"],row["values"])
