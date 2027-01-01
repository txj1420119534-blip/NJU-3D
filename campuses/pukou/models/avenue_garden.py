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


def planting(c,s):
    from math import atan2,pi
    from random import Random
    from arbor import topiary
    from avenue_plants import broadleaf,roadside
    from star_green import block
    key=g.GREEN
    rng=Random(76228)
    kit={}
    pads=beds()

    def use(label,make,*params):
        if label not in kit:
            p=c.part(key,label,1)
            make(p,*params)
            kit[label]=p
        return kit[label]

    def position(zone,x,y):
        if not pads[zone].covers(sh.Point(x,y)):
            raise ValueError(("Outside planting strip",zone,x,y))
        return plant_height(s,zone,x,y)

    def clipped(p,seed,palette):
        block(p,seed,palette)
        # The block is planted along local X. Clip the tips more
        # closely on the roadway side than at the ends.
        p.vertices=[(u*.958,v*.738,w*1.211) for u,v,w in p.vertices]

    def tree(p,variant):
        broadleaf(p,76172+variant,(1,0,2,0,1)[variant],variant==4)
        if variant==1:
            # One low limb over the pavement was below headroom after
            # scaling. Raise its fork, keeping the whitewash and tip heights.
            def lift(z):
                return z+max(0.,min(.941,(z-1.08)*.844,(9.87-z)*.157))
            p.vertices=[(x,y,lift(z)) for x,y,z in p.vertices]

    # The bare winter crowns in 1-14 r help locate the inner rank.
    # Green forms use the denser view from above in 1 b.
    for zone,stems in (("corner",g.CORNER),("west",g.SOUTH_W),
                       ("east",g.SOUTH_E),("north",g.UPPER_W),
                       ("soil",g.UPPER_E),("bow",g.BOW)):
        for j,(x,y,height) in enumerate(stems):
            if zone=="soil" or zone=="corner" and j==1:
                q=use("fork"+str(j%2),roadside,j%2)
            else:
                n=(j+len(zone))%5
                if zone=="corner":n=4
                q=use("crown"+str(n),tree,n)
            factor=height/max(a[2] for a in q.vertices)
            z=position(zone,x,y)
            c.instance(q,x,y,z,rng.random()*2*pi,factor)
            w=max(.363,.555*factor)
            c.obstacle(key,x,y,w,w,z-.123,3.421)
    for i,(zone,points) in enumerate(g.HEDGES):
        line=sh.LineString(points)
        n=int(np.ceil(line.length/.807))
        for j in range(n):
            t=(j+.5)*line.length/n
            loc=line.interpolate(t)
            x,y=loc.x,loc.y
            before,after=(line.interpolate(t+d) for d in (-.205,.205))
            angle=atan2(after.y-before.y,after.x-before.x)
            z=position(zone,x,y)
            variant=(j+2*i)%4
            q=use("hedge"+str(variant),clipped,51175+variant,(1,2,1,0)[variant])
            c.instance(q,x,y,z,angle+(j%2)*pi,rng.uniform(.977,1.044))
        for first,last in zip(points,points[1:]):
            angle=atan2(last[1]-first[1],last[0]-first[0])
            # Split the collider to follow the slope over longer runs.
            a=sh.LineString((first,last))
            n=int(np.ceil(a.length/3.842))
            for j in range(n):
                p=a.interpolate((j+.5)/n,normalized=True)
                z=position(zone,p.x,p.y)
                c.obstacle(key,p.x,p.y,a.length/n+.045,.748,z-.199,1.179,angle)
    # Low, individually articulated bushes near the waste bins. The two
    # paths retain the side openings where the edging is interrupted.
    for j,(zone,x,y,scale) in enumerate((
            ("corner",-19.413,-302.706,.91),("corner",-17.174,-301.968,.812),
            ("west",-15.974,-323.46,.614),("west",-15.912,-326.571,.727),
            ("west",-16.017,-329.148,.871),("west",-15.898,-351.044,.568),
            ("east",16.371,-327.811,.588),("east",16.341,-323.98,.754),
            ("east",16.359,-321.826,.717),("east",16.425,-316.108,.796),
            ("east",16.435,-295.166,.718),("east",16.367,-289.864,.703),
            ("north",-9.473,-248.756,.678),("north",-10.871,-248.119,.973),
            ("north",-10.913,-246.513,.943),("north",-10.82,-239.921,1.148),
            ("north",-10.749,-232.551,.916),("north",-9.449,-217.836,.894),
            ("bow",18.222,-280.513,.697),("bow",19.811,-280.669,.868),
            ("bow",21.043,-280.075,.925),("bow",23.894,-279.835,.528),
            ("bow",25.464,-279.939,.692),("bow",27.026,-279.941,.59))):
        z=position(zone,x,y)
        p=use("clipped"+str(j%3),topiary,Random(78193+j%3),(1,0,2)[j%3])
        c.instance(p,x,y,z,rng.random()*2*pi,scale)
        c.obstacle(key,x,y,scale*1.741,scale*1.749,z-.113,scale*1.44)
    mulch(s,c.part(key,"litter",1),pads["soil"])


def mulch(s,p,bed):
    """Dry yellow fragments beside three white trunks in the 1 f view."""
    from math import cos,sin
    from random import Random
    rng=Random(76026)
    a,b,u,v=bed.bounds
    inner=bed.buffer(-.089)
    for _ in range(729):
        x,y=rng.uniform(a,u),rng.uniform(b,v)
        if not inner.covers(sh.Point(x,y)):continue
        angle=rng.random()*6.283
        c,d=cos(angle),sin(angle)
        r=rng.uniform(.038,.097)
        def point(v,w,z):
            a=x+r*(c*v-d*w)
            b=y+r*(d*v+c*w)
            return (a,b,plant_height(s,"soil",a,b)+.003+z*r)
        p.add([point(-.98,0.,0.),point(-.12,-.233,.188),point(0.,0.,.062),
               point(.92,.103,.163),point(-.11,.36,.09)],
              [(0,1,2),(1,3,2),(2,3,4),(0,2,4)],
              rng.choice(("rust","socle","grass","oak","turf4")))
