"""Piers and lookout in local metres. Heights are derived from the current terrain.
Lake and shelter locations come from the two campus guides. Structural details
and the north-shore falls are estimates; no construction detail was available.
"""
from math import atan2,ceil,cos,pi,sin
from geometry import GRID,rotate,ring,rect,uv
from gates import pavilion


def bank(p,coords):
    """On the auditorium side, replace the hard curb by two turf gradients."""
    def vertex(i):
        x,y=coords[i]
        a,b=coords[(i-1)%(len(coords)-1)],coords[(i+1)%(len(coords)-1)]
        u,v=uv(x,y)
        strength=min(1.,max(0.,(u-587)*.139),max(0.,(671.-u)*.18),
                     max(0.,(v-792.)*.13),max(0.,(824.-v)*.155))
        # The exposed arc runs east-west with the lake south of it.
        t=atan2(b[1]-a[1],b[0]-a[0])
        nx,ny=sin(t),-cos(t)
        if ny>0:nx,ny=-nx,-ny
        def section(d,z):
            return (x+d*nx*strength,y+d*ny*strength,z)
        return strength,(section(0,-.106),section(1.04,-.289),section(2.68,-.672),
                         section(2.83,-.834))
    old,a=vertex(0)
    for i in range(len(coords)-1):
        new,b=vertex(i+1)
        if new>.001 or old>.001:
            for h,mat in enumerate(('moss','meadow','earth')):
                face=[a[h],a[h+1],b[h+1],b[h]]
                if a[h][0]>b[h][0]:face.reverse()
                p.poly(mat,face)
        elif old==new==0:
            p.wall('stone',coords[i],coords[i+1],-.299,-.013,.34,.106)
        a,old=b,new


def boards(p,x0,x1,width,angle=0,z=.1,closed=True,spacing=.246):
    """Deck along an axis, with clear approach on the positive-x side."""
    def point(x,y=0):return rotate(x,y,angle)
    n=ceil((x1-x0)/spacing); step=(x1-x0)/n
    p.box('teak',*point((x1+x0)*.5),z-.202,x1-x0,width-.08,.248,angle)
    for j in range(n):
        p.box('cedar' if j%7 else 'teak',*point(x0+step*(j+.5)),z-.045,
              step-.009,width,.089,angle)
    a=(width-.311)*.5
    for i in (-1,1):
        y=i*a
        j0,j1=x0+.126,x1-.147
        p.rail((*point(j0,y),z),(*point(j1,y),z),1.04,1.57,'teak')
        N=ceil((j1-j0)/3.1)
        for j in range(N+1):
            x=j0+(j1-j0)*j/N
            p.cylinder('slate',*point(x,y*.9),-1.11,z-.161,.137,9)
            p.box('redwood',*point(x,y),z+.503,.114,.114,1.176,angle)
            p.box('base',*point(x,y),z+1.091,.166,.166,.086,angle)
    if closed:p.rail((*point(x0+.126,-a),z),(*point(x0+.126,a),z),1.04,1.35,'teak')


def piers(s,park):
    q=s.site('10_places','lakeside','丽泽湖 | 六角水亭与栈桥',628,870,tags=(52,))
    angle=atan2(13,16)
    pavilion(q,0,0,-.014,5.13,6,angle-pi/6,(3,))
    for i in range(6):
        a=angle-pi/6+pi*i/3
        q.cylinder('slate',4.61*cos(a),4.61*sin(a),-1.42,.02,.373,8)
    boards(q,-22.46,-4.98,3.57,angle,.089,False)
    q.box('step',*rotate(-23.32,0,angle),-.116,1.76,3.58,.235,angle)
    s.avoid(q,rect(*rotate(-13.99,0,angle),21.86,4.52,angle))
    s.avoid(q,ring(0,0,6.49,6.49,20))
    # Short landing visible at the east-shore bend on the campus plan.
    a=s.site('10_places','lize_east','丽泽湖 | 东岸临水小台',680,884,tags=(52,))
    boards(a,-8.21,8.41,5.23,z=.096)
    a.slab('step',8.4,-2.64,14.2,2.64,-.18,.006)
    for i in (-1,1):
        a.box('slate',-7.34,1.79*i,-.548,1.93,1.28,.811)
        park.local(a,'tree',5.67,i*4.36,-.14,.95*i,k=1.24,conf=0,mode='sapling')
        park.local(a,'bench',8.9,i*1.79,.011,-i*pi*.5)
        for j in range(16):
            x=2.5+j*.711
            park.local(a,'shrub',x,i*(3.41+.41*sin(j/7)),-.123,.528*j,
                       k=.825+.16*sin(j*.89),conf=(1,3,4)[j%3],mode='spec')
    s.avoid(a,rect(3.,0.,24.,10.39))
    # The southeast side has an inlet. The exact extent of the dock is inferred.
    k=s.site('10_places','kui_pier','魁星湖 | 木栈道',1073,922,tags=(53,))
    boards(k,-11.,11.,4.9,z=.112)
    k.slab('step',10.99,-2.49,13.91,2.49,-.124,.013)
    s.avoid(k,rect(1.48,0,25.7,5.62))
    for j in range(3):
        park.local(k,'bench',5.-j*3.27,-1.59,.112,0)
    for i in (-1,1):
        for j in range(7):
            x=4.82+j*1.36
            park.local(k,'shrub',x,i*(3.62+.68*sin(j)),-.126,.36*j,k=1.45,conf=j%4)
        park.local(k,'tree',9.73,i*5.27,-.116,.31*i,k=1.33,conf=1,mode='sapling')
    # Island at the northeast bend, clear of both approach lines.
    w=s.site('10_places','lize_isle','丽泽湖 | 小岛',664.2,858.1,tags=(52,))
    w.prism('meadow',ring(0,0,3.81,8.53,25),-.133,.065)
    for j in range(21):
        t=2*pi*j/21
        park.local(w,'shrub',2.85*cos(t),6.91*sin(t),.011,t,
                   k=1.34+.34*cos(j*7),conf=(1,3,4)[j%3],mode='spec')
    for j in range(3):
        park.local(w,'tree',.6*cos(2.66*j),-4.65+j*4.47,.047,.15*j,
                   k=(.88,1.21,.79)[j],mode=0,conf=(3,4,0)[j])
    s.avoid(w,ring(0,0,4.24,9.95,24))
    q=s.site('10_places','lize_bridge','丽泽湖 | 南北两汊间小桥',584,793,deg=35,tags=(52,))
    q.box('walk',0,0,-.146,24.31,4.38,.37)
    for i in (-1,1):
        q.rail((-11.01,2.04*i,.04),(11.01,2.04*i,.04),1.1,1.67,'steel')
        q.box('stone',0,1.96*i,.107,23.08,.28,.144)
        for j in range(-5,6):
            q.box('base',j*2.21,2.04*i,.541,.16,.165,1.21)
            q.box('step',j*2.21,2.04*i,1.167,.216,.217,.079)
    for x in (-5.55,5.55):q.box('base',x,0,-.553,.81,3.85,.92)
    s.avoid(q,rect(0,0,25.42,4.71))


def lookout(s,p,t,park):
    """Approach from higher ground. Test the bottom, both edges and the top."""
    x,y,z,_,_=p.transforms[0]
    def world(u,v):
        X,Y=rotate(u,v,GRID)
        return x+X,y+Y
    def floor(u,v):return t.ground(*world(u,v))-z
    surround=[floor(*pt) for pt in ring(0,0,7.,7.,48)]
    pad=max(surround)+.063
    shelter=pad+.31
    p.cylinder('slate',0,0,min(surround)-.18,pad-.38,6.46,32)
    for j in range(8):
        top=pad-.34-j*.99
        p.cylinder('base',0,0,top-.173,top,6.57,32)
    p.cylinder('stone',0,0,pad-.49,pad+.091,6.68,32)
    pavilion(p,0,0,pad,4.83,8,pi/8,(3,))
    # Coping, screen and fixed benches stay out of the west opening.
    arc=[(6.39*cos(i*pi/16),6.39*sin(i*pi/16),pad+.093) for i in range(-14,15)]
    for a,b in zip(arc,arc[1:]):p.rail(a,b,1.07,1.64,'steel')
    # The hill drops to the east. The old mesh ascended eastward through it.
    a,b,d=6.18,14.66,16.89
    upper=max(floor(-d,g) for g in (-1.71,0,1.71))+.112
    low=pad+.097
    count=ceil((upper-low)/.171)
    p.stair('step',-a,0,low,b-a,3.54,upper-low,count,pi,'stone')
    p.slab('walk',-d,-1.781,-b,1.781,upper-1.17,upper)
    top=floor(-19.,0)+.144
    p.inclined('walk',[(-19.,-1.487),(-d,-1.78),(-d,1.78),(-19.,1.487)],
               [top,upper,upper,top],.47)
    for k in (-1,1):
        rail=[(-d,1.64*k,upper),(-b,1.64*k,upper),(-a,1.64*k,low+.054)]
        for v,w in zip(rail,rail[1:]):
            p.rail(v,w,1.06,1.63,'steel')
            p.beam('teak',(v[0],v[1],v[2]+1.082),(w[0],w[1],w[2]+1.082),.084,.078)
        p.beam('base',(-b,1.766*k,upper-.126),(-a,1.766*k,low-.111),.176,.61)
        for j in range(18):
            u,v=-7.46-j*.54,k*(2.49+.538*sin(j*1.173))
            park.local(p,'shrub',u,v,floor(u,v)-.111,.49*j,k=.87+.26*cos(j),
                       mode='spec',conf=(1,3,4)[j%3])
        for j in range(4):
            u,v=-6.1-j*3.27,k*(4.46+.76*sin(j*.876))
            park.local(p,'tree',u,v,floor(u,v)-.162,.77*j,k=.82+.17*cos(j),
                       mode='spec',conf=(0,3,4,1)[j])
    s.avoid(p,ring(0,0,8.,8.,24))
    s.avoid(p,rect(-12.97,0.,13.45,10.91))
    s.meta['lookout_xyz']=(x,y,z+shelter)
    s.meta['lookout_walk']=[(-19.,0.,z+top),(-d,0.,z+upper),(-b,0.,z+upper),
                             (-a,0.,z+low),(-5.21,0.,z+low),(-4.49,0.,z+shelter),
                             (1.21,0.,z+shelter)]
    s.meta['lookout_flight']=dict(treads=count,going=(b-a)/count,rise=(upper-low)/count)
    s.camera('HillDoor','望湖亭西侧梯道',(*world(-15.95,0.),z+upper+1.63),
             (*world(0.,0.),z+shelter+1.61),25.5)
    s.camera('HillStair','望湖亭回望山径',(*world(-4.01,.06),z+shelter+1.63),
             (*world(-17.73,0.),z+upper+1.51),23.)
    s.camera('HillPath','山脊步道',(*world(-18.82,-.01),z+top+1.63),
             (*world(-1.91,0.),z+shelter+1.43),32.3)
