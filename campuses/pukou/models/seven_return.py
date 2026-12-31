"""Roof return and the small polygonal block north of former Hall Seven.

Read x westwards from the south-east corner of the roof return. The
yard is higher than the public court. The two roofs and large windows
are registered separately. Details below tree level are provisional.
"""
from contextlib import contextmanager,ExitStack
from math import pi,cos,sin
from random import Random
import numpy as np

from seven_shell import (b,slab,cut,axis,facade,breaks,window,DRAW,LINE,STEEL)
from seven_plant import collectors
import seven_back as r

KEY="diningNorth"
FLOOR,LOFT,ROOF=r.FLOOR,r.LOFT,r.ROOF
LOW,TOP=r.LOW_ROOF,r.RIM
YAW=b.YAW-r.A
BASE=3.631


@contextmanager
def room(c,*tags):
    parts=[c.part(KEY,k[0],k[1]) if isinstance(k,tuple) else c.part(KEY,k) for k in tags]
    with ExitStack() as stack:
        for part in parts:stack.enter_context(part.at(*r.xy(0.,0.),0.,YAW))
        yield parts


def barrier(c,a,d,lo=FLOOR-.283,hi=ROOF,thick=.239,offset=.117):
    n,yaw=axis(a,d)
    x=(a[0]+d[0])*.5+offset*sin(yaw)
    y=(a[1]+d[1])*.5+offset*cos(yaw)
    c.obstacle(KEY,*r.xy(x,y),n,thick,lo,hi-lo,YAW+yaw)


def closed(p,f,x,w,y,low,high):
    p.box(x,y+.086,(low+high)*.5,w,.129,high-low,"seven_reveal")
    for side in (-1,1):
        p.box(x+side*w*.246,y-.007,(low+high)*.5,w*.475,.067,high-low-.107,"cool_tile")
        f.box(x+side*.122,y-.092,low+1.018,.034,.087,.339,"chrome")
    f.box(x,y-.074,high-.086,w-.072,.045,.064,"brushed")


def course(p,n,h,w=.173):
    p.block(-.01,n+.01,-.023,.009,h-.5*w,h+.5*w,LINE)


def parapet(edge,n,h,z):
    edge.block(0.,n,.0,.177,h,z-.052,DRAW)
    edge.block(0.,n,.0,.199,z-.052,z,"weatherboard")
    edge.block(.0,n,.178,.196,h,h+.231,"slate")


def primary(c):
    with room(c,"slabs","wall","roof_rim","bands","frames",("ribs",1)) as (p,e,t,k,g,f):
        slab(p,r.RING,BASE,FLOOR-.063,"seven_reveal")
        slab(p,r.RING,FLOOR-.063,FLOOR,"ash3")
        slab(p,r.RING,LOFT-.203,LOFT,"stone")
        slab(p,r.RING,ROOF-.314,ROOF-.061,"seven_return")
        slab(p,r.RING,ROOF-.061,ROOF,"charcoal_felt")
        for i,a in enumerate(r.RING):
            d=r.RING[(i+1)%6]
            with facade(a,d,e,t,k,g,f) as n:
                holes=[]
                def light(x,width,bottom,top,count,glass="pane1"):
                    holes.append((x-width*.5,x+width*.5,bottom,top))
                    window(g,x,(bottom+top)*.5,width,top-bottom,count,glass,bar=.641)
                def door(x,width,top):
                    holes.append((x-width*.5,x+width*.5,FLOOR,top))
                    closed(g,f,x,width,.041,FLOOR,top)
                if i==0:
                    # 3-13 left. Blind upper wall with a tall recessed
                    # panel, a downpipe and a small window beside the hood.
                    holes.append((5.316,6.808,12.117,15.369))
                    e.block(5.306,6.818,.115,.256,12.113,15.38,"white_tile")
                    light(3.597,1.073,9.328,11.023,2,"pane2")
                    door(5.796,1.699,10.827)
                    g.block(4.627,7.022,-1.343,.084,11.042,11.169,"concrete")
                    for x in np.linspace(4.683,6.961,7):
                        f.box(x,-.616,11.178,.033,1.387,.024,"chrome_edge")
                    f.cyl(.405,-.079,FLOOR-.231,.064,8.439,"brushed",9)
                    for h in np.linspace(FLOOR+.09,15.932,5):
                        f.box(.405,.0,h,.147,.168,.061,"rail")
                    # Far end partly hidden by the row of trees.
                    light(9.4,1.967,9.338,11.013,3)
                elif i==1:
                    for j in range(8):
                        light(2.017+3.462*j,2.923,14.563,15.586,5,
                              "pane1" if j%3 else "pane3")
                    for j in range(3):
                        light(2.109+3.479*j,2.682,9.409,11.012,5)
                    for x in (10.988,24.025):
                        f.cyl(x,-.086,FLOOR-.414,.058,ROOF-FLOOR+.567,"brushed",8)
                        for z in (8.672,11.619,14.524,16.248):
                            f.box(x,-.022,z,.131,.155,.043,"rail")
                    # Two arms cross the garden below the high windows.
                    for x in (14.596,22.611):
                        f.tube((x,.083,13.667),(x,-5.893,13.667),.027,"metal",6)
                        f.tube((x,-5.893,13.667),(x,-5.893,LOW),.028,"silver",6)
                elif i==2:
                    for j in range(2):
                        light(1.987+3.558*j,2.619,14.627,15.511,4)
                        light(1.983+3.562*j,2.266,9.396,11.048,3)
                elif i==3:
                    light(1.744,1.981,14.713,15.613,4)
                elif i==4:
                    light(2.337,2.123,9.361,11.023,3)
                    light(2.354,2.022,14.715,15.682,4)
                elif i==5:
                    for j in range(7):
                        x=2.422+j*3.431
                        light(n-x,2.323,14.679,15.597,4,"pane3")
                    # Three small windows and the lower doorway read
                    # against the south elevation. x runs eastwards here.
                    for x in (15.883,19.514,22.956):
                        z0=10.129 if x==19.514 else 10.037
                        light(n-x,1.157,z0,11.287,2)
                    door(n-19.514,1.661,9.957)
                    for x in (17.024,20.897):
                        f.box(n-x,-.027,10.584,.193,.088,.239,"metal")
                        f.wall(n-x,-.074,10.607,.161,.186,"beam")
                breaks(e,.0,n,FLOOR,ROOF-.314,holes)
                course(k,n,11.65,.201)
                course(k,n,15.968,.228)
                parapet(t,n,ROOF,r.H)
            barrier(c,a,d)
    with room(c,"thermal",("roof_marks",1)) as (p,f):
        collectors(p,-9.279,9.289,ROOF,"canopy_cyan")
        # Flat bitumen cap with narrow waterproofing upstands.
        for i in range(11):
            x=.312+1.136*i
            length=r.L-.397 if x>r.CUT else r.L-r.NOTCH-.391
            if x<r.D-.149:f.top(-.194-length*.5,x,ROOF+.001,length,.019,"slate")
        for x,y in [(7.781,5.341),(25.242,8.778),(25.948,8.776)]:
            f.cyl(-x,y,ROOF-.01,.116,.073,"rail",9)
            f.cyl(-x,y,ROOF+.047,.068,.286,"whitewash",8)
            f.cyl(-x,y,ROOF+.319,.085,.069,"cool",8)


def polygonal(c):
    """Lower dog-leg. The dark fascia shelters a recessed frontage."""
    with room(c,"low_deck","low_walls","low_frames","porch",("vents",1)) as (p,e,g,t,f):
        slab(p,r.LOW,BASE,FLOOR-.176,"seven_reveal")
        slab(p,r.LOW,FLOOR-.176,FLOOR-.095,"ash1")
        slab(p,r.LOW,LOW-.331,LOW-.054,"seven_soffit")
        slab(p,r.LOW,LOW-.054,LOW,"terrace_tan")
        for i,(a,d) in enumerate(zip(r.LOW,r.LOW[1:])):
            with facade(a,d,e,g,t,f) as n:
                course(t,n,11.624,.181)
                parapet(t,n,LOW,TOP)
                z=FLOOR-.101
                if i==1:
                    opening=(.481,n-.548)
                    # Depth and internal doors are estimates. Leave
                    # both sides of the return solid up to the jambs.
                    h=10.792
                    breaks(e,0.,n,z,LOW-.331,[(*opening,z,h)])
                    t.block(.425,n-.501,-.149,.0,h-.11,11.933,"menu_brown")
                    t.block(.433,n-.509,-.19,-.138,11.873,11.962,"buff_glass")
                    # Three light silhouettes are visible in 3-13.
                    # No text or logos are recreated.
                    for j in range(3):
                        x=.45+(j+.5)*(n-.989)/3.
                        f.box(x,-.164,11.371,.283,.031,.389,"clad")
                        f.box(x+.076,-.167,11.405,.172,.034,.17,"weatherboard")
                    for x in opening:
                        g.box(x,.847,(z+h)*.5,.137,1.848,h-z,"seven_reveal")
                    g.block(.481,n-.548,1.692,1.917,z,LOW-.331,"unlit")
                    for x in np.linspace(.615,n-.699,7):
                        f.box(x,1.622,(z+h)*.5,.058,.148,h-z,"brushed")
                    for j in range(6):
                        a0,d0=.615,n-.699
                        x=a0+(j+.5)*(d0-a0)/6.
                        mat="pane1" if j in (2,3) else "pane3"
                        g.wall(x,1.663,z+1.497,(d0-a0)/6.-.06,2.611,mat)
                        f.box(x,1.601,z+2.421,(d0-a0)/6.,.128,.062,"silver")
                    f.box(n*.5,1.548,z+.026,n-.927,.229,.059,"charcoal_felt")
                    # The unverified recessed frontage is closed to visitors.
                elif i==0:
                    slots=[(.521,3.343,10.573,11.421),(3.687,n-.239,z,10.823)]
                    breaks(e,.0,n,z,LOW-.331,slots)
                    window(g,1.932,10.997,2.822,.848,5,"pane1")
                    g.block(3.687,n-.239,.041,.136,z,10.823,"rail")
                    for x in np.linspace(3.716,n-.25,6):f.box(x,.019,9.216,.024,.062,2.368,"brushed")
                else:e.block(.0,n,.0,.243,z,LOW-.331,DRAW)
                if i!=1:
                    t.block(.0,n,-.018,.026,8.221,8.405,"seven_return")
            barrier(c,a,d,hi=TOP)
        # The planter rests on the slab. A sheet-metal tank and a low
        # partition occupy the west end nearest the tree-lined road.
        x,y,z=r.WELL
        t.cyl(-x,y,LOW,.43,z-LOW,"ash2",19)
        t.cyl(-x,y,z-.045,.478,.051,"granite",19)
        t.cyl(-x,y,z+.004,.349,.005,"soil",19)
        f.cyl(-x,y,z+.008,.275,.009,"peat",19)
        t.box(-15.801,18.364,LOW+.194,.537,.398,.388,"cool")
        t.box(-15.801,18.364,LOW+.379,.553,.413,.068,"brushed")
        t.top(-15.801,18.364,LOW+.416,.469,.352,"mint")
        f.box(-18.094,r.LOW[2][1]-.077,TOP-.063,.146,.285,.247,"stone")
        f.box(-16.805,r.LOW[2][1]-.122,TOP-.066,.151,.241,.267,"stone")
        x,y=r.TANK
        t.box(-x,y,LOW+.35,1.739,1.284,.699,"wall")
        t.box(-x,y,LOW+.702,1.783,1.329,.087,"chrome_edge")
        t.box(-x,y,LOW+.761,1.602,1.17,.079,"canopy_cyan")
        f.cyl(-x+.337,y+.294,LOW+.792,.137,.179,"brushed",10)
        f.tube((-23.54,y+.191,LOW+.211),(-x+.823,y+.191,LOW+.211),.043,"chrome",8)
        f.tube((-23.54,y+.191,LOW+.005),(-23.54,y+.191,LOW+.211),.043,"chrome",8)
        f.cyl(-27.993,19.317,LOW,.039,2.423,"metal",7)
        f.tube((-27.993,19.317,LOW+2.399),(-27.994,18.556,LOW+2.399),.043,"brushed",7)


def growing(c):
    # Keep the beds, planting, small pots and their instance transforms
    # separate. Pattern and colours estimated from 2-17/3-13.
    rng=Random(51714)
    greens=[]
    for j,tones in enumerate([("mint","lemon","hedge2"),("pine","hedge","mint"),
                              ("lemon","lemon","mint"),("hedge2","bamboo","pine")]):
        q=c.part(KEY,"rosette"+str(j),1)
        for i in range(7):
            a=2.39996*i
            w=rng.uniform(.115,.172)
            h=rng.uniform(.121,.255)
            def pt(x,y,z):
                return (cos(a)*x-sin(a)*y,sin(a)*x+cos(a)*y,z)
            q.add([(0.,0.,-.009),pt(w*.52,-.053,h*.712),pt(w,.0,h),
                   pt(w*.52,.053,h*.712),pt(w*.43,.0,h*.557)],
                  [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],rng.choice(tones))
        greens.append(q)
    with room(c,"soil",("pots",1)) as (p,k):
        import shapely as sh
        from shapely.geometry import Polygon
        limit=Polygon(r.LOW).buffer(-.368)
        for j,(y,m,n,code) in enumerate([(12.98,11.662,23.664,3),(13.97,11.762,23.665,3),
                                        (15.122,11.734,24.616,1),(16.005,12.224,24.766,0),
                                        (16.883,13.411,24.849,2)]):
            w=.842
            mat="peat" if j%2 else "soil"
            patch=sh.intersection(sh.box(m,y-w*.5,n,y+w*.5),limit)
            slab(p,list(patch.exterior.coords)[:-1],LOW-.004,LOW+.126,mat)
            for x in np.arange(m+.118,n-.064,.269):
                for z in (-.257,.0,.257):
                    a=x+rng.uniform(-.041,.041)
                    d=y+z+rng.uniform(-.029,.029)
                    if not sh.contains_xy(patch,a,d):continue
                    group=code if x<22.68 else 1
                    if j<2 and (15.1<x<18.1 or rng.random()<.282):continue
                    c.instance(greens[group],*r.xy(a,d),LOW+.126,rng.random()*6.28,
                               rng.uniform(.914,1.798))
        # Pots and a few scattered buckets at the far end of the garden.
        for i in range(14):
            x=25.264+i%4*.596+rng.uniform(-.122,.122)
            y=13.115+(i//4)*.73+rng.uniform(-.094,.094)
            tone=rng.choice(("brushed","pearl","slate","cyan_pottery"))
            k.frustum(-x,y,LOW,.163,.234,.315,tone,9)
            k.cyl(-x,y,LOW+.304,.247,.054,"cool",9)
            k.cyl(-x,y,LOW+.357,.204,.031,"peat",9)
            if i%5:
                c.instance(greens[i%4],*r.xy(x,y),LOW+.384,rng.random()*6.28,
                           rng.uniform(1.614,2.473))


def build(c):
    c.group(KEY,"原七食堂北翼与折角附房","bld","VR 2-17 / 3-12 / 3-13 · 校图 2024",
            r.xy(12.7,7.006),"roof photo fit, estimated lower storey")
    primary(c)
    polygonal(c)
    growing(c)
    def add(name,label,x,y,z,u,v,q,lens=25.,span=None):
        c.camera("D7N"+name,"北翼与折角附房 · "+label,(*r.xy(x,y),z),(*r.xy(u,v),q),lens,span)
    add("Allotment","屋顶种植",4.727,23.084,18.91,17.347,15.976,12.965,29.)
    add("Out","坡上入口",8.861,23.845,9.447,15.948,17.237,10.584,23.)
    import seven_yard as yard
    add("End","东端", -8.01,5.932,float(yard.yard(r.uv(-8.01,5.932)[0]))+1.66,0.,5.736,11.573,21.)
    add("Notch","西院门侧",21.611,-10.291,9.447,19.638,.0,11.614,24.)
    add("Roof","俯看折角与长屋顶",32.445,28.712,35.863,14.651,9.124,13.186,31.)
    add("South","南侧全貌",17.16,-28.855,22.887,14.,2.,11.836,29.99)
    add("EastOrtho","东立面",-18.,9.693,10.872,1.,9.693,10.872,span=30.5)
    add("WestOrtho","西立面",49.,9.693,10.872,10.,9.693,10.872,span=30.5)
    add("FrontOrtho","折角檐下",14.167,38.,10.872,14.167,10.,10.872,span=32.8)
    add("BackOrtho","高院一侧",14.167,-18.,10.872,14.167,10.,10.872,span=32.8)
