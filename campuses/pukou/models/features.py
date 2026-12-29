"""Campus landscape structures, small landmarks, and removable city backdrop."""
from math import pi,tau,sin,cos,atan2,hypot
from random import Random
from shapely.geometry import Point,LineString
from details import sign,stairs,handrail,glass_wall
from blocks import wing


def stage(c,s):
    """Three pale arches and a pond. Radius, seats and grade inferred."""
    key=c.group("music","音乐台",ref="2024 guide · 管委会风景",xy=(-125,99))
    p=c.part(key,"arcade");d=c.part(key,"seating",1)
    z=-.91
    with p.at(-130,106,z):
        p.cyl(0,0,-2.54,11.3,2.48,"stone",40)
        p.cyl(0,0,-.06,11.56,.21,"light_walk",40)
        for j in (-1,0,1):
            p.arch(5.43*j,0,.16,5.45,1.06,7.71,4.09,4.51,"pale",18)
            for side in (-1,1):
                t=5.43*j+side*2.48
                p.box(t,0,.51,.77,1.6,.72,"stone")
                p.box(t,0,4.08,.69,1.66,.33,"stone")
                p.box(t,0,3.78,.68,1.43,.19,"pearl")
                p.box(t,0,7.44,.72,1.76,.36,"stone")
        p.box(0,0,7.88,17.41,1.78,.31,"pale")
        p.box(0,0,8.12,17.79,1.86,.23,"stone")
        p.box(0,0,8.37,17,1.45,.37,"wall")
        for k in range(5):p.box(0,0,7.04+k*.14,16.52,1.17,.06,"stone")
    # Shallow horseshoe seating overlooking the water. Keep a gap for access.
    for side in (-1,1):
        for k in range(8):
            r=15.3+k*1.14;zp=-1.65+.21*k
            points=[]
            for i in range(18):
                a=side*(.126+i*.095)
                points.append((-130+r*sin(a),96-r*cos(a)))
            for a,b in zip(points,points[1:]):
                d.girder(a,b,zp-1.4,zp,1.33,"slate")
                d.girder(a,b,zp,zp+.11,1.27,"stone" if k%3==0 else "turf")
    s.free(-130,93,53,52)
    c.obstacle(key,-130,106,16.4,1.09,z,8.3)
    s.road("音乐台径",[(-120,55),(-129,76),(-130,82)],3.12,"walk",False)


def pavilion(c,s,x,y,title,key,shade,roof):
    key=c.group(key,title,ref="2024 guide · 校管委会照片",xy=(x,y))
    p=c.part(key,"posts");d=c.part(key,"eaves",1)
    z=s.z(x,y)
    with p.at(x,y,z),d.at(x,y,z):
        for j in range(3):p.box(0,0,-.34+j*.155,7.55-.51*j,7.55-.51*j,1.061,"stone")
        p.box(0,0,.524,6.41,6.41,.145,"tile")
        for u in (-1,1):
            for v in (-1,1):
                p.cyl(u*2.56,v*2.56,.58,.208,3.84,shade,10)
                p.cyl(u*2.56,v*2.56,.51,.289,.23,"slate",10)
                p.box(u*2.56,v*2.56,4.02,.69,.69,.38,"timber")
        for j in range(4):
            with p.at(yaw=j*pi/2),d.at(yaw=j*pi/2):
                p.box(0,-2.56,4.24,6.38,.41,.61,"wood")
                if j:
                    p.box(0,-2.59,.98,4.83,.45,.18,"mahogany")
                    for a in range(-6,7):d.box(.352*a,-2.62,1.29,.065,.095,.76,"wood")
                    p.box(0,-2.63,1.62,4.79,.117,.15,"mahogany")
                for a in range(-6,7):d.box(.41*a,-2.96,4.34,.23,1.28,.21,"tile")
                # Radial tiles grow out from a pyramidal cap and curl up at the corners.
                def at(k,f):
                    t=k/7
                    w=.13+3.91*f
                    return (t*w,-w,6.72-2.13*(f**.6)+.79*f**3*abs(t)**4)
                for k in range(-7,7):
                    for h in range(6):
                        a,b=at(k,h/6),at(k+1,h/6)
                        A,B=at(k,(h+1)/6),at(k+1,(h+1)/6)
                        p.panel([a,A,B,b],roof)
                        d.tube(a,A,.081 if k!=-7 else .113,roof,5)
                    d.tube(at(k,1),at(k+1,1),.128,"dark",6)
                p.tube(at(7,1),(4.55,-4.55,5.87),.121,roof,6,end=.051)
        p.cyl(0,0,6.51,.31,.29,"dark",10)
        p.oval(0,0,7.04,.32,.32,.39,"dark")
        p.box(0,-2.81,3.99,3.92,.12,.87,"pine")
        sign(p,title,0,-2.92,3.98,.46,"gold",spacing=1.25,serif=True)
    s.free(x,y,11,11)
    for a in (-1,1):
        for b in (-1,1):c.obstacle(key,x+a*2.56,y+b*2.56,.51,.51,z,4.08)


def lion(c,s):
    key=c.group("lion","世纪雄狮及名人园",kind="prop",ref="VR 2-01 / 1-21 · 2024 guide",xy=(-284,-217))
    p=c.part(key,"stone")
    x,y=-284,-215;z=s.z(x,y)+.06
    with p.at(x,y,z,-.69):
        p.box(0,0,.54,4.7,2.64,1.6,"tile")
        p.box(0,0,1.34,4.93,2.72,.17,"socle")
        sign(p,"世纪雄狮",0,-1.36,.87,.37,"gold",serif=True)
        p.oval(-.35,0,2.22,1.45,.65,.87,"granite",14)
        p.oval(.66,0,2.92,.79,.69,.8,"rock",13)
        p.oval(.93,-.11,3.07,.58,.59,.58,"granite",12)
        p.oval(1.38,-.24,2.99,.29,.37,.21,"stone",9)
        for side in (-1,1):
            p.oval(.7,side*.43,3.48,.19,.16,.23,"granite",7)
            p.oval(.71,side*.4,1.94,.26,.22,.66,"granite",8)
            p.oval(.81,side*.44,1.43,.36,.24,.16,"granite",8)
            p.oval(-1.16,side*.42,1.86,.56,.3,.56,"granite",9)
        p.tube((-1.64,.2,2.34),(-2.02,.58,1.48),.117,"granite",7)
    c.obstacle(key,x,y,5,3,z,4,-.69)
    s.free(x,y,8,8)
    for x,y in [(-259,-195),(-299,-243),(-240,-145),(61,-112),(66,-75),(36,-45)]:
        z=s.z(x,y)
        with p.at(x,y,z):
            p.cyl(0,0,-.4,2.64,.61,"granite",12)
            p.box(0,0,1.09,1.21,1.09,1.87,"sandstone")
            p.box(0,-.57,1.34,.6,.082,.36,"bronze")
            p.oval(0,0,2.3,.47,.31,.41,"bronze",9)
            p.oval(0,0,2.73,.218,.223,.311,"bronze",9)
        s.free(x,y,6,6)


def perimeter(c,s):
    key=c.group("fences","校界、步道与次入口","prop","OSM w89782182 · 2024 guide · VR 2-16",(-300,-35))
    p=c.part(key,"entries");d=c.part(key,"wall",1)
    doors=[(-653,-397,0,25),(-783,-185,-pi/2,22),(-246,311,.93,20),(55,87,pi,12)]
    for x,y,a,w in doors:
        z=s.z(x,y)
        with p.at(x,y,z,a):
            for side in (-1,1):
                p.box(side*w*.43,0,1.96,1.16,1.28,5.16,"stone")
                p.box(side*w*.43,0,4.56,1.73,1.89,.3,"cool")
                p.box(side*w*.43,0,4.94,1.87,1.94,.42,"pale")
                for j in range(8):
                    p.box(side*(w*.43-1-j*.23),0,.86,.073,.14,1.53,"rail")
                for h in (.21,1.36):p.box(side*(w*.43-1.68),0,h,2.11,.14,.11,"rail")
            p.box(w*.43+4,.52,1.32,5.2,4.32,3.36,"wall")
            glass_wall(p,w*.43+4,-1.69,.92,5.05,1.86,1,5,"reflect")
            p.box(w*.43+4,.42,3.07,6.2,5.49,.39,"tile")
            p.box(w*.43+4,.42,3.32,6.38,5.55,.12,"sand")
        s.free(x,y,w+16,18,a)
    for a,b in zip(s.boundary.exterior.coords,list(s.boundary.exterior.coords)[1:]):
        length=hypot(b[0]-a[0],b[1]-a[1]);n=max(1,round(length/4.84))
        def at(i):
            x=a[0]+i/n*(b[0]-a[0]);y=a[1]+i/n*(b[1]-a[1])
            return x,y,s.z(x,y)
        for j in range(n):
            x,y,z=at(j);u,v,t=at(j+1)
            if y<-421 and (abs(x)<35 or abs(x+653)<23):continue
            if any(hypot(x-X,y-Y)<W*.78 for X,Y,A,W in doors):continue
            if -.11<y+186<6 and x<-763:continue
            d.box(x,y,z+.79,.39,.39,1.93,"stone")
            d.box(x,y,z+1.78,.48,.48,.15,"pale")
            h=min(z,t)
            d.girder((x,y),(u,v),h-.42,h+.35,.28,"rock")
            for k in (.44,1.44):d.tube((x,y,z+k),(u,v,t+k),.049,"rail",5)
            for i in range(1,9):
                a0,b0,c0=at(j+i/9)
                d.box(a0,b0,c0+.94,.043,.043,1.22,"iron")


def outer_districts(c,s,group):
    """Off-campus context inferred from 1_l, 1_f, 1_b, 3-04_l and 3-05_f.
    The mesh belongs to the optional city group, never the surveyed campus.
    """
    r=Random(44622)
    roads=c.part(group,"streets")
    def road(a,b,w=9):
        s.strip(roads,a,b,w,"asphalt",.039,3.6)
        if w<6.5:return
        length=hypot(b[0]-a[0],b[1]-a[1])
        n=max(1,round(length/26))
        def along(t):
            return a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
        for j in range(n):
            s.strip(roads,along((j+.13)/n),along((j+.62)/n),.167,"paint",.108)
    for y in (424,505,595):
        road((-920,y),(-240,y),7.3 if y!=424 else 13)
    for x in (-816,-719,-550,-427,-352,-247):
        road((x,424),(x,634),5.6)
    road((-829,-622),(-817,421),14.6)
    road((-971,-570),(-964,412),8.8)
    for y in (-379,-288,-175,-128,0,94,181,331):
        road((-961,y),(-818,y),5.75)
    road((-964,405),(-815,405),9.3)
    road((-965,-565),(-549,-565),11.91)
    road((-971,-612),(397,-598),9.4)
    road((267,-455),(279,547),12.94)
    road((358,-453),(352,553),9.7)
    road((-161,516),(353,505),7.71)
    for y in (183,252,311,371,467):
        road((119,y),(295,y),5.1)
    # East, southwest and northern housing seen from high campus viewpoints.
    q=c.part(group,"estates")
    def terrace(x,y,w,d,h,angle,roof=True):
        z=s.z(x,y)-1.63
        with q.at(x,y,z,angle):
            shade=r.choice(("sand","far","grid","cool","plaza2"))
            q.box(0,0,h*.5-.91,w,d,h+1.82,shade)
            q.box(0,0,h,w+.47,d+.48,.257,"stone")
            if roof:
                m=r.choice(("tile","rust","terra","brick"))
                for i in (-1,1):
                    q.panel([(-w*.508,d*.533*i,h+.18),(w*.508,d*.533*i,h+.18),
                             (w*.423,0,h+1.83),(-w*.423,0,h+1.83)],m)
                    q.panel([(i*w*.508,-d*.533,h+.18),(i*w*.508,d*.533,h+.18),(i*w*.423,0,h+1.83)],m)
            else:
                q.top(0,0,h+.131,w-.45,d-.45,"slate")
            for i in (-1,1):
                with q.at(0,i*(d/2+.031),0,0 if i<0 else pi):
                    for j in range(1,round(h/3.05)):q.wall(0,-.07,j*3.02,w-.95,1.39,"far_shade")
                    for j in range(max(2,round(w/8))):
                        x0=w*((j+.52)/max(2,round(w/8))-.5)
                        q.box(x0,-.07,h*.5,1.4,.76,h+.22,shade)
    for row,y in enumerate((442,471,489)):
        for i in range(9):
            x=-766+i*60+row*5
            if i in (1,4) and row==2:continue
            terrace(x,y,r.uniform(39,47),11.91,r.choice((14.,15.2,17.7)),-.034)
    for row,y in enumerate((547,582)):
        for i in range(5):
            terrace(-174+i*63,y,37,13,17.72+row*2.8,-.025)
    for j in range(7):
        for i in (-1,1):
            x=-896+i*31.4
            y=32+j*41
            terrace(x,y,48,13.93,r.choice((12.21,15.33,19.17)),.032)
    # Slender tower pair at end of the west dormitory vista.
    for x,y,n in [(-930,-84,27),(-938,-35,30),(-892,-103,17),
                  (-903,-212,19),(-861,-256,14),(-868,-335,17)]:
        block(c,q,x,y,s.z(x,y),27.1,16.38,n,r)
    for x,y,w,d,n in [(306,124,36,15,23),(318,211,35,16,19),
                      (314,278,37,14,22),(309,337,39,17,17),(312,437,37,17,23)]:
        block(c,q,x,y,s.z(x,y),w,d,n,r)
    for j in range(3):
        for i in range(4):
            terrace(-782+55*i,-496-j*21,40,14,10.2,.024,True)
    for i in range(6):
        terrace(-221+77*i,-534,64.7,42.62,14.73,.018,False)
    for i in range(4):
        terrace(391,-320+i*142,97.4,25.82,15.14,pi/2,False)
    for i in range(2):
        for j in range(3):
            terrace(-135+j*63,387+i*39,49,18,17.72,.008,True)


def context(c,s):
    """No inferred offsite feature is counted as an on-campus building."""
    rng=Random(31707)
    key=c.group("city","校外背景 · 可隐藏","context","OSM low-detail context · inferred skyline",(-310,0),"context")
    outer_districts(c,s,key)
    p=c.part(key,"mapped")
    for way,(tags,g) in s.vec.items():
        if "building" not in tags or s.boundary.contains(g.centroid):continue
        x0,y0,x1,y1=g.bounds
        x=(x0+x1)/2;y=(y0+y1)/2;w=x1-x0;d=y1-y0
        z=s.z(x,y)
        if tags.get("building:levels")=="33":
            block(c,p,x,y,z,w,d,33,rng)
        else:p.prism(g,z-5,z+9.34,"far_shade")
    p=c.part(key,"skyline")
    # Only the NE cluster is traced from OSM. The remainder is an occlusion background.
    for i in range(2):
        for j in range(5):
            x=92+68*j+i*28
            y=536+56*i
            block(c,p,x,y,s.z(x,y)-1.1,rng.uniform(45,64),14,rng.randrange(21,30),rng)
    for j in (0,1,2,5,6,8,9):
        x=-1013+rng.uniform(-6,7);y=-340+j*88
        block(c,p,x,y,s.z(x,y),26,44,rng.randrange(14,24),rng)
    for j in range(6):
        x=-678+84*j;y=550+rng.uniform(-17,16)
        block(c,p,x,y,s.z(x,y),60,16,rng.randrange(8,14),rng)
    for x,y,w,d in [(-119,238,96,17),(-66,208,17,62),(-43,269,104,23),(-121,294,152,18),
                    (-20,322,82,18),(-417,-551,171,114),(315,-153,77,28),(318,-251,71,18)]:
        block(c,p,x,y,s.z(x,y),w,d,rng.randrange(4,7),rng)
    # Extend the model with a low skirt and a broad colour field. No black border in aerial views.
    p=c.part(key,"hills")
    x0=float(s.X[0]);y0=float(s.Y[0]);x1=float(s.X[-1]);y1=float(s.Y[-1])
    for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
        n=round(hypot(b[0]-a[0],b[1]-a[1])/s.step)
        for i in range(n):
            u=a[0]+(b[0]-a[0])*i/n;v=a[1]+(b[1]-a[1])*i/n
            x=a[0]+(b[0]-a[0])*(i+1)/n;y=a[1]+(b[1]-a[1])*(i+1)/n
            p.panel([(u,v,-23),(x,y,-23),(x,y,s.z(x,y)),(u,v,s.z(u,v))],"turf0")
    p.top(-304,0,-22.8,6000,6500,"turf1")
    # Profile of the long low ridge behind the track.
    for j in range(8):
        x=-790+145*j
        p.oval(x,952+rng.randrange(-61,80),-72,rng.uniform(236,372),rng.uniform(235,322),
               143+39*sin(j*.59),"leaf2_2" if j%2 else "shade",24,7,rng,.14)
    for j in range(28):
        a=tau*j/28
        x=-304+1450*cos(a);y=1510*sin(a)
        p.oval(x,y,-91,rng.uniform(389,661),rng.uniform(270,580),rng.uniform(105,198),
               rng.choice(["shade","leaf2_3","leaf0_2"]),16,6,rng,.34)
    # Lattice radio mast west of the hall, retained as an estimate from the school photograph.
    for j in range(3):
        a=tau*j/3;x=-38+cos(a)*.61;y=33+sin(a)*.61
        p.cyl(x,y,s.z(x,y),.115,34,"iron",6)
    for i in range(18):
        z=i*1.91-2.8
        p.cyl(-38,33,z,.86,.084,"slate",6)
        if i>12:
            p.box(-37.11,33,z+.89,.29,.68,1.51,"iron")
            p.box(-38.89,33,z+.81,.23,.59,1.32,"rail")
    p.cyl(-38,33,30.44,.068,4.51,"iron",6)
    s.free(-38,33,4,4)


def block(c,p,x,y,z,w,d,n,rng):
    with p.at(x,y,z):
        h=n*2.96
        p.box(0,0,h/2-2,w,d,h+4,rng.choice(("far","far_shade","cool","sand")))
        p.box(0,0,h+.16,w+.49,d+.49,.43,"far")
        for j in range(1,n):
            p.wall(0,-d/2-.026,j*2.96,w-.84,1.67,"slate")
            with p.at(0,d/2+.026,j*2.96,pi):
                p.wall(0,0,0,w-.84,1.57,"slate")
            with p.at(w/2+.027,0,j*2.96,pi/2):
                p.wall(0,0,0,d-.91,1.55,"slate")
            with p.at(-w/2-.027,0,j*2.96,-pi/2):
                p.wall(0,0,0,d-.91,1.55,"slate")
        count=max(2,round(w/4.6))
        for j in range(1,count):
            p.box(-w/2+j*w/count,-d/2-.15,h/2,.64,.36,h,"grid")
        for j in range(1,max(2,round(d/4.63))):
            p.box(w/2+.16,-d/2+j*d/max(2,round(d/4.63)),h/2,.44,.72,h,"far")
        for j in range(0,count,3):
            u=-w/2+(j+.53)*w/count
            p.box(u,-d/2,h/2,3.17,1.17,h+1.4,"far")
            p.box(u,0,h+1.54,4.73,5,3.28,"far")


def gardens(c,s):
    stage(c,s)
    pavilion(c,s,-76,48,"共青亭","youth","rust","pine")
    pavilion(c,s,-376,-234,"百年纪念亭","century","rust","slate")
    lion(c,s)
    perimeter(c,s)
    context(c,s)
    s.road("百年纪念亭步径",[(-385,-247),(-377,-239),(-371,-231),(-376,-222),(-392,-230),
                          (-392,-239),(-379,-241),(-334,-227)],2.47,"walk",False)
    s.road("名人园东",[(-260,-159),(-236,-194),(-277,-227),(-259,-253),(-262,-298)],2.31,"walk",False)
    s.road("共青亭山路",[(-90,21),(-84,41),(-75,45)],2.27,"walk",False)
    s.road("东北门",[(-125,53),(-109,70),(-104,121),(43,94),(56,79)],3.32,"walk",False)
