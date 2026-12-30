"""South-turn controls, playing surfaces, open stands and track equipment."""
from math import pi,cos,sin,radians
from contextlib import ExitStack

from shapely.geometry import box,LineString,Point,Polygon
from shapely.ops import unary_union

import fields as f
from fields import X,Y,Z,AZ,APRON,SPAN,LANE,INNER,OUTER,N,WIDTH,LENGTH,oval


def sector(p,x,y,r1,r2,a,b,z,material,n=64):
    points=[];faces=[]
    for j in range(n+1):
        t=a+(b-a)*j/n
        for r in (r1,r2):points.append((x+r*cos(t),y+r*sin(t),z))
        if j:faces.append((2*j-2,2*j-1,2*j+1,2*j))
    p.add(points,faces,material)


def footing(s,t):
    # An 8 m DEM cell spans the entire west stand. Add a buried edge
    # below it at the same X and elevation as the corresponding 4 m
    # samples. Keep the regular grid as the prefix of the vertex list.
    i=int((-352.-s.X[0])/s.step)
    n=len(s.X)
    extra={}
    for j,y in enumerate(s.Y):
        if 128.<=y<=296.:
            extra[j]=len(t.vertices)
            t.vertices.append((-348.,float(y),-.82))
    for j in range(min(extra)-1,max(extra)+1):
        a=j*n+i
        b,c,d=a+1,a+1+n,a+n
        lo=extra.get(j)
        hi=extra.get(j+1)
        if lo is None:faces=[(a,b,c),(a,c,hi),(a,hi,d)]
        elif hi is None:faces=[(a,lo,c),(lo,b,c),(a,c,d)]
        else:faces=[(a,lo,hi),(a,hi,d),(lo,b,c),(lo,c,hi)]
        k=2*(j*(n-1)+i)
        t.faces[k:k+2]=faces[:2]
        t.faces.extend(faces[2:])
        t.materials.extend([t.materials[k]]*(len(faces)-2))


def track(p,lines):
    # A solid dark apron, cut around the sand trays. Retain the
    # extra northern crescent, outside the eight competition lanes.
    from track_paint import finish,jumps,runways
    spine=LineString([(0,-SPAN),(0,SPAN)])
    west,east,cap,low=f.WEST,f.EAST,f.NORTH,f.SOUTH
    from track_rim import front
    apron=Polygon([(west,low),(east,low),*front(),(west,cap)])
    apron=apron.union(Point(0,-SPAN).buffer(APRON,quad_segs=96).intersection(
        box(west,-104.,east,low+.1)))
    p.prism(apron.difference(jumps()),-.59,0.,"runoff")
    back=Point(0,50.34).buffer(40.853,quad_segs=116).intersection(box(-36.,74.,36.,93.))
    p.prism(back,-.041,.016,"track_ext")
    paces=INNER+f.SPRINT*LANE
    pad=unary_union([spine.buffer(OUTER,quad_segs=144),box(-paces,-f.SY,-31.58,f.SY),
                     box(31.58,-f.SY,OUTER,f.SY)])
    p.prism(pad,-.059,.021,"track")
    for i in range(N):
        r=INNER+LANE*i
        tone="track_a" if i%2 else "track_b"
        for side in (-1,1):
            p.top(side*(r+LANE*.5),0,.025,LANE,2*SPAN,tone)
            a=0 if side==1 else pi
            sector(p,0,side*SPAN,r,r+LANE,a,a+pi,.025,tone,192)
    # The two extra western lanes stop short of both bends. Keep
    # them outside the closed annulus audited in play_check.
    for j in range(N,f.SPRINT):
        p.top(-INNER-LANE*(j+.5),0,.025,LANE,2*f.SY,
              "sprint_outer" if j%2 else "sprint_inner")
    for j in range(N+1):
        r=INNER+LANE*j
        for side in (-1,1):
            a=0 if side==1 else pi
            sector(lines,0,side*SPAN,r-.027,r+.027,a,a+pi,.030,"field_line",192)
    finish(lines)
    runways(p,lines)
    for side in (-1,1):
        # The tips are at approximately (+/-24,57) in 3-05_f.
        a=0. if side==-1 else pi-.749
        sector(p,23.54*side,57.173,.81,20.673,a,a+.749,.026,"turf2",57)
        lines.cyl(23.54*side,57.173,.017,.863,.013,"field_fade",32)
        lines.cyl(23.54*side,57.173,.021,.804,.013,"concrete",32)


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
    import track_rim
    track_rim.build(c,p,d,key)
    toe,dx,rise,base,span=60.612,.941,.521,1.61,14.714
    for j in range(4):
        u=-(toe+(j+.5)*dx)
        h=base+(j+1)*rise
        for k in range(-3,4):
            p.box(u,k*span,(h-.814)*.5,dx,span-1.76,h+.814,"stone")
            d.top(u,k*span,h+.004,dx*.56,span-1.78,"clad")
        for k in range(-4,4):
            for i in range(3):
                z=h-rise+(i+1)*rise/3
                x=u-dx*((i+.5)/3-.5)
                y=(k+.5)*span
                p.box(x,y,(z-.814)*.5,dx/3,1.76,z+.814,"concrete")
                d.top(x+.108,y,z+.003,.046,1.66,"pale")
    x,y=oval(-(toe+2*dx),0)
    c.obstacle(key,x,y,4*dx,7*span+1.76,Z,base+4*rise+.1,radians(AZ))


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
    for u,v in f.MASTS:
        x,y=oval(u,v)
        from math import atan2
        c.instance(lights,x,y,Z,a+atan2(-u,v))
        c.obstacle(key,x,y,.72,.72,Z,19.4)
    s.free(X,Y,130,202,a)
    # The guide does not show a diagonal road across the east terraces.
    # Keep a maintenance walk on the straight, stopping short of the woods.
    s.road("体育场东侧",[(-217.62,225),(-217.44,254),(-217.07,273)],3.25,"walk")
    import inlet
    s.road("体育场南门",[inlet.DOWN[-1],(-310.217,101.43),(-290,101.62),
                        (-251,102.03),(-227,104),(-218.7,115)],4.3,"walk",False,offset=.086)
