"""Fan-shaped checked paving, planted path, grit and trees at the west entrance."""
from math import atan,cos,sin,pi,hypot
from random import Random
import numpy as np
import shapely as sh
from geometry import rect,rotate,AXIS,wing,ccw
from terrain import chaikin,polygons
from road_frame import line,HALF,T
from plants import bulb
from roadside import support

C,D=(-72.16,-102.124),(-71.99,-106.199)
EDGE=HALF+.127
MOUTH=(105.105,115.483)


def garden():
    a,b=[line(d,EDGE) for d in MOUTH]
    north=chaikin([a,(-79.881,-105.251),(-78.339,-105.391),(-78.12,-104.34),
                   (-77.37,-103.03),(-74.684,-101.97),C],3)
    south=chaikin([b,(-81.444,-115.37),(-80.037,-113.813),(-78.145,-112.367),
                   (-76.873,-110.133),(-77.437,-108.524),(-77.958,-107.63),
                   (-77.483,-106.642),(-75.492,-106.361),D],3)
    return sh.Polygon([*north,*south[::-1]])


def slope(x,y):
    s=(x-line(-y,EDGE)[0])/hypot(1.,T)
    return -.03+.052*min(1.,s/9.43)


def entrance(s):
    floor=garden()
    assert floor.is_valid
    p=s.part('09_roads','mountain_apron','南雍楼 | 西入口扇形铺装',theta=AXIS,tags=(8,))
    def patch(geom,mat,offset):
        for part in polygons(geom):
            for tri in sh.constrained_delaunay_triangles(part).geoms:
                if tri.area<.000001:continue
                pts=ccw(list(tri.exterior.coords)[:-1])
                p.poly(mat,[(x,y,slope(x,y)+offset) for x,y in pts])
    # The continuous support closes every joint. Actual granite squares
    # follow one rotated grid all the way to the curving planting pits.
    patch(floor,'joint',-.005)
    sh.prepare(floor)
    angle=pi/4-atan(T)
    count=0
    L=.391
    for j in range(-24,25):
        for i in range(-24,25):
            u,v=rotate(j*L,i*L,angle)
            x,y=u-77.97,v-108.683
            tile=rect(x,y,L-.009,L-.009,angle)
            face=sh.Polygon(tile)
            if not floor.intersects(face):continue
            mat=('step' if (i-3*j)%8 else 'ivory') if (i-j)%2==0 else ('stone' if (j+2*i)%3 else 'base')
            if floor.contains(face):
                p.poly(mat,[(a,b,slope(a,b)) for a,b in tile])
            else:patch(face.intersection(floor),mat,0.)
            count+=1
    s.meta['pocket']=dict(area=floor.area,tiles=count)


def flax(m,c):
    """Small clumps of upright sword leaves beside the paving."""
    rng=Random(242098+c)
    for j in range(53):
        a=j*2.399+rng.uniform(-.432,.385)
        h=rng.uniform(.534,1.23)
        r=.817-.42*h+rng.uniform(-.087,.16)
        x,y=rotate(r,0,a)
        u,v=rotate(0,rng.uniform(.033,.077),a)
        mat=rng.choice(('winery','joint','redwood','maple') if c else ('gan','box','green'))
        b=(u-.05*x,v-.05*y,-.091)
        d=(-u-.05*x,-v-.05*y,-.091)
        p=(x*.536+u*.788,y*.536+v*.788,h*.69)
        q=(x*.536-u*.788,y*.536-v*.788,h*.69)
        m.poly(mat,[b,d,q,p])
        m.poly(mat,[p,q,(x,y,h)])


def stone_band(m,rng,line,width=.39):
    path=sh.LineString(chaikin(line,3))
    for i in np.arange(.073,path.length-.085,.172):
        x,y=path.interpolate(i).coords[0]
        X,Y=path.interpolate(i+.08).coords[0]
        u,v=(X-x)/.08,(Y-y)/.08
        r=width*(.836+.349*sin(i*2.36))
        for offset in np.arange(-r+.04,r,.148):
            k=offset+rng.uniform(-.028,.029)
            a=x-v*k
            b=y+u*k
            w=rng.uniform(.094,.153)
            bulb(m,rng.choice(('stone','ivory','limestone','sand','stone')),
                 a,b,-.091,w,w*.811,w*.867,6,3,rng,.246)


def plant(s,park):
    p=s.part('08_land','mountain_beds','南雍楼 | 临路花境与排水',theta=AXIS,tags=(8,))
    rng=Random(90166)
    from woodland import tuft
    plants=[park.proto('shrub_sedge_'+str(c),'林下 | 草丛',1,tuft,c) for c in (0,1,2)]
    sword=[park.proto('shrub_sword_'+str(c),'西入口 | 剑叶',1,flax,c) for c in (0,1)]
    # Original road and garden samples remain unchanged.
    ties=park.proto('mountain_ties','沿山路 | 树木三角支撑',1,support)
    for j,(x,d,q) in enumerate([(-77.316,114.966,.923),(-78.506,128.362,1.126),
                              (-70.268,130.447,.977),(-78.651,101.802,.848)]):
        u,v=wing(x,-d)
        park.put('tree',u,v,-.121,AXIS+j*1.472,k=q,conf=(2,1,4,1)[j],mode='sapling')
        ties.add(u,v,-.093,AXIS+j*1.472,.991)
        p.prism('earth',[(x+.573*cos(i*pi/9),-d+.576*sin(i*pi/9)) for i in range(18)],-.176,-.079)
    # The narrow white strip loops around a small island, then follows
    # the sloping window. The stone sizes and outfall are provisional.
    stone_band(p,rng,[(-73.756,-114.753),(-73.787,-112.293),(-72.11,-111.284),
               (-71.386,-112.741),(-71.931,-114.369),(-73.923,-114.652),
               (-74.884,-116.94),(-74.03,-119.267),(-73.473,-121.922),
               (-75.93,-123.1),(-75.337,-125.637)],.467)
    stone_band(p,rng,[(-81.27,-115.837),(-79.889,-115.362),(-79.03,-113.67),
                       (-77.471,-112.556),(-76.374,-110.06)],.266)
    for j in range(23):
        d=117.36+j*.515
        park.local(p,'shrub',-67.96+.155*sin(j*.46),-d,-.023,j*.56,k=.713,
                   conf=3,mode='spec' if j%3==0 else 1)
    for (X,Y,w,h,count) in [
        (-73.12,-113.191,.477,.586,6),(-76.304,-111.144,.499,1.11,8),
        (-75.974,-116.943,.391,2.034,9),(-77.56,-122.224,.74,1.71,11),
        (-73.132,-125.087,1.66,2.46,24),(-75.107,-129.124,2.123,1.543,17),
        (-78.428,-103.531,.642,.71,6),(-74.69,-107.616,1.687,.52,10),
        (-73.057,-109.799,1.744,1.31,11),(-69.348,-98.821,1.892,.947,14),
        (-72.474,-96.88,2.171,.761,10)]:
        for j in range(count):
            x=X+w*rng.uniform(-1.,1.)
            y=Y+h*rng.uniform(-1.,1.)
            if j%4:
                q=rng.choice((0,0,1,1,2,3,4))
                park.local(p,'shrub',x,y,-.083,rng.random()*pi,k=rng.uniform(.416,.771),
                           conf=q,mode='spec' if j%3 else 1)
            else:
                sword[int(j%12==0)].add(*wing(x,y),-.094,j*1.236,rng.uniform(.56,1.091))
    for j in range(246):
        d=rng.uniform(106.,131.8)
        r=rng.random()
        x=(-75.66+1.168*sin(d*.671) if r<.5 else -70.951+.852*sin(d*.285))
        x+=rng.uniform(-1.23,1.42)
        if 109.3<d<111.45 and -72.4<x<-69.8:continue
        if d<108.12:continue
        plants[j%3].add(*wing(x,-d),-.118,j*2.418,rng.uniform(.368,.982))
    for j in range(12):
        d=rng.uniform(120.,128.)
        x=-74.29+rng.uniform(-1.742,2.491)
        bulb(p,rng.choice(('stone','limestone','base')),x,-d,-.058,
             rng.uniform(.223,.429),rng.uniform(.187,.377),rng.uniform(.183,.358),7,4,rng,.212)
    p.box('base',-79.725,-121.109,-.079,.914,.942,.091,-.129)
    p.box('hill',-79.725,-121.109,-.028,.813,.846,.037,-.129)
