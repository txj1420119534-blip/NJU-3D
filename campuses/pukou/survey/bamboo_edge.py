"""Tie the long verges to observations from both ends of the east road.

Coordinates are the same metres as rear_lane, before d.world().
"""
from math import tau,hypot
from random import Random

import numpy as np
import shapely as sh


BORDERS={
 ("3-10","r"):{
    "lamp":(25,606,.821,248),"treeRight":(702,714,.825),
    "tree2":(532,553,.831),"tree3":(491,518,.793),
    "treeL":(124,539,.838),"elm2":(249,510,.793),"elm3":(299,497,.771),
    "elm4":(322,494,.715),"elm5":(353,486,.698),"elm6":(370,481,.683),
    "scrub":(659,610,.826),"red1":(589,550,.859,509),"red2":(507,532,.842,499),
    "rung1":(27,528,.811),"rung2":(102,518,.826),"rung3":(171,514,.783),
    "rung4":(235,499,.73),"rung5":(299,483,.691),"rung6":(349,474,.639)},
 ("2-11","r"):{**{f"culm{i}":(x,y,.381)for i,(x,y) in enumerate([
          (13,516),(64,507),(109,502),(163,496),(222,483),(246,481),
          (289,479),(326,468),(360,459),(390,456),(431,460)])},
          "scrub":(686,565,.248),"treeW":(807,501,.197),"tree":(549,507,.232)},
 ("2-12","r"):{**{f"culm{i}":(x,y,.297)for i,(x,y) in enumerate([
          (24,496),(67,489),(120,487),(177,488),(209,483),(245,477),(280,470)])},
          "tree":(541,525,.297),"light":(83,573,.305,347),"lamp2":(309,460,.324,427)},
 ("2-12","l"):{**{f"culm{i}":(x,y,.297)for i,(x,y) in enumerate([
          (887,511),(762,488),(718,495),(692,474),(621,477),(583,475),(535,473)])},
          "east1":(722,522,.307),"east2":(615,495,.313),"east3":(565,487,.367),
          "east4":(533,481,.411),"east5":(521,478,.398),"west":(409,484,.33)}}

# Control points along the visible outer edge. Y, X in metres.
# The depth of the belt beyond the first row is conjectural.
EDGES=[
    [(-108.14,80.694),(-94.63,80.814),(-82.01,78.88),(-79.69,79.638),
     (-75.3,79.896),(-71.69,80.454)],
    [(-51.28,77.54),(-46.89,77.712),(-24.66,75.819),(-11.65,75.108),(3.02,74.294),
     (11.83,73.686),(16.72,73.379),(18.79,74.93),(24.25,75.01),(32.41,74.63)],
    [(54.19,76.916),(59.93,77.728),(64.47,77.604),(69.65,76.299),(85.93,75.687),
     (106.84,73.991),(132.41,73.358),(145.63,72.484),(151.96,71.736),(156.039,72.273)]]


# Two small red covers visible from the corner, use the same shape as
# the first cover at house 16. Their contents are unknown.
RED=[(61.49,157.18,.661,.426),(62.63,154.913,.695,1.084)]
TRUNKS=[
    ("winter",61.051,-75.9,12.575,1.844),
    ("scrub",68.819,-69.416,1.339,3.05),
    ("young",69.672,-74.311,3.787,.85),
    ("winter",62.707,162.67,13.411,1.902),
    ("winter",62.612,157.34,12.031,1.023),
    ("winter",62.64,152.34,12.418,2.133),
    ("lean",61.916,160.598,4.207,.225),
    ("young",61.783,157.973,4.133,4.155),
    ("winter",70.59,149.25,11.419,3.42),
    ("winter",69.997,135.28,11.158,1.767),
    ("winter",72.73,63.28,12.857,.413),
    ("lean",71.44,58.481,4.243,2.914),
    ("lean",71.799,73.229,3.876,1.744),
    ("lean",71.927,135.75,3.34,.774),
    ("lean",71.638,142.447,5.795,4.114)]


def limits(existing,roots,reserve):
    """Keep the lawn open and extend only the three measured edges.

    Test all candidate roots against the same fixed path buffers, tree
    bases and fixtures before checking the radii of neighbouring clumps.
    Use a separate stream so the woods further up the hill do not move.
    """
    r=Random(665311)
    edges=[np.asarray(row).T for row in EDGES]
    def keep(kind,x,y,h,a,b):
        if kind in ("gold","hedge"):return True
        if y<-70.08 and x<79.35:return False
        if 27.728<y<37.08 and x<74.25:return False
        if 51.43<y<54.2 and x<76.15:return False
        for curve in edges:
            if curve[0,0]<=y<=curve[0,-1] and x<np.interp(y,*curve):return False
        return True
    result=[q for q in existing if keep(*q)]
    cells={}
    def record(x,y,b):
        cells.setdefault((int(x),int(y)),[]).append((x,y,b))
    for k,x,y,h,a,b in result:record(x,y,b)
    for x,y,b in roots:record(x,y,b+.214)
    import bamboo_lane as ridge
    import dining as d
    lane=sh.LineString([d.local(*p) for p in ridge.PAVED])
    tilt=Random(661911)
    side=sh.LineString([(72.075,-63.155),(77.447,-45.383)])
    for n,(curve,count) in enumerate(zip(edges,(4,4,5))):
        for j in range(count):
            for t in np.arange(curve[0,0]+j%2*.74,curve[0,-1]+.3,1.607):
                y=t+r.uniform(-.28,.311)
                x=np.interp(y,*curve)+.189+1.479*j+r.uniform(-.197,.218)
                pt=sh.Point(x,y)
                radius=.622
                if sh.dwithin(reserve,pt,radius+.344) or sh.dwithin(side,pt,1.166):continue
                if any(hypot(x-u,y-v)<b+radius
                       for ix in range(int(x)-2,int(x)+3)
                       for iy in range(int(y)-2,int(y)+3)
                       for u,v,b in cells.get((ix,iy),())):continue
                detail=not j and (y<-69. or 8.<y<33. or 53.<y<81. or 133.<y)
                mode=r.choice(("old","ash","jade","cold") if detail else ("deep","screen","deep"))
                h=r.uniform(9.51,12.56)+.276*j
                a=r.uniform(0.,tau)
                if detail and tilt.random()<.719:
                    mode="sunlit" if n==0 else "inclined"
                    a=tilt.uniform(2.49,3.95)
                # Near the ridge, where the paving is higher than the
                # roots, use narrower crowns to clear the body envelope.
                if sh.dwithin(lane,pt,4.47) and mode in ("deep","screen"):
                    mode="upright"
                result.append((mode,x,y,h,a,radius))
                record(x,y,radius)
    return result
