"""Measured roof profiles of the material centre and the long shop behind it.

Names follow the September 2024 campus guide. Only the red building is
labelled. The back walls, internal depths and the loading yard are estimates.
"""
from contextlib import ExitStack
from math import pi
from shapely.geometry import Polygon

import poly_site as a

RED="northCourt"
SHOP="northWorks"
# Distances of the unobserved northern eaves, in the front building's axes.
N=a.K+4.884
Q=a.E+a.W-a.T
BASE=a.THRESHOLD
HALL_BASE=2.422
GUTTER=.653
DOORS=(-13.476,10.649)


def solids(c,key,p,location,angle):
    def make(l,r,s,n,b,h,tone="stone"):
        p.block(l,r,s,n,b,h,tone)
        c.obstacle(key,*location((l+r)*.5,(s+n)*.5),r-l,n-s,b,h-b,angle)
    return make


def tile(p,d,tri):
    # Split along lines of equal height. The course shadows and red caps
    # follow the actual inclined roof when viewed from any direction.
    x,y,z=tri
    if (y[0]-x[0])*(z[1]-x[1])<=(z[0]-x[0])*(y[1]-x[1]):
        raise ValueError(("folded roof",tri))
    p.panel(tri,"slope_red")
    lo,hi=sorted((min(q[2] for q in tri),max(q[2] for q in tri)))
    for j in range(1,18):
        line=lo+(hi-lo)*j/18
        parts=[]
        for i,u in enumerate(tri):
            v=tri[i-1]
            if (u[2]-line)*(v[2]-line)>=0.:continue
            t=(line-u[2])/(v[2]-u[2])
            parts.append((u[0]+(v[0]-u[0])*t,u[1]+(v[1]-u[1])*t,line))
        if len(parts)==2:d.tube(*parts,.016,"slope_scarlet",5)


def roof(p,d):
    w,i,t=a.W,a.I,a.T
    low=a.eave()+[(w,Q),(i,Q),(i,N),(-i,N),(-i,Q),(-w,Q)]
    outer=Polygon(low)
    p.prism(outer,a.H-.495,a.H,"pearl")
    p.prism(outer.buffer(.022,join_style="mitre"),a.H-.052,a.H+.047,"tile_dark")
    top=a.curb()
    lip=Polygon(top)
    # Recessed flat centre with parapet, pale coping and a dark membrane.
    p.prism(lip,a.R-.57,a.R-.414,"membrane")
    p.prism(lip.difference(lip.buffer(-.203,join_style="mitre")),a.R-.43,a.R,"clad")
    cap=lip.buffer(.026,join_style="mitre")
    d.prism(cap.difference(lip.buffer(-.238,join_style="mitre")),a.R-.047,a.R+.014,"white")
    for k in (-1,1):d.tube((k*t,a.K,a.R-.361),(k*t,a.E,a.R),.114,"terra",8)
    low=[(*b,a.H+.047) for b in low]
    high=[(*b,a.R-.361) for b in top]+[(-t,a.E,a.R),(t,a.E,a.R)]
    links=[0,0,0,1,2,3,4,5,5,5,9,9,6,7,8,8]
    for j,y in enumerate(low):
        x=low[j-1]
        u,v=high[links[j-1]],high[links[j]]
        tile(p,d,(x,y,v))
        if u!=v:tile(p,d,(x,v,u))
        d.tube(x,y,.078,"tile_dark",7)
        valley=j in (2,3,6,7,12,13)
        d.tube(y,v,.073 if valley else .106,"tile" if valley else "terra",7)


def body(c,p):
    # Recess the casements in wall strips. The wall behind the entrance
    # stays closed. Nothing here asserts a room plan for the institute.
    from masonry import SchoolWalls
    walls=SchoolWalls(c,RED)
    i=a.I+GUTTER
    x=a.W-GUTTER
    front=a.D+GUTTER
    back=N-GUTTER
    up=a.H-.495
    u=a.C-GUTTER
    z=1.329
    cut=.372
    wing=Q-GUTTER
    center=a.F+GUTTER
    levels=((4.287,6.086),(8.255,9.91))
    main=((4.317,6.137),(8.414,10.013))
    def core(l,r,s,n,near=True,far=True,w=0.,e=0.,low=z,top=up):
        south=s+(cut if near else 0.)
        north=n-(cut if far else 0.)
        p.block(l+w,r-e,south,north,low,top,"clad")
        if low<4.:
            c.obstacle(RED,*a.world((l+r)*.5,(s+n)*.5),r-l,n-s,low,top-low,a.ANGLE)
    def face(x,y,yaw,start,end,holes,seed=0,h=levels,l=z,t=up):
        walls.face(p,x,y,yaw,start,end,l,t,h,holes,colour="clad",
                   guard=False,sash="pearl",seed=seed,crown=False)
    core(-i,i,front,back)
    face(0.,back,pi,-i,i,[(j*3.347,1.957,3) for j in range(-3,4)],3)
    # Short blind stretch between the two returns is hidden by the porch.
    p.block(-u,u,front,front+cut,z,up,"clad")
    for k in (-1,1):
        l,r=sorted((k*i,k*x))
        core(l,r,GUTTER,wing,w=cut if k<0 else 0.,e=cut if k>0 else 0.)
        # Flank windows, their inner pair and the AC cabinet visible in G.
        face(0.,GUTTER,0.,l,r,sorted((t*k,2.031,3) for t in (17.122,19.612)),2)
        face(0.,wing,pi,-r,-l,sorted((-t*k,1.953,3) for t in (16.491,20.105)),4)
        mid=(wing+GUTTER)*.5
        half=(wing-GUTTER)*.5-cut
        face(k*x,mid,k*pi*.5,-half,half,
             [(b,1.854,3) for b in (-6.537,-3.325,0.,3.325,6.537)],1)
        l0,r0=sorted((k*u,k*i))
        face(0.,front,0.,l0,r0,sorted((k*t,1.494,2) for t in (8.397,11.826)),1)
        walls.ac(p,i*k,1.169,8.736,-pi*.5*k)
        p.block(l-.066,r+.066,GUTTER-.079,wing+.069,6.434,6.892,"porcelain")
        p.block(l-.046,r+.046,GUTTER-.051,wing+.055,1.68,3.165,"slate")
        l,r=sorted((2.929*k,u*k))
        core(l,r,center,front,far=False,top=6.63)
        face(0.,center,0.,l,r,[(k*4.863,2.941,4)],1,main[:1],z,6.63)
        p.block(l-.057,r+.057,center-.063,front-.075,1.729,3.166,"slate")
        for u0,y0,rot in [(x*k,wing-.568,pi*.5*k),(x*k,GUTTER+.665,pi*.5*k),
                         (12.938*k,front,0.),(5.981*k,back,pi)]:
            with p.at(u0,y0,0.,rot):
                p.tube((0,-.174,2.13),(0,-.174,10.488),.072,"metal",9)
                for j in range(6):
                    p.tube((0,-.174,2.534+j*1.487),(0,-.174,2.592+j*1.487),.089,"silver",8)
                    p.box(0.,-.082,2.56+j*1.487,.034,.192,.051,"rail")
    core(-u,u,center,front,far=False,low=6.63)
    face(0.,center,0.,-u,u,[(-4.738,3.068,4),(0.,4.056,5),
         (4.738,3.068,4)],0,main[1:],6.63,up)
    p.block(-2.929,2.929,1.476,front,1.42,6.63,"shadowline")
    c.obstacle(RED,*a.world(0.,1.488),5.858,.431,1.43,5.2,a.ANGLE)
    p.block(-i,i,front-.079,back+.069,6.434,6.892,"porcelain")
    p.block(-i,i,front-.064,back+.063,1.68,3.165,"slate")
    # Keep the visible soffit below the beam. Coincident down-facing
    # faces at 6.630 m suppressed the indirect light in Cycles.
    p.block(-u-.053,u+.053,center-.079,front-.076,6.588,6.892,"porcelain")


def entrance(p,d):
    from lixing_terrace import wedge,edge
    center=a.F+GUTTER
    # The awning follows the middle bay only. Its thin cream fascia
    # clears the first-floor windows. Brackets and returns are estimates.
    w=7.775
    y=-2.734
    top=7.448
    high=8.127
    base=6.966
    p.block(-w,w,y,center,base,top-.082,"pearl")
    p.block(-w+.08,w-.08,center,0.,base+.036,top-.139,"stone")
    wedge(p,-w+.141,w-.141,y-.081,center+.018,top,high,"slope_scarlet",top-.104)
    d.box(0.,y-.044,top-.043,2*w-.054,.151,.095,"slope_drain")
    for j in range(107):
        x=(j-53)*(w-.175)/53.
        d.tube((x,y-.081,top),(x,center+.018,high),.022,"slope_red",5)
    for j in range(1,6):
        v=y-.081+(center+.099-y)*j/6
        d.box(0.,v,top+(high-top)*j/6,2*w-.274,.044,.029,"terra")
    for k in (-1,1):
        x=6.736*k
        for y0,z0 in ((center-.197,6.864),(y+.073,base-.07)):
            d.box(x,y0,z0,.217,.34,.171,"metal")
        d.tube((x,center,6.349),(x,y+.079,base),.066,"bronze",7)
        for j in range(3):
            d.tube((k*(.912+j*1.914),y+.509,base-.029),
                   (k*(.912+j*1.914),y+.509,base+.021),.097,"beam",12)
    # Shallow glazed lobby backing: no equipment or floor plan inferred.
    p.block(-2.924,2.924,1.292,1.522,BASE+.016,6.622,"pane0")
    p.block(-2.895,2.895,1.18,1.303,5.966,6.611,"wall")
    for j in range(6):
        x=(j-2.5)*.963
        d.box(x,1.257,4.174,.872,.049,2.256,"pane1" if j in (2,3) else "pane2")
        d.box(x,1.254,5.686,.897,.047,.538,"green_glass")
        d.box(x,1.18,3.085,.962,.103,.157,"silver")
        if j in (2,3):
            a0=.153 if j==3 else -.153
            d.tube((a0,1.01,3.765),(a0,1.01,4.579),.023,"brass",10)
            for z in (3.805,4.53):d.tube((a0,1.01,z),(a0,1.247,z),.018,"brass",8)
    for j in range(-3,4):p.box(j*.963,1.198,4.475,.066,.13,3.047,"metal")
    for z in (BASE+.04,5.358,5.996):
        p.box(0.,1.196,z,5.818,.157,.087,"metal")
    for x in (-2.924,2.924):d.box(x,-.127,4.725,.037,2.572,3.552,"porcelain")
    # Three rises to a single top landing. Joint lines follow the tread.
    p.block(-2.922,2.922,a.LANDING,1.303,1.323,BASE,"stair")
    for j in range(3):
        z=BASE-a.RISE*j
        v=a.LANDING-a.GO*j
        if j:p.block(-2.922,2.922,v,v+a.GO,1.329,z,"stair")
        edge(d,0.,v,5.838,z)
        for k in range(-3,4):
            d.top(k*.782,v+.173,z+.0012,.005,.333,"seam")
    for k in (-1,1):
        u=3.063*k
        p.box(u,(a.TOE+center)*.5,2.581,.281,center-a.TOE,1.248,"stone")
        p.box(u,(a.TOE+center)*.5,3.248,.322,center-a.TOE+.057,.091,"marble_cap")
    for k in range(-3,4):d.top(k*.782,-.463,BASE+.0012,.005,3.028,"seam")
    for j in range(4):d.top(0.,-1.822+j*.752,BASE+.0014,5.839,.006,"seam")


def ridge(p,d,width,depth,h,r,tone,weather=False):
    # A folded edge and vertical gable return close the two sloping sheets.
    x=width*.5
    y=depth*.5
    z=h+r
    p.box(0.,y,h-.112,width,depth,.188,"clad")
    for k in (-1,1):
        b=y*(1+k)
        row=[(-x,b,h),(x,b,h),(x,y,z),(-x,y,z)]
        p.panel(row if k==-1 else row[::-1],tone)
        p.box(0,b,h-.09,width,.123,.186,"clad" if weather else tone)
        g=[(k*x,0.,h-.019),(k*x,depth,h-.019),(k*x,y,z)]
        p.panel(g if k==1 else g[::-1],"clad")
        for end in (0.,depth):
            p.tube((k*x,end,h),(k*x,y,z),.115,tone,6)
        count=round(width/.401)
        for j in range(1,count):
            u=(j/count-.5)*width
            d.tube((u,b,h),(u,y,z),.027,"silver" if weather else "slope_rose",5)
            if weather and (j*41+13)%11<6:
                left=u-.182
                l=1.-.1*((j+1)*7%6)
                pts=[(left,b,h+.009),(u+.184,b,h+.009),
                     (u+.184,b-k*l*y,h+l*r+.009),(left,b-k*l*y,h+l*r+.009)]
                d.panel(pts if k==-1 else pts[::-1],"canopy_oxide" if j%2 else "roof_rust")
    p.tube((-x,y,z),(x,y,z),.101,"porcelain" if weather else "rose_eave",8)


def stores(c,p,h,d):
    x=a.WIDTH*.5-.538
    z=a.M-.201
    make=solids(c,SHOP,p,a.rear,a.HALL)
    make(-x,x,1.481,a.LENGTH-.545,1.608,z,"porcelain")
    start=-x
    for u in DOORS:
        l,r=u-1.7295,u+1.7295
        make(start,l,.545,1.481,1.629,z,"porcelain")
        p.block(start,l,.478,.577,HALL_BASE-.255,2.846,"slate")
        p.block(l,r,.545,1.481,7.772,z,"porcelain")
        p.block(l,r,.545,1.481,1.709,HALL_BASE,"service")
        p.block(l,r,1.425,1.492,HALL_BASE,7.772,"iron")
        start=r
    make(start,x,.545,1.481,1.629,z,"porcelain")
    p.block(start,x,.478,.577,HALL_BASE-.255,2.846,"slate")
    ridge(h,d,a.WIDTH,a.LENGTH,a.M,.694,"rose")
    u=x+5.339
    make(u-3.742,u+3.742,.394,17.824,1.537,7.21,"clad")
    with h.at(u,-.216),d.at(u,-.216):
        ridge(h,d,8.211,18.616,7.405,1.228,"canopy_tin",True)


def warehouse(p,d):
    # Deep returns, piers and closed shutter leaves. Only opening widths
    # and the red sheet envelope are legible. The handles are indicative.
    for u in (-15.942,-10.577,-4.389,1.677,7.689,13.605):
        p.box(u,.487,5.372,.336,.193,6.171,"clad")
    p.box(0.,.475,7.99,42.957,.183,.379,"clad")
    for j,x in enumerate(DOORS):
        with p.at(x,.545),d.at(x,.545):
            for k in (-1,1):
                p.box(k*1.696,.388,5.094,.087,.799,5.362,"gunmetal")
                p.box(k*1.481,.81,2.732,.156,.193,.483,"silver")
            p.box(0.,.453,7.59,3.32,.795,.317,"metal")
            for q in range(43):
                d.box(0.,.874,2.534+q*.114,3.347,.074,.095,("gunmetal","iron")[j])
            for u in (-1.347,1.347):
                d.box(u,.791,3.399,.351,.074,.057,"chrome")
            d.box(0.,.873,HALL_BASE+.053,3.391,.128,.126,"black")
    # In Z the two clear jambs flank a band masked by trees. Continue
    # a strip of high lights across the uncertain central portion.
    for x,w in [(-18.993,4.686),(-7.54,3.484),(-1.463,3.434),(4.51,3.579),(17.893,5.437)]:
        p.box(x,.524,6.952,w,.058,.962,"pane0")
        n=round(w/.61)
        for j in range(n+1):d.box(x+(j/n-.5)*w,.453,6.952,.051,.111,1.04,"silver")
        for z in (6.438,7.46):p.box(x,.466,z,w+.11,.174,.081,"metal")
    w=a.WIDTH*.5-.538
    for k in (-1,1):
        with p.at(k*w,a.LENGTH*.5,0.,k*pi*.5),d.at(k*w,a.LENGTH*.5,0.,k*pi*.5):
            for j in (-2,-1,0,1,2):
                p.box(j*4.774,-.043,5.993,.297,.218,7.94,"clad")
            for j in range(4):
                x=(j-1.5)*4.774
                p.box(x,-.073,7.38,3.41,.166,1.254,"pane1")
                for i in range(7):
                    d.box(x+(i-3)*.559,-.179,7.38,.059,.112,1.289,"metal")
                for z in (6.73,8.03):d.box(x,-.155,z,3.55,.174,.086,"metal")
    for y0,rot in ((.545,0.),(a.LENGTH-.545,pi)):
        with p.at(0.,y0,0.,rot):
            for x in (-21.5,-7.62,7.62,21.5):
                p.tube((x,-.236,2.121),(x,-.236,a.M-.131),.086,"metal",9)
                for j in range(5):p.box(x,-.107,2.767+j*1.59,.044,.252,.035,"silver")
    p.box(0.,a.LENGTH-.51,2.566,2*w,.164,.622,"service")
    for j in range(10):
        u=(j-4.5)*4.243
        p.box(u,a.LENGTH-.479,6.279,.266,.145,7.211,"shell")
    x=w+5.339
    p.box(x,.342,4.022,3.41,.131,3.229,"canopy_slip")
    for u in (-1.723,0.,1.723):p.box(x+u,.251,4.033,.08,.096,3.27,"metal")
    for j in range(14):d.box(x,.226,2.612+j*.211,3.407,.074,.026,"silver")
    p.box(x,.279,6.381,3.921,.252,.573,"brass")


def cameras(c):
    for name,title,eye,goal,lens in (
        ("Aerial","北侧双坡屋面和南侧红顶",(-43.,-41.,57.),(0.,19.,5.),33.2),
        ("Approach","金陵大道北望",(2.859,-19.91,4.181),(1.713,2.,6.489),20.27),
        ("Entry","研究中心门廊",(-6.716,-9.17,4.041),(.517,.128,5.251),21.67),
        ("West","西侧翼部与窗列",(-32.337,-6.661,4.228),(-21.481,7.237,6.293),25.),
        ("East","东侧看退进",(17.552,-8.654,15.87),(12.531,4.361,7.812),18.03),
        ("Rear","从后院看北立面",(6.33,32.85,4.127),(3.829,14.615,7.14),19.6),
        ("Deck","从东北看平顶与翼部",(25.423,24.627,27.277),(7.64,8.489,11.25),26.74),
        ("Yard","双坡长屋与侧棚",(-24.145,23.513,4.088),(-.824,35.441,6.671),22.84),
        ("Shed","锈迹与折面",(34.223,24.571,5.462),(24.611,35.185,6.998),23.28)):
        c.camera("Poly"+name,"高分子楼一带 · "+title,a.world(*eye),a.world(*goal),lens)
    for label,title,eye,target,width in (
        ("Front","南立面",(0.,-64.,8.354),(0.,0.,8.354),51.55),
        ("Back","北立面",(0.,75.,8.354),(0.,9.,8.354),51.55),
        ("Side","东立面",(81.,8.424,8.354),(0.,8.424,8.354),26.92),
        ("Left","西立面",(-81.,8.424,8.354),(0.,8.424,8.354),26.92)):
        c.camera("Poly"+label,"高分子工程材料研究中心 · "+title,
                 a.world(*eye),a.world(*target),51.,ortho=width)
    for k,title,v in (("Front","南",-74.),("Back","北",85.)):
        c.camera("PolyStore"+k,"双坡长屋 · "+title+"立面",
                 a.rear(4.7,v,6.57),a.rear(4.7,13.,6.57),51.,ortho=58.2)


def build(c,s):
    c.group(RED,"高分子工程材料研究中心 · 红顶楼",ref="2024-09 guide · VR 3-05, 3",
            xy=a.world(0.,8.75))
    with ExitStack() as stack:
        parts=[c.part(RED,k,n) for k,n in (("body",0),("tiles",0),("ridges",1),
                    ("porch",0),("door",1))]
        for p in parts:stack.enter_context(p.at(a.X,a.Y,0.,a.ANGLE))
        body(c,parts[0])
        roof(*parts[1:3])
        entrance(*parts[3:])
    s.free(*a.world(0.,8.77),a.W*2.,Q-a.F,a.ANGLE)
    c.group(SHOP,"网球场东侧 · 双坡长屋及侧棚（用途待核）",
            ref="VR 3-05, 3 · guide outline only",xy=a.rear(0.,12.5),confidence="provisional")
    with ExitStack() as stack:
        parts=[c.part(SHOP,k,n) for k,n in (("body",0),("roof",0),("seams",1),
                    ("panels",0),("shutters",1))]
        for p in parts:stack.enter_context(p.at(*a.rear(0.,0.),0.,a.HALL))
        stores(c,*parts[:3])
        warehouse(*parts[3:])
    s.free(*a.rear(4.64,12.5),54.2,a.LENGTH+.87,a.HALL)
    cameras(c)
