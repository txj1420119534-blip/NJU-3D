"""White trunk marks, light head and a temporary car in the university VR."""
import argparse
from math import cos,sin
from pathlib import Path
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project
from yun_edge_fit import read,stats
import yun
import yun_lane
import yun_trees as b


def overlay(view,pts):
    i,x,y,w,h,s=yun.OUTER[view]
    _,face,n,*_=yun.VIEWS[i]
    return project(camera_matrix(yun.corrected(i,yun.stations()[i]),face,
                   np.array([n*.5-x,n*.5-y,n*.5])*s),pts)


def test():
    points=read("yunJunction",b.TRUNKS,2.78)
    offset=sh.distance(b.west(),sh.points(points))
    positions=np.array([b.pose(*o)[:2] for o in b.VALUES])
    extra=[b.pose(*o)[:2] for o in b.INTERPOLATED]
    changed=np.linalg.norm(positions-points,axis=1)
    half=read("yunJunction",b.TRUNKS,3.28)
    paired=read("yunShuttle",b.SECOND,2.8)
    # 3-04 sees a dark row. Test alignment with the inferred
    # tree line, not a unique correspondence to each mark.
    others=sh.distance(sh.points(paired),sh.MultiPoint(np.vstack((positions,extra))))
    lx,ly,az=b.posts()[0]
    reach=b.REACH
    lamps=overlay("yunShuttle",[(lx,ly,2.72),(lx,ly,2.72+b.SHOULDER),
                  (lx+reach*cos(az),ly+reach*sin(az),2.72+b.TOP-.026)])
    lamp_error=lamps-np.array([(1034,316),(1034,178),(1016,158)])
    x,y,angle=yun_lane.side(*b.CAR,2.03)
    car=overlay("yunShuttle",[(x+2.272*sin(angle),y-2.272*cos(angle),2.72+.177)])
    return dict(assumed_z_m=2.78,west_mark_xy_m=points.round(3).tolist(),
                raw_offset_m=stats(offset),inside=int(sum(offset<5.5)),
                adjust_m=stats(changed),half_m_shift=stats(np.linalg.norm(points-half,axis=1)),
                secondary_m=stats(others),lamp_uv=lamps.round(3).tolist(),
                lamp_error_px=lamp_error.round(2).tolist(),
                saloon_uv=car[0].round(2).tolist(),saloon_mark=[599,337])


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=test()
    dump(args.out,data)
    print(data)
