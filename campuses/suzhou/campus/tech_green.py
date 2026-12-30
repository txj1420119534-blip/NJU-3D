"""Northern stair and garden of building 21. M1 diagram, G18 for rise.

The flight count, side landings, planting, underside and all fittings
are estimates. Keep the undercroft open to cross at field level.
"""
from math import pi
from tech import part,BASE,PITCH,Y0,Y1,GAP
from geometry import ring

START=104.153
WIDTH=15.55
RUN=5.732
REST=2.126
FLIGHTS=3
COUNT=14
BEG=-.022
RISE=(BASE-BEG)/FLIGHTS
END=START-RUN*FLIGHTS-REST*(FLIGHTS-1)


# G18 puts the entrance one course above the visible podium joint.
PLAZA=BASE+PITCH
UP=15
UPRUN=4.431
UPREST=1.469
FIRST=END-1.527
LAST=FIRST-2*UPRUN-UPREST


def stairs(m,park):
    m.slab('walk',-12.126,START,12.126,START+3.383,-.138,BEG)
    for j in range(FLIGHTS):
        y=START-(RUN+REST)*j
        z=BEG+j*RISE
        m.stair('step',0.,y,z,RUN,WIDTH,RISE,COUNT,-pi/2,'base')
        D=y-RUN
        h=z+RISE
        if j<FLIGHTS-1:
            m.slab('step',-WIDTH*.5,D-REST,WIDTH*.5,D,-.147,h)
        for i in (-1,1):
            x=i*(WIDTH*.5-.236)
            m.rail((x,y,z+.089),(x,D,h+.089),.964,1.306,'steel')
            if j<FLIGHTS-1:m.rail((x,D,h+.089),(x,D-REST,h+.089),.964,1.319,'steel')
            for k in range(7):
                t=y-RUN*k/7
                h0=z+RISE*(k+1)/7
                m.slab('stone',WIDTH*.5*i,t,12.126*i,t-RUN/7,-.138,h0+.37)
                m.slab('lawn',7.956*i,t,11.966*i,t-RUN/7,h0+.362,h0+.429)
                for lane in range(3):
                    park.local(m,'shrub',i*(8.598+1.232*lane),t-.446,h0+.424,
                               k+j*.35,k=.834,conf=3 if lane else 4)
            if j<FLIGHTS-1:
                m.slab('stone',WIDTH*.5*i,D,12.126*i,D-REST,-.127,h+.37)
                m.slab('lawn',7.958*i,D,11.963*i,D-REST,h+.36,h+.427)
                for lane in range(3):
                    park.local(m,'shrub',i*(8.594+1.281*lane),D-1.142,h+.42,.056*j,k=.991,conf=3)
            for k in range(4):
                t=y-k*RUN/4
                h0=z+(k+1)*RISE/4
                edge=19.411+i*.24+.685*k+1.203*j
                m.slab('stone',12.126*i,t,edge*i,t-RUN/4,-.103,h0-.084)
                m.slab('fern',12.135*i,t-.022,(edge-.061)*i,t-RUN/4+.022,h0-.094,h0+.052)
            if j<FLIGHTS-1:
                m.slab('lawn',12.126*i,D,(21.431+1.221*j)*i,D-REST,-.144,h+.061)
    # Back slab behind the last riser, and flanking terraces.
    m.slab('step',-23.82,Y1,23.82,END,BASE-.59,BASE)
    for i in (-1,1):
        m.slab('slate',11.98*i,Y1,23.82*i,END,-.148,BASE-.571)
        m.slab('grass_dark',23.74*i,Y1+.047,39.89*i,Y1+9.34,-.147,1.897)
        m.slab('lawn',23.98*i,Y1+.051,39.72*i,Y1+9.026,1.889,1.966)
        for j in range(6):
            x=23.77+j*2.543
            top=BASE-.791*(j+.629)
            m.slab('stone',i*x,Y1+.07,i*(x+2.541),Y1+5.874,-.157,top)
            m.slab('fern',i*(x+.063),Y1+.127,i*(x+2.451),Y1+5.732,top-.012,top+.077)
            for k in range(4):
                park.local(m,'shrub',i*(x+1.271),Y1+1.011+k*1.283,top+.073,
                           j*.461,k=.983,conf=1 if j%2 else 3)
        m.rail((23.64*i,Y1+.12,BASE),(23.64*i,END-.12,BASE),mat='iron',glass=True)
        m.rail((23.64*i,END-.12,BASE),(12.123*i,END-.12,BASE),mat='iron')



def upper(m,park):
    for j in range(2):
        y=FIRST-(UPRUN+UPREST)*j
        bottom=BASE+j*PITCH*.5
        h=bottom+PITCH*.5
        d=y-UPRUN
        m.stair('step',0.,y,bottom,UPRUN,22.886,PITCH*.5,UP,-pi/2,'stone')
        if not j:m.slab('step',-11.443,d-UPREST,11.443,d,BASE-.018,h)
        for side in (-1,1):
            x=11.166*side
            m.rail((x,y,bottom+.079),(x,d,h+.079),.986,1.352,'steel')
            if not j:m.rail((x,d,h+.079),(x,d-UPREST,h+.079),.986,1.421,'steel')
            for k in range(5):
                top=bottom+PITCH*(k+1)/10
                Y=y-k*UPRUN/5
                m.slab('stone',11.443*side,Y,15.991*side,Y-UPRUN/5,
                       BASE-.018,top+.313)
                m.slab('grass_dark',11.601*side,Y,15.882*side,Y-UPRUN/5,
                       top+.307,top+.379)
                for line in range(2):
                    park.local(m,'shrub',side*(12.647+line*2.022),Y-.472,top+.378,
                               .167*k,k=1.079,conf=1 if k%2 else 4)
            if not j:m.slab('stone',11.443*side,d-UPREST,15.991*side,d,BASE-.012,h+.313)
    m.slab('titanium',-15.99,LAST,15.99,Y1,-.039,BASE)
    # The side walls return on a diagonal to the C/D corners.
    for j in (-1,1):
        for k in range(7):
            y=FIRST-1.168*k
            z=BASE+.671*(k+1)
            m.slab('stone',15.988*j,y,16.428*j,y-1.168,BASE-.031,z)


def deck(s,park):
    m=part(s,'platform','北入口大阶、栽植台与底层通道')
    stairs(m,park)
    upper(m,park)
    r=GAP*.5
    m.slab('walk',-r,Y0,r,LAST,PLAZA-.643,PLAZA)
    m.slab('titanium',-r,Y0,r,Y0+.237,PLAZA-.73,PLAZA-.118)
    m.slab('terrazzo',-r,Y0,r,Y1,-.115,.051)
    # A longitudinal aisle and three cross aisles frame the polygonal beds.
    h=part(s,'terrace','平台庭园、连椅与庭灯',level=1)
    for i in (-1,1):
        for j in range(6):
            y=Y0+3.102+j*10.193
            m.box('titanium',i*8.203,y,PLAZA*.5,.658,.666,PLAZA-.12)
            m.box('carbon',i*8.203,y,PLAZA-.985,.871,1.164,.715)
            h.box('opal',i*5.395,y,PLAZA-.69,1.278,.192,.051)
        for j in range(3):
            y=Y0+8.91+j*19.646
            m.slab('stone',i*9.613,y-6.593,i*13.738,y+6.583,PLAZA-.018,PLAZA+.424)
            m.slab('fern',i*9.76,y-6.464,i*13.567,y+6.37,PLAZA+.413,PLAZA+.512)
            for k in (-1,1):
                park.local(m,'tree',i*11.578,y+3.607*k,PLAZA+.501,j*.399,
                           conf=(j+k+1)%4,mode='sapling',k=.712)
                for n in range(3):
                    park.local(m,'shrub',i*10.65,y+k*(2.261+n*1.446),PLAZA+.511,
                               j*.316,conf=1 if n else 3,k=.803)
            for k in (-1,1):
                h.box('cedar',i*9.431,y+1.885*k,PLAZA+.441,.617,3.479,.079)
            if i==1:
                m.prism('stone',ring(0.,y,5.762,5.152,6),PLAZA-.013,PLAZA+.263)
                m.prism('lawn',ring(0.,y,5.595,4.967,6),PLAZA+.262,PLAZA+.312)
        for y in (Y0+17.3,Y0+38.01,Y0+53.914):
            # The last bay abuts the stair. Stop beside the planter
            # instead of hiding the entire lamp base in its soil.
            park.local(h,'light',i*(14.115 if y>Y0+50 else 11.774),y,PLAZA,0.,k=.851)
        park.local(h,'human',i*7.467,58.337+i*.31,PLAZA,-1.692,conf=2 if i>0 else 1)
        m.rail((i*3.005,Y0+.142,PLAZA),(i*15.677,Y0+.142,PLAZA),mat='steel',glass=True)
    s.meta['tech_steps']=dict(first=START,last=LAST,rise=PLAZA-BEG,
                              riser=(RISE/COUNT,PITCH/(2*UP)),tread=(RUN/COUNT,UPRUN/UP),
                              flights=FLIGHTS+2,steps=COUNT*FLIGHTS+2*UP)
