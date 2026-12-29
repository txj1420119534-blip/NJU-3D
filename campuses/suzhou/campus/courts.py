"""East courtyards and elevated gardens. Speculative planting, evidence-led volumes."""
from math import pi, sin, cos
from geometry import rect, wing, AXIS, lerp, arc
from nanyong import COURTS
import mountain
import court_plants
from ridge import height,west as roof_edge,trail
from facade import glazed


def garden(s,park):
    p=s.east("court_paths","南雍楼 | 三园两庭及学院座凳")
    mountain.planting(p,park)
    from east_mid import garden as middle
    middle(s,park)
    # The central light well is part of ridge.py. Keep the wings' five
    # smaller planted courts independent of the long central approach.
    for i,(key,x,y,z) in enumerate(COURTS[:5]):
        west=i<3
        x0,x1=(-49.25,-31.25) if west else (18.2,42.)
        y0,y1=y-8.9,y+8.9
        p.slab("walk",x0,y0,x1,y1,-.18,-.009)
        p.slab("stone",x0,y-.97,x1,y+.97,-.03,.017)
        s.avoid(p,rect((x0+x1)/2,y,x1-x0,18))
        if i==0:
            court_plants.brook(p,park,y)
        elif i in (1,3):
            court_plants.planted(p,park,i,x0,x1,y)
        elif i==2:
            court_plants.leisure(p,park,x0,x1,y)
        elif i==4:
            court_plants.study(p,park,x0,x1,y)
        park.local(p,"human",(x0+x1)/2+3.44,y+.694,.019,i*.88)
    east=s.east("ridge_furniture","南雍楼 | 空中步道花池与树池护栏",level=1)
    park.local(east,"tree",8.73,-79.72,-4.766,1.18,k=.88,conf=3,mode='spec')
    for j in range(12):
        x=7.41+(j%2)*2.1+.39*sin(.91*j);y=-72.63-1.863*(j//2)
        park.local(east,"shrub",x,y,-4.76,j*.51,k=.85,conf=(j%3)*2,mode='spec')
        park.local(east,"reed",x+.74,y-.49,-4.763,j*.43,k=.7)
    park.local(east,'seated',11.98,-81.63,-4.907,0,conf=4)
    park.local(east,'seated',4.87,-104.097,1.37,pi/2,conf=2)
    for i,(x,y,z) in enumerate(s.meta.get('atrium_trees',[])):
        if i in (0,1,3):
            park.local(east,'seated',x+2.27,y+.14,.002,-.12,conf=i*2%5)
            if i==0:park.local(east,'seated',x+2.27,y-1.09,.002,.198,conf=1)
        if i in (2,4):park.local(east,'seated',x-2.31,y+1.13,0,pi,conf=i)

        park.local(east,"tree",x,y,z,i*.71,k=.405 if i<5 else .35,conf=i%3,mode='spec')
        for j in range(8):
            a=j*pi/4
            park.local(east,"shrub",x+1.053*cos(a),y+1.926*sin(a),z,.8+j,
                       k=.705,conf=(i+j)%4,mode='spec')
    import moon
    moon.populate(east,park,s.meta)
    # Inhabit the lobby and gallery with small groups at the side of paths.
    for x,y,z,t,c in [(-8.68,-16.19,.007,-.38,2),(-8.77,-17.38,.007,.16,1),
                      (-8.54,-18.38,.007,.49,3)]:
        park.local(east,'seated',x,y,z,t,conf=c)
    for x,y,z,t,c in [(-4.12,-12.18,.001,-1.01,7),(-3.43,-13.32,.001,2.14,1),
                      (-5.87,-49.25,5.26,.02,5),(9.31,-27.63,2.137,1.57,4)]:
        park.local(east,'human',x,y,z,t,conf=c)
    for i,(x,y,z,id) in enumerate(s.meta.get('roof_trees',[])):
        for j in range(6):
            a=j*pi/3
            park.local(east,"shrub",x+.98*cos(a),y+1.19*sin(a),z,i*.66+j,k=.57,mode='spec')
        scale=.68 if x>10 else .65
        if y==-46:scale=.47
        park.local(east,"tree",x,y,z-.06,i*.46,k=scale,conf=i%4,mode='spec')
    for i,d in enumerate((19,27,44,56,75,92,112,119,134)):
        x=2.81 if i%2 else roof_edge(d)+1.24
        if abs(x-trail(d))<1.58:x=.15
        if any(abs(x-X)<2.1 and abs(d+Y)<3.08 for X,Y,Z,K in s.meta['roof_trees']):continue
        z=height(d)
        if i in (1,2,3,6):park.local(east,"bench",x,-d,z+.066,pi/2)
        else:park.local(east,"light",x,-d,z,0,k=.78)
        east.cylinder("slate",x,-d,z-.38,z+.052,.25,9)
    for u,v,z,t in [(2.48,-26,0,1.8),(-3.51,-19.7,0,2.4),(.6,-51,0,-1.2),
                    (-.07,-53,0,2.3),(1.5,-93,0,1.8),(-5.2,-38.6,0,1.7),
                    (33,-83.71,.019,2.4),(-4.21,-119,height(119)+.08,pi/2),
                    (-3.42,-62,height(62)+.08,pi/2)]:
        park.local(east,'human',u,v,z,t)


def field_canopy(s,park):
    a=s.east('field_canopy','南雍楼 | 体育场侧门架、休息廊和红墙')
    # Twin ends flank an open axis. The roof should read as a thin datum
    # above the glass edge when viewed from the sports field.
    # Extend to the first riser at -164 m. The sunken hall cut ends at
    # -164.03 m and previously left a 30 mm drop through the podium.
    a.slab('walk',-55.6,-171.39,56.3,-163.98,-.164,.001)
    a.slab('graphite',-53,-164,54,-148.94,6.19,6.59)
    a.box('steel',.5,-164.,6.55,107.18,.31,.71)
    a.box('base', .5,-156.45,6.76,107,15.08,.248)
    a.box('roof',.5,-156.45,6.91,106.6,14.78,.125)
    # Cut-outs for the two ends are open under the shared portico.
    for side in (-1,1):
        x=side*30.8
        a.box('step',x,-155.,-.056,34.8,20.04,.169)
        a.box('scarlet',16.28*side,-155.89,2.45,5.91,12.6,4.9)
        a.box('vermilion',16.28*side,-155.89,5.56,5.9,12.51,1.32)
        for u in (22.5,27.5,32.5,37.5,42.5,47.5):
            a.box('steel',side*u,-162.66,3.1,.189,.235,6.25)
            a.box('charcoal',side*u,-149.89,3.1,.189,.235,6.25)
        glazed(a,(side*23,-150),(side*50,-150),-.013,6.281,1.75,'clear','iron',cross=1)
        glazed(a,(side*50,-150),(side*50,-162.91),-.013,6.281,1.75,'clear','iron',cross=1)
        a.box('walk',41.6*side,-140,-.054,25.8,26.48,.16)
        for i in range(4):
            park.local(a,'bench',side*(25+7*i),-152,.028)
        for i in range(3):
            park.local(a,'tree',side*(57+i*4.5),-167+i*4.9,-.07,i,k=.88)
    s.avoid(a,rect(0,-156,110,38))
