"""Paved opening, mountain drive and planted verge opposite the oval rooms.

A11, A12 and A28. Geometry of the winding garden path and of individual
planting pits is illustrative. The mountain path stays a separate mesh.
"""
from math import cos,sin,pi
from geometry import wing,rotate,AXIS,lerp
from road_frame import line,HALF
from plants import bulb
import random


def lamp(m):
    # On this alignment light arms point uphill, perpendicular to the drive.
    for h,r in [(.154,.156),(.263,.116)]:
        m.cylinder('steel',0,0,h-.188,h+.049,r,10)
    m.tube('steel',(0,0,.319),(0,0,4.807),.087,.065,10)
    m.beam('steel',(0,0,4.807),(-.677,0,4.962),.119,.102)
    m.beam('alum',(-.342,0,4.89),(-.924,0,5.008),.247,.096)
    m.beam('opal',(-.407,0,4.823),(-.823,0,4.911),.207,.045)


def support(m):
    for i in range(3):
        a=i*2*pi/3
        m.tube('oak',(.865*cos(a),.865*sin(a),-.131),
               (.18*cos(a),.18*sin(a),1.67),.055,.037,7)
    for z in (1.467,1.571):m.cylinder('charcoal',.026,.01,z,z+.057,.246,11)


def bank(s,park,net):
    # Reserve a finite planting bed, independent of camera positions. Keep
    # the trees in the neighbouring woodland outside the roadside clearing.
    s.exclusion.append([wing(*line(d,r)) for d,r in
                        [(9.,-7.92),(129.,-7.92),(130.,15.14),(9.,12.71)]])
    s.exclusion.append([wing(x,y) for x,y in
                        [(-77.,-111.),(-49.,-111.),(-49.,-96.),(-77.,-96.)]])
    light=park.proto('mountain_lamp','沿山路 | 单挑灯具',0,lamp)
    ties=park.proto('mountain_ties','沿山路 | 树木三角支撑',1,support)
    from huqiu import LAMPS
    for d in LAMPS:
        x,y=wing(*line(d,3.978))
        light.add(x,y,-.097,AXIS-.12743,1.)
    for j in range(20):
        d=14.316+j*5.97
        if 103<d<111:continue
        X,Y=line(d,-5.182-.086*sin(.58*j))
        x,y=wing(X,Y)
        a=AXIS+.741*j
        park.put('tree',x,y,-.109,a,k=.937+.051*cos(.92*j),conf=(1,2,0,4)[j%4],mode='sapling')
        ties.add(x,y,-.093,a,1.)
    # The projecting paving at d=168 links the stand to the drive. Leave
    # the plane at d=106 clear for a second, step-free crossing to the trail.
    woods=next(q for k,q,*_ in net.placement if k=='east_wood')
    import shapely as sh
    path=[]
    for d in (107.,168.):
        p=wing(*line(d) if d<124 else (-91.27,-d))
        x,y=woods.interpolate(woods.project(sh.Point(*p))).coords[0]
        u,v=rotate(x,y,-AXIS)
        path.append([u,v])
        m=s.part('09_roads','foothill_'+str(int(d)),'庄里山 | 东路与步道接缝 '+str(int(d)),theta=AXIS)
        a=(u,v)
        b=line(d,-HALF-.081) if d<124 else (-93.91,-d)
        junction=a
        if 'huqiu' in s.meta:
            from huqiu import GREY,west
            junction=west(-v,GREY-.287) if d<124 else (u+GREY-.226,v)
        m.wall('meadow' if d==107. and 'huqiu' in s.meta else 'walk',
               junction,b,-.194,-.039,2.6 if d==107. else 3.221)
        s.avoid(m,[(a[0],a[1]-1.9),(b[0],b[1]-1.9),(b[0],b[1]+1.9),(a[0],a[1]+1.9)])
    s.meta['foothill_links']=path


def entry(p,park):
    # Diagonal checked granite, flush towards the asphalt. The main
    # accessible route narrows and bends north to meet the central gap.
    A,B=[line(d,HALF+.127) for d in (105.103,110.566)]
    C,D=(-72.16,-102.124),(-71.99,-106.199)
    for j in range(21):
        for k in range(11):
            pts=[]
            for h,g in [(0,1),(1,1),(1,0),(0,0)]:
                u=(j+.017+.966*h)/21
                v=(k+.018+.964*g)/11
                x,y=lerp(lerp(A,B,v),lerp(C,D,v),u)
                pts.append((x,y,-.029+.051*u))
            p.poly(('step' if (k+j)%4==1 else 'stone') if (k+j)%2 else 'base',pts)
    p.inclined('joint',[B,D,C,A],[-.034,.017,.017,-.034],.143)
    p.prism('walk',[C,D,(-49.02,-105.591),(-49.02,-101.956)],-.193,.022)
    p.slab('stone',-65.22,-109.73,-49.13,-105.465,-.168,.012)
    for i in range(27):
        p.box('base',-71.71+.822*i,-104.003,.0226,.014,3.334,.004)
    # The smaller entrance in the gap between the two elliptical rooms.
    a,b=[line(d,HALF+.109) for d in (45.7,49.88)]
    p.inclined('step',[a,b,(-66.117,-49.88),(-66.117,-45.7)],[-.031,-.031,.016,.016],.143)
    for i,(x,y) in enumerate([(-80.97,-104.352),(-78.21,-107.46),(-72.63,-101.68),
                               (-69.34,-106.789),(-68.45,-50.63)]):
        p.box('iron',x,y,.175,.148,.161,.487)
        p.box('opal',x-.077,y,.207,.024,.112,.32)
        p.box('steel',x,y,.445,.166,.178,.054)
    rng=random.Random(1207)
    for i,(x,y) in enumerate([(-78.23,-102.17),(-74.11,-106.77),(-75.42,-100.34),
                              (-69.214,-107.51),(-71.93,-108.721)]):
        for j in range(10):
            u=x+.791*cos(j*.6)+rng.uniform(-.64,.64)
            v=y+.577*sin(j*.6)+rng.uniform(-.344,.344)
            if j%4==0:
                bulb(p,'lightbrick' if j==4 else 'stone',u,v,-.049,.528,.361,.281,7,4,rng,.252)
            else:
                park.local(p,'shrub',u,v,-.096,j*.443,k=.54,conf=(i+j)%4,mode='spec')
                if j%3==0:park.local(p,'reed',u+.527,v,-.081,j*.77,k=.53)
