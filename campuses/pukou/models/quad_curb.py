"""Reversible street furniture below the western edge of the 1-07 panorama."""
from math import atan,cos,pi,sin
from random import Random

from bike_street import bicycle
from masonry import condenser
from motor import on_slope
from star_verge import lamp
from quad_site import WALK,Z,SLAB
import humanities as h

KEY="quadStreet"
PARK="quadWest"
# Glare obscures the lamps near the gate. Keep those beside the curb
# and clear of the measured width of both walks.
SIDE_LAMPS=((-8.361,1.128),(-8.219,14.698),(-8.313,24.583),(-8.316,39.027),
            (-3.41,-10.947),(.404,-10.91),(17.591,-11.028),
            (28.736,-11.077),(55.316,-11.134),(71.398,-10.953),(85.907,-10.867))
PAVEMENT=((89.594,-9.716),(90.422,-1.941),(89.992,10.623),(90.245,21.818),(90.272,38.301),(89.683,47.219))
CAR_ROWS=(1,7,9,11,12,15,16,17,18,20,21,22,24)


def lamps(c,s):
    p=c.part(KEY,"glassHead")
    lamp(p)
    for u,v in (*SIDE_LAMPS,*PAVEMENT):
        x,y=h.at(u,v)
        z=s.z(x,y)+(WALK if (u,v) in PAVEMENT else 0.)
        c.instance(p,x,y,z,h.TURN,1.)
        c.obstacle(KEY,x,y,.328,.328,z-.18,3.945,h.TURN)
    # Condenser on a concrete pad against the east glass. Do not copy
    # it to hundreds of upper windows where 1-03 shows unbroken stone.
    p=c.part(KEY,"box")
    x,y=h.at(h.LENGTH+h.PROJECT,3.258)
    z=s.z(x,y)
    with p.at(x,y,z,h.TURN+pi*.5):
        p.box(0.,-.377,.033,1.286,.778,.211,"quad_ash")
        with p.at(0.,.002,.198):condenser(p)
    c.obstacle(KEY,*h.at(h.LENGTH+h.PROJECT+.402,3.258),.797,1.295,z-.094,1.071,h.TURN)


def cycles(c,s):
    # A sparse rank on the south and a short row north of the east
    # doorway. Keep a gap for a person at either end of the stand.
    rng=Random(74334)
    racks={}
    def park(u,v,angle,finish,colour):
        a=h.TURN+angle
        x,y=h.at(u,v)
        size=rng.uniform(.942,1.012)
        d=.539*size
        back=s.z(x+d*sin(a),y-d*cos(a))
        nose=s.z(x-d*sin(a),y+d*cos(a))
        # Match both tyre contact points on the graded stand. The
        # variation in pitch is small enough to reuse quantised poses.
        slope=round(atan((nose-back)/(2*d))/.012)*.012
        key=(slope,colour)
        if key not in racks:
            p=c.part(KEY,"cycle"+str(len(racks)))
            bicycle(p,colour,slope)
            racks[key]=p
        z=.5*(back+nose)+finish
        c.instance(racks[key],x,y,z-.00223*size,a,size)
        c.obstacle(KEY,x,y,.487,1.708*size,z-.073,1.378*size,a)

    for i in range(36):
        if i in (5,14,16,17,23,26,27,30):continue
        x=24.554+i*.662
        v=-18.229+rng.uniform(-.213,.202)
        mat=rng.choice(("silver","teal","blue","yellow","silver","tread"))
        park(x,v,(-.129 if i%7 else pi)+rng.uniform(-.085,.098),SLAB,mat)
    for k in range(5):
        park(83.148+.657*k,32.593,.11+.031*k,Z,("teal","blue","silver")[k%3])
    p=c.part(KEY,"cycleStand")
    # A 42 x 22 pixel panel facing the approach from the east. Place
    # its foot in the grass behind the kerb, not in the bicycle slab.
    x,y=h.at(40.451,-20.705)
    z=s.z(x,y)
    with p.at(x,y,z,h.TURN+pi*.5):
        p.cyl(0.,.044,-.267,.032,2.361,"quad_hinge",10)
        p.box(0.,0.,1.996,.717,.037,.402,"quad_tin")
        p.box(0.,-.021,1.996,.699,.012,.382,"chalk")
        p.box(0.,-.029,1.996,.67,.011,.365,"blue")
        # A pictogram substitutes for lettering too small to transcribe.
        def ink(u,v):
            return (u,-.048,1.998+v)
        for x0 in (-.143,.143):
            def rim(k):
                a=k*pi/8.
                return ink(x0+.078*cos(a),-.043+.078*sin(a))
            for j in range(16):p.tube(rim(j),rim(j+1),.008,"chalk",6)
        a,b,c0,d,e=((-.143,-.043),(-.036,-.043),(-.095,.059),(.081,.059),(.143,-.043))
        for left,right in ((a,b),(b,c0),(c0,a),(c0,d),(b,d),((.059,.12),e),
                           ((.059,.12),(.124,.12)),(c0,(-.109,.092)),
                           ((-.14,.092),(-.077,.092))):
            p.tube(ink(*left),ink(*right),.009,"chalk",6)
    c.obstacle(KEY,x,y,.183,.167,z-.13,2.426,h.TURN)


def traffic(c,s):
    # Treat parked cars as time-dependent props. The lane to the
    # northeast door must stay clear along its full centre line.
    def pose(u,v,yaw,paint):
        return *h.at(u,v),h.TURN+yaw,paint
    on_slope(c,KEY,s,[
        pose(-10.31,2.183,pi-.021,"car_gray"),pose(-10.224,18.357,pi+.014,"car_blue"),
        pose(86.615,28.274,-pi/2+.047,"car_blue")],Z)
    # The separate parking field is raised on the other side of the lane.
    c.group(PARK,"文科综合楼 · 西停车带","prop","VR 1-09 · illustrative cars",h.at(-17.917,16.))
    paints=("car_gray","white","rail","car_blue","car_green","white","car_gray","quad_tin")
    places=[pose(-17.923,-21.476+2.71*j,pi*.5*(1 if i%5 else -1),
                 paints[i%len(paints)]) for i,j in enumerate(CAR_ROWS)]
    on_slope(c,PARK,s,places,SLAB,tall=(1,4,7,9))


def build(c,s):
    c.group(KEY,"文科综合楼 · 路灯与停车","prop","VR 1-03 / 07 / 08 / 09",h.at(36.,-18.))
    lamps(c,s)
    cycles(c,s)
    traffic(c,s)
