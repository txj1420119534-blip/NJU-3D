"""Open-air court, rain gallery and east fan at Yuanhe.

The coordinate frame is the same one as for Nanyong. Angles in this module
are in degrees, increasing from local +X towards +Y. Heights refer to the
teaching complex's ground datum. See survey/forum.py for controls.
"""
from math import cos, sin, radians, ceil, hypot, atan2, sqrt

from geometry import lerp, wing, rect, ellipse

X, Y = -29., 158.
GRADE = .055
RING = 4.58
FRONT = 13.12
LIP = (120., 243.)
BOTTOM, TOP = 2.99, 14.85
DISPLAY = (155.2, 210.12, 5.5, 11.82)
START, END = -84.35, 53.21
INNER, OUTER = 6.70, 12.3
HEIGHT = .451
NROWS = 6
RISERS = NROWS * 3
PITCH = (OUTER-INNER)/NROWS
AISLES = (-43., 11.)


def at(a, r, x=X, y=Y):
    t = radians(a)
    return x + r*cos(t), y + r*sin(t)


def arc(a, b, r, n=None, x=X, y=Y):
    n = n or ceil(abs(a-b)/2.25)
    return [at(a+(b-a)*i/n, r, x, y) for i in range(n+1)]


def ring(m, mat, a, b, r0, r1, z0, z1, n=None):
    n = n or ceil(abs(b-a)/2.25)
    m.circlewall(mat, X, Y, r1, r1, r1-r0, z0, z1, radians(a), radians(b), n)


def screen(s):
    p = s.east('yuanhe_wall', '元和楼 | 大屏悬挑、灰色压顶和玻璃退台', tags=(11,36))
    a, b = LIP
    ring(p,'shadow',a+4.5,b-6.,14.745,15.35,-.15,BOTTOM+.16,52)
    for i in range(26):
        t = a+4.5 + (b-a-10.5)*i/26
        ring(p,'joint',t+.049,t+(b-a-10.5)/26-.049,14.675,14.755,.09,BOTTOM-.334,2)
        if i%3==1:
            x,y = at(t,14.)
            p.cylinder('steel',x,y,BOTTOM-.21,BOTTOM+.018,.095,10)
            p.cylinder('opal',x,y,BOTTOM-.234,BOTTOM-.21,.071,10)
    ring(p,'base',a,b,FRONT,15.38,BOTTOM,TOP,60)
    ring(p,'slate',a,b,FRONT+.1,15.38,BOTTOM-.045,BOTTOM,60)
    ring(p,'steel',a,b,FRONT-.02,FRONT+1.,TOP,TOP+.058,60)
    for i in range(4):
        for z in (BOTTOM+.083+.315*i,TOP-.285-.315*i):
            ring(p,'stone',a,b,FRONT-.285+.049*i,FRONT+.026,z,z+.214,60)
            ring(p,'alum',a,b,FRONT-.293+.049*i,FRONT+.015,z+.21,z+.235,60)
    # Horizontal panel joints and radial butt joints on the two end panels.
    lo, hi, z0, z1 = DISPLAY
    for left,right in ((a,lo-.18),(hi+.18,b)):
        for j in range(1,7):
            z = BOTTOM+1.23+j*(TOP-BOTTOM-2.44)/7
            ring(p,'base',left,right,FRONT-.029,FRONT+.013,z,z+.02)
        for j in range(1,6):
            t = left+j*(right-left)/6.
            p.box('steel',*at(t,FRONT-.012),(TOP+BOTTOM)/2,.039,.017,TOP-BOTTOM-2.58,radians(t))
    s.meta['yuanhe_screen'] = dict(sector=[a,b], inner_m=FRONT, display=list(DISPLAY),
                                   base_m=BOTTOM, cornice_m=TOP)
    artwork(s)


def artwork(s):
    # Authored in geometry: a pair of campus silhouettes, a line of trees and
    # mountains. No source pixels, still images, logotypes or traced posters.
    m = s.east('yuanhe_panel', '元和楼 | 可替换屏面 · 两岸', tags=(11,36))
    lo, hi, bottom, top = DISPLAY
    ring(m,'charcoal',lo-.41,hi+.41,FRONT-.075,FRONT+.11,bottom-.081,top+.081,36)
    radius = FRONT-.115
    mid = (bottom+top)/2
    for k,z in enumerate((bottom,mid)):
        ring(m,'blue',lo,hi,radius,FRONT-.061,z,z+3.16,36)
        ring(m,'opal',lo,hi,radius-.026,radius+.01,z+1.27,z+1.39,36)
        ring(m,'green' if not k else 'jade',lo,hi,radius-.031,radius+.003,z,z+.38,36)
        for i in range(30):
            a = lo+(hi-lo)*i/30
            b = lo+(hi-lo)*(i+1)/30
            h = .65+.14*sin(i*1.8)+.08*sin(i*.7)
            ring(m,'gan',a,b,radius-.102,radius-.024,z+.29,z+h,1)
        for i in range(4):
            a = lo+.64+13.36*i
            b = a+12.97
            upper = z+1.54+.38*((i+k)%3)
            shade = ('clay','ivory','coalbrick','sky')[(i+2*k)%4]
            ring(m,shade,a,b,radius-.052,radius-.013,z+.47,upper,8)
            ring(m,'paper',a,b,radius-.08,radius-.034,upper,upper+.067,8)
            for j in range(7):
                u = a+.55+j*1.76
                ring(m,'ink',u,u+1.09,radius-.072,radius-.042,z+.58,upper-.11,1)
                for h in (.954,1.325):
                    if h < upper-z-.125:
                        ring(m,'pearl',u,u+1.09,radius-.081,radius-.063,z+h,z+h+.037,1)
    ring(m,'opal',lo,hi,radius-.091,radius-.024,mid-.04,mid+.04,36)


def bowl(s):
    p = s.east('yuanhe_seats','元和楼 | 东侧六排看台与双梯道', tags=(11,36))
    a = START
    cuts = []
    for mid in AISLES:
        cuts.append((a,mid-5.,1))
        cuts.append((mid-5.,mid+5.,3))
        a = mid+5.
    cuts.append((a,END,1))
    for left,right,steps in cuts:
        for i in range(NROWS*steps):
            r = INNER + PITCH*i/steps
            h = GRADE + HEIGHT*(i+1)/steps
            # Distinct footprints for each row and each of the three risers.
            if left==START:
                # The first seat returns inwards. The end cheek widens towards
                # the top, so its exposed edge is not another radial seam.
                for mat,u,low,high in (('limestone',r,GRADE,h-.055),('ivory',r-.016,h-.055,h)):
                    a=arc(START+5.85*(1-i/NROWS),right,u,18)
                    b=arc(START+5.85*(1-(i+1)/NROWS),right,r+PITCH,18)
                    for j in range(18):
                        p.prism(mat,(a[j],b[j],b[j+1],a[j+1]),low,high)
            else:
                ring(p,'limestone' if steps==1 else 'stone',left,right,r,r+PITCH/steps,GRADE,h-.055)
                ring(p,'ivory' if steps==1 else 'step',left,right,r-.016,r+PITCH/steps,h-.055,h)
            if steps==3:
                ring(p,'base',left+.48,right-.48,r+.029,r+.071,h,h+.004,4)
    deck = GRADE+NROWS*HEIGHT
    ring(p,'step',START,END,OUTER,13.29,-.044,deck)
    ring(p,'base',START,END,13.27,13.534,.041,deck+.54)
    for e in (START,END):
        ring(p,'base',e-.51,e+.51,OUTER-.052,13.5,GRADE,deck+.54,1)
    ring(p,'base',END-.25,END+1.45,INNER-.14,13.23,GRADE,deck+.52,1)
    ring(p,'stone',END-.32,END+1.52,INNER-.17,13.26,deck+.52,deck+.595,1)
    # Rail and a light fascia just above the rear parapet.
    for a,b in zip(arc(START,END,13.382,48),arc(START,END,13.382,48)[1:]):
        for h in (deck+.697,deck+.873,deck+1.066):
            p.tube('alum',(*a,h),(*b,h),.029,n=6)
        p.cylinder('steel',*a,deck+.517,deck+1.062,.031,6)
    s.meta['yuanhe_seats']=dict(angles=[START,END], tread_run_m=PITCH/3,
                                tread_rise_m=HEIGHT/3, rows=NROWS, aisles=list(AISLES))


def covered(m, start, end, width, spacing, supports=True):
    x,y = start
    X1,Y1 = end
    length = hypot(X1-x,Y1-y)
    # This is an overhead rain canopy. The uninterrupted walking surface is
    # at grade, not an unguarded elevated walkway.
    m.wall('walk', start,end,-.194,.038,width)
    m.wall('pearl',start,end,RING-.251,RING-.074,width)
    m.wall('stone',start,end,RING-.079,RING,width+.073)
    n=max(1,round(length/spacing))
    for side in (-1,1):
        shift = side*(width*.5-.18)
        dx,dy = -(Y1-y)/length*shift,(X1-x)/length*shift
        m.wall('alum',(x+dx,y+dy),(X1+dx,Y1+dy),RING-.198,RING+.065,.091)
        if supports:
            for i in range(n):
                u,v=lerp(start,end,(i+.5)/n)
                m.cylinder('steel',u+dx,v+dy,.013,RING-.197,.091,10)
                m.cylinder('base',u+dx,v+dy,.026,.21,.132,10)


def canopy(s, park):
    m = s.east('yuanhe_gallery', '元和楼 | 环廊雨棚与仁园步行联系', tags=(11,))
    ring(m,'alabaster',0,360,13.31,16.34,RING-.275,RING-.094,112)
    ring(m,'stone',0,360,13.25,16.407,RING-.094,RING,112)
    ring(m,'pearl',END,LIP[0],13.225,13.331,RING-.26,RING+.038)
    ring(m,'pearl',LIP[1],360+START,13.225,13.331,RING-.26,RING+.038)
    for a in (62,78,95,112,250,263,281,294,309,325,341,358,16,34,49):
        m.cylinder('steel',*at(a,14.83),.028,RING-.255,.092,10)
    # Avoid a roof seam along the tangency and at the junction of the two arms.
    covered(m,(-29.56,103.42),(-29.56,142.28),7.48,6.8)
    covered(m,(-39.36,120.2),(-33.15,120.2),11.53,6.1,False)
    covered(m,(-28.86,119.54),(-23.09,119.54),4.31,6.1,False)
    from ren_frame import CANOPY, east
    for i,(a,b) in enumerate(zip(CANOPY,CANOPY[1:])):
        u,v=lerp(a,b,.5)
        dx,dy=b[0]-a[0],b[1]-a[1]
        d=hypot(dx,dy)
        angle=atan2(dy,dx)
        p=lerp(a,b,-1.86/d if i else 0.)
        q=lerp(a,b,1.+1.86/d if i<2 else 1.)
        covered(m,p,q,4.07,6.4,False)
        s.avoid(m,rect(u,v,d+3.78,5.46,angle))
    # Keep the two rows of supports off the carriageway and its kerbs.
    for x,y in ((45.26,-39.16),(45.26,-31.24),(45.26,-24.13),
                (37.34,-27.57),(37.34,-19.54),(37.34,-5.54)):
        for sign in (-1,1):
            m.cylinder('steel',*east(x+sign*1.741,y),.026,RING-.233,.093,10)
    for x,y in [(-28.9,113.36),(-30.26,136.2),east(44.38,-35.),east(38.1,-21.)]:
        park.local(m,'human',x,y,.041,.493,conf=int(-x)%6)
    for j,(x,y) in enumerate([(-35.79,112.19),(-36.1,132.41),(-36.66,139.7),
                               (-24.24,126.7),(-23.82,135.4),(-13.18,139.1),
                               (-31.18,177.82),(-27.13,185.14),(-8.16,185.08),
                               (-20.22,139.18),(-34.22,128.22),(-24.14,141.41)]):
        park.local(m,'tree',x,y,-.158,j*.3,k=.603+.1*(j%3),mode='sapling',conf=j%5)
    s.avoid(m,rect(-29.58,124.,12.,43.))


def east_fan(s):
    m = s.east('yuanhe_fan','元和楼 | 东翼扇形屋盖与外墙',tags=(11,))
    # Interior is unobserved. Only the outside envelope is represented.
    # The fan and its paving are independent of the adjacent dining shell.
    count = 48
    outer = arc(-11.8,53.15,41.68,count,-26.174,156.797)
    inner = arc(-36.21,52.9,16.21,count)
    profile = [(0.,7.31),(.169,7.76),(.169,8.25),(.332,8.79),(.332,9.22),
               (.49,9.78),(.49,10.21),(.647,10.77),(.647,11.25),(.791,11.71),
               (.963,12.93),(1.,12.91)]
    for i,(p,q,u,v) in enumerate(zip(inner,inner[1:],outer,outer[1:])):
        m.prism('base',(p,q,v,u),-.23,.092)
        m.wall('base',p,q,.055,7.31,.22)
        m.wall('steel',u,v,.044,12.86,.17)
        m.wall('base',u,lerp(u,p,.038),.07,12.875,.245)
        for j,((a,z),(b,h)) in enumerate(zip(profile, profile[1:])):
            A,B,C,D=lerp(p,u,a),lerp(q,v,a),lerp(q,v,b),lerp(p,u,b)
            if a==b:
                m.wall('lintel',A,B,z-.132,h,.106)
                continue
            m.inclined('jade' if j==9 else 'alloy',(A,B,C,D),(z,z,h,h),.177)
            if j==9:
                m.beam('pearl',(*A,z+.066),(*D,h+.066),.119,.196)
                for t in (0.,.51,1.):
                    y = z+(h-z)*t
                    m.wall('pearl',lerp(A,D,t),lerp(B,C,t),y-.1,y+.152,.125)
            elif i%3==0:
                m.beam('alum',(*A,z),(*D,h),.028,.017)
            if i in (0,count-1):
                one,two = (A,D) if not i else (B,C)
                base=.079
                m.wall('base',one,two,base,min(z,h)-.039,.22)
                if abs(z-h)>.063:
                    m.inclined('base',(A,B,C,D),(z,z,h,h),abs(z-h)+.05)
                for div in (0.,.5):
                    target = lerp(one,two,div)
                    m.wall('lintel',target,lerp(target,(B if not i else A),.42),
                           base,z+div*(h-z)-.071,.158)
    s.avoid(m,inner+outer[::-1])


def build(s,park):
    p=s.east('yuanhe','元和楼 | 中央露天广场与十六食堂')
    p.cylinder('alabaster',X,Y,-.168,GRADE,16.56,112)
    for i in range(-28,29):
        dy=i*.567
        d=sqrt(16.31**2-dy**2)
        p.box('base',X,Y+dy,GRADE,2*d,.011,.002)
    for i in range(-19,20):
        dx=i*.845
        d=sqrt(16.31**2-dx**2)
        p.box('base',X+dx,Y,GRADE,.012,2*d,.0022)
    for r in (6.57,6.62,13.156):
        ring(p,'base',0.,360.,r,r+.027,GRADE-.009,GRADE+.003,112)
    s.avoid(p,ellipse(X,Y,17.22,17.22,48))
    s.meta['yuanhe_center']=(*wing(X,Y),GRADE)
    screen(s)
    bowl(s)
    canopy(s,park)
    east_fan(s)
    import shiliu
    shiliu.build(s,park)
