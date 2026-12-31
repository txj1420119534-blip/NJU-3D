"""One photographed row with a planted margin toward the water.

Instances retain their roots as local origins. The streetlight has a
continuous curved arm. Other repetitions and all colours are estimates.
"""
from math import cos,pi,sin,tau
from random import Random

from rowtree import tree
import motor
import yun_lane as a
import yun_trees as b

LEAVES="yunAvenue"
POLES="yunPoles"


def lamp(p):
    p.box(0.,0.,-.078,.413,.424,.371,"concrete")
    p.box(0.,0.,.123,.282,.284,.062,"metal")
    for u in (-.099,.099):
        for v in (-.099,.099):p.cyl(u,v,.131,.019,.062,"iron",6)
    h=b.SHOULDER
    p.cyl(.0,.0,.137,.117,.484,"canopy_slip",12)
    p.tube((.0,.0,.447),(.0,.0,h),.086,"yun_pale",12,end=.05)
    for t in (.538,1.518):
        p.cyl(.0,.0,t,.092,.044,"chrome",12)
    r=b.BEND
    start=(.0,.0,h)
    for j in range(9):
        angle=(j+1)*pi/18
        end=(r-r*cos(angle),.0,h+(b.TOP-h)*sin(angle))
        p.tube(start,end,.049,"yun_pale",9,end=.048)
        start=end
    p.tube(start,(b.REACH-.104,.0,b.TOP),.051,"brushed",9)
    p.oval(b.REACH,.0,b.TOP-.026,.214,.106,.063,"brushed",10,5)
    p.oval(b.REACH,.0,b.TOP-.079,.181,.084,.038,"beam",10,5)


def street(c,s):
    p=c.group(POLES,"金陵大道 · 弯臂路灯","prop",
              "VR 3-04 F · first station only",b.FOOT,"illustration")
    piece=c.part(p,"arc")
    lamp(piece)
    for x,y,t in b.posts():
        h=s.z(x,y)
        c.instance(piece,x,y,h,t)
        c.obstacle(p,x,y,.254,.264,h-.183,b.TOP+.21)
    key=c.group("yunSaloon","金陵大道 · 西侧小车","prop",
                "VR 3-04 F · temporary occupancy",(-657.62,120.91),"illustration")
    motor.on_slope(c,key,s,[(*a.side(*b.CAR,2.03),"car_blue")],a.OFFSET)


def rooted(c,s,key,p,x,y,k,az,r):
    z=s.z(x,y)
    c.instance(p,x,y,z,az,k)
    c.obstacle(key,x,y,2*r*k,2*r*k,z-.22,3.48*k+.536)


def roadside(c,s):
    key=c.group(LEAVES,"金陵大道 · 西侧白刷树列","veg",
                "VR 2-17 R / 3-04 F · 16 trunk marks",(-658.51,124.01),
                "approximate, stems and interpolation separate")
    trees=[]
    for i in (0,1):
        p=c.part(key,"wash_"+str(i))
        tree(p,Random(54103+i),2*i)
        # Keep foliage above the bushed edge, shading the pavement
        # without projecting low branches into passing vehicles.
        p.vertices[:]=[(x*.902,y*.917,z+.429*min(1.,max(0.,(z-1.23)/1.127)))
                       for x,y,z in p.vertices]
        trees.append(p)
    r=Random(54108)
    for j,spec in enumerate(b.VALUES+b.INTERPOLATED):
        # Preserve the remaining scales and random rotations when the
        # infill at the northern path to house 25 is omitted.
        if j==len(b.VALUES):r.random()
        if j>=len(b.VALUES):j+=1
        x,y,k=b.pose(*spec)
        rooted(c,s,key,trees[(j+j//3)%2],x,y,k,r.random()*tau,.249)
    c.camera("JinRow","金陵大道 · 树下北向",(-658.371,106.144,4.341),
             (-656.063,133.354,6.013),30)
    c.camera("JinCoach","金陵大道 · 路灯回望",(-644.319,135.068,4.531),
             (-646.361,123.771,5.211),26)
    c.camera("JinLamp","金陵大道 · 白色弯臂",(-651.376,118.672,4.368),
             (-643.561,127.15,6.065),23)


def build(c,s):
    street(c,s)
    roadside(c,s)
