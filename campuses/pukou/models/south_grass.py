"""Open lawn under VR 1-05. Keep a gap in front of the cycle line."""
from math import cos,sin,tau
from random import Random

import shapely as sh
from shapely.affinity import rotate

from arbor import canopy,spray
from star_green import leafy,ball
from ribbons import cover
import yu_lawn as t


def sapling(p,rng):
    for j in range(3):
        x,y=.159*cos(2.094*j),.159*sin(2.094*j)
        p.tube((.032*x,.023*y,-.165),(x,y,.789),.023,"bark",5,end=.012)
        for i in range(17):
            a=i*2.399+j
            h=.296+i*.026
            limb=x+.157*cos(a),y+.157*sin(a),h+.24
            p.tube((x*h/.789,y*h/.789,h),limb,.008,"bark",4,end=.004)
            for k in range(8):
                b=a+2.4*k
                start=limb[0]+.083*cos(b),limb[1]+.083*sin(b),limb[2]-.144+.037*k
                spray(p,rng,start,b,rng.randrange(4),2,.159)


def plant(c,key,s):
    inst={}
    rng=Random(76233)
    for x,y,h,name in (*[p[3:] for p in t.TOPS],*t.EDGES):
        if not h:continue
        if name not in inst:
            p=c.part(key,name,1)
            if name=="ball":
                ball(p,rng,0)
                p.vertices=[(u*.724,v*.724,w) for u,v,w in p.vertices]
            elif name=="twig":sapling(p,rng)
            elif name=="round":canopy(p,rng,0)
            elif name=="plane":leafy(p,rng,1)
            elif name=="lime":canopy(p,rng,2)
            elif name=="plume":
                leafy(p,rng,0)
                # Dense low evergreen with the lower foliage near the grass.
                p.vertices=[(u*1.09,v*1.09,w*.587) for u,v,w in p.vertices]
            else:raise ValueError(name)
            inst[name]=p,max(v[2] for v in p.vertices)
        p,size=inst[name]
        z=s.z(x,y)
        a=rng.random()*tau
        c.instance(p,x,y,z,a,h/size)
        radius={"plume":.367*h,"ball":.47*h,"twig":.172}.get(name,.207*h/10.)
        c.obstacle(key,x,y,2*radius,2*radius,z-.151,h+.151,a)


def mow(c,key,s):
    # Mowing patterns change. Two interrupted runs are visible in the
    # open sector. Short variations keep the stripes from looking paved.
    p=c.part(key,"sward",1)
    rng=Random(76103)
    outline=sh.Polygon([(33.82,-352.1),(32.94,-335.66),(37.64,-329.25),
                         (40.29,-323.33),(47.72,-320.83),(52.19,-323.57),
                         (63.7,-322.64),(72.1,-325.11),(76.4,-325.38),
                         (80.21,-330.63),(74.97,-340.61),(79.77,-344.02),
                         (72.04,-350.32),(60.01,-348.76),(54.27,-345.34),
                         (43.7,-347.59),(38.04,-352.65)])
    outline=outline.buffer(2.,quad_segs=4).buffer(-1.84,quad_segs=4)
    for side in (-1,1):
        # Work on parallel, separated lanes. Clip each pass to the
        # same DTM grid as the asphalt and the four inset covers.
        lanes={m:[] for m in ("turf3","turf_dust","turf_ash")}
        for i in range(91):
            x=29.41+.283*i
            y=-354.02+.397*i
            width=rng.uniform(.083,.179)
            if side<0:
                start,end=-346.+rng.uniform(-1.7,1.7),-323.+rng.uniform(-3.7,3.8)
                line=sh.LineString([(x,start),(x+.022,-333.),(x-.082,end)])
                line=rotate(line,-5.8,origin=(45.,-338.))
            else:
                start,end=49.52+rng.uniform(-1.23,1.78),78.84+rng.uniform(-1.,1.)
                line=sh.LineString([(start,y),(59.21,y-.044),(end,y+.156)])
                line=rotate(line,-3.1,origin=(53.,-340.))
            stripe=outline.intersection(line.buffer(width*.5,cap_style="flat"))
            if not stripe.is_empty:
                lanes[rng.choice(("turf3","turf3","turf_dust","turf_ash"))].append(stripe)
        for mat,geoms in lanes.items():
            if geoms:cover(s,p,sh.union_all(geoms),mat,.009 if side>0 else .005,False)


def access(c,key,s):
    p=c.part(key,"plates",1)
    for _,_,_,x,y,h,name in t.TOPS:
        if h:continue
        if name=="square":
            outer=sh.box(x-.411,y-.411,x+.411,y+.411)
            inner=sh.box(x-.312,y-.312,x+.312,y+.312)
            core=sh.Point(x,y).buffer(.211,quad_segs=5)
        else:
            outer=sh.Point(x,y).buffer(.541,quad_segs=7)
            inner=outer.buffer(-.09)
            core=inner.buffer(-.083)
        cover(s,p,outer,"seam",.038)
        cover(s,p,inner,"iron",.051,False)
        cover(s,p,core,"rail",.057,False)
        for j in (-1,0,1):
            y0=y+j*.091
            cover(s,p,sh.box(x-.138,y0-.011,x+.138,y0+.011),"iron",.062,False)


def build(c,s):
    key=c.group(t.KEY,"玉辉楼 · 南草坪","veg","NJU VR 1-05 d / f / l",(62.4,-343.))
    plant(c,key,s)
    mow(c,key,s)
    access(c,key,s)
