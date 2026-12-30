"""Northern gate context, including the blue cantilever and centre barrier."""
from math import atan2,hypot,ceil
import numpy as np
import shapely as sh
from shapely.ops import substring

import lanshan
import lanshan_row as q
from district import context,LOCAL
from ribbons import cover
from north_entrance import plank

LO,HI=244.,425.


def lanes():
    ends=sh.box(-224.,LO,-158.,HI)
    ways={n:g.intersection(ends) for n,t,g in context() if n in (884840076,884840080)}
    def north(line):
        a=line.coords
        return sh.reverse(line) if a[0][1]>a[-1][1] else line
    return [north(ways[n]) for n in (884840076,884840080)]


def middle(ways):
    # Interpolate both directions at every change in heading. Use a
    # narrow rail, not a planted strip across the approach to the gate.
    xy=[sh.get_coordinates(k) for k in ways]
    y=np.unique(np.concatenate([a[:,1] for a in xy]))
    x=np.mean([np.interp(y,a[:,1],a[:,0]) for a in xy],axis=0)
    return sh.LineString(np.c_[x,y])


def dashes(p,s,line):
    n=round(line.length/8.4)
    parts=[substring(line,i*line.length/n,(i+.45)*line.length/n).buffer(
        .068,cap_style="flat",join_style="mitre") for i in range(n)]
    cover(s,p,sh.union_all(parts),"paint",.128,False)


def road(c,s):
    w=LOCAL["兰山路"]
    key=q.POLE
    p=c.part(key,"verge")
    d=c.part(key,"lines",1)
    west,east=ways=lanes()
    for i,line in enumerate(ways):
        dashes(d,s,line)
        boundary=line.offset_curve((1-2*i)*(w*.5-.179),join_style="mitre")
        if not i:boundary=boundary.difference(sh.LineString(lanshan.LANE).buffer(3.44))
        cover(s,d,boundary.buffer(.075,cap_style="flat",join_style="mitre"),
              "white",.128,False)
    # A paved cycling strip, red service belt and narrow kerb on the
    # side opposite the gate. Leave a slot in the west pavement.
    def band(from_axis,lo,hi):
        return from_axis.offset_curve(.5*(lo+hi),join_style="mitre").buffer(
            .5*(hi-lo),cap_style="flat",join_style="mitre")
    cover(s,p,band(east,-6.59,-3.112),"asphalt",.132)
    cover(s,p,band(east,-4.886,-3.137),"clay",.17)
    cover(s,p,band(east,-7.807,-6.578),"plaza",.18)
    cover(s,p,band(east,-3.304,-3.116),"pearl",.225)
    cover(s,p,band(east,-6.754,-6.56),"stone",.233)
    # Clip the outer kerb to the clear side of the wall.
    path=band(west,3.133,4.727).intersection(sh.box(-214.,274.,-177.,404.))
    path=path.intersection(sh.Polygon([*lanshan.SIDE[:8],(-155.,395.),(-155.,225.)]).buffer(-.19))
    path=path.difference(sh.LineString(lanshan.LANE).buffer(3.29))
    cover(s,p,path,"plaza2",.181)
    # Fill the gaps between OSM carriageways behind the central rail.
    central=sh.Polygon([*west.coords,*east.coords[::-1]])
    gaps=central.difference(sh.union_all([g.buffer(w/2-.072,quad_segs=2) for g in ways]))
    cover(s,p,gaps,"asphalt",.123,False)
    # Median. Preserve all changes in tangent when sampling the rail.
    line=middle(ways)
    cover(s,p,line.buffer(.317,cap_style="flat",join_style="mitre"),"stone",.155)
    rail=c.part(key,"median")
    pick=c.part(key,"balusters",1)
    for a,b in zip(line.coords,line.coords[1:]):
        x,y=a
        dx,dy=b[0]-x,b[1]-y
        n=ceil(hypot(dx,dy)/2.98)
        az=atan2(dy,dx)
        def point(t):
            u,v=x+t*dx,y+t*dy
            return u,v,s.z(u,v)
        for i in range(n):
            m,u=point(i/n),point((i+1)/n)
            for z in (.351,.976):plank(rail,m,u,z,z+.066,.072,"porcelain")
            for j in range(12):
                xx,yy,zz=point((i+j/12)/n)
                if j:
                    pick.box(xx,yy,zz+.696,.029,.052,.58,"porcelain",az)
                else:
                    rail.box(xx,yy,zz+.575,.102,.132,1.058,"chalk",az)
                    rail.box(xx,yy,zz+.167,.309,.327,.159,"stone",az)
                    rail.box(xx,yy,zz+.958,.11,.137,.087,"blue",az)
    x,y,z=point(1.)
    rail.box(x,y,z+.575,.102,.132,1.058,"chalk",az)
    return west,east


def marker(p,s):
    x,y,z=q.SIGN
    w,h=q.PANEL
    u=q.BRACKET
    base=s.z(x+u,y)+.14-z
    with p.at(x,y,z):
        p.box(u,0,base+.054,.682,.67,.214,"concrete")
        p.cyl(u,0,base+.139,.317,.197,"stone",10)
        p.frustum(u,0,base+.32,.21,.153,h*.5-base-.213,"pearl",12)
        p.cyl(u,0,h*.5+.091,.159,.145,"pale",12)
        for level in (-.88,.88):
            p.tube((-w/2+.17,.141,level),(u,0,level),.094,"white",8,end=.132)
            for j in range(5):p.box((j-2)*.81,.084,level,.093,.131,.334,"chrome")
        p.box(0,0,0,w,.132,h,"metal")
        p.box(0,-.073,0,w-.096,.024,h-.11,"lanshan_blue")
        for k in (-1,1):
            p.box(0,-.087,k*(h/2-.108),w-.221,.008,.035,"pale")
            p.box(k*(w/2-.108),-.087,0,.035,.008,h-.218,"pale")
        # Cross symbol only. The names and numbers are not legible.
        def stroke(a,b,width=.091):
            p.tube((a[0],-.115,a[1]),(b[0],-.115,b[1]),width*.5,"chalk",6)
        stroke((0.,-.976),(0.,.733),.148)
        stroke((-.712,-.151),(.712,-.151),.142)
        for m in (-1,1):
            stroke((m*.253,.523),(0.,.833),.137)
            for d in (-1,1):stroke((m*.48,-.151+d*.186),(m*.74,-.151),.117)
            for z0 in (-.793,-.263,.267):
                stroke((m*.953,z0),(m*1.674,z0))
        stroke((-.713,1.058),(.714,1.058),.114)


def build(c,s):
    c.group(q.POLE,"兰山路 · 双向车道与北门对侧路牌","context",
            "w884840076 w884840080 · VR 3-05 / 3-12 / 3-11",q.SIGN[:2],
            "Sign from five views. Kerbs, posts and markings approximate.")
    road(c,s)
    marker(c.part(q.POLE,"sign"),s)
    c.camera("BankSign","兰山路 · 沿分隔带向北",
             (-194.428,345.36,s.z(-194.428,345.36)+1.817),
             (-193.808,380.146,8.731),36.)
