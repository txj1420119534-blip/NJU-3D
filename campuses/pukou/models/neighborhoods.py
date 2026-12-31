"""Campus precincts west of the teaching spine. Dimensions from the guide
and mapped footprints, storeys and circulation reconstructed from photographs.
"""
from math import cos, sin, pi, tau, radians
from blocks import wing, pitch_roof
from details import sign

# The four northwestern buildings are located and numbered from the
# 2024 map alone. 29 and 27 lie west of 28 and 26, respectively.
RESIDENCE = (
    # no., x, y, width, depth, floors, source way, absolute plinth
    (27,-738,166,48,11,5,0,2.92), (26,-676,166,48,11,5,0,2.92),
    (29,-738,202,48,11,5,0,2.92), (28,-676,202,48,11,5,0,2.92),
)


def dorms(c,s):
    for i,x,y,w,d,n,mapped,z in RESIDENCE:
        origin="w"+str(mapped) if mapped else "2024 guide · approximate location"
        key=c.group(f"home{i:02}","学生公寓 · "+str(i)+" 幢",ref=origin,xy=(x,y),
                    confidence="estimate" if mapped else "provisional")
        height=3.22
        a=0
        wing(c,key,x,y,z,w,d,n,"neutral",h=height,mat="porcelain",
             bay=3.65,roof="flat",sides=(0,2),angle=a)
        p=c.part(key,"stairwell")
        for side in (-1,1):
            with p.at(x,y,z,a),p.at(w*.5*side,0,0,side*pi/2):
                p.box(0,-.2,height*n/2,4.2,.6,height*n+.39,"sand")
                for k in range(n):
                    p.wall(0,-.525,.9+height*k,2.08,1.51,"pane2")
                    for t in (-1,1):p.wall(t*(d*.42),-.082,1.4+height*k,1.17,1.6,"pane3")
                if side==(1 if x<-650 else -1):
                    offset=d*.374
                    p.box(offset,-.3,10.87,1.71,.69,1.71,"tile")
                    sign(p,str(i),offset,-.69,10.85,.831,"white",spacing=.62)
        s.free(x,y,w+6,d+3,a)
    from jinling import houses
    houses(c,s)
    import four_wings
    four_wings.build(c,s)
    s.road("公寓西口",[(-772,145),(-771,184),(-647,184)],4.7,"service")


def food(c,s):
    from refectory import refectory
    refectory(c,s)
    import bath_lane,bath_body
    bath_lane.build(c,s)
    bath_body.build(c,s)
    import seven_house
    seven_house.build(c,s)
    s.free(-445,-178,41,13)
    import seven_steps
    seven_steps.build(c,s)


def clinic(c,s):
    import clinic_yard
    clinic_yard.build(c,s)
    from west_court import build as xiping
    from south_two import build as secondary_gate
    xiping(c,s)
    secondary_gate(c,s)


def atelier(c,s):
    from artcourt import precinct
    precinct(c,s)
    key=c.group("nursery","实训大棚",ref="w593198425",xy=(-453,-350))
    p=c.part(key,"hotbeds")
    for j in range(6):
        x=-480+j*10.86
        p.box(x,-350,1.12,10.61,30.11,3.48,"frost")
        pitch_roof(p,p,x,-350,2.89,10.84,30.47,1.79,"sky_glass")
        for k in range(12):
            y=-365+2.69*k
            for i in (-1,1):
                p.tube((x+i*5.39,y,2.9),(x,y,4.7),.08,"metal",5)
                p.box(x+i*5.32,y,1.21,.085,.12,3.39,"metal")
    c.obstacle(key,-453,-350,66,31,-.3,5.1)
    s.hard(-453,-371,67,7)


def neighborhoods(c,s):
    dorms(c,s)
    food(c,s)
    clinic(c,s)
    atelier(c,s)
