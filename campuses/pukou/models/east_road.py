"""Eastern bend of Lanshan Road. Shown with the off-campus context.

Only the median rail and the zebra crossing are placed from the Music
Stage view. Their stations are projected onto the 2-way OSM alignment.
Mark widths, spacing and the end of the western rail remain estimates.
"""
from math import atan2,ceil,hypot

import numpy as np
import shapely as sh
from shapely.ops import substring
from district import context,LOCAL
from north_entrance import plank
from ribbons import cover

WINDOW=(-114.,68.,128.,185.)
CROSS=(-28.56,145.38)
ENDS=((-32.19,146.58),(-25.13,144.2),(1.6,134.39))


def profile():
    ways={n:g.intersection(sh.box(*WINDOW)) for n,_,g in context() if n in (884840076,884840080)}
    south,north=ways[884840076],sh.reverse(ways[884840080])
    a,b=sh.get_coordinates(south),sh.get_coordinates(north)
    if not all(np.all(np.diff(v[:,0])>0) for v in (a,b)):
        raise ValueError("Check OSM carriageway direction")
    x=np.unique(np.r_[a[:,0],b[:,0]])
    centre=sh.LineString(np.c_[x,(np.interp(x,*a.T)+np.interp(x,*b.T))/2])
    # The two cut planes are north-south. Allow the skew line paint to
    # finish on solid pavement even at the very first and last stations.
    area=sh.Polygon([*a,*b[::-1]]).buffer(.423,quad_segs=3)
    return south,north,centre,area


def fence(c,s,key,line):
    p=c.part(key,"east_rail")
    for a,b in zip(line.coords,line.coords[1:]):
        u,v=a
        dx,dy=b[0]-u,b[1]-v
        n=ceil(hypot(dx,dy)/2.986)
        angle=atan2(dy,dx)
        def point(t):
            x,y=u+t*dx,v+t*dy
            return x,y,s.z(x,y)
        for i in range(n):
            for z in (.323,.96):
                plank(p,point(i/n),point((i+1)/n),z,z+.061,.056,"porcelain")
            for j in range(12):
                x,y,z=point((i+j/12)/n)
                if j:
                    p.box(x,y,z+.67,.027,.04,.612,"chalk",angle)
                else:
                    p.box(x,y,z+.567,.106,.116,1.031,"porcelain",angle)
                    p.box(x,y,z+.166,.247,.292,.139,"stone",angle)
    x,y=line.coords[-1]
    z=s.z(x,y)
    p.box(x,y,z+.567,.106,.116,1.031,"porcelain",angle)
    p.box(x,y,z+.166,.247,.292,.139,"stone",angle)


def lanes(c,s,key,ways):
    south,north,centre,_=ways
    mid=centre.project(sh.Point(CROSS))
    l,r,end=[centre.project(sh.Point(p)) for p in ENDS]
    gap=substring(centre,l,r).buffer(11.,cap_style="flat")
    c0=centre.interpolate(mid)
    dx,dy=np.subtract(centre.interpolate(mid+1.).coords[0],c0.coords[0])
    def local(u,v):
        return c0.x+dx*u-dy*v,c0.y+dy*u+dx*v
    def strip(p,t):
        return sh.LineString(p).buffer(.5*t,cap_style="flat",join_style="mitre")
    paint=c.part(key,"east_lines")
    road=LOCAL["兰山路"]*.5
    white=[]
    for sign,way in ((-1,south),(1,north)):
        n=round(way.length/8.32)
        for i in range(n):
            d=substring(way,i*way.length/n,(i+.436)*way.length/n)
            white.append(strip(d.coords,.161).difference(gap))
        edge=way.offset_curve(sign*(road-.377),join_style="mitre")
        band=strip(edge.coords,.144)
        if sign>0:band=band.difference(sh.box(-55.46,143.,-48.82,161.))
        white.append(band)
        u=sign*4.03
        white.append(strip([local(u,sign*.29),local(u,sign*7.119)],.248))
        for dist in (11.56,27.41):
            for v in (2.23,5.967):
                mark=[local(sign*dist+a,sign*v+b) for a,b in
                      ((-1.327,0.),(0.,.54),(1.327,0.),(0.,-.54),(-1.327,0.))]
                white.append(strip(mark,.129))
    # Stripes parallel to traffic. Keep an opening in the centre fence.
    for i in range(-8,9):
        white.append(strip([local(-3.176,.834*i),local(3.176,.834*i)],.449))
    cover(s,paint,sh.union_all(white),"paint",.126,False)
    yellow=sh.union_all([strip(centre.offset_curve(q,join_style="mitre").coords,.142)
                         for q in (-.154,.154)]).difference(gap)
    cover(s,paint,yellow,"yellow",.127,False)
    fence(c,s,key,substring(centre,mid-41.431,l))
    fence(c,s,key,substring(centre,r,end))
