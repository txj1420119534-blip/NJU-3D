"""Planting pockets along Central Avenue and the strips behind each bay.

The two southern footways and the stair apron stay open. Heights off
the curbs use the same triangulation as the asphalt. The Yuhui pockets
share its slope instead of being stacked on a horizontal terrace.
"""
import numpy as np
import shapely as sh

import avenue_posts as g
from avenue_surface import gradient,outline,lips
from park_turn import world
from ribbons import cover

LIFT=.148
ISLAND=.044


def beds():
    road=outline().buffer(.092,quad_segs=3)
    west=sh.box(-16.824,-379.293,-13.54,-317.207).difference(road)
    west=west.difference(sh.box(-17.,-335.668,-13.,-332.312))
    corner=sh.box(-21.06,-305.177,-12.99,-299.597).difference(road)
    north=sh.box(-12.296,-250.884,-5.454,-203.746).difference(road)
    south,north_lip=lips()
    island=sh.box(100.764,16.17,104.321,31.142).difference(north_lip.buffer(.043))
    # The bent arm stands immediately behind the curved grass line.
    inner=sh.Polygon([(100.507,-12.376),(104.7,-9.788),(115.267,-9.89),
                      (114.851,-11.984),(109.376,-12.363),(106.714,-14.735),
                      (103.447,-15.837),(101.411,-14.954)])
    bow=world(inner.difference(south.buffer(.017))).difference(road).simplify(.004)
    east=sh.box(14.04,-379.46,17.228,-281.356).difference(road)
    east=east.difference(sh.box(13.,-335.317,18.,-330.192)).difference(bow)
    result=dict(west=west,corner=corner,north=north.simplify(.003),
                east=east.simplify(.003),bow=bow,soil=world(island).simplify(.003))
    for k,f in result.items():
        if not f.is_valid or f.area<.1:raise ValueError((k,sh.is_valid_reason(f)))
    return result


def plant_height(site,kind,x,y):
    if kind=="bow":return gradient(x,y)
    if kind=="soil":return gradient(x,y)+ISLAND
    return site.z(x,y)+LIFT


def substrate(c,s):
    key=c.group(g.GREEN,"中央大道 · 道旁树与绿篱","veg",
                "VR 1, 1-04, 1-14",(.67,-303.))
    for kind,shape in beds().items():
        p=c.part(key,kind)
        if kind in ("bow","soil"):
            def upper(xy,z):
                return np.array([plant_height(s,kind,x,y) for x,y in xy])
            cover(s,p,shape,"post_soil" if kind=="soil" else "turf3",.291,adjust=upper)
        else:
            cover(s,p,shape,"turf2",LIFT)
