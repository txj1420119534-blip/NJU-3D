"""Small exterior cues in the three street views around the palm lawn."""
from math import cos,sin,tau

import numpy as np
import shapely as sh

from ribbons import cover
import lixing as l
import palm as a
import student_entries


def seams(c,s):
    p=c.part(a.KEY,"pavement")
    # '3-06 right' looks down the concrete lane, with one long joint
    # and regular transverse cuts. Reuse the exact terrain triangles.
    line=sh.LineString(l.RING[2:10])
    lo=line.project(sh.Point(-386.711,63.52))
    hi=line.project(sh.Point(-389.371,-5.73))
    edges=[sh.LineString([line.interpolate(t) for t in np.linspace(lo,hi,76)])]
    for t in np.arange(lo+.465,hi,4.567):
        x,y=line.interpolate(t).coords[0]
        if y<-.217 or 47.<y<54.:continue  # keep both side-road joints clear
        u,v=line.interpolate(t+.096).coords[0]
        norm=np.hypot(u-x,v-y)
        dx,dy=(v-y)*3.327/norm,(x-u)*3.327/norm
        edges.append(sh.LineString(((x-dx,y-dy),(x+dx,y+dy))))
    shape=sh.union_all([k.buffer(.007,cap_style="flat") for k in edges])
    cover(s,p,shape,"joint",.0867,False)


def bumps(c,s):
    # The black and yellow modules look nearly flat in the oblique.
    # Build the rounding on the solved surface rather than a level box.
    p=c.part(a.KEY,"rubber")
    get=lambda x,y:student_entries.height(s.student_walk,x,y)
    n=17
    for i in range(n):
        def at(t):
            return -429.094+t*4.217,23.849-t*.112
        pts=[]
        faces=[]
        for j,(v,z) in enumerate(((-.178,-.004),(-.125,.019),(-.043,.036),(.043,.036),
                                  (.125,.019),(.178,-.004))):
            for t in ((i+.006)/n,(i+.994)/n):
                x,y=at(t)
                pts.append((x,y+v,get(x,y+v)+z))
            if j:
                k=2*j
                faces.append((k-2,k-1,k+1,k))
        faces.extend(((10,8,6,4,2,0),(1,3,5,7,9,11)))
        p.add(pts,faces,"yellow" if i%2 else "black")
        for t in ((i+.158)/n,(i+.842)/n):
            x,y=at(t)
            p.cyl(x,y,get(x,y)+.032,.013,.006,"seam",8)
    # Covers share the crossfall of the lane. No utility layout is inferred.
    p=c.part(a.KEY,"discs",1)
    for x,y in ((-427.192,26.249),(-427.812,41.384),(-429.217,53.928),
                (-391.681,-17.811),(-388.043,18.661),(-385.38,9.771)):
        def point(u,v,h):
            z=get(x+u,y+v) if x<-420. else s.z(x+u,y+v)+(.087 if y<0 else .083)
            return x+u,y+v,z+h
        for rad,h,mat in ((.354,.003,"iron"),(.321,.005,"slate"),(.293,.006,"tar")):
            rim=[point(rad*cos(t*tau/32),rad*sin(t*tau/32),h) for t in range(32)]
            for j in range(32):p.panel((point(0.,0.,h),rim[j-1],rim[j]),mat)
        for v in np.arange(-.244,.26,.044):
            span=(.283**2-v*v)**.5
            p.panel((point(-span,v,.0083),point(span,v,.0083),
                     point(span,v+.018,.0083),point(-span,v+.018,.0083)),"rail")


def poles(c,s):
    # Simplified white cantilever, road-side bin and small information
    # board in the shade opposite the lower east entry. The sign is unreadable.
    p=c.part(a.KEY,"poles")
    for x,y,z,r in ((-385.312,-13.117,s.z(-385.312,-13.117),.09),
                    (-423.804,25.496,3.792,.124)):
        with p.at(x,y,z,r):
            p.cyl(0.,0.,-.538,.117,.656,"metal",12)
            p.frustum(0.,0.,.105,.079,.055,4.847,"pearl",12)
            p.cyl(0.,0.,4.857,.091,.211,"metal",12)
            p.tube((.053,0.,4.903),(-2.821,0.,4.903),.041,"pearl",10)
            p.tube((0.,0.,4.571),(-.569,0.,4.903),.023,"metal",8)
            p.cyl(-2.784,0.,4.675,.033,.231,"metal",8)
            p.frustum(-2.784,0.,4.551,.127,.084,.147,"metal",12)
            p.oval(-2.784,0.,4.532,.109,.107,.129,"slate",12,6)
        c.obstacle(a.KEY,x,y,.188,.188,z-.26,5.266)
    for x,y in ((-383.335,10.53),(-382.001,59.017)):
        z=s.z(x,y)
        with p.at(x,y,z):
            for k in (-.228,.228):
                p.box(0.,k,.432,.354,.374,.913,"metal")
                p.box(-.164,k,.784,.048,.304,.149,"iron")
                p.box(-.181,k,.459,.013,.198,.18,"rail" if k<0. else "pine")
                p.box(0.,k,.944,.406,.417,.108,"rail")
            p.box(.112,.0,.472,.207,.906,1.016,"stone")
        c.obstacle(a.KEY,x,y,.445,.944,z-.093,1.161)
    x,y=-382.181,54.032
    z=s.z(x,y)
    with p.at(x,y,z,-.227):
        for d in (-.467,.467):
            p.cyl(.0,d,-.231,.028,1.431,"metal",7)
        p.box(0.,0.,.991,.064,1.126,.767,"metal")
        p.box(-.034,.0,.991,.007,.966,.661,"cloth")
        p.box(-.039,.0,1.21,.005,.938,.146,"green_type")
        p.box(-.041,.19,.923,.004,.418,.329,"mint")
    c.obstacle(a.KEY,x,y,.123,1.115,z-.162,1.64,-.227)


def build(c,s):
    seams(c,s)
    bumps(c,s)
    poles(c,s)
