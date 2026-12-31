"""Hill stair with fitted risers, handrails and the lower service court."""
from random import Random

import numpy as np
from shapely import Polygon
from ribbons import cover
import seven as b
import seven_rise as r
from seven_rise import (point,local,TRACE,PAD,TOP,BASE,RAIL,WIDTH,
                        X,Y,YAW,MEET,SEAM,STEP_GROUP as KEY)

HALF=WIDTH/2.


def court(c,s):
    # The field on the far side of the parking bays stays grass.
    # At the bend the paving turns towards the foot of the stair.
    local_edge=[(-12.161,-19.361),(-11.693,-8.894),(-11.614,-5.39),
                (-12.249,-.326),(-12.451,2.91),(-12.702,8.802),
                (-12.875,14.567),(-12.491,19.1),(-12.259,21.891)]
    edge=[b.world(*q) for q in local_edge]
    outline=[*edge,point(-1.683,-HALF),point(.002,-HALF),point(.002,HALF),
             point(-3.763,HALF),b.world(-6.95,31.),b.world(1.436,30.501),b.world(3.56,23.5),
             b.world(9.,8.34),b.world(31.711,3.28),b.world(44.17,9.51),
             b.world(49.765,8.02),b.world(49.765,-18.66)]
    shape=Polygon(outline)
    if not shape.is_valid:raise ValueError("Invalid apron")
    p=c.part(KEY,"court")
    def low(xy,z):
        u,v=local(xy[:,0],xy[:,1])
        a=np.clip((u+3.56)/3.56,0.,1.)*np.clip((HALF+1.162-abs(v))/1.162,0.,1.)
        return z+a*(BASE-z)
    cover(s,p,shape,"concrete",r.APRON,adjust=low)


def paving(c,s):
    """Continuous stone treads with joint marks and non-slip grooves."""
    p=c.part(KEY,"steps")
    top=c.part(KEY,"granite")
    seams=c.part(KEY,"cuts",1)
    q=Random(23731)
    with p.at(X,Y,0.,YAW),top.at(X,Y,0.,YAW),seams.at(X,Y,0.,YAW):
        for i,a,z in TRACE:
            d=TRACE[i+1][1] if i<32 else PAD
            ground=min(s.z(*point(t,e)) for t in (a,(a+d)/2.,d) for e in (-HALF,0.,HALF))
            p.block(a+.027,d,-HALF+.024,HALF-.024,min(z-.207,ground-.319),z-.084,"flag_dusk")
            p.block(a+.008,d-.003,-HALF+.022,HALF-.022,z-.172,z-.041,"aggregate")
            # The fitted station is the upper front corner of the slab.
            p.block(a,d,-HALF,HALF,z-.068,z,"granite")
            if i==32:continue
            width=d-a
            rows=max(1,round(width/.535))
            for col in range(6):
                lo=-HALF+col*WIDTH/6.
                hi=lo+WIDTH/6.
                mat=q.choice(["ash2","ash3","ash1","ash2","ash1"])
                for j in range(rows):
                    start=a+width*j/rows
                    finish=a+width*(j+1)/rows
                    top.block(start+.003,finish-.003,lo+.003,hi-.003,z-.015,z+.0018,mat)
                if col:seams.top((a+d)*.5,lo,z+.0022,width-.009,.007,"seam")
            for j in range(1,rows):
                seams.top(a+width*j/rows,0,z+.0022,.006,WIDTH-.012,"seam")
            for u in (.033,.055):
                seams.top(a+u,0,z+.0029,.007,WIDTH-.375,"seam")
            for side in (-1,1):
                p.box((a+d)*.5,side*(HALF-.129),z+.046,width,.254,.092,"concrete")
                top.box((a+d)*.5,side*(HALF-.129),z+.094,width-.006,.253,.018,"granite")


def crown(c):
    """2-10 right. Small stones, narrow cross path and one returning rail."""
    from math import pi,cos,sin,tau
    p=c.part(KEY,"pebble_bed")
    inlay=c.part(KEY,"inlay",1)
    rail=c.part(KEY,"landing_rail")
    y=-HALF+.144
    start=r.END+.036
    end=r.END+r.RETURN
    with p.at(X,Y,TOP,YAW),inlay.at(X,Y,TOP,YAW),rail.at(X,Y,TOP,YAW):
        lo,hi=y+.129,y+3.074
        p.block(r.END+.004,PAD-.004,lo,hi,-.017,.0013,"pebble_path")
        # Uneven edges, in staggered courses. A shallow crown gives each
        # pebble a highlight while keeping the near-flat walking surface.
        rng=Random(5025843)
        for i in range(69):
            u=r.END+.046+(PAD-r.END-.092)*i/68
            for j in range(41):
                x=u+rng.uniform(-.003,.003)
                d=lo+.045+(hi-lo-.123)*(j+(i%2)*.452)/40+rng.uniform(-.004,.004)
                a=rng.uniform(0.,tau)
                size=rng.uniform(.024,.034)
                tone=rng.choice(("granite_wet","stone","marble_cap","pale","aggregate",
                                 "ash2","pearl","slate","white_tile","terrazzo"))
                e=[]
                for k in range(7):
                    t=a+tau*k/7
                    w=size*rng.uniform(.895,1.076)
                    e.append((x+w*cos(t),d+w*1.043*sin(t),.00146))
                inlay.add([*e,(x,d,rng.uniform(.0025,.00297))],
                          [(k,(k+1)%7,7) for k in range(7)],tone)
        # The return curls away from the top step. The panel ends at
        # the penultimate post, short of the round nose of the handrail.
        z=RAIL
        bend=.124
        panel=end-.271
        rail.tube((start,y,z),(end-bend,y,z),.031,"chrome",10)
        last=end-bend,y,z
        for a in np.linspace(0.,pi/2.,8)[1:]:
            pt=end-bend+bend*sin(a),y,z-bend+bend*cos(a)
            rail.tube(last,pt,.031,"chrome",10)
            last=pt
        rail.cyl(end,y,-.011,.031,z-bend+.016,"chrome",10)
        for off in (.163,z-.147):
            rail.tube((start,y,off),(panel,y,off),.016,"chrome",8)
        for i in range(1,27):
            x=start+(panel-start)*i/26
            if i in (11,26):
                rail.cyl(x,y,-.014,.026,z+.015,"chrome",9)
                rail.cyl(x,y,.001,.052,.023,"chrome_edge",9)
            else:inlay.cyl(x,y,.164,.009,z-.311,"metal",6)
        c.obstacle(KEY,*point((start+end)/2.,y),end-start,.14,TOP-.093,z+.129,YAW)


def rail(c):
    p=c.part(KEY,"handrail")
    f=c.part(KEY,"balusters",1)
    ends=[(TRACE[i][1]+.036,TRACE[i][2]) for i in (0,10,11,21,22,32)]
    with p.at(X,Y,0.,YAW),f.at(X,Y,0.,YAW):
        for side in (-1,1):
            d=side*(HALF-.144)
            runs=ends if side<0 else ends[:4]
            for j,(a,z) in enumerate(runs):
                if not j:continue
                u,k=ends[j-1]
                n=3 if j%2 else 2
                for off,radius in ((RAIL,.031),(.228,.017),(RAIL-.104,.013)):
                    p.tube((u,d,k+off),(a,d,z+off),radius,"chrome",10 if radius>.02 else 7)
                for m in range(n+int(j==len(runs)-1)):
                    x=u+(a-u)*m/n
                    low=r.profile(x)+(.103 if x<r.END else .001)
                    high=k+(z-k)*m/n+RAIL
                    p.cyl(x,d,low-.004,.027,high-low+.009,"chrome",8)
                    f.cyl(x,d,low+.001,.056,.019,"chrome_edge",9)
                    f.cyl(x,d,high-.024,.032,.036,"brushed",9)
                for m in range(1,8*n):
                    if not m%8:continue
                    x=u+(a-u)*m/(8*n)
                    z0=k+(z-k)*m/(8*n)
                    f.cyl(x,d,z0+.227,.0089,RAIL-.33,"metal",6)
                c.obstacle(KEY,*point((a+u)*.5,d),a-u,.138,k-.249,z-k+RAIL+.274,YAW)


def cross(c,s):
    """Two visible arms of a path at right angles to the landing."""
    from seven_rise import SIDE,CROSS_MIN,CROSS_MAX
    p=c.part(KEY,"flagstones")
    rng=Random(506411)
    for k,end in enumerate(SIDE):
        sign=(-1.,1.)[k]
        def grade(xy,z):
            t,d=local(*xy.T)
            a=np.clip((t-PAD)/(SEAM-PAD),0.,1.)
            later=np.clip((abs(d)-HALF)/(end-HALF),0.,1.)
            x,y=point(PAD,sign*HALF)
            h=TOP+a*(s.z(x,y)+.089-TOP)
            return h+(z-h)*later
        def base(xy,z):return grade(xy,z)-.0047
        n=round((end-HALF)/.612)
        for i in range(n):
            a=HALF+(end-HALF)*i/n
            b=HALF+(end-HALF)*(i+1)/n
            cover(s,p,r.strip(CROSS_MIN,CROSS_MAX,sign*a,sign*b),
                  "aggregate",.094,False,adjust=base)
            mat=rng.choice(("ash1","ash3","stone","whitewash","terrazzo"))
            cover(s,p,r.strip(CROSS_MIN,CROSS_MAX,sign*(a+.002),sign*(b-.002)),
                  mat,.094,True,adjust=grade)


def link(c,s):
    """Meet the graded crest beside the stripe, without a threshold."""
    p=c.part(KEY,"link")
    def adjust(xy,z):
        t,v=local(*xy.T)
        a=np.clip((t-PAD)/(SEAM-PAD),0.,1.)
        return TOP+a*(z-TOP)
    # Insert cross joints at the change of grade and along the link.
    edges=[PAD,r.CROSS_MAX,*np.linspace(PAD,SEAM,9)[1:],MEET]
    for a,d in zip(edges,edges[1:]):
        cover(s,p,r.span(a,d),"concrete",.089,False,adjust=adjust)
    # Stop short of the actual carriageway on both sides of the path.
    q=c.part(KEY,"retaining")
    for side in (-1,1):
        y=HALF*side
        station=np.linspace(r.CROSS_MAX+.104,MEET-4.175,29)
        last=None
        for t in station:
            x,v=point(t,y)
            ground=s.z(x,v)
            z=float(adjust(np.array([[x,v]]),np.array([ground+.089]))[0])
            with q.at(X,Y,0.,YAW):
                if last:
                    a,h,f=last
                    q.block(a,t,y-.068,y+.068,min(f,ground)-.168,min(h,z)-.015,"foundation")
                    q.tube((a,y,h+.012),(t,y,z+.012),.058,"granite",8)
            last=t,z,ground


def cameras(c,s):
    def cam(name,title,t,u,t1,u1,h,lens=24.,z=None):
        x,y=point(t,u)
        if z is None:z=r.height(x,y,s.z(x,y))
        c.camera(name,title,(x,y,z+1.66),(*point(t1,u1),h),lens)
    cam("SevenRise","原七食堂 · 望东坡",-5.343,.27,10.473,-.04,7.28,22.)
    cam("SevenMiddle","东坡 · 中间平台",5.182,-.37,16.478,.27,8.61,21.)
    cam("SevenDrop","东坡 · 从上平台望回",r.END+1.031,.289,-8.3,.24,3.065,22.)
    cam("SevenReturn","东坡 · 林下接路",r.END+3.934,-.51,r.MEET+2.,-.06,8.573,24.)
    cam("SevenWall","东坡 · 护栏侧面",7.38,-19.377,7.45,.15,6.022,31.,9.391)
    cam("SevenUpper","东坡 · 与上方车道",-18.675,-47.293,15.464,-.707,6.06,41.,60.65)


def build(c,s):
    c.group(KEY,"原七食堂 · 前场与东坡","prop","VR 2-17 / 2-18 / 2",point(r.END*.5))
    court(c,s)
    paving(c,s)
    rail(c)
    crown(c)
    cross(c,s)
    link(c,s)
    import seven_bank
    seven_bank.build(c,s)
    cameras(c,s)
    c.seven_rise=r.metadata()
    import seven_court
    seven_court.build(c,s)
    import seven_terrace
    seven_terrace.build(c,s)
