"""A provisional covered gallery in the footprint west of field 33.

The school guides show an extended straight and a wider, short central
structure. Neither bay spacing nor tier and seat counts are surveyed.
"""
from math import pi
from geometry import wing,rect
from lane_frame import field,HEADING,ground

START=-49.692
END=-56.174
Z=-.029
RISE=.157
ROWS=7
HALF=15.369
AISLES=(-14.395,0.,14.395)
TOP=Z+2*ROWS*RISE


def bay(s):
    m=s.part('06_sport','lane_chair','东区运动场 | 看台坐席',tags=(33,),proto=True)
    for y in (-.149,.149):
        m.box('iron',-.087,y,.129,.076,.082,.267)
        m.box('iron',-.057,y,.031,.219,.124,.059)
    m.box('bluecoat',0.,0.,.299,.418,.473,.079)
    m.box('infield',.04,0.,.341,.344,.471,.038)
    m.box('denim',.193,0.,.308,.043,.469,.076)
    m.inclined('bluecoat',[(-.245,-.233),(-.179,-.233),(-.179,.233),(-.245,.233)],
               [.474,.331,.331,.474],.049)
    return m


def build(s,park):
    m=field(s,'stand','田径直道外侧阶梯')
    q=field(s,'rail','看台栏杆与护脚')
    p=field(s,'steps','三条中间踏步')
    m.slab('base',-51.28,-49.75,-46.72,58.31,-.183,Z)
    m.slab('base',-59.677,-HALF-.539,-51.277,HALF+.539,-.183,Z)
    # Access from the wooded avenue. Keep this path level until it meets
    # the shoulder, matching the grade of the model at the kerb.
    m.inclined('walk',[(-80.22,22.14),(-51.273,22.14),(-51.273,25.316),(-80.22,25.316)],
               [-.056,Z,Z,-.056],.139)
    s.avoid(m,rect(-65.1,23.71,29.1,3.35))
    s.avoid(m,rect(-53.14,0.,15.77,32.327))
    s.avoid(m,rect(-49.,4.,4.87,109.7))
    for y in AISLES:
        p.stair('step',START,y,Z,START-END,1.948,TOP-Z,2*ROWS,pi,'pearl')
    seats=bay(s)
    for side in (-1,1):
        for i in range(ROWS):
            a=START+(END-START)*i/ROWS
            b=START+(END-START)*(i+1)/ROWS
            h=Z+RISE*2*(i+1)
            m.slab('stone',a,.974*side,b,13.421*side,Z-.05,h)
            m.slab('alabaster',a-.03,.979*side,a+.011,13.41*side,h-.056,h+.002)
            for j in range(20):
                X,Y,H=ground(b+.481,side*(1.569+.592*j),h)
                seats.add(*wing(X,Y),H,HEADING)
        y=side*HALF
        q.rail((START,y,Z),(END,y,TOP),1.096,1.25,'steel')
        q.rail((END,y,TOP),(-58.891,y,TOP),1.096,1.254,'steel')
        q.beam('iron',(START,y,Z+.111),(END,y,TOP+.111),.101,.16)
        for k in range(7):
            q.beam('steel',(START,y,Z+.239+k*.122),(END,y,TOP+.239+k*.122),.029,.031)
    m.slab('walk',-58.926,-HALF,END,HALF,Z-.12,TOP)
    q.rail((-58.874,-HALF,TOP),(-58.874,HALF,TOP),1.172,1.685,'steel')
    for k in range(6):
        q.box('steel',-58.874,0.,TOP+.216+k*.151,.031,HALF*2,.031)
    q.box('base',-58.874,0.,TOP+.076,.112,HALF*2,.152)
    shelter(s)
    for i,side in enumerate((-1,1)):
        for j in range(4):
            park.local(m,'bench',-50.43,side*(18.+j*9.31),Z,-pi/2,conf=i)


def shelter(s):
    m=field(s,'canopy','西侧小看台钢檐')
    q=field(s,'soffit','下弦、灯具与接缝',level=1)
    L,R=-59.59,-48.093
    H=17.052
    def h(x):return 5.922+(x-L)*.0748
    def layer(p,mat,x,y,X,Y,z,d):
        p.inclined(mat,[(x,y),(X,y),(X,Y),(x,Y)],
                   [h(x)+z,h(X)+z,h(X)+z,h(x)+z],d)
    layer(m,'roof',L,-H,R,H,0.,.173)
    layer(m,'alum',L+.116,-H+.108,R-.112,H-.108,-.17,.04)
    for x in (L,R):
        m.box('steel',x,0.,h(x)-.134,.135,2*H,.389)
    for j in (-1,1):
        layer(m,'steel',L,j*H-.053,R,j*H+.053,.046,.394)
    for j in range(49):
        y=-16.723+j*.697
        layer(q,'steel',L,y-.019,R,y+.019,.043,.048)
    for j in range(6):
        y=(j-2.5)*5.18
        for x in (-58.452,-57.948):
            m.cylinder('pearl',x,y,TOP-.114,h(x)-.213,.135,12)
            m.cylinder('steel',x,y,TOP-.05,TOP+.319,.151,12)
        m.beam('steel',(-57.948,y,4.365),(-54.35,y,h(-54.35)-.532),.179,.21)
        m.beam('steel',(-58.452,y,4.831),(L,y,h(L)-.46),.133,.172)
        for z,d in ((-.194,.047),(-.233,.291),(-.517,.056)):
            thick=.038 if d>.15 else .25
            layer(m,'pearl',L+.05,y-thick*.5,R-.084,y+thick*.5,z,d)
        m.box('gunmetal',L+.067,y,3.113,.096,.111,5.974)
    m.box('steel',L+.069,0.,5.804,.18,H*2,.316)
    for i in range(5):
        y=(i-2)*5.18
        for x in (-54.466,-51.12):
            q.box('iron',x,y,h(x)-.31,.243,3.12,.213)
            q.box('light',x,y,h(x)-.423,.144,2.821,.038)
