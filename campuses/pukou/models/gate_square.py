"""Paired railings, planting pockets and the apron facing Xuefu Road.

All dimensions are estimates. See notes/gatehouses.md for periods and controls.
Coordinates are in the campus frame. Heights in the helpers are relative to
ENTRY. Keep the open apron and the two sloping approaches free of stock.
"""
from math import atan2,pi,hypot,tau
from random import Random

from stations import ENTRY,GATE
from gate_house import X,Y,W

KEY="southYard"
TREE="southShade"
WEST=(-37.24125,-431.52643)
EAST=(38.85516,-432.33518)
RETURN=GATE+Y+.421
RAIL=X+W*.5-.393
ISLAND=GATE+1.974


def block(c,x,y,w,d,z,h,a=0,asset=KEY):
    c.obstacle(asset,x,y,w,d,ENTRY+z,h,a)


def railing(c,p,a,b,high,*,short=False,first=False):
    """Solid plinth with separate rails, posts and small square pickets."""
    x,y=a
    u,v=b
    angle=atan2(v-y,u-x)
    length=hypot(v-y,u-x)
    n=max(1,round(length/(1.92 if short else 3.002)))
    pitch=length/n
    with p.at(x,y,ENTRY,angle):
        if not short:
            p.box(length/2,.0,.098,length,.231,.336,"slate")
            p.box(length/2,.0,.271,length,.251,.074,"stone")
        for i in range(0 if first else 1,n+1):
            h=high+.031
            x0=pitch*i
            p.box(x0,.0,(h+.149)/2,.086,.091,h-.149,"iron")
            p.box(x0,.0,h-.006,.125,.129,.081,"metal")
            p.box(x0,.0,.329 if not short else .158,.143,.137,.163,"iron")
        for i in range(n):
            mid=pitch*(i+.5)
            base=.216 if short else .396
            for h in ((base,high-.228) if short else (base,high-.412,high-.186)):
                p.box(mid,.002,h,pitch-.079,.061,.043,"iron")
            count=max(1,round(pitch/.167))
            for j in range(1,count):
                x0=pitch*(i+j/count)
                z=high-.059
                p.box(x0,0.,(base-.047+z)/2,.029,.034,z-base+.047,"iron")
                if short:continue
                p.frustum(x0,.0,z-.006,.035,.005,.087,"metal",4,pi/4.)
    block(c,(x+u)*.5,(y+v)*.5,length,.159 if short else .254,.075,high,angle)


def wings(c):
    p=c.part(KEY,"railings")
    for side,end in ((-1,WEST),(1,EAST)):
        start=(side*RAIL,RETURN)
        mid=(side*33.86,-411.712)
        # The first bay returns to the back of the outer corner post.
        angle=atan2(mid[1]-start[1],mid[0]-start[0])
        high=2.283 if side==1 else 1.773
        railing(c,p,start,mid,high)
        railing(c,p,mid,end,high)
        # At the point of attachment fit the last segment to the masonry.
        with p.at(*start,ENTRY,angle):
            p.box(.416,0.,.532,.039,.093,.714,"iron")
            for z in (.435,high-.375):
                p.box(.338,0.,z,.138,.074,.071,"rail")


def link(c):
    # The historic east lattice and the west waiting bays differ. Model
    # one stationary arrangement, leaving the centre lane to the avenue.
    p=c.part(KEY,"link")
    q=c.part(KEY,"waiting",1)
    row=GATE-.339
    railing(c,p,(13.741,row),(20.599,row),1.537,short=True,first=True)
    with q.at(14.789,row,ENTRY):
        for j in range(10):
            x=j*.403
            for k in (-1,1):
                q.tube((x,-.061,.241 if k==1 else 1.379),
                       (x+.413,-.061,1.379 if k==1 else .241),.026,"rail",6)
        q.box(4.177,-.006,.811,.377,.427,1.412,"rail")
        q.box(4.177,-.223,1.077,.256,.067,.331,"teal")
        for j in (-.136,.136):q.cyl(4.177+j,-.113,.128,.071,.161,"tread",8)
    # Two waist-high queue lanes, punctuated by the taller central stand.
    with q.at(-17.306,row,ENTRY):
        for i in range(4):
            u=1.488-i*.992
            q.box(u,0.,.564,.201,1.244,.963,"chrome")
            q.box(u,-.632,.618,.153,.042,.816,"mahogany")
            q.box(u,.023,1.041,.223,1.232,.076,"rail")
            q.box(u,-.287,1.094,.126,.183,.042,"teal")
            q.box(u,-.784,.66,.088,.313,.079,"chrome")
            block(c,-17.306+u,row,.239,1.252,.085,1.021)
        for side in (-1,1):
            with q.at(side*2.493,0.,0.):
                for h in (.258,1.034):q.box(0.,0.,h,1.85,.056,.067,"chrome")
                for i in range(11):
                    q.cyl(-.877+i*.174,0.,.09,.022,.953,"metal",8)
            block(c,-17.306+side*2.493,row,1.855,.103,.092,1.014)
        for j in range(3):
            u=1.488-(j+.5)*.992
            q.box(u,.0,.633,.8,.049,.569,"frost")
            block(c,-17.306+u,row,.807,.081,.298,.636)
    # A low enclosed bed on the campus side of the link.
    with p.at(z=ENTRY):
        for side in (-1,1):
            u=side*16.973
            p.box(u,ISLAND,.124,3.66,1.719,.251,"rock")
            p.box(u,ISLAND,.233,3.387,1.434,.064,"soil")
            for k in (-1,1):
                p.box(u,ISLAND+.806*k,.243,3.674,.126,.088,"marble_cap")
                p.box(u+k*1.778,ISLAND,.241,.126,1.489,.081,"marble_warm")
            block(c,u,ISLAND,3.669,1.735,.068,.221)


def edges(c):
    # The dark/bright striped and white cones in 1-12 are loose objects.
    # Heights and positions are schematic. Keep clear of both ramps.
    for n,color in enumerate(("yellow","white")):
        p=c.part(KEY,"cone"+str(n),1)
        p.box(0.,0.,.03,.396,.396,.061,"tread",.074)
        p.cyl(0.,0.,.048,.182,.069,"tread",14)
        for j in range(6):
            r=.153-.019*j
            p.frustum(0.,0.,.113+.091*j,r,r-.019,.091,
                      color if j%2==0 or n==1 else "tread",14)
        p.cyl(0.,0.,.656,.041,.036,"tread" if n==0 else "white",14)
    for side in (-1,1):
        cones=[(19.675,-402.706),(25.423,-402.413),(27.485,-402.507),
               (31.461,-402.941),(31.49,-404.812)]
        for j,(u,v) in enumerate(cones):
            x=side*u
            z=.095
            n=int(j==2 and side==1)
            c.instance(c.part(KEY,"cone"+str(n)),x,v,ENTRY+z,.034*j,1.)
            block(c,x,v,.375,.375,z,.69)
    p=c.part(KEY,"stops",1)
    for j in range(8):
        z=.136+.006*(j%2)
        p.box(0.,-.819+j*.234,z,.197,.23,.154,"tread" if j%3 else "yellow")
    for side in (-1,1):
        for j in range(6):
            y=-411.386-j*2.834
            x=side*(33.043+.456*j)
            c.instance(p,x,y,ENTRY,.124*side,1.)
            block(c,x,y,.215,1.875,.064,.145,.124*side)


def footprint(c):
    # Return the cordon to the two stone end posts of the mapped wall.
    c.group(KEY,"南一门 · 学府路广场","prop","VR 1-01 / 1-12 / 1-13 · 2024 plan",
            (0.,-414.),"age and arrangement of movable objects unknown")
    wings(c)
    link(c)
    edges(c)
    p=c.part(KEY,"bank")
    with p.at(z=ENTRY):
        for side in (-1,1):
            x=side*40.659
            p.box(x,-394.213,.019,15.13,5.681,.183,"turf1")
            p.box(x,-394.206,.113,15.132,5.688,.046,"turf2")
            for k in (-1,1):
                p.box(x,-394.206+2.85*k,.062,15.143,.139,.244,"stone")
                p.box(x+7.507*k,-394.209,.066,.138,5.64,.239,"stone")
    for name,sign in (("West",-1),("East",1)):
        label="西" if sign<0 else "东"
        c.camera("SouthRail"+name,"南一门 · "+label+"侧栏杆与停车带",
                 (16.514*sign,-418.98,ENTRY+1.728),(sign*31.8,-403.724,ENTRY+2.246),21.)
        c.camera("SouthPalm"+name,"南一门 · "+label+"侧后檐",
                 (43.143*sign,-386.381,ENTRY+1.763),(sign*28.17,-392.67,ENTRY+2.763),23.)
    c.camera("SouthRoof","南一门 · 学府路至横路",
             (54.36,-447.7,ENTRY+46.1),(.42,-409.7,ENTRY+1.403),25.3)
    c.camera("SouthExit","南一门 · 出校看题刻背面",
             (-3.073,-413.714,ENTRY+1.72),(.69,-436.75,ENTRY+2.097),20.1)


def parked(c,sedans):
    # A and B both show side rows, not individual fixed stalls.
    # Use the existing wheel geometry and paint studies without additional
    # draws from the campus traffic seed. Sizes vary by less than four percent.
    for side in (-1,1):
        for j in range(6):
            if (side,j) in ((1,2),(-1,4)):continue
            x=side*(30.301+.456*j)
            y=-411.386-j*2.834
            a=-side*pi/2+.091*side+(pi if j in (1,4) else 0.)
            scale=1.-.012*((j+side)%4)
            c.instance(sedans[(6+2*j+side)%len(sedans)],x,y,ENTRY+.071,a,scale)


def trees(c):
    from landscape import broadleaf
    from training import fan
    c.group(TREE,"南一门 · 棕榈和树池","veg","VR 1-01 / 1-12 / 1-13",
            (0.,-394.1),"species, spacing and pruning estimated")
    p=c.part(TREE,"palms")
    fan(p)
    for side in (-1,1):
        for i,(x,y,scale) in enumerate(((34.241,-393.784,1.017),(37.036,-393.472,1.104),
                                        (40.335,-392.547,.922),(44.342,-393.143,.972))):
            c.instance(p,side*x,y,ENTRY+.113,i*2.399+.7*side,scale)
            block(c,side*x,y,.472,.472,.105,3.234*scale,asset=TREE)
        q=c.part(TREE,"east" if side>0 else "west")
        broadleaf(q,Random(4416+side),0 if side<0 else 2,True,True,True)
        # Keep the crown between the tower and the rear corner of the roof.
        span=max(abs(x) for x,y,z in q.vertices)
        fit=min(.939,2.803/span)
        q.vertices=[(x*fit,y,z*.843) for x,y,z in q.vertices]
        c.instance(q,side*16.973,ISLAND,ENTRY+.236)
        block(c,side*16.973,ISLAND,.61,.61,.231,3.989,asset=TREE)
    p=c.part(TREE,"understorey",1)
    r=Random(7145)
    for i in range(7):
        u,v=r.uniform(-.21,.215),r.uniform(-.152,.159)
        p.oval(u,v,.206,.276,.255,r.uniform(.16,.221),
               ("hedge2","hedge","leaf1_2")[i%3],7,4,r,.482)
    for side in (-1,1):
        for i in range(5):
            for k in (-1,1):
                c.instance(p,16.973*side+(i-2)*.627,ISLAND+.322*k,ENTRY+.236,
                           r.uniform(0,tau),r.uniform(.752,.928))
        for i in range(17):
            c.instance(p,side*(33.861+.824*i),-396.426,ENTRY+.126,
                       r.uniform(0,tau),r.uniform(.875,1.416))
        for i in range(7):
            x=42.057+i*.876
            c.instance(p,side*x,-391.949,ENTRY+.132,r.uniform(0,tau),r.uniform(.84,1.297))
    # Re-use the same palm for the longer line on the other side of the
    # eastern railing. The points fall within the original grass margin.
    for i in range(4):
        x=38.746+i*.387
        y=-402.591-3.692*i
        c.instance(c.part(TREE,"palms"),x,y,ENTRY+.031,1.986*i,.921+.035*i)
        block(c,x,y,.441,.441,-.042,3.164,asset=TREE)
