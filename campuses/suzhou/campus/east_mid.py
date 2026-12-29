"""Nanyong court 7, the long garden entered from the east.

One upper crossing from M2, with the axis of its two planted strips checked
against M1. Trees, benches and the precise column grid are inferred.
"""
from math import pi,sin,cos
from random import Random

import shapely as sh

from geometry import rect
from facade import glazed
from contour import extrude
from court_plants import bamboo


def gallery(s):
    """Connect the garden threshold to the two southern teaching wings."""
    m=s.east('east_mid_screen','南雍楼 | 东中院穿堂与暗砖廊')
    for a,b in [(-94.,-87.48),(-82.53,-76.)]:
        glazed(m,(18.118,a),(18.118,b),.005,4.89,1.46,'clear','iron')
        for k in (-1,1):
            y=(a+b)/2+k*1.41
            m.box('steel',18.037,y,2.61,.121,.081,5.22)
    m.slab('lightbrick',17.848,-87.48,18.39,-82.53,3.615,4.903)
    m.slab('charcoal',17.633,-87.551,18.776,-82.502,3.505,3.696)
    m.slab('opal',17.718,-87.44,17.812,-82.538,3.49,3.523)
    # The transverse garden beyond is open. This perimeter gallery is
    # north-south, behind the east-facing wall of the atrium.
    for y in (-87.491,-82.529):
        m.box('charcoal',18.097,y,1.808,.504,.192,3.63)
        m.box('brass',18.354,y,1.57,.019,.149,2.906)
    for z,t in ((5.25,9.52),(9.52,13.79)):
        m.slab('walk',18.14,-94.,22.55,-76.,z-.391,z)
        m.slab('white',18.15,-94.,22.641,-76.,z-.47,z-.378)
        glazed(m,(22.49,-94.),(22.49,-76.),z,t-.41,1.52,'clear','iron',cross=0)
        for y,Y in ((-94.,-90.835),(-88.724,-81.333),(-79.242,-76.)):
            m.slab('bluebrick',17.898,y,18.268,Y,z,t-.333)
            m.slab('base',17.824,y,17.922,Y,z,z+.154)
        for y,Y in ((-90.835,-88.724),(-81.333,-79.242)):
            m.slab('bluebrick',17.898,y,18.268,Y,z+2.833,t-.333)
            m.slab('steel',17.838,y,18.272,Y,z+2.731,z+2.844)
            for u in (y,Y):
                m.box('anodized',18.05,u,z+1.397,.372,.105,2.794)
        # Walls at the ends stop just outside the circulation portals.
        for y in (-76.044,-93.956):
            m.box('bluebrick',20.247,y,z+1.856,4.31,.134,3.72)
        for k in range(6):
            m.cylinder('light',20.13,-77.5-3*k,z-.504,z-.457,.082,12)
    m.slab('white',14.788,-94.41,22.65,-75.61,13.302,13.782)
    m.slab('roof',14.79,-94.41,22.65,-75.61,13.779,13.897)
    glazed(m,(17.955,-94.),(17.955,-76.),13.807,18.024,1.83,'clear','steel')
    for y in (-92.86,-89.634,-80.228,-77.078):
        m.box('bluebrick',22.26,y,2.454,.611,.568,4.922)
        m.box('slate',22.26,y,.103,.662,.633,.206)
    for y in (-92.367,-77.648):
        m.box('light',18.122,y,4.712,7.191,.115,.083)


def garden(s,park):
    gallery(s)
    m=s.east('east_mid_garden','南雍楼 | 东中院、林带与穿院石径')
    s.avoid(m,rect(41.67,-85.,47.14,18.41))
    m.slab('walk',18.132,-94.,65.277,-76.,-.27,.005)
    m.slab('walk',16.452,-87.36,18.169,-82.636,-.118,.018)
    # Keep a clear strip along the raised central path, including at the
    # doorway. Small strips use their actual thickness in the walk model.
    m.slab('step',18.146,-86.957,61.77,-83.043,-.011,.015)
    # Rise gently to the east loop sidewalk, which has +.041 m finished grade.
    m.inclined('step',[(61.77,-86.957),(64.16,-86.957),(64.16,-83.043),(61.77,-83.043)],
               [.015,.039,.039,.015],.111)
    m.slab('step',64.16,-86.957,65.305,-83.043,-.042,.039)
    for i in range(33):
        x=18.382+1.323*i
        m.box('base',x,-85,.0158,.016,3.887,.002)
    rng=Random(74023)
    for sign in (-1,1):
        m.box('slate',43.951,-85+2.024*sign,.013,42.288,.091,.026)
        for i in range(8):
            x=23.481+i*5.722
            m.box('alum',x,-85+sign*2.027,.029,.46,.12,.022)
            m.box('light',x,-85+sign*2.027,.042,.359,.059,.012)
        for run,(a,b) in enumerate(((24.1,34.381),(36.421,46.687),(51.802,55.413),(57.97,61.414))):
            y=-85+4.57*sign
            u=(a+b)*.5
            path=sh.box(a+.562,y-1.477,b-.562,y+1.477).buffer(.568,quad_segs=6)
            outer=path.buffer(.222,quad_segs=3)
            extrude(m,'stone',outer.difference(path),-.01,.213)
            extrude(m,'moss',path,-.03,.162)
            for i in range(2 if run<2 else 1):
                x=u+(-2.583+5.166*i if run<2 else 0.)
                park.local(m,'tree',x,y,.142,k=.813+.064*sign,conf=(i+run*2)%4,mode='sapling')
                m.circlewall('earth',x,y,.61,.61,.477,.149,.169,n=16)
                for k in range(3):
                    t=2*pi*k/3+.18*run
                    m.tube('fir',(x+.821*cos(t),y+.821*sin(t),.112),
                           (x+.086*cos(t),y+.086*sin(t),1.793),.037,.027,n=6)
            for k in range(round((b-a)*2.6)):
                x=rng.uniform(a+.31,b-.31)
                park.local(m,'shrub',x,y+rng.uniform(-1.47,1.47),.142,
                           rng.uniform(0,6.28),k=rng.uniform(.427,.741),conf=rng.randrange(4),mode='spec')
            if run<2:
                for i in (-1,1):
                    x=u+2.424*i
                    v=-85+2.564*sign
                    m.box('stone',x,v,.295,2.66,.636,.362)
                    for j in range(5):
                        m.box('oak',x,v+(j-2)*.126,.491,2.792,.114,.071)
                park.local(m,'seated',u+sign*2.263,-85+2.448*sign,.025,-sign*pi/2,conf=run)
        for x in (25.482,37.99,45.363,54.71):
            park.local(m,'light',x,-85+sign*6.862,.018,-sign*pi/2,k=.69)
        park.local(m,'human',53.39+sign*6.45,-85+sign*1.284,.017,pi*(1-sign)/2,conf=4)
        for i in range(4):
            x=47.561+.949*i
            m.box('gravel',x,-85+4.31*sign,.01,.032,4.324,.015)
    for i in range(2):
        bamboo(m,rng,25.934,-85+(-1)**i*5.721,6)
