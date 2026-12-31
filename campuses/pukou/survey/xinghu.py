"""Xing Lake, in the Jinling Avenue/dining hall coordinate system.

The two OSM outlines describe overlapping parts of one depression. Retain
both as provenance. The model bank below is editable independently of them.
"""
from math import cos,sin,radians,pi
import numpy as np
from shapely.geometry import Polygon, Point
import dining as d

# See xinghu_fit.py for observations, units and joint residuals.
RING=(62.648032,-227.151103,-4.109707,6.371118,4.065511,1.930357)
DISK=(102.291083,-240.518351,-3.30836,5.814655)
CURVE=(74.631082,-211.755029,29.566501)
TOE=((34.508,-201.1567),(46.8806,-202.6504))
SEATS=((10.245,-253.697),(15.9459,-254.5287),(20.7343,-253.3662),
       (25.6963,-252.8004),(30.7316,-253.4376),(34.9991,-255.4758))
WALL=((10.69,-251.639),(13.869,-251.183),(17.465,-250.46),(20.011,-249.708),
      (24.196,-249.061),(27.638,-249.441),(31.564,-249.853),(34.978,-250.866))
# Edges are snapped into smooth courses. South heights use a nominal
# seat height of .455 m. Deck tread depths and the bed level are inferred.
SEAT_Z=-3.7881
BED=-4.956
TREAD=.421
RISER=.158
LOW=-3.23455
HIGH=LOW+3*RISER
FRONT=.787
END=-190.528
MINUS,PLUS=radians(-26.21),radians(27.88)
DECK=TOE[0][0],TOE[1][0],END,LOW,TREAD,RISER,FRONT
MOSAIC=DISK[-1]+.856


def rim(x):
    a,b=TOE
    t=(x-a[0])/(b[0]-a[0])
    return (1-t)*a[1]+t*b[1]-.923*t*(1-t)


def point(t,delta=0.):
    a,b,r=CURVE
    return a+(r+delta)*cos(t),b+(r+delta)*sin(t)


def arc(t0=MINUS,t1=PLUS,delta=0.,n=24):
    return [point(t0+(t1-t0)*j/n,delta) for j in range(n+1)]


def circle(t,r=MOSAIC):
    return DISK[0]+r*cos(t),DISK[1]+r*sin(t)


# Edge controls are ordered clockwise. Keep the water line behind the
# projecting steps and under the rim of the round stone lookout.
BASIN=(
    (-11.6,-195.6),(-8.344,-192.981),(-2.,-192.322),(6.87,-191.537),
    (15.652,-191.247),(25.196,-192.942),(33.205,-193.148),(40.947,-193.554),
    (48.707,-190.265),(59.6,-189.5),(69.4,-185.4),(82.,-187.6),
    (91.4,-190.9),(96.8,-195.4),*arc(PLUS,MINUS,.033,20),
    (102.47,-230.954),(102.451,-233.62),
    *(circle(pi*.5+j*pi/16,MOSAIC-.092) for j in range(17)),
    (107.73,-247.055),(112.423,-245.34),(116.9,-243.2),(117.422,-248.67),
    (114.189,-254.311),(107.41,-256.673),(98.403,-259.512),(92.5,-259.5),
    (80.3,-258.6),(72.,-257.1),(59.9,-258.4),(51.7,-261.9),(43.345,-261.07),
    (40.386,-258.258),(38.672,-255.332),(36.881,-252.568),
    *reversed(WALL),(4.38,-251.718),(-1.5,-248.3),(-6.2,-246.8),
    (-12.1,-241.7),(-14.3,-236.1),(-14.3,-232.5),(-12.6,-228.2),
    (-8.3,-220.),(-8.6,-214.4),(-12.,-210.3),(-12.32,-201.461))
NORTH=[(34.389,-191.001),(47.02,-191.01),(46.953,-184.18),
       (42.218,-182.818),(35.658,-184.248)]
SOUTH=[*WALL,(36.218,-252.451),(36.79,-256.832),(34.967,-257.129),
       (30.829,-254.881),(25.679,-254.138),(20.092,-254.643),
       (15.45,-255.605),(9.176,-255.201),(8.762,-251.563)]
EAST=[*arc(),*arc(PLUS,MINUS,5.092)]
LINK=[(101.122,-224.589),(105.913,-226.981),(105.556,-235.718),
      (100.856,-235.62),(100.44,-232.293)]
RAMP=[(107.216,-204.841),(116.712,-205.78),(116.182,-216.833),(107.492,-216.454)]
ROUNDS=[circle(j*pi/36) for j in range(72)]
# Free movement and scripted shots use these exact plate boundaries. Heights
# here are walking datums. The visible outer kerb, wall and railing are solid.
PLATES=[(NORTH,HIGH),(SOUTH,SEAT_Z),(EAST,DISK[2]),(LINK,DISK[2]),
        (ROUNDS,DISK[2]),(RAMP,DISK[2])]
META=dict(frame=[d.X,d.Y,d.Z,d.ANGLE],ring=RING,disk=DISK,curve=CURVE,
          basin=[d.world(*q) for q in BASIN],plates=PLATES,deck=DECK,toe=TOE,
          seats=SEATS,bed=BED)
POLY=Polygon(BASIN)
TRACK=(-28.541,35.121,-183.212,1.084,-.282)
META["track"]=TRACK
META["slope"]=(-23.41,5.77)
META["crossfall"]=(.025,3.169)


def footpath(u):
    """Ground tie to Jinling Avenue. Grade is an estimate."""
    a,b,y,w,z=TRACK
    t=np.clip((u+20.671)/10.742,0.,1.)
    v=y-4.51*t*t*(3.-2.*t)
    start,stop=META["slope"]
    level=z+(HIGH-z)*np.clip((u-start)/(stop-start),0.,1.)
    return v,level


def crown(u,v):
    """Follow the Jinling grade across the entrance, fade into the curve."""
    mid,z=footpath(u)
    slope,run=META["crossfall"]
    return z+slope*(v-mid)*np.clip(1.-(u-META["slope"][0])/run,0.,1.)


def steps(u,v):
    a,b,last,low,pitch,step,d0=DECK
    h=v-rim(u)
    if a<=u<=b and v<=last and h>=0.:
        return low+step*sum(max(0.,min(1.,.5+(h-d0-i*pitch)/.152)) for i in range(3))
    return None

FLOORS=[(Polygon(q),h) for q,h in PLATES]


def height(x,y):
    u,v=d.local(x,y)
    if TRACK[0]<=u<=TRACK[1]:
        path,_=footpath(u)
        if abs(v-path)<TRACK[3]:return crown(u,v)+d.Z
    z=steps(u,v)
    if z is not None:return z+d.Z
    pt=Point(u,v)
    for area,h in FLOORS:
        if area.covers(pt):return h+d.Z
    return None
