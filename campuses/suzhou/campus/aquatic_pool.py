"""Hypothetical 50 x 25 m competition tank and its deck equipment."""
from math import pi,sin,cos
from aquatic_frame import FLOOR,PIT,WATER,part

LANES=10
BAY=2.5
A=25.
B=12.5


def patch(p,tone,u,v,U,V):
    p.poly(tone,[(u,v,WATER),(U,v,WATER),(U,V,WATER),(u,V,WATER)])


def tank(s):
    p=part(s,'pool_tank','池壁、压顶和池底')
    q=part(s,'pool_water','水面与泳道带')
    p.slab('lagoon',-A-.237,-B-.237,A+.237,B+.237,PIT-.234,PIT)
    for sign in (-1,1):
        x=sign*A
        y=sign*B
        p.slab('lagoon',x,-B,x+sign*.215,B,PIT-.01,FLOOR-.038)
        p.slab('lagoon',-A-.215,y,A+.215,y+sign*.215,PIT-.01,FLOOR-.038)
        p.box('pearl',0.,y+sign*.132,FLOOR-.008,2*A,.264,.051)
        p.box('pearl',x+sign*.132,0.,FLOOR-.008,.264,2*B+.528,.051)
        for i in range(4):
            d=.347+.059*i
            p.box('alloy' if i%2 else 'shell',0.,y+sign*d,FLOOR+.001,50.812,.054,.007)
            p.box('alloy' if i%2 else 'shell',x+sign*d,0.,FLOOR+.001,.054,25.644,.007)
        for j in range(50):
            p.box('alum',j-24.5,y+sign*.431,FLOOR+.005,.012,.26,.004)
    for i in range(LANES):
        y=(i+.5-LANES/2)*BAY
        p.box('net_floor',0.,y,PIT+.003,46.48,.222,.009)
        for sign in (-1,1):
            p.box('net_floor',sign*23.295,y,PIT+.003,.116,1.16,.009)
            p.box('net_floor',sign*(A-.009),y,-1.,.021,.222,1.624)
        # The strips at the water plane approximate the floor markings
        # for simple renderers. All patches are coplanar and disjoint.
        xs=(-A,-23.32,-23.13,23.13,23.32,A)
        for j,(a,b) in enumerate(zip(xs,xs[1:])):
            if j in (0,4):
                patch(q,'indoor_pool',a,y-1.25,b,y+1.25)
            else:
                w=.558 if j!=2 else .096
                patch(q,'indoor_pool',a,y-1.25,b,y-w)
                patch(q,'lane_depth',a,y-w,b,y+w)
                patch(q,'indoor_pool',a,y+w,b,y+1.25)


def ropes(s):
    p=part(s,'pool_lines','分道线和仰泳旗')
    for i in range(1,LANES):
        y=(i-LANES/2)*BAY
        c='pool_gold' if i in (4,5,6) else ('pool_green' if i in (1,9) else 'lane_blue')
        p.tube('ivory',(-25.,y,WATER),(25.,y,WATER),.047,n=8)
        for j in range(100):
            x=(j-49.5)*.5
            tone='cherry' if abs(x)>20. else c
            if abs(x) in (10.25,.25):tone='coalbrick'
            p.tube(tone,(x-.221,y,WATER),(x+.221,y,WATER),.077,n=8)
    for x in (-20.,20.):
        for y in (-12.874,12.874):
            p.cylinder('alum',x,y,FLOOR,2.623,.049,10)
        p.tube('steel',(x,-12.88,2.574),(x,12.88,2.574),.018,n=6)
        for j in range(52):
            y=(j-25.5)*.49
            p.poly('pearl' if j%2 else 'pool_cyan',[(x,y-.198,2.572),(x+.023,y,2.18),
                                                      (x,y+.198,2.572)])


def starts(s):
    p=part(s,'pool_start','出发台与池梯')
    for i in range(LANES):
        y=(i+.5-LANES/2)*BAY
        p.box('alum',-25.541,y,.092,.686,.66,.134)
        p.box('ivory',-25.486,y,.317,.461,.524,.469)
        p.box('pool_cyan',-25.718,y,.331,.021,.506,.263)
        p.box('mist',-25.327,y,.543,.847,.688,.114)
        p.box('infield',-25.326,y,.614,.814,.664,.044)
        p.box('lane_blue',-25.599,y,.67,.2,.589,.124)
        p.box('steel',-24.934,y,.257,.05,.639,.053)
        for sign in (-1,1):
            v=y+sign*.277
            p.beam('alum',(-24.934,v,.257),(-25.199,v,.347),.043,.044)
    for x in (-17.5,17.5):
        for sign in (-1,1):
            y=sign*B
            for v in (x-.23,x+.23):
                p.cylinder('alum',v,y+sign*.42,FLOOR,.624,.032,10)
                p.cylinder('alum',v,y-sign*.19,-1.239,.624,.032,10)
                def point(j):
                    a=j*pi/12
                    return (v,y+sign*(.115+.305*cos(a)),.624+.305*sin(a))
                for i in range(12):
                    p.tube('alum',point(i),point(i+1),.033,n=8)
            for i in range(4):
                p.box('alum',x,y-sign*.19,-1.197+.31*i,.504,.1,.051)


def build(s):
    tank(s)
    ropes(s)
    starts(s)
