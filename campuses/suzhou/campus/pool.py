"""Nanyong west entrance. The stone pool south of the oval in A16L.

The profile is editable in the building frame. The rim stays high enough
to mask the joint between the pathway, planting bed and water.
"""
from math import pi,cos,sin
from random import Random
import numpy as np
import shapely as sh

from geometry import AXIS,wing,ring
from terrain import chaikin
from glen import rock
from woodland import tuft,bracken

LEVEL=.043
# Endpoints of the existing diagonal from the checked drive to the path.
APPROACH=((-70.813,-104.496),(-57.556,-103.352))
EDGE=[(-64.51,-105.86),(-64.01,-104.57),(-63.18,-104.261),
      (-62.43,-104.536),(-61.267,-104.188),(-59.119,-104.305),
      (-57.43,-104.323),(-56.079,-104.851),(-55.44,-105.367),
      (-56.41,-105.903),(-58.482,-106.087),(-59.176,-106.738),
      (-60.04,-107.656),(-60.838,-107.927),(-62.019,-107.869),
      (-62.623,-107.94),(-63.116,-107.337),(-63.925,-107.248)]


def build(s,park):
    p=s.part('08_land','oval_pool','南雍楼 | 山侧石岸水院',theta=AXIS,tags=(8,))
    pebbles=s.part('08_land','oval_shore','南雍楼 | 近岸碎石和浅滩',theta=AXIS,tags=(8,),level=1)
    rng=Random(16801)
    shore=sh.Polygon(chaikin(EDGE,2,True))
    assert shore.is_valid
    def material(m,polygon,z):
        for tri in sh.constrained_delaunay_triangles(polygon).geoms:
            if tri.area<1e-6: continue
            a,b,c=list(tri.exterior.coords)[:3]
            if not tri.exterior.is_ccw:b,c=c,b
            p.poly(m,[(*q,z) for q in (a,b,c)])
    # Do not let unrelated slabs show through the dark reflecting surface.
    material('pond',shore,LEVEL)
    verge=sh.Polygon(chaikin([(-69.155,-106.228),(-66.166,-105.918),
          (-65.462,-104.261),(-63.91,-103.943),(-61.168,-103.895),
          (-56.27,-103.894),(-51.49,-104.22),(-49.421,-105.032),
          (-49.44,-108.48),(-54.27,-108.109),(-58.567,-108.773),
          (-61.751,-108.732),(-64.82,-108.49),(-68.914,-108.061)],2,True))
    verge=verge.intersection(sh.box(-66.786,-111.,-51.452,-100.))
    verge=verge.difference(sh.LineString(APPROACH).buffer(.425))
    assert verge.contains(shore)
    material('earth',verge-shore,LEVEL-.006)
    material('moss',verge-shore.buffer(.284),LEVEL+.005)
    for a,b in zip(shore.exterior.coords,list(shore.exterior.coords)[1:]):
        p.wall('base',a,b,-.168,LEVEL+.055,.119)
        p.wall('gravel',a,b,LEVEL+.047,LEVEL+.084,.174)
    land=shore.exterior
    sedge=[park.proto('shrub_sedge_'+str(j),'林下 | 草丛',1,tuft,j) for j in (0,1,2)]
    fern=[park.proto('shrub_ovalleaf_'+str(j),'石岸 | 水边蕨叶',1,bracken,j) for j in (0,1)]
    (x0,y0),(x1,y1)=APPROACH
    def inland(a,r):
        # Buried toes can be wider than the exposed stone. Keep even those
        # below the projected northern tangent of the diagonal approach.
        x,y=a
        return (x,min(y,y0+(y1-y0)*(x-x0)/(x1-x0)-.43-1.26*r))
    def herb(x,y,j,k=1):
        a=(fern[j%2] if j%5 in (1,2) else sedge[j%3])
        angle,scale=AXIS+rng.random()*2*pi,k*rng.uniform(.433,.929)
        if verge.covers(sh.Point(x,y)):a.add(*wing(x,y),.067,angle,scale)
    n=round(land.length/.397)
    for j in range(n):
        # Clockwise order. Tangent and left normal fix individual stones
        # to the measured arc, including the narrow projecting northern bank.
        u=land.length*(j+.26)/n
        a=np.array(land.interpolate(u).coords[0])
        dx,dy=np.array(land.interpolate(u+.079).coords[0])-a
        normal=np.array([-dy,dx])/.079
        b=a+.051*normal
        k=1.306 if j%5==2 else rng.uniform(.676,1.093)
        tint=('stone','slate','base','limestone','stone','base')[j%6]
        if b[1]>-104.54 and b[0]<-60:k*=.756
        rock(p,rng,*inland(b,.28*k),.036,.28*k,.23*k,k*rng.uniform(.123,.398),j*2.371,tint)
        for t in range(6):
            c=a+normal*rng.uniform(-.213,.339)+[rng.uniform(-.191,.198),rng.uniform(-.153,.177)]
            k=rng.uniform(.052,.117)
            rock(pebbles,rng,*inland(c,k),.053,k,k*.74,k*.839,.921*t,('slate','base','sand')[t%3])
        for t in range(5):
            c=b+normal*(.17+t*.097)+np.array([rng.uniform(-.214,.214),rng.uniform(-.119,.119)])
            herb(*c,13*j+t,.48 if b[0]<-62.81 or b[1]<-107.1 else .748)
        if j%4==1:
            x,y=b+normal*.343
            if y< -104.126 and verge.covers(sh.Point(x,y)):
                scale=.488 if x<-62.74 or y<-107.204 else .843
                park.local(p,'shrub',x,y,.062,1.227*j,k=scale*rng.uniform(.37,.664),
                           conf=(1,4,0,3,4,1)[(j//4)%6],mode='spec')
    # Mix close low leaves and airy standards. Keep a view through the
    # trunks from the drive to the lit ground floor under the high gallery.
    for i,(x,y,k) in enumerate([(-54.19,-101.72,.793),(-53.168,-107.484,.689)]):
        p.prism('moss',ring(x,y,.732,.512,18),-.142,.056)
        park.local(p,'tree',x,y,.052,i*1.714,k=k,conf=(1,4)[i],mode='sapling')
        for j in range(9):
            park.local(p,'shrub',x+.756*cos(.7*j),y+.43*sin(.7*j),.054,
                       .771*j,k=.578,conf=(i+j)%4,mode='spec')
    for i in range(66):
        x,y=rng.uniform(-55.799,-49.87),rng.uniform(-107.991,-104.369)
        if x>-51.814 or shore.distance(sh.Point(x,y))<.392:continue
        if i%3:herb(x,y,i,1.55)
        else:park.local(p,'shrub',x,y,.053,.728*i,k=rng.uniform(.417,.909),
                        conf=(2,1,3,4)[(i//3)%4],mode='spec')
    for j in range(43):
        x,y=rng.uniform(-68.021,-64.52),rng.uniform(-107.544,-105.331)
        herb(x,y,j,1.106)
    for j in range(5):
        park.local(p,'shrub',-57.981+.353*cos(j*1.26),-104.066-.14*sin(j*1.26),
                   .073,.46*j,k=.676,conf=2,mode='spec')
    for i in range(3):
        park.local(p,'shrub',-64.719+.392*i,-104.69+.174*i,.055,
                   i*1.58,k=(.538,.421,.339)[i],conf=1,mode='spec')
    s.meta['oval_water']=dict(level=LEVEL,area_m2=round(shore.area,4),
                              reflection=[wing(x,y) for x,y in list(land.coords)[:-1:3]],
                              length_m=round(land.length,4),edge_stones=n)
