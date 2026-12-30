"""Three residential pitches by Cheng B. Read M1 and V125 together.
M2 shows five identical net-court symbols. Avoid inferring a competition
standard, a club or permanent signage from these schematic markings.
"""
from math import sin,pi
from geometry import rect,ring,arc
from west_court import gate,fence,light,tree,SPAN
from cheng_frame import (ORIGIN,PAIR,NET,NORTH,SOUTH,W,DIV,GOAL_W,GOAL_E,E,
                         TOP,BOTTOM,HALF,Y,GATES,LEVEL)


def stripe(m,points,width=.076,closed=False):
    m.path('line',points,width,.0068,LEVEL+.004,closed)


def serve(m,k,x):
    y=NET
    m.slab('court_apron',x-4.53,y-9.034,x+4.53,y+9.034,-.015,LEVEL-.002)
    stripe(m,rect(x,y,9.,18.),.052,True)
    for s in (-1,0,1):
        stripe(m,[(x-4.5,y+s*3),(x+4.5,y+s*3)],.05)
        if s==0:continue
        for side in [-1,1]:
            u=x+side*4.5
            stripe(k,[(u,y+s*9.213),(u,y+s*9.372)],.05)
            for j in range(5):
                a=u+side*(.18+.337*j)
                stripe(k,[(a,y+s*3),(a+side*.155,y+s*3)],.048)
    for sign in (-1,1):
        a=x+sign*5.34
        m.cylinder('steel',a,y,LEVEL,2.655,.056,14)
        m.cylinder('lane_blue',a,y,LEVEL,1.869,.167,14)
        m.cylinder('court_pale',a,y,1.804,1.885,.172,14)
        k.box('white',a,y+.14,.952,.174,.04,.244)
        for j in range(9):
            k.cylinder('scarlet' if j%2 else 'line',x+sign*4.5,y,2.44+j*.09,2.53+j*.09,.017,8)
        for z in (1.513,2.474):
            m.beam('iron',(a,y,z),(x+sign*4.892,y,z-.024),.016)
    def pt(t,j):
        a=t*9.78-4.89
        return x+a,y,LEVEL+2.43-.034*(1-(a/4.89)**2)-j*.1
    for j in range(11):
        tone='white' if j in (0,10) else 'net_strand'
        o=m if j in (0,7,10) else k
        for i in range(16):
            o.beam(tone,pt(i/16,j),pt((i+1)/16,j),.016 if j%10==0 else .004,
                   .071 if j==0 else .049 if j==10 else .004)
    for i in range(99):
        k.beam('net_strand',pt(i/98,0),pt(i/98,10),.005)


def goal(m,k,x,side):
    # Locally the goal line is u=0. Soft back net, hem and corner ties.
    def p(u,v,z):return (x+side*u,Y+v,LEVEL+z)
    for s in (-1,1):
        m.beam('white',p(0,1.54*s,.0),p(0,1.54*s,2.08),.08)
        m.beam('white',p(0,1.54*s,.048),p(1.26,1.54*s,.048),.065)
        m.beam('white',p(.749,1.54*s,2.037),p(1.26,1.54*s,.047),.044)
        for i in range(10):
            k.beam('scarlet',p(0,1.54*s,.2*i),p(0,1.54*s,.2*i+.096),.083)
    m.beam('white',p(0,-1.54,2.04),p(0,1.54,2.04),.08)
    m.beam('white',p(1.26,-1.54,.048),p(1.26,1.54,.048),.063)
    for j in range(15):
        k.beam('scarlet',p(0,-1.45+.2*j,2.04),p(0,-1.35+.2*j,2.04),.084)
    def depth(t):return .749+.511*t+.145*sin(pi*t)
    for j in range(21):
        t=j/20
        a=depth(t)
        z=2.04-1.992*t
        o=m if j in (0,9,16) else k
        o.beam('line',p(a,-1.54,z),p(a,1.54,z),.006)
        for s in (-1.,1.):o.beam('line',p(0.,1.54*s,z),p(a,1.54*s,z),.006)
    for j in range(32):
        v=-1.54+j*(3.08/31)
        k.beam('line',p(0.,v,2.04),p(.749,v,2.04),.005)
        for i in range(5):
            a=i*.2
            k.beam('line',p(depth(a),v,2.04-1.992*a),p(depth(a+.2),v,2.04-1.992*(a+.2)),.006)
    for j in range(1,10):
        for s in (-1.,1.):
            k.beam('line',p(depth(0.)*j/10,s*1.54,2.04),p(1.26*j/10,s*1.54,.05),.005)
        k.beam('line',p(depth(0.)*j/10,-1.54,2.04),p(depth(0.)*j/10,1.54,2.04),.005)


def pitch(m,k):
    a=GOAL_E-GOAL_W
    for i in range(14):
        t=GOAL_W+i*a/14
        m.slab('turf' if i%2 else 'grass',t,Y-10.,t+a/14,Y+10.,-.036,LEVEL-.002)
    stripe(m,rect(HALF,Y,a,20.),.082,True)
    stripe(m,[(HALF,Y-10),(HALF,Y+10)],.08)
    stripe(m,ring(HALF,Y,3.,3.,64),.08,True)
    m.cylinder('white',HALF,Y,LEVEL-.003,LEVEL+.006,.128,18)
    for s,x in ((-1,GOAL_W),(1,GOAL_E)):
        goal(m,k,x,s)
        for n in (-1,1):
            r=arc(0.,0.,6.,6.,0.,pi/2,24)
            stripe(m,[(x-s*dx,Y+n*(dy+1.58)) for dx,dy in r])
            r=arc(0.,0.,.25,.25,0.,pi/2,13)
            stripe(k,[(x-s*dx,Y+n*(10.-dy)) for dx,dy in r])
        stripe(m,[(x-s*6.,Y-1.58),(x-s*6.,Y+1.58)])
        for d in (6.,10.):
            m.cylinder('white',x-s*d,Y,LEVEL-.003,LEVEL+.006,.099,12)


def perimeter(m,k):
    for x,y,n in [(W,SOUTH,NORTH),(DIV,SOUTH,TOP),(E,BOTTOM,TOP)]:
        fence(m,k,(x,y),(x,n))
    for x,r,y,t,doors in [(W,DIV,SOUTH,NORTH,GATES[:2]),(DIV,E,BOTTOM,TOP,GATES[2:])]:
        fence(m,k,(x,y),(r,y))
        start=x
        for g in doors:
            fence(m,k,(start,t),(g-SPAN/2,t))
            gate(m,k,g-SPAN/2,t,GATES.index(g),1)
            start=g+SPAN/2
        fence(m,k,(start,t),(r,t))
    for u,s in [(W,-1),(DIV,-1),(E,1)]:
        for t in (Y-7.71,Y+5.98):
            light(m,u+.31*s,t,7.14,-s)


def approach(s,park,p):
    p.slab('walk',361.119,-86.34,391.583,-72.027,-.128,.036)
    p.slab('walk',391.581,-84.297,417.461,-72.466,-.128,.037)
    for i,x in enumerate(GATES):
        t=TOP if i==2 else NORTH
        p.slab('step',x-1.83,t-.48,x+1.83,-71.65,-.108,.039)
        for j in range(10):
            p.box('stone',x,t+.866+j*1.127,.04,3.62,.015,.006)
    for i,x in enumerate((365.3,376.21,390.337,397.93,408.655,415.31)):
        y=(-81.041 if i<3 else -78.283)
        d=2.226
        p.slab('stone',x-d,y-1.081,x+d,y+1.081,.035,.451)
        p.slab('grass_dark',x-d+.121,y-.968,x+d-.124,y+.967,.446,.477)
        p.box('oak',x,y-1.32,.492,4.17,.622,.163)
        for v in (-1.,1.):
            p.box('stone',x+v*1.556,y-1.34,.286,.341,.611,.442)
        park.local(p,'tree',x,y,.425,.883*i,k=.741+.105*(i%3),conf=(i+3)%5,mode='sapling')
        for j in (-1.,1.):
            park.local(p,'shrub',x+1.428*j,y,.457,.172*i,k=.582,conf=i%3,mode='spec')
        if i in (0,3):
            park.local(p,'seated',x-.511,y-1.372,.0365,-pi*.5,k=1.074,conf=i)
    for j in range(12):
        x=392.218+1.074*j+(5.138 if j>=8 else 0.)
        park.local(p,'bike',x,-74.55,.037,1.276,conf=j%4)
    park.local(p,'human',379.31,-80.19,.047,1.27,conf=3)
    park.local(p,'human',400.29,-80.29,.049,1.481,conf=4)
    for i,x in enumerate((364.,370.,376.2,382.1,388.81,395.6,402.291,408.9,415.3)):
        v=-115.746 if x<DIV else -112.837
        tree(p,park,x,v,.778+.046*(i%4),(i+2)%4)


def build(s,park):
    def part(k,label,level=0):
        return s.site('06_sport',k,'诚园南 | '+label,*ORIGIN,level=level,tags=(25,))
    m=part('residence_courts','场地、围网、照明和球门')
    detail=part('residence_lines','网眼与标线',1)
    p=part('residence_seat','树池、入口与看台')
    m.slab('lane_blue',W,SOUTH,DIV,NORTH,-.161,LEVEL-.011)
    m.slab('net_edge',DIV,BOTTOM,E,TOP,-.164,LEVEL-.011)
    for x in PAIR:serve(m,detail,x)
    pitch(m,detail)
    perimeter(m,detail)
    approach(s,park,p)
    for x,r,y,t in ((W,DIV,SOUTH,NORTH),(DIV,E,BOTTOM,TOP)):
        s.avoid(m,[(x,y),(r,y),(r,t),(x,t)])
    s.avoid(m,[(361.,-87.3),(417.55,-87.3),(417.55,-72.13),(361.,-72.13)])
    s.avoid(m,[(361.,-118.),(390.,-118.),(418.,-115.),(418.,-108.),(361.,-108.)])
    s.meta['cheng_pitch']=dict(volley=list(PAIR),net=NET,bounds=[GOAL_W,GOAL_E,Y-10,Y+10],
                               level=LEVEL,gates=list(GATES))
