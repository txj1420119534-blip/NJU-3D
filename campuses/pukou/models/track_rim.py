"""East straight, northeast tiers and the low wall on the northwest curve.

The two outer arcs do not share a seating rake. All offsets are measured
in the stadium frame. The apron uses the same mitre and sampled vertices.
"""
from math import sin,cos,pi,asin,acos,radians

import fields as f
from crest import TIER as STEP,RISER as RISE,ROWS

THETA=acos(14.434/f.RIM)
WEST=pi-asin((f.NORTH-f.SPAN)/f.RIM)
END=-63.04


def chain(a,b,r,n):
    return [(r*cos(t),f.SPAN+r*sin(t)) for t in [a+(b-a)*i/n for i in range(n+1)]]


def east(offset):
    r=f.RIM+offset
    return chain(acos((f.EAST+offset)/r),THETA,r,64)


def west(offset):
    return chain(THETA,WEST,f.RIM+offset,108)


def front():
    return east(0)+west(0)[1:]


def edge(c,key,a,b,width,height,inside=0.):
    # Short boxes tangent to the arc, rather than the bounding box of
    # the crescent, which would block the running lanes.
    k=max(2,round((b-a)*f.RIM/3.92))
    r=f.RIM+width/2+inside
    for i in range(k):
        t=a+(i+.5)*(b-a)/k
        x,y=f.oval(r*cos(t),f.SPAN+r*sin(t))
        c.obstacle(key,x,y,width+.072,r*(b-a)/k+.11,f.Z,height,radians(f.AZ)+t)


def terrace(offset):
    return [(f.EAST+offset,END),*east(offset)]


def build(c,p,d,key):
    for i in range(ROWS):
        h=(i+1)*RISE
        u=i*STEP
        tone=("cinder","socle","socle","cinder","socle","socle","cinder")[i]
        p.prism(terrace(u)+terrace(u+STEP)[::-1],-.81,h,tone)
        d.prism(terrace(u+.002)+terrace(u+.083)[::-1],h-.048,h+.011,"aggregate")
        # A narrow line of slab joints visible from the upper promenade.
        for j in range(26):
            v=END+4.84*(j+1)
            d.top(f.EAST+u+.466,v,h+.005,.727,.022,"iron")
        for t in (.618,.687,.756,.825,.894,.963,1.032,1.101,1.17,1.239,1.308):
            r=f.RIM+u+.466
            with d.at(r*cos(t),f.SPAN+r*sin(t),h,t):
                d.top(0,0,.005,.727,.022,"iron")
    maxrise=RISE*ROWS
    length=f.JOIN-END
    x,y=f.oval(f.EAST+ROWS*STEP/2,END+length/2)
    c.obstacle(key,x,y,STEP*ROWS,length,f.Z,maxrise+.05,radians(f.AZ))
    edge(c,key,acos(f.EAST/f.RIM),THETA,STEP*ROWS,maxrise+.05)
    # The continuous pale edging ends well before the western tower.
    p.prism(west(0)+west(.36)[::-1],-.682,.378,"concrete")
    p.prism(west(-.016)+west(.377)[::-1],.378,.445,"pale")
    edge(c,key,THETA,WEST,.39,.445)
    for i in range(31):
        t=THETA+(WEST-THETA)*i/30
        r=f.RIM+.163
        with d.at(r*cos(t),f.SPAN+r*sin(t),.445,t):
            d.top(0,0,.003,.362,.026,"seam")
