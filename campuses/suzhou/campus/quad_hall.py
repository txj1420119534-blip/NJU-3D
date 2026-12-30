"""Central through-route and upper crossing. Internal stair geometry inferred."""
from math import pi
import shapely as sh
from contour import extrude
from facade import glazed
from quadwall import pier
from quad_frame import (part,CORE,INNER,BRIDGE,LEVELS,DECK,EAVE,END_NORTH,
                        END_SOUTH,STAIR_X,START,RUN,N,LAND,LAST,STEP)

FLOOR=LEVELS[0]
CLEAR=2.567
FINISH=EAVE-.328
SPAN=1.566


def stair(p,sign):
    x=STAIR_X
    for i in range(4):
        y=sign*(START-i*(RUN+LAND))
        h=FLOOR+STEP*i
        _,b,z=p.stair('step',x,y,h,RUN,SPAN*2,STEP,N,-sign*pi/2,'lintel',.278)
        if i<3:
            p.slab('step',x-SPAN,b,x+SPAN,b-sign*LAND,z-.264,z)
            for a in (x-1.414,x+1.414):
                p.box('pearl',a,b-sign*.653,(z+FLOOR)/2,.144,.517,z-FLOOR)
        for a in (x-1.455,x+1.455):
            p.beam('lab_band',(a,y,h-.082),(a,b,z-.148),.215,.311)
            p.rail((a,y,h+.113),(a,b,z),1.059,1.173,'steel',True)
            if i<3:
                p.rail((a,b,z),(a,b-sign*LAND,z+.126),1.059,1.424,'steel',True)
    for k in (-1,1):
        a=x+k*(SPAN+.098)
        p.rail((a,sign*LAST,DECK),(a,sign*(START+.073),DECK),1.163,1.512,'steel',True)
    p.rail((x-SPAN-.098,sign*(START+.073),DECK),
           (x+SPAN+.098,sign*(START+.073),DECK),1.163,1.526,'steel',True)


def doors(p,y,outer):
    for side in (-1,1):
        a,b=(side*CLEAR,y),(side*CORE,y)
        glazed(p,a,b,FLOOR,DECK-.414,1.428,'veilglass','steel',cross=3)
        p.box('lab_band',side*(CLEAR+.138),y,2.132,.278,.468,4.281)
        p.box('lab_rib',side*(CLEAR+.491),y,1.363,.631,.186,2.634)
        p.box('light',side*(CLEAR+.49),y,2.491,.494,.21,.062)
    glazed(p,(-CLEAR,y),(CLEAR,y),3.882,DECK-.414,
           1.411,'veilglass','steel',cross=1)
    p.box('steel',0,y,3.854,CLEAR*2+.311,.674,.367)
    p.box('opal',0,y,3.656,CLEAR*2+.041,.438,.05)
    if outer:
        a,b=(CORE,y),(-CORE,y)
        if y<0:a,b=b,a
        pier(p,a,b,DECK-.504,FINISH,1.178)
        p.wall('pearl',a,b,FINISH-.04,EAVE+.147,.642)
        for z in LEVELS[2:]:
            p.wall('lab_mull',a,b,z-.357,z+.019,.678)
        p.box('opal',0,y,DECK-.63,9.114,.452,.104)


def gallery(p,sign,end):
    doors(p,sign*end,True)
    doors(p,sign*INNER,False)
    stair(p,sign)
    # Existing courtyard blocks close the two lateral walls of each lobby.
    for direction in [-1,1]:
        x=direction*(CORE-.134)
        p.wall('mist',(x,sign*INNER),(x,sign*end),FLOOR,FINISH,.289)
        for i in range(1,7):
            y=sign*(INNER+(end-INNER)*i/7)
            a=x-direction*.247
            p.box('lab_band',a,y,FINISH*.5,.351,.512,FINISH)
            if direction<0:
                p.box('oak',a+.233,y,3.286,.235,4.611,6.416)
                p.box('light',a+.365,y,4.187,.054,4.143,.066)
                p.box('steel',a+.539,y,.276,1.145,3.421,.241)
                p.box('cedar',a+.545,y,.462,1.171,3.492,.147)
            p.box('lab_rib',a,y,DECK+2.114,.586,4.272,3.98)
            for i in (-1,0,1):
                p.box('slate',a-direction*.339,y+1.239*i,DECK+2.1,.142,.096,4.031)


def bridge(p):
    # Golden-toned strips under the high span mark the north-south passage.
    for sign in (-1,1):
        x=BRIDGE*sign
        a,b=(x,-INNER),(x,INNER)
        if sign<0:a,b=b,a
        glazed(p,a,b,DECK-.611,FINISH,1.377,'veilglass','steel',cross=6)
        for j in range(21):
            y=INNER*(j/10-1)
            p.box('lab_band',x+.3*sign,y,(FINISH+DECK-.517)/2,.746,.245,FINISH-DECK+.546)
        for j in [-1,0,1,2,3]:
            z=DECK+j*4.7 if j>=0 else DECK-.588
            p.box('lab_band',x,0.,z-.143,1.033,2*INNER+.261,.381)
        for j in range(19):
            x=sign*(1.191+.817*j)
            p.box('teak' if j in (3,6,11) else 'pearl',x,0.,8.885,.385,2*INNER,.18)
            if j%5==0:p.box('opal',x,0.,8.781,.136,2*INNER-.499,.063)
        for j in (-1,1):
            p.box('base',sign*12.997,j*6.57,DECK+.147,2.976,4.144,.324)
            for k in range(8):
                p.box('oak',sign*12.997,j*6.57+(k-3.5)*.498,DECK+.385,3.097,.437,.16)


def build(s):
    from quad_roof import wells
    p=part(s,'quad_hall','两端门厅与跨街大厅')
    deck=sh.union_all([sh.box(-CORE,-END_SOUTH,CORE,END_NORTH),
                       sh.box(-BRIDGE,-INNER,BRIDGE,INNER)])
    top=deck.buffer(.094,join_style='mitre').difference(wells())
    extrude(p,'lab_band',top,FINISH-.32,FINISH+.019)
    for sign,end in ((1,END_NORTH),(-1,END_SOUTH)):
        void=sh.box(STAIR_X-SPAN-.032,sign*LAST,STAIR_X+SPAN+.032,sign*START)
        deck=deck.difference(void)
        gallery(p,sign,end)
    extrude(p,'terrazzo',deck,DECK-.564,DECK,base='mist',edge='lab_band')
    p.slab('terrazzo',-CORE,-END_SOUTH-.45,CORE,END_NORTH+.45,-.074,FLOOR)
    for axis in [-1.,1.]:
        x=axis*1.83
        p.box('lab_rib',x,0.,FLOOR+.002,.098,109.88,.004)
        p.box('steel',x,0.,DECK+.002,.072,109.88,.004)
        for j in range(13):
            y=-54.+8.72*j
            if abs(y)>INNER:
                p.box('opal',x,y,DECK-.606,.149,7.97,.089)
            p.box('opal',x,y,FINISH-.39,.31,6.653,.164)
    bridge(p)
