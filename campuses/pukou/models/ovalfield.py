"""South-turn controls, playing surfaces, open stands and track equipment."""
from math import pi,cos,sin,radians
from contextlib import ExitStack

from shapely.geometry import box,LineString
from shapely.ops import unary_union

from details import handrail
from fields import X,Y,Z,AZ,APRON,SPAN,LANE,INNER,OUTER,N,WIDTH,LENGTH,oval


def sector(p,x,y,r1,r2,a,b,z,material,n=64):
    points=[];faces=[]
    for j in range(n+1):
        t=a+(b-a)*j/n
        for r in (r1,r2):points.append((x+r*cos(t),y+r*sin(t),z))
        if j:faces.append((2*j-2,2*j-1,2*j+1,2*j))
    p.add(points,faces,material)


def track(p,lines):
    # A green run-off area follows the oval. Straight sprints extend
    # beyond the bends. The south infield appears red, the north has
    # two wedge-shaped grass inserts in the school's 3-05_f.
    spine=LineString([(0,-SPAN),(0,SPAN)])
    extensions=[box(s-4.97,-68.5,s+4.97,68.5)for s in (-41.38,41.38)]
    apron=unary_union([spine.buffer(APRON,quad_segs=70),box(-54,-64,54,64)])
    p.prism(apron,-.59,0.,"runoff")
    pad=unary_union([spine.buffer(OUTER,quad_segs=70),*extensions])
    p.prism(pad,-.059,.021,"track")
    for i in range(N):
        r=INNER+LANE*i
        tone="track_a" if i%2 else "track_b"
        for side in (-1,1):
            p.top(side*(r+LANE*.5),0,.025,LANE,2*SPAN,tone)
            a=0 if side==1 else pi
            sector(p,0,side*SPAN,r,r+LANE,a,a+pi,.025,tone,120)
    for j in range(N+1):
        r=INNER+LANE*j
        for side in (-1,1):
            a=0 if side==1 else pi
            sector(lines,0,side*SPAN,r-.031,r+.031,a,a+pi,.0295,"paint",128)
            lines.top(side*r,0,.0295,.061,2*SPAN,"paint")
            lines.top(side*r,side*55.22,.025,.054,26.04,"paint")
    for j in range(N):
        r=INNER+(j+.5)*LANE
        for side in (-1,1):
            lines.top(r*side,SPAN*side,.031,LANE,.074,"paint")
            # Staggered starts and relay marks measured along each arc.
            dr=LANE*j-(.10 if j else 0.)
            for k in (1,2):
                t=k*pi*dr/r+(0 if side>0 else pi)
                with lines.at(0,side*SPAN,0,t):
                    lines.top(r,0,.0314,LANE-.016,.081,"yellow" if k==1 else "paint")
            for k in range(5):
                lines.top(r*side,side*(SPAN+4.78+k*4.836),.026,LANE*.54,.084,"paint")
    for side in (-1,1):
        sector(p,0,SPAN,15.03,31.91,.12 if side==1 else pi*.528,
               pi*.472 if side==1 else pi-.12,.026,"turf2",51)
        # Long-jump pits, white foul lines and short auxiliary runways.
        u=48.76*side
        for y in (-36.,36.):
            p.box(u,y,.005,2.96,8.9,.026,"stone")
            p.top(u,y,.022,2.72,8.65,"terrace_sand")
            lines.top(u,y*.803,.028,1.25,.21,"paint")
        p.top(u,0,.015,2.24,62.85,"track")
        for a in (-1,1):
            lines.top(u+a*.786,0,.019,.065,62.88,"paint")
    for j in range(33):
        lines.top(-46.77,-65.41+4.065*j,.009,.134,1.63,"duct")


def turf(p,d):
    from sport import arc
    # Architecturally thin painted markings, all over solid backing.
    half=LENGTH/2
    p.box(0,0,-.121,70.,104.6,.314,"turf")
    for j in range(25):
        p.top(0,(j-12)*4.184,.038,69.999,4.184,"turf" if j%2 else "stripe")
    for sign in (-1,1):
        p.top(sign*WIDTH/2,0,.041,.126,LENGTH,"paint")
        p.top(0,sign*half,.0415,WIDTH,.126,"paint")
        for x in (-1,1):
            p.top(20.16*x,(half-8.25)*sign,.042,.118,16.5,"paint")
            p.top(9.16*x,(half-2.75)*sign,.042,.118,5.5,"paint")
            a=(0. if x<0 else pi*.5) if sign<0 else (pi*1.5 if x<0 else pi)
            arc(d,x*WIDTH*.5,sign*half,.042,1.,a=a,b=a+pi*.5,n=10)
        p.top(0,(half-16.5)*sign,.042,40.32,.128,"paint")
        p.top(0,(half-5.5)*sign,.042,18.32,.128,"paint")
        arc(p,0,(half-11)*sign,.042,9.15,a=-2.495 if sign==1 else .646,
            b=-.646 if sign==1 else 2.495,n=38)
        d.cyl(0,sign*(half-11),.039,.109,.005,"paint",14)
    arc(p,0,0,.042,8.29,width=.13,n=72)
    p.top(0,0,.041,WIDTH,.123,"paint")
    d.cyl(0,0,.041,.103,.005,"paint",14)


def goal(p,w=7.32,h=2.44,depth=1.61):
    """Front opens to -Y. Segmented net, depth and kick-back supports."""
    for s in (-1,1):
        u=s*w/2
        p.cyl(u,0,0,.055,h,"white",10)
        p.tube((u,0,h),(u,.57,h),.042,"white",7)
        p.tube((u,depth,.034),(u,.57,h),.036,"white",7)
        p.tube((u,0,.034),(u,depth,.034),.034,"white",7)
        for j in range(1,5):
            v=depth*j/5
            p.tube((u,v,.04),(u,v,min(h,h*(depth-v)/(depth-.57))),.009,"white",4)
    for y,z in ((0,h),(.57,h),(depth,.034)):
        p.tube((-w/2,y,z),(w/2,y,z),.051 if y==0 else .025,"white",8)
    for j in range(1,14):
        k=j/14
        v=.57+(depth-.57)*k
        z=h*(1.-k)
        p.tube((-w/2,v,z),(w/2,v,z),.008,"white",4)
        for u in (-w/2,w/2):p.tube((u,0,z),(u,v,z),.008,"white",4)
    for j in range(1,37):
        u=w*(j/37.-.5)
        p.tube((u,depth,.034),(u,.57,h),.008,"white",4)
        p.tube((u,.57,h),(u,0,h),.008,"white",4)


def terraces(c,p,d,key):
    # The west stand has straight stair runs. East and north are
    # open planted embankments with narrow precast ledges.
    for side,rows in ((-1,10),(1,6)):
        rise=.307 if side==-1 else .227
        for j in range(rows):
            u=side*(51.48+j*.757)
            h=(j+1)*rise
            for k in range(-3,4):
                seat_y=k*15.26
                p.box(u,seat_y,(h-.814)*.5,.757,13.50,h+.814,
                      ("stone" if j%3 else "cool") if side==-1 else "concrete")
                if side==-1:
                    d.box(u,seat_y,h+.034,.503,13.31,.069,"stone" if j%2 else "clad")
                else:
                    d.top(u,seat_y,h+.004,.438,13.49,"turf0")
                for end in (-1,1):
                    y=(k+end*.5)*15.26
                    if end==1 and k<3:continue
                    for i in (-1,1):
                        z=h if i>0 else h-rise/2
                        x=u+i*side*.757/4
                        p.box(x,y,(z-.814)*.5,.757/2,1.76,z+.814,"concrete")
                        d.top(x-.141*side,y,z+.003,.046,1.66,"pale")
        edge=side*(51.48+(rows-.75)*.757)
        if side==-1:
            handrail(d,(edge,-53.3),(edge,53.3),rise*rows)
            for y in (-54.25,54.25):
                d.tube((-51.21,y,1.08),(edge,y,rise*rows+1.08),.035,"rail",6)
                for j in range(rows):
                    d.cyl(-51.48-j*.757,y,(j+1)*rise,.029,.997,"rail",7)
        x,y=oval(side*(51.48+(rows-1)*.3785),0)
        c.obstacle(key,x,y,rows*.757,108.59,Z,rows*rise+.1,radians(AZ))
    for i in range(5):
        radius=54.61+i*.815
        # Individual risers follow the northern bend, with two landings.
        for a,b in ((.31,.92),(1.,1.821),(1.912,2.83)):
            t=[a+(b-a)*j/40 for j in range(41)]
            ring=[(r*cos(u),SPAN+r*sin(u)) for r,k in ((radius,t),(radius+.808,t[::-1])) for u in k]
            p.prism(ring,-.59,.236*(i+1),"stone")
            sector(d,0,SPAN,radius+.22,radius+.61,a,b,.236*(i+1)+.002,"turf0",40)


def build(c,s):
    key=c.group("track","田径场 · 足球场与露天看台",
                ref="w89782131 · 3_r / 3-05_d,f / 3-12",xy=(X,Y))
    with ExitStack() as stack:
        def part(name,tier=0):
            p=c.part(key,name,tier)
            stack.enter_context(p.at(X,Y,Z,radians(AZ)))
            return p
        track(part("arena"),part("lanes",1))
        turf(part("pitch"),part("spots",1))
        terraces(c,part("stands"),part("rails",1),key)
    a=radians(AZ)
    main=c.part(key,"goal")
    aux=c.part(key,"portable_goal",1)
    goal(main)
    goal(aux,5.36,2.08,1.02)
    lights=c.part(key,"lights")
    lights.cyl(0,0,-.477,.163,19.41,"metal",12)
    lights.cyl(0,0,-.181,.34,.57,"stone",10)
    for i in range(4):
        for j in range(2):
            x=(i-1.5)*.856;z=18.13+j*.685
            lights.box(x,0,z,.829,.312,.643,"rail")
            lights.box(x,-.166,z,.801,.046,.604,"pale")
            for k in range(3):lights.box(x,-.19,z-.171+j*.001+k*.17,.692,.035,.073,"white")
    for j in range(8):lights.box(0,0,16.1+j*.26,.53,.28,.045,"iron")
    for side in (-1,1):
        x,y=oval(0,side*LENGTH/2)
        c.instance(main,x,y,Z+.042,a+(0 if side>0 else pi))
        c.obstacle(key,*oval(0,side*(LENGTH/2+.8)),7.46,1.736,Z,2.56,a)
        for end in (-1,1):
            x,y=oval(side*33.85,end*24.35)
            c.instance(aux,x,y,Z+.042,a-side*pi/2)
            c.obstacle(key,*oval(side*34.35,end*24.35),1.15,5.46,Z,2.18,a)
            x,y=oval(side*50.91,end*63.36)
            c.instance(lights,x,y,Z,a+(-side*pi/4 if end>0 else pi+side*pi/4))
            c.obstacle(key,x,y,.72,.72,Z,19.4)
    s.free(X,Y,121,202,a)
    s.road("体育场东侧",[(-219.9,225),(-220.4,254),(-224,272),(-237,290),(-254,303),
                          (-272,311),(-302,321),(-324,324)],3.25,"walk")
    import inlet
    s.road("体育场南门",[inlet.DOWN[-1],(-310.217,101.43),(-290,101.62),
                        (-251,102.03),(-227,104),(-218.7,115)],4.3,"walk",False,offset=.086)
