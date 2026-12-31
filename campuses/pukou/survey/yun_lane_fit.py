"""Compare the curve, low roofs and parking with the four fixed crops."""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump,shapes
from yun_edge_fit import read,stats
import yun as u
import yun_lane as a

CURB=[(32,669),(150,658),(285,625),(574,604),(713,576),(883,557)]
STREET=[(516,419),(564,338),(678,289),(786,244)]
HUT=[(718,283),(838,323),(862,310),(743,272)]
GROUND=[(721,336),(831,376),(858,360)]
BLUE=[(375,300),(556,353),(418,451),(342,421),(398,338)]
WEST=[(70,44),(320,53),(356,78),(260,92),(109,86)]
SHED=[(509,118),(612,119),(622,136),(518,133)]
CARS=[(151,216),(196,182),(244,288),(249,316),(275,370)]
SHUTTLES=[(642,456),(674,475),(710,473),(896,426),(929,440)]


def bounds(b):
    x,y,w,d,*_=b
    return sh.box(x-w/2,y-d/2,x+w/2,y+d/2)


def footprint(name,uv,block,z):
    xy=read(name,uv,z)
    return dict(z=z,points_m=xy.round(3).tolist(),
                to_outline=stats(sh.distance(sh.points(xy),bounds(block).boundary)))


def survey():
    def curb(q,height,pts=CURB,view="yunBlue"):
        data=read(view,pts,height)
        return stats(sh.distance(q.offset_curve(5.5),sh.points(data)))
    old=sh.LineString([(-655,94),(-654,141),(-618,224),(-550,259)])
    route=sh.LineString([(-655.,94.),*a.JINLING])
    original=shapes()[89782168][1]
    edge=.077+a.MARGIN
    group=sh.points(read("yunParking",CARS,a.MARGIN+a.COURT))
    mid=a.court()
    distances=[round(float(m.distance(mid)),3) for m in group]
    canopy=a.BLUE
    g=a.HUT
    corner=u.world(26,u.EAST,u.BACK-.153)
    lower=read("yunBlue",[BLUE[0]],a.MARGIN+a.COURT)[0]
    high=read("yunBlue",[BLUE[0]],canopy[-1])[0]
    compare=[round(float(np.linalg.norm(k-corner)),4) for k in (lower,high)]
    positions=sh.points(read("yunShuttle",[(947,318),(1033,313)],2.77))
    vans=sh.points(read("yunJunction",SHUTTLES,2.74))
    return dict(
        old_curb=curb(old,edge),osm_curb=curb(original,edge),new_curb=curb(route,edge),
        street_check=curb(route,2.79,STREET,"yunShuttle"),
        side_strip_m=sh.distance(vans,route).round(3).tolist(),
        parking_m=distances,
        hut=footprint("yunHut",HUT,g,6.192),hut_foot=footprint("yunHut",GROUND,g,2.862),
        west=footprint("yunParking",WEST,a.STORE,a.STORE[-1]),
        rear=footprint("yunField",SHED,a.REAR,a.REAR[-1]),
        canopy=footprint("yunBlue",BLUE,canopy,canopy[-1]),
        corner_distance_low_high_m=compare,
        vehicle_and_post_m=sh.get_coordinates(positions).round(3).tolist())


if __name__=="__main__":
    parse=argparse.ArgumentParser()
    parse.add_argument("out",type=Path)
    opts=parse.parse_args()
    result=survey()
    dump(opts.out,result)
    print(result)
