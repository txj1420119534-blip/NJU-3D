"""The cross-connection, two scooped edges and planted foreground in M1/M2.

Two garden roofs have a flat link. At street level the aisle continues
through both wings. All unmarked roof construction is provisional.
"""
from math import pi,cos,sin,sqrt
from geometry import rect,ring,lerp
from facade import glazed
from tech import part,GAP,WIDTH,Y0
from tech_ab import A0,A1,AY,AX,B0,B1,BY,BX
from tech_green import PLAZA


MID=6.427
LIMIT=WIDTH+GAP*.5
SHOULDER=7.563
BRIDGE=3.086


def cut(x,side):
    d=x*side-44.87
    # Two alternating semicircular bites visible on the official plan.
    return side*(SHOULDER-4.792*sqrt(max(0.,1.-(d/8.346)**2)))


def plan():
    return sorted(set([-LIMIT,LIMIT,-3.33,3.33]+
        [side*x for side in (-1,1) for x in (11.147,19.06,27.031,33.774,57.751,64.182)]+
        [side*(44.87+8.346*cos(i*pi/18)) for side in (-1,1) for i in range(19)]))


def roof_strip(m,x,X,edge,side):
    y=edge(x,side)
    Y=edge(X,side)
    loop=[(x,0),(X,0),(X,Y),(x,y)]
    if side<0:loop.reverse()
    for z,mat in ((MID,'terrazzo'),(PLAZA,'walk')):
        m.prism(mat,loop,z-.527,z)
        a,b=(x,y),(X,Y)
        cap=.002 if z==PLAZA and side==1 and x<0 and X>0 else .188
        m.wall('cherry' if z==MID else 'carbon',a,b,z-.52,z+cap,.284,.032)
        m.wall('scarlet',a,b,z-.549,z-.478,.311,.034)
    if not (x<0 and X>0):
        a,b=(x,y-side*.323),(X,Y-side*.323)
        glazed(m,a,b,MID+.108,PLAZA-.511,1.511,'jade','iron',cross=0)
        if min(abs(X),abs(x))>19.2:
            n=max(1,int((X-x)/1.13))
            for k in range(n):
                u,v=lerp((x,y),(X,Y),(k+.5)/n)
                m.box('titanium',u,v+side*.163,(MID+PLAZA)*.5,.097,.439,PLAZA-MID-.127)
    else:
        m.box('alum',0.,side*SHOULDER,(MID+PLAZA)*.5,X-x,.194,PLAZA-MID)
    if side<0 or X<=-3.33 or x>=3.33:
        m.rail((x,y-.174*side,PLAZA),(X,Y-.174*side,PLAZA),1.177,1.596,'iron',True)
    if min(abs(x),abs(X))>9. and min(abs(y),abs(Y))>6.961:
        m.slab('stone',x,.721*y,X,.931*Y,PLAZA,PLAZA+.421)
        m.slab('fern',x+.044,.739*y,X-.044,.916*Y,PLAZA+.414,PLAZA+.483)


def crossing(s,park):
    m=part(s,'crossing','东西连廊 | 两处弧形退台及屋顶步道')
    xs=plan()
    m.slab('step',-80.781,-3.071,82.537,3.071,-.179,.047)
    for side in (-1,1):
        for x,X in zip(xs,xs[1:]):
            roof_strip(m,x,X,cut,side)
        for k in range(-8,9):
            if not k:continue
            x=8.194*k
            y=cut(x,side)
            A=(x,y-.717*side)
            m.box('titanium',*A,MID*.5,.563,.563,MID+.142)
            m.box('iron',*A,MID-.687,.718,.717,.776)
            if abs(y)>6.89 and abs(x)>10.:
                for j in (-1,1):
                    park.local(m,'shrub',x+j*1.169,side*6.247,PLAZA+.481,k*.413+j,
                               k=.789,conf=3 if k%2 else 1)
            m.box('opal',x,side*1.749,MID-.551,3.027,.115,.053)
    # Short projecting path to the north terrace. At grade a wide aisle
    # runs from the undercroft to the planted south approach.
    m.slab('step',-BRIDGE,SHOULDER,BRIDGE,Y0,PLAZA-.482,PLAZA)
    m.slab('step',-3.744,-13.677,3.744,Y0+.014,-.131,.05)
    for i in (-1,1):
        X=i*(BRIDGE-.131)
        m.rail((X,SHOULDER-.123,PLAZA),(X,Y0+.163,PLAZA),1.177,1.489,'iron',True)
        m.box('carbon',BRIDGE*i,(SHOULDER+Y0)*.5,PLAZA-.287,.109,Y0-SHOULDER,.51)
        m.box('cherry',BRIDGE*i,(SHOULDER+Y0)*.5,PLAZA-.481,.124,Y0-SHOULDER,.068)
    # Upper east return. The mapped enclosed walkway to the dining hall
    # connects to D, not to this exposed end of the transverse gallery.
    e=LIMIT-.114
    m.rail((e,-SHOULDER,PLAZA),(e,SHOULDER,PLAZA),1.177,1.556,'iron',True)
    glazed(m,(e,-SHOULDER+.267),(e,SHOULDER-.267),MID,PLAZA-.495,
           1.49,'jade','iron',cross=0)
    for i in (-1,1):
        glazed(m,(-e,i*3.654),(-e,i*(SHOULDER-.267)),MID,PLAZA-.495,1.29,'jade','iron')
    s.meta['tech_crossing']=dict(mid=MID,roof=PLAZA,notch_xy=(44.87,SHOULDER-4.792),
                                 bridge_clear=2*(BRIDGE-.163))


def southern_garden(s,park):
    m=part(s,'approach','南侧林荫步道与回车庭')
    m.slab('step',-3.797,-77.842,3.797,-13.651,-.146,.047)
    m.slab('walk',A1,-71.875,B0,-9.931,-.126,.024)
    for Y in (-70.351,-46.513,-21.729):
        m.slab('stone',A1,Y-2.172,B0,Y+2.172,.022,.039)
        for j in range(35):
            x=15.148-j*.861
            m.box('step',x,Y,.037,.816,3.886,.016)
    for x,y,door in ((AX,AY,-108.221),(BX,BY,-105.772)):
        m.slab('walk',x-3.366,door,x+3.384,y+.02,-.154,.04)
    for i in (-1,1):
        for a,b in ((-67.874,-49.117),(-43.824,-24.172),(-19.132,-11.034)):
            m.slab('stone',4.361*i,a,12.562*i,b,.01,.262)
            m.slab('grass_dark',4.484*i,a+.105,12.421*i,b-.099,.257,.322)
            for row in range(2):
                n=max(1,round((b-a)/6.37))
                for k in range(n):
                    x=i*(6.729+row*3.731)
                    y=a+(b-a)*(k+.5)/n
                    park.local(m,'tree',x,y,.318,(k+row+i)*1.632,k=.767+row*.114,
                               conf=(row+2*k+i)%4,mode='sapling' if not row else 0)
                    for j in (-1,1):
                        park.local(m,'shrub',x+j*.79,y+1.427*j,.318,1.87*k+row,
                                   k=.953,conf=(row+k+j)%4)
                    if not row:
                        m.box('charcoal',4.378*i,y,.332,.526,3.016,.374)
                        m.box('cedar',4.337*i,y,.537,.647,3.025,.074)
        # Clear the 3.025 m long seats in each of the three beds.
        for y in (-61.622,-37.274,-17.63):
            park.local(m,'light',4.03*i,y,.024,0.,k=.81)
    # Circular planting in the roundabout. No pavement on top of the tree.
    m.cylinder('stone',0.,-85.593,-.131,.241,7.119,44)
    m.cylinder('lawn',0.,-85.593,.235,.303,6.855,44)
    m.circlewall('base',0.,-85.593,4.889,4.889,.337,.305,.583,n=44)
    m.circlewall('cedar',0.,-85.593,4.911,4.911,.416,.578,.623,n=44)
    park.local(m,'tree',.142,-85.475,.302,-.672,conf=1,mode='spec',k=1.074)
    for k in range(21):
        a=2*pi*k/21.
        park.local(m,'shrub',3.756*cos(a),-85.593+3.756*sin(a),.301,a,
                   conf=3 if k%2 else 0,k=.832)
    # Five pairs between the columns and the first lane. Separate the
    # two rows by the length of a bicycle plus a small aisle.
    for i in (-1,1):
        for j in range(5):
            x=-32.631+j*3.5
            park.local(m,'bike',x,-77.59+i*1.423,.03,1.28+.06*j)
    port=part(s,'portico','A 座南侧 | 折边雨棚与柱廊')
    s.avoid(port,rect(-38.02,-87.406,47.43,32.069))
    port.slab('stone',-61.046,-100.707,-16.417,AY,-.169,.03)
    port.slab('step',AX-3.41,-100.725,AX+3.416,AY,.029,.048)
    # Stepped outline at the entrance, long parallel folds like M1.
    a,b=-60.774,-16.296
    z=6.387
    def end(x):return -100.554 if x<-41.75 else -96.281-(x+41.75)*.193
    for j in range(42):
        x=a+(b-a)*j/42
        X=x+(b-a)/42
        y,Y=end(x),end(X)
        t=(x+X)*.5
        p=lerp((x,y),(X,Y),.5)
        for pts,heights,mat in (
                ([(x,y),p,(t,AY),(x,AY)],[z,z+.177,z+.177,z],'alloy'),
                ([p,(X,Y),(X,AY),(t,AY)],[z+.177,z,z,z+.177],'clear' if j%4==1 else 'steel')):
            port.inclined(mat,pts,heights,.113)
        port.wall('pearl',(x,y),(X,Y),z-.372,z+.061,.174)
    for j in range(5):
        x=a+1.219+j*(b-a-2.438)/4
        port.box('iron',x,(AY+end(x))*.5,z-.284,.261,AY-end(x),.382)
        for k in range(3):
            y=AY-3.485-k*11.281
            port.cylinder('titanium',x,y,.019,z-.328,.231,14)
            port.cylinder('steel',x,y,.022,.541,.267,14)
            if j<4:
                port.box('iron',x+5.246,y,z-.296,10.576,.217,.358)
                port.box('opal',x+5.246,y,z-.49,5.321,.201,.037)
    s.meta['tech_south_entry']=dict(canopy=(a,b,AY,z),roundabout=(0.,-85.593,7.119))
