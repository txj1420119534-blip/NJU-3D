"""Two crossings in the lab district. Stair and lobby arrangements inferred."""
from math import pi
import shapely as sh
from two_frame import (part,INNER_N,INNER_S,NECK,ANNEX_X,FLOORS,
                       OVER,LIP,OUT,START,GOING,LANDING,ENDS)
from two_skin import ribbon

FLOOR=FLOORS[0]
RISE=(OVER-FLOOR)/2
HALF=1.164
LOW=FLOORS[2]


def step(p,x):
    for i in range(2):
        z=FLOOR+i*RISE
        a=START-i*(GOING+LANDING)
        _,b,h=p.stair('step',x,a,z,GOING,2*HALF,RISE,16,-pi/2,'two_joint',.246)
        if not i:
            p.slab('step',x-HALF,b,x+HALF,b-LANDING,h-.244,h)
        for u in (x-HALF+.091,x+HALF-.091):
            p.beam('slate',(u,a,z-.033),(u,b,h-.173),.176,.253)
            p.rail((u,a,z+.133),(u,b,h+.027),1.067,1.189,'steel')
            if not i:
                p.box('slate',u,b-.94,(FLOOR+h)/2,.306,.363,h-FLOOR)
                p.rail((u,b,h),(u,b-LANDING,h+.129),1.066,1.163,'steel')


def walkway(p):
    x=59.322
    p.slab('step',x,LIP,ANNEX_X+.02,OUT,OVER-.459,OVER)
    p.slab('lab_band',x,LIP,ANNEX_X+.02,OUT,OVER-.722,OVER-.455)
    for u in ENDS:
        step(p,u)
    for a,b,y in [(x,ENDS[0]-HALF+.091,LIP),(ENDS[0]+HALF-.091,ENDS[1]-HALF+.091,LIP),
                  (ENDS[1]+HALF-.091,ANNEX_X,LIP),(x,ANNEX_X,OUT)]:
        p.wall('lab_rib',(a,y),(b,y),OVER-.211,OVER+.486,.268)
        p.rail((a,y,OVER+.48),(b,y,OVER+.48),.781,1.582,'lab_cap',True)
    for u in (65.686,76.997):
        for y in (LIP-1.783,OUT+1.724):
            p.box('lab_band',u,y,2.417,.521,.791,5.131)
            p.box('slate',u,y,.394,.622,.877,.825)
        p.box('two_shade',u,(LIP+OUT)*.5,OVER-.772,.684,LIP-OUT,.419)
    for j in range(6):
        p.box('two_joint',70.491,OUT+.961+1.735*j,OVER-.765,19.332,.208,.237)


def median(p):
    # A short block between opposite inner facades as drawn on M2.
    x=122.218
    X=NECK
    y,Y=INNER_S,INNER_N
    p.slab('cloud',x,y,X,Y,LOW-.486,LOW)
    p.slab('inside',x,y,X,Y,LOW,FLOORS[4])
    p.slab('lab_band',x,y,X,Y,FLOORS[4]-.351,FLOORS[4]+.219)
    for u,sgn in [(x,-1),(X,1)]:
        a,b=(u,y),(u,Y)
        if sgn<0:a,b=b,a
        ribbon(p,a,b,first=2,end=4)
        for j in range(8):
            p.box('two_silver',u+.484*sgn,y+1.168+j*2.95,
                  (LOW+FLOORS[4])/2,.866,.147,FLOORS[4]-LOW+.441)
    for i in range(6):
        u=x+2.638+i*7.567
        for v in (y+3.562,Y-2.514):
            p.box('lab_band',u,v,LOW/2,.741,.85,LOW)
            p.box('two_slate',u,v,.389,.853,.942,.774)
        for j in (-1,1):
            p.box('alum',u+j*1.408,(Y+y)*.5,LOW-.631,.554,Y-y,.336)
            p.box('opal',u+j*1.408,(Y+y)*.5,LOW-.808,.16,Y-y,.049)


def build(s,q,park):
    p=part(s,'two_link','南端跨街桥与双梯')
    walkway(p)
    median(part(s,'two_centre','横街上层连体'))
    s.avoid(q,list(sh.box(60.97,OUT-1.614,ANNEX_X+.559,INNER_S).exterior.coords)[:-1])
    # The street stays open below the span. Both stairs are reachable
    # without walking in the road.
    for j,u in enumerate(ENDS):
        q.slab('walk',u-1.67,-313.221,u+1.669,-224.278,-.138,FLOOR)
        for k in range(5):
            q.box('base',u+1.413,-237.751-k*10.11,.024,.271,1.289,.009)
    q.inclined('walk',[(69.291,-225.79),(79.317,-225.79),(79.317,-222.71),(69.291,-222.71)],
               [.061,.045,.045,.061],.198)
    # Begin the fall at the outer edge of the flat apron. Starting four
    # metres earlier hid the first part of the incline beneath paving.
    q.inclined('walk',[(187.103,-225.79),(193.441,-225.79),(193.441,-222.71),(187.103,-222.71)],
               [.027,-.046,-.046,.027],.193)
    for i in range(2):
        x=94.+i*20.
        q.box('base',x,-232.271,.164,14.437,4.14,.331)
        q.box('lawn',x,-232.271,.337,13.977,3.814,.086)
        for j in range(3):
            park.local(q,'tree',x+(j-1)*5.337,-232.271,.376,.732*j,k=.851,conf=1+i)
            for k in range(3):
                park.local(q,'shrub',x+(j-1)*5.337+(k-1)*1.616,
                           -231.064,.374,.443*i,k=.782,conf=(i+k)%3)
