"""Winding footway and landings on the west bank (M1, M2, G07)."""
from itertools import pairwise
from math import degrees,pi
import shapely as sh
from dining_frame import BASE,T,ENTRY,WEST,CROSS,bezier,shell
from terrain import fill

# Control line of the row of trees. Two breaks clear the entrance and
# leave the approach from the pavilion free of trunks.
SHORE=(bezier((115.893,126.423),(117.213,136.),(114.228,153.923),(111.326,163.858),16)+
       bezier((111.326,163.858),(107.84,176.506),(103.131,187.532),(100.115,194.29),21)+
       [(100.115,194.29)])
TO_WATER=[(118.871,116.947),(116.74,122.638),(113.144,126.11),(110.71,134.381),
          (109.219,144.531),(107.1,154.829),(105.733,CROSS),
          (101.22,178.799),(98.937,188.021),(94.949,195.884),(90.74,198.134)]


def build(s,park):
    p=s.site('10_places','canteen_19_garden','十九食堂 · 湖滨慢道',*BASE,deg=degrees(T))
    forecourt=sh.Polygon([(62.314,127.662),(93.817,127.662),(108.115,126.419)]+
                         SHORE+[(95.41,201.303),(86.111,204.913),(71.316,199.448),
                                (63.11,194.752)])
    drives=[sh.LineString(points).buffer(width,quad_segs=7) for points,width in [
            ([(ENTRY,117.017),(ENTRY,129.44)],3.171),
            ([(61.659,WEST),(70.,WEST)],3.681),
            ([(61.55,187.613),(62.344,193.131),(69.011,198.12),
              (82.516,202.94),(92.576,203.217)],2.91),
            ([(118.812,116.937),(116.741,123.719),(111.284,129.218),
              (101.83,129.794)],3.142)]]
    outer=sh.union_all([forecourt,*drives]).buffer(1.212).buffer(-1.212)
    apron=outer.difference(sh.Polygon(shell(.048)))
    fill(p,'walk',apron,.045)
    for r in sh.get_parts(apron):
        s.avoid(p,list(r.exterior.coords)[:-1])
        for a,b in pairwise(r.exterior.coords):
            if sh.Point(a).distance(sh.Point(b))>.026:
                p.wall('step',a,b,-.173,.045,.165)
    # Continuous darker joints alongside the window and the outer kerb.
    for a in (sh.Polygon(shell()).buffer(2.149),outer.buffer(-.82),outer.buffer(-.547)):
        fill(p,'stone',a.boundary.buffer(.072).intersection(apron),.047)
    for j in range(29):
        y=126.317+j*2.711
        cut=sh.box(61.425,y,116.351,y+.027).intersection(apron)
        fill(p,'stone',cut,.046)
    fill(p,'alabaster',sh.LineString(TO_WATER).buffer(.103).intersection(apron),.047)
    for j in range(6):
        p.box('alabaster',ENTRY-2.473+j*.99,117.085,.044,.341,5.126,.006)
    # West facade: planted pockets stop short of the side door.
    for i,(a,b) in enumerate([(132.122,148.719),(157.341,185.579)]):
        bed=sh.LineString([(64.918,a),(64.918,b)]).buffer(.794)
        p.prism('stone',list(bed.exterior.coords)[:-1],.041,.418)
        fill(p,'green',bed.buffer(-.147),.421)
        for j in range(i*8+12):
            park.local(p,'shrub',64.918,a+1.403*j,.409,i+j,k=.852,conf=(i+j)%3,mode='spec')
    shore=sh.LineString(SHORE)
    for j,d in enumerate((5.3,12.011,19.62,26.991,32.827,43.235,50.577,58.691,65.372)):
        x,y=shore.interpolate(d).coords[0]
        park.local(p,'tree',x+.636,y,-.022,1.227*j,k=1.117+.037*(j%4),conf=j%3,mode='sapling')
        if j not in (3,4,8):
            park.local(p,'light',x-.687,y+.363,.045,.21,k=.745)
    for j,(x,y,a) in enumerate([(100.753,177.633,.942),(108.843,154.766,-1.473),
          (90.624,128.932,.673),(93.775,197.262,1.623),(110.617,141.653,-1.594),
          (104.079,163.625,pi),(104.913,163.641,pi+.3)]):
        park.local(p,'human',x,y,.045,a,k=.96+j*.019,conf=j%6)
    s.meta['refectory']['walk_size']=round(apron.area,3)
