"""The stepped drive west of the former seventh canteen.

Keep the two parking surfaces, the west gates and the planting separate.
Ground to the north and circulation details are estimates. No number
plates, third-party signs or vehicle graphics are reproduced.
"""
from math import pi,atan2,ceil
import numpy as np
import seven as b
import seven_yard as y
from seven_shell import slab,cut,facade,axis
from ribbons import cover

KEY=y.KEY
Z=y.DRIVE_Z
LOW=y.BAYS


def block(c,a,d,z,h,width):
    u,v=(a[0]+d[0])*.5,(a[1]+d[1])*.5
    n,angle=axis(a,d)
    c.obstacle(KEY,*b.world(u,v),n,width,z,h,b.YAW+angle)


def levels(c,s):
    # A full retaining face on the low side, flush surface on the high side.
    p=c.part(KEY,"upper_slab")
    with p.at(b.X,b.Y,0.,b.YAW):
        slab(p,y.APRON,2.756,Z-.146,"foundation")
        slab(p,y.APRON,Z-.146,Z,"concrete")
    def meet(xy,h):
        u,v=b.uv(*xy.T)
        k=np.clip((u-y.SEAM)/(y.END-y.SEAM),.0,1.)
        return Z+k*(h-Z)
    q=c.part(KEY,"drives")
    for gate in y.GATES:
        # Stop on the road, beyond the break in the curb. An offset
        # of 2.5 mm avoids a coplanar overlap at the flared end.
        cover(s,q,y.shape(gate),"service",y.RD+.0025,adjust=meet)
    low=c.part(KEY,"lower_slab")
    cover(s,low,y.shape(y.PUBLIC),"concrete",y.PAVE)
    # Reserve the public strip on the outside of the glazed west wall
    # and both branches of the upper court for negotiating the entrances.
    s.reserve.extend([y.shape(y.PUBLIC),y.shape(y.APRON),*[y.shape(a) for a in y.GATES]])


def divider(c):
    e=y.LOW_WALL
    p=c.part(KEY,"divider")
    cap=c.part(KEY,"divider_cap")
    q=c.part(KEY,"low_pocket",1)
    with p.at(b.X,b.Y,0.,b.YAW),cap.at(b.X,b.Y,0.,b.YAW),q.at(b.X,b.Y,0.,b.YAW):
        slab(p,e,2.708,7.631,"seven_reveal")
        slab(p,e,7.631,7.732,"soil")
        for i,(a,d) in enumerate(zip(e,(*e[1:],e[0]))):
            z=8.929 if i in (3,4) else 8.048
            with facade(a,d,p,cap) as n:
                p.block(-.073,n+.073,-.142,.093,2.794,z-.116,"seven_face")
                cap.block(-.117,n+.124,-.167,.139,z-.13,z,"ash1")
                p.block(-.081,n+.081,-.151,.039,7.53,7.707,"seven_return")
                if i in (0,2):
                    for j in range(1,4):
                        cap.box(n*.5,-.148,3.138+.977*j,n-.05,.019,.029,"stone")
            block(c,a,d,2.91,z-2.91,.286)
        # Canted edge of the planted trough. Yellow-green strips in 2-17.
        for v in (31.599,32.092,32.573,33.069,33.554):
            for x in np.linspace(42.617,48.124,16):
                q.oval(-x,v,7.885,.269,.262,.229,"lemon" if int(x*3+v)%4==2 else "mint",6,3)
        cut(p,50.86,55.412,32.874,34.908,7.711,7.837,"dirt")


def gate(c):
    p=c.part(KEY,"fence")
    k=c.part(KEY,"pickets",1)
    a,d=47.374,51.604
    u=y.SEAM-.029
    with p.at(b.X,b.Y,0.,b.YAW),k.at(b.X,b.Y,0.,b.YAW):
        for v in (a,d):
            cut(p,u-.238,u+.238,v-.229,v+.229,Z-.124,Z+1.967,"gunmetal")
            cut(p,u-.261,u+.261,v-.252,v+.252,Z+1.912,Z+2.068,"charcoal")
            cut(p,u-.255,u+.255,v-.241,v+.241,Z-.012,Z+.203,"rail")
            block(c,(u,v-.239),(u,v+.239),Z-.168,2.247,.501)
        for lo,hi in [(35.155,a-.186),(d+.186,75.092)]:
            length=hi-lo
            cnt=ceil(length/3.18)
            for i in range(cnt+1):
                v=lo+length*i/cnt
                cut(p,u-.055,u+.055,v-.056,v+.056,Z-.241,Z+1.557,"rail")
                k.cyl(-u,v,Z+1.544,.085,.073,"gunmetal",7)
            for h in (.211,.444,1.278,1.378):
                cut(p,u-.038,u+.038,lo,hi,Z+h,Z+h+.039,"gunmetal")
            cut(p,u-.128,u+.128,lo,hi,4.026,Z+.105,"aggregate")
            for v in np.arange(lo+.077,hi-.032,.144):
                k.box(-u,v,Z+.806,.024,.022,1.377,"gunmetal")
            block(c,(u,lo),(u,hi),Z-.42,1.983,.204)
        # Short green bin near the northern gate post.
        cut(p,54.706,55.351,54.948,55.566,Z+.034,Z+.862,"tray_green")
        cut(p,54.658,55.397,54.888,55.629,Z+.823,Z+.973,"jade_lite")
        for v in (54.993,55.448):
            k.tube((-55.312,v-.049,Z+.107),(-55.312,v+.049,Z+.107),.107,"charcoal",10)
        block(c,(55.032,54.91),(55.032,55.609),Z,1.01,.69)


# Positions record one photographic instant, not permanent parking rules.
PARKED=((48.24,7.2,-1.52,"black"),(47.55,10.79,1.6,"metal"),
        (47.24,13.69,-1.54,"white"),(47.15,16.91,1.51,"car_red"),
        (47.436,20.26,1.535,"ginger"),(47.117,26.06,1.555,"white"),
        (50.057,41.781,pi-.084,"white"),(53.038,59.773,1.62,"white"),
        (39.768,95.423,atan2(1.776,1.391)-pi,"sandstone"))


def cars(c,s):
    import motor

    class Surface:
        def z(self,x,n):
            _,v=b.uv(x,n)
            return s.z(x,n)+y.PAVE if v<30.6 else Z

    poses=[(*b.world(u,v),b.YAW+a,colour) for u,v,a,colour in PARKED]
    motor.on_slope(c,KEY,Surface(),poses,0.,tall=(8,))
    p=c.part(KEY,"north_bays")
    with p.at(b.X,b.Y,0.,b.YAW):
        def stripe(a,d):
            with facade(a,d,p) as n:p.block(.0,n,-.039,.039,Z-.011,Z+.006,"paint")
        for i in range(6):
            u,v=27.097+i*1.948,92.396+i*1.59
            stripe((u,v),(u+2.913,v-3.566))
            if i<5:stripe((u,v),(u+1.948,v+1.59))


def paving(c,s):
    from shapely import LineString,Point
    from shapely.ops import substring
    stripe=c.part(KEY,"center_line")
    points=[b.world(*q) for q in y.LINE]
    line=LineString(points)
    for j in range(-6,14):
        t=line.project(Point(*b.world(y.center(y.BUMP[0]),y.BUMP[0])))+j*6.037
        segment=substring(line,t+.517,t+3.113).buffer(.057,cap_style="flat")
        cover(s,stripe,segment,"yellow",y.RD+.0037,skirt=False)
    # Separate transverse modules, measured centre and estimated crown.
    p=c.part(KEY,"slow")
    mid,half,h,w=y.BUMP
    bands=np.linspace(-w,w,22)
    path=sorted({t*side for t,k in y.CURVE for side in (-1.,1.)})
    def here(d,t,deep=False):
        v=mid+t*half
        x,n=b.world(y.center(v)+d,v)
        return x,n,s.z(x,n)+y.RD+(-.019 if deep else y.hump(v))
    for j,(a,d) in enumerate(zip(bands,bands[1:])):
        tone="yellow" if j%2 else "tread"
        for lo,hi in zip(path,path[1:]):
            p.panel([here(d,lo),here(a,lo),here(a,hi),here(d,hi)],tone)
            if j==0:
                p.panel([here(a,lo,True),here(a,hi,True),here(a,hi),here(a,lo)],tone)
            if j==len(bands)-2:
                p.panel([here(d,hi,True),here(d,lo,True),here(d,lo),here(d,hi)],tone)
        for offset in (-.095,.095):
            x,n,z=here(.5*(a+d)+offset,0.)
            p.cyl(x,n,z-.002,.014,.003,"rail",6)
    # Small pale square beside the north wall, flush to grass. The red
    # point next to it may be a hydrant. Keep it clear of the white edge.
    pad=c.part(KEY,"utility_pad")
    cover(s,pad,y.shape(y.HYDRANT),"concrete",.059)
    x,n=b.world(59.548,90.962)
    z=s.z(x,n)+.059
    pad.cyl(x,n,z-.01,.152,.127,"gunmetal",10)
    pad.cyl(x,n,z+.101,.103,.592,"poppy",10)
    pad.cyl(x,n,z+.597,.138,.055,"metal",10)
    pad.oval(x,n,z+.697,.125,.121,.105,"poppy",10)
    pad.tube((x,n-.191,z+.414),(x,n+.199,z+.414),.067,"red",9)
    c.obstacle(KEY,x,n,.291,.372,z-.021,.871)


def trees(c,s):
    from rowtree import tree,screen
    from math import tau
    from random import Random
    rng=Random(517166)
    maple=c.part(KEY,"street_tree")
    tree(maple,Random(517013),1)
    # A lighter, taller line than the full summer canopy in the east court.
    maple.vertices[:]=[(x*.794,n*.794,z*1.064) for x,n,z in maple.vertices]
    laurel=c.part(KEY,"laurel")
    tree(laurel,Random(517421),0,False)
    culms=c.part(KEY,"bamboo")
    screen(culms,Random(517931),4)
    def seed(p,u,v,q):
        x,n=b.world(u,v)
        if p is culms and getattr(c,"minghu",False):
            import trail
            x,n=trail.verge(x,n)
        z=s.z(x,n)
        c.instance(p,x,n,z-.081,rng.random()*tau,q)
        thick=(.469 if p!=culms else 1.276)*q
        c.obstacle(KEY,x,n,thick,thick,z-.263,3.421*q)
    # The whitewashed trunks are the references. Interpolate through
    # the hidden gaps with the same median centre distance.
    east=[(-12.644,-4.881),(-7.469,-5.071),(-2.522,-4.881),(2.781,-4.766),
          (7.747,-4.95),(12.572,-4.771),(17.022,-4.53),(22.251,-4.713),
          (27.337,-4.791),(32.331,-4.823),(37.486,-4.886),(42.58,-4.612),
          (57.557,-4.818),(63.56,-4.804),(68.497,-4.598),(73.497,-4.738),
          (78.02,-5.011),(82.324,-5.119),(88.057,-4.891),(108.402,-4.946)]
    for v,d in east:seed(maple,y.center(v)+d,v,rng.uniform(.933,1.207))
    west=[-12.541,-7.136,-2.355,2.639,7.479,12.574,17.619,22.538,
          27.612,32.312,37.224,41.783,46.326,51.133,56.324,61.443,
          66.609,71.956,76.996,81.712,86.571,91.073,96.277,101.303,106.519]
    for v in west:
        seed(maple,y.center(v)+rng.uniform(4.614,5.319),v,rng.uniform(.934,1.253))
    # Green shoulder below the ascending road. Leave a gap above the
    # planted trough and follow the ground rather than the car court.
    for v in (-12.911,-7.384,-1.604,4.183,10.318,16.824,23.664,29.147):
        seed(laurel,rng.uniform(53.057,54.537),v,rng.uniform(.96,1.308))
    for u,v,size in [(46.908,99.771,1.288),(49.517,103.391,1.136),
                     (54.796,106.208,1.21),(41.601,105.625,1.177),
                     (36.907,103.479,1.288)]:
        seed(laurel,u,v,size)
    # Bamboo bank opposite. Individual clusters, not billboard cards.
    for i in range(2):
        for v in np.arange(-14.+i*2.304,108.,4.733):
            u=y.center(v)+8.616+i*3.989+rng.uniform(-.611,.545)
            seed(culms,u,v+rng.uniform(-.426,.491),rng.uniform(1.276,1.79))
    from life import lamp
    light=c.part(KEY,"post")
    lamp(light,True)
    for v in (-3.234,21.171,45.125,70.874,94.82):
        u=y.center(v)-4.114
        x,n=b.world(u,v)
        z=s.z(x,n)
        c.instance(light,x,n,z,b.YAW+pi,.949)
        c.obstacle(KEY,x,n,.347,.347,z-.08,5.431)


def canvas(c):
    """Loose weather cover over the parked vehicle in the upper yard."""
    from math import cos,sin,copysign,tau
    from random import Random
    p=c.part(KEY,"cloth")
    u,v,rot=53.741,41.769,b.YAW-.238
    # Superelliptical sections, shoulder to roof. The hem rises over
    # both axles. Wrinkle phases continue across adjacent height rings.
    profile=[(.214,1.004,2.295,.012),(.402,1.018,2.316,.0),
             (.747,1.012,2.314,.0),(.934,.992,2.189,.015),
             (1.041,.981,1.811,.172),(1.436,.831,1.198,.116),
             (1.538,.768,.93,.152),(1.577,.649,.791,.153),
             (1.59,.399,.609,.15)]
    rng=Random(17013)
    count=64
    phase=rng.uniform(0.,tau)
    tones=("canvas0","canvas1","canvas2","canvas3")
    def turn(x):return copysign(abs(x)**.369,x)
    x,n=b.world(u,v)
    with p.at(x,n,Z,rot):
        prev=[]
        for j,(h,a,d,dy) in enumerate(profile):
            ring=[]
            for i in range(count):
                angle=i*tau/count
                slope=13.*angle+.26*j+phase
                flutter=sin(slope)*.011+sin(angle*21.-.39*j)*.007+rng.uniform(-.009,.009)
                l=(a+flutter)*turn(cos(angle))
                t=(d+1.89*flutter)*turn(sin(angle))+dy
                q=h+(.097*flutter if j>4 else flutter)
                if j<3:
                    taper=max(0.,1.-abs(abs(t)-1.37)/.74)
                    q+=taper*(.314-.125*j)
                ring.append((l,t,q))
            if prev:
                for i in range(count):
                    level=round(1.484+.754*sin(i*.779+j*.73)+rng.uniform(-.73,.724))
                    p.panel([prev[i-1],prev[i],ring[i],ring[i-1]],tones[level])
            prev=ring
        p.panel(ring,"canvas2")
        p.box(0.,0.,.314,1.498,3.966,.211,"ink")
        for l in (-.831,.831):
            for t in (-1.37,1.37):
                p.tube((l-.102,t,.322),(l+.102,t,.322),.322,"tread",20)
                p.tube((l-.108,t,.322),(l+.108,t,.322),.189,"silver",16)
    c.obstacle(KEY,x,n,2.094,4.696,Z-.031,1.711,rot)


def service(c):
    from eight_street import moped
    canvas(c)
    # Two wheeled containers with sloping lids. No waste decals or brands.
    p=c.part(KEY,"bins")
    for u,v,a,wall in [(50.787,36.794,-.112,"charcoal"),(52.39,36.606,.067,"jade_lite")]:
        x,n=b.world(u,v)
        with p.at(x,n,Z,b.YAW+a):
            for side in (-1,1):
                for t in (-.253,.253):
                    p.tube((side*.494-.041,t,.105),(side*.494+.041,t,.105),.105,"tread",12)
                    p.box(side*.494,t,.17,.024,.045,.111,"metal")
                p.box(side*.68,.0,.896,.061,.883,.063,"chrome_edge")
                p.box(side*.662,.0,.754,.103,.111,.351,"rail")
            p.box(.0,.0,.623,1.257,.818,.843,wall)
            p.box(.0,.0,.987,1.339,.863,.062,"gunmetal")
            for k in (-1,1):
                p.panel([(-.651,.43*k,1.013),(.651,.43*k,1.013),(.651,.0,1.251),
                         (-.651,.0,1.251)] if k==-1 else
                        [(.651,.43,1.013),(-.651,.43,1.013),(-.651,.0,1.251),(.651,.0,1.251)],"ginger")
                a0=(.651*k,-.43,1.013)
                tri=[a0,(.651*k,.43,1.013),(.651*k,0.,1.251)]
                p.panel(tri if k==1 else tri[::-1],wall)
                p.tube((-.193,.442*k,1.058),(.193,.442*k,1.058),.029,"dark",7)
            p.tube((-.69,.0,1.224),(.69,.0,1.224),.036,"chrome_edge",8)
        c.obstacle(KEY,x,n,1.442,.94,Z-.018,1.265,b.YAW+a)
    bike=c.part(KEY,"scooter")
    moped(bike,.0)
    # The small two-wheeler by the van is visible from above.
    x,n=b.world(43.391,97.276)
    from materials import MAT
    for i,key in enumerate(bike.materials):
        if key==MAT["white"]:bike.materials[i]=MAT["car_red"]
    c.instance(bike,x,n,Z,b.YAW+1.473)
    c.obstacle(KEY,x,n,.654,1.751,Z-.016,1.316,b.YAW+1.473)


def cameras(c,s):
    def cam(name,title,u,v,tu,tv,h,lens=22.):
        x,n=b.world(u,v)
        z=y.level(x,n,s.z(x,n))
        c.camera(name,title,(x,n,z+1.66),(*b.world(tu,tv),h),lens)
    cam("D7WestGate","西山路 · 铁门向上院",63.264,49.685,42.935,47.218,9.746,25.)
    cam("D7Low","低院 · 弧梯与挡墙",42.532,12.846,40.713,30.477,7.368,24.)
    cam("D7Supply","原七食堂 · 沿上院望南",48.456,56.595,45.853,36.891,10.432)
    cam("D7Behind","北巷 · 入口向附房",44.022,95.808,42.141,87.58,10.761)
    cam("D7Corner","北巷 · 主屋折角",31.396,89.097,38.189,83.03,10.856)
    cam("D7WestRise","西山路 · 黄黑减速带",62.834,23.467,62.312,46.171,9.335,24.)
    cam("D7NGrass","西山路 · 北侧路缘",62.512,100.132,53.51,90.91,9.616)
    cam("D7Canvas","铁门内 · 车罩和桶位",44.864,37.698,52.174,39.559,8.641,22.)
    cam("D7Van","北巷 · 从车位望西",36.197,99.137,41.532,95.426,8.775,20.)
    cam("D7Notch","上院 · 北端夹角",53.843,66.713,51.86,73.838,10.363)


def build(c,s):
    c.group(KEY,"原七食堂 · 两级院落与西山路门","prop","VR 2-17 / 3-13 / 校图 2024",b.world(48.,48.))
    levels(c,s)
    divider(c)
    gate(c)
    cars(c,s)
    paving(c,s)
    trees(c,s)
    service(c)
    cameras(c,s)
    c.seven["courts"]=y.metadata()
