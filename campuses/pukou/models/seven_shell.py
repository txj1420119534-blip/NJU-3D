"""The former seventh canteen at the foot of the Yuying stair.

Long axis of each part is expressed here in the local building frame.
Reflect U once on entering the mesh vocabulary. No negative object scale.
"""
from contextlib import contextmanager,ExitStack
from math import asin,atan2,cos,degrees,hypot,pi,radians,sin
import numpy as np
from shapely import Polygon
import seven as b
import seven_west as w


KEY="diningOld"
SILL,HEAD=8.704,11.687
GSILL,GHEAD=4.373,6.719
LEVEL=w.LEVEL
DECK,CEILING=12.692,12.317
SW=b.WIDTH
D=b.DEPTH
DIA=4.158
NOSE=-6.916
FX=NOSE-DIA*.5
TAIL=D+DIA
NXY,NORTH,bend=b.SETBACK
REAR=4.361
START=degrees(asin((SW-w.X)/w.WALL))
CUT_A=w.circle(START,w.WALL)[1]
END_C=(w.X+w.WALL,w.Y)
SOUTH=(SW,0.)
SE=(0.,0.)
ES=(0.,D)
FAC=(NOSE,D)
END=(NOSE,TAIL)
STEEL="seven_frame"
DRAW="seven_face"
LINE="seven_band"
TOE=b.TOE
STEP=b.STEP
PLATFORM=STEP-.016
PAD=2.628


def reverse(points):
    return [(-u,v) for u,v in points]


def slab(p,uv,z0,z1,mat):
    p.prism(reverse(uv),z0,z1,mat)


def cut(p,east,west,south,north,z0,z1,mat):
    p.block(-west,-east,south,north,z0,z1,mat)


def axis(a,d):
    x,y=a[0]-d[0],d[1]-a[1]
    return hypot(x,y),atan2(y,x)


def barrier(c,a,d,bottom,top,depth=.199,offset=.0):
    n,yaw=axis(a,d)
    u,v=(a[0]+d[0])*.5+offset*sin(yaw),(a[1]+d[1])*.5+offset*cos(yaw)
    c.obstacle(KEY,*b.world(u,v),n,depth,bottom,top-bottom,b.YAW+yaw)


def obstacle(c,x0,x1,y0,y1,z,h):
    c.obstacle(KEY,*b.world((x0+x1)*.5,(y0+y1)*.5),x1-x0,y1-y0,z,h,b.YAW)


@contextmanager
def facade(a,d,*parts):
    length,yaw=axis(a,d)
    with ExitStack() as stack:
        for p in parts:stack.enter_context(p.at(-a[0],a[1],0.,yaw))
        yield length


@contextmanager
def room(c,*names):
    parts=[c.part(KEY,k[0],k[1]) if isinstance(k,tuple) else c.part(KEY,k) for k in names]
    with ExitStack() as f:
        for p in parts:f.enter_context(p.at(b.X,b.Y,0.,b.YAW))
        yield parts


def round_end():
    return [(NOSE-DIA*.5*sin(a),D+DIA*.5*(1.-cos(a))) for a in np.linspace(0.,pi,17)]


# Front face of the service wing on the west, then the angled back wall
# from 2-17. The service wall beyond the glass bays is considerably less
# certain than the south and east fronts.
NW=(41.295,69.497)
WEST=[NW,(41.295,44.424),(42.584,44.424),(42.584,34.472),
      (END_C[0],34.472),END_C]
NE=[END,(-5.007,TAIL),(-5.007,b.EAST[1]),(b.EAST[0],b.EAST[1]),
    (b.EAST[0],NORTH),(NXY,NORTH),(NXY,bend),(26.623,68.871),NW]
ARCHES=[START,*np.linspace(0.,w.DOOR,6),*np.linspace(w.DOOR,w.LAST,5)[1:],
        *np.linspace(w.LAST,90.,11)[1:]]
ARC=[w.circle(t,w.WALL) for t in ARCHES[::-1]]
EAST=round_end()
SIDE=[*EAST,*NE[1:],*WEST[1:]]
LIMIT=21.611
SUN=[(0.,LIMIT),(b.LIP,LIMIT)]
WALL=SIDE+ARC[1:]
UPPER=[SE,ES,*WALL,SOUTH]
LOWER=[(b.LIP,b.LIP),(b.LIP,LIMIT),(0.,LIMIT),ES,*WALL,
       (SW,b.LIP)]


def base(c):
    with room(c,"ground_floor","service_floor","first_floor","terrace") as (lower,rear,upper,deck):
        slab(lower,LOWER,PAD,PLATFORM,"gallery_stone")
        slab(lower,LOWER,PLATFORM,STEP,"seven_floor")
        # Back rises towards the kitchens, screened by the counter.
        slab(rear,[(b.EAST[0],45.015),*NE[4:],(NW[0],45.015)],PAD,REAR,"marble_warm")
        slab(upper,UPPER,b.SOFFIT,LEVEL-.023,"seven_soffit")
        slab(upper,UPPER,LEVEL-.023,LEVEL,"seven_floor")
        # Leave a real hole for the fifteen lanterns.
        u,v,dx,dy,_,_=b.GLASS
        hole=reverse([(u+dx*i,v+dy*j) for i,j in [(-.5,-.5),(2.5,-.5),(2.5,4.5),(-.5,4.5)]])
        face=Polygon(reverse(UPPER),[hole])
        deck.prism(face,CEILING,DECK-.047,"seven_soffit")
        deck.prism(face,DECK-.047,DECK,"seven_roof")


def porch(c):
    with room(c,"terraces",("flag_joints",1),"portico","beams") as (steps,marks,post,beam):
        # Three lower nosings return round the corner of the top landing.
        for i in range(1,4):
            t=b.LIP-i*b.RUN
            h=STEP-i*b.RISE
            uv=[(t,t),(t,LIMIT),(t+b.RUN,LIMIT),(t+b.RUN,t+b.RUN),
                (SW,t+b.RUN),(SW,t)]
            slab(steps,uv,PAD+.087,h,"seven_stair")
            for j in range(18):
                x=1.218*j+.471*(i%2)
                marks.top(-x,t+b.RUN*.5,h+.0012,.006,b.RUN-.005,"seam")
                marks.top(-t-b.RUN*.5,x,h+.0012,b.RUN-.005,.006,"seam")
            for delta in (.032,.056):
                top=t+delta
                marks.top(-(SW+top)*.5,top,h+.0021,SW-top,.006,"stone")
                marks.top(-top,(LIMIT+top)*.5,h+.0021,.006,LIMIT-top,"stone")
        # Apron stones model the last short step to the terrain court.
        t=b.TOE
        slab(steps,[(t,t),(t,LIMIT),(t-.282,LIMIT),(t-.282,t-.282),
                    (SW,t-.282),(SW,t)],PAD+.033,b.FOOT,"seven_stair")
        for k in range(4):
            for j in range(4):
                # The portico extends around the east, with a second rank
                # of piers either side of the public doorway.
                u=b.EDGE+k*b.SPAN
                v=b.EDGE+j*b.PITCH
                n=.227 if k*j else .213
                cut(post,u-n-.023,u+n+.023,v-n-.023,v+n+.023,STEP,STEP+.113,"joint")
                cut(post,u-n,u+n,v-n,v+n,STEP+.113,b.SOFFIT,"white_tile")
                cut(post,u-n-.026,u+n+.026,v-n-.026,v+n+.026,b.SOFFIT-.217,b.SOFFIT,"ivory")
                obstacle(c,u-n,u+n,v-n,v+n,STEP,b.SOFFIT-STEP)
        for j in range(1,4):
            v=b.EDGE+j*b.PITCH
            cut(beam,.524,SW-.051,v-.164,v+.164,b.SOFFIT-.173,b.SOFFIT,"seven_soffit")
        for j in range(1,4):
            u=b.EDGE+j*b.SPAN
            cut(beam,u-.159,u+.159,.478,25.517,b.SOFFIT-.206,b.SOFFIT,"seven_soffit")


def window(p,x,z,w,h,cols=4,glass="curtain",front=.128,*,bar=.608):
    """Separate sill, jambs, opening lights and overlights."""
    y=front
    z0,z1=z-.5*h,z+.5*h
    x0,x1=x-.5*w,x+.5*w
    s=z0+bar*h
    n=.048
    for q in (x0+n*.5,x1-n*.5):
        p.box(q,y,z,n,.088,h,STEEL)
    for level in (z0+.024,z1-.024,s):
        p.box(x,y,level,w-.064,.087,.048,STEEL)
    for j in range(1,cols):
        xx=x0+j*w/cols
        p.box(xx,y,z0+.5*(s-z0),.049,.076,s-z0-.043,STEEL)
        if j==cols//2:p.box(xx,y,.5*(s+z1),.056,.085,z1-s-.024,STEEL)
    for j in range(cols):
        xx=x0+(j+.5)*w/cols
        if (j%2)==1 or cols<3:continue
        # A shallow second frame on alternating operable leaves.
        p.box(xx,y-.042,z0+.103,w/cols-.04,.026,.022,"metal")
        p.box(xx,y-.042,s-.059,w/cols-.04,.026,.022,"metal")
        for side in (-1,1):
            p.box(xx+side*(w/cols*.5-.054),y-.042,(z0+s+.044)*.5,
                  .021,.026,s-z0-.149,"metal")
    p.wall(x,y+.016,z,w-.049,h-.049,glass)
    p.box(x,.079,z0-.027,w+.071,.263,.054,"seven_reveal")


def breaks(p,left,right,floor,ceil,openings,depth=.253):
    cuts=sorted({left,right,*(x for lo,hi,_,_ in openings for x in (lo,hi))})
    if cuts[0]!=left or cuts[-1]!=right:raise ValueError(("Opening outside wall",left,right,cuts))
    for l,r in zip(cuts,cuts[1:]):
        z=floor
        for lo,hi,bt,top in sorted(openings,key=lambda q:q[2]):
            if lo>l or hi<r:continue
            if bt<z or top>ceil:raise ValueError(("Overlapping openings",z,bt,top))
            if bt>z:p.block(l,r,0.,depth,z,bt,DRAW)
            z=top
        if z<ceil:p.block(l,r,0.,depth,z,ceil,DRAW)


def ribbon(p,n):
    for lo,hi in [(SILL-.253,SILL-.047),(HEAD+.015,HEAD+.243)]:
        p.block(0.,n,-.023,.012,lo,hi,LINE)


def coping(p,n):
    p.block(.0,n,.0,.196,DECK,b.TOP-.059,DRAW)
    p.block(.0,n,.0,.202,b.TOP-.059,b.TOP,"weatherboard")


def straight(c):
    with room(c,"wings","long_lights","strings","edge",("downpipes",1)) as (wall,light,line,lip,rwp):
        for i,(a,d,count,space,left,clear) in enumerate([
                (SOUTH,SE,6,3.19,1.539,2.374),(SE,ES,8,3.309,1.412,2.434)]):
            with facade(a,d,wall,light,line,lip,rwp) as n:
                openings=[]
                for j in range(count):
                    lo=left+j*space
                    hi=lo+clear
                    if not i:lo,hi=n-hi,n-lo
                    openings.append((lo,hi,SILL,HEAD))
                    window(light,(lo+hi)*.5,(SILL+HEAD)*.5,hi-lo,HEAD-SILL)
                breaks(wall,0.,n,LEVEL,CEILING,openings)
                ribbon(line,n)
                coping(lip,n)
                if i:
                    for j in (1,3,5,7):
                        x=left+j*space-.447
                        rwp.cyl(x,-.082,b.SOFFIT+.038,.056,b.TOP-b.SOFFIT-.042,"seven_reveal",10)
                        for z in (7.662,9.289,11.825,12.983):
                            rwp.box(x,-.044,z,.148,.114,.062,"seam")
                barrier(c,a,d,LEVEL,CEILING,.242,.119)
        # Return wall at the western end of the square upper floor.
        a=(SW,CUT_A)
        with facade(a,SOUTH,wall,line,lip,light) as n:
            breaks(wall,.0,n,LEVEL,CEILING,[(.282,2.716,SILL,HEAD)])
            window(light,1.499,(SILL+HEAD)*.5,2.434,HEAD-SILL)
            coping(lip,n)
            ribbon(line,n)
        barrier(c,a,SOUTH,LEVEL,CEILING,.243,.121)


def recess(c,wall,light,line,edge,a,d,ground=STEP,panes=None,skip=False,upper_only=False):
    with facade(a,d,wall,light,line,edge) as n:
        slots=[]
        pitch=n/(panes if panes else max(1,round(n/3.616)))
        if n>1.607 and not skip:
            rows=[(SILL,HEAD)]
            if not upper_only:rows.append((max(ground+.716,GSILL),GHEAD))
            width=min(2.217,pitch-.614)
            for i in range(round(n/pitch)):
                x=(i+.5)*pitch
                for lo,hi in rows:
                    slots.append((x-width*.5,x+width*.5,lo,hi))
                    window(light,x,(lo+hi)*.5,width,hi-lo,4 if width>2. else 3)
        breaks(wall,0.,n,ground,CEILING,slots)
        ribbon(line,n)
        coping(edge,n)
    barrier(c,a,d,ground,CEILING,.219,.112)


def back(c):
    with room(c,"supply","rear_frames","rear_bands","rear_edge") as (p,f,k,t):
        for j,(a,d) in enumerate(zip(NE,NE[1:])):
            if j==6:
                with facade(a,d,t) as n:coping(t,n)
                import seven_service
                seven_service.build(c)
                seven_service.views(c)
                continue
            pitch={0:1,3:4,4:2,7:4}.get(j)
            recess(c,p,f,k,t,a,d,STEP if j<4 else REAR,pitch,j in (1,2),j>=4)
        for j,(a,d) in enumerate(zip(WEST,WEST[1:])):
            recess(c,p,f,k,t,a,d,REAR if j==0 else STEP,None,j in (1,3),j<=2)
        # The east end turns through a full half circle. Stand a
        # continuous two-storey vertical window in its outmost sector.
        for j,(a,d) in enumerate(zip(EAST,EAST[1:])):
            with facade(a,d,p,k,f,t) as n:
                if j in (6,7,8,9):
                    p.block(0.,n,0.,.242,STEP,5.853,DRAW)
                    p.block(0.,n,0.,.242,11.619,CEILING,DRAW)
                    f.box(.012,.127,8.742,.032,.058,5.793,STEEL)
                    f.wall(n*.5,.133,8.736,n,5.766,"pane1")
                    for z in (5.886,7.545,8.799,10.21,11.59):
                        f.box(n*.5,.112,z,n,.074,.048,STEEL)
                else:p.block(0.,n,0.,.236,STEP,CEILING,DRAW)
                coping(t,n)
            barrier(c,a,d,STEP,CEILING,.226,.111)
        # Single window next to the return and the delivery awning.
        with facade(ES,FAC,p,k,f,t) as n:
            slots=[(.298,1.771,SILL,HEAD),(.369,1.823,4.34,6.76)]
            breaks(p,0.,n,STEP,CEILING,slots)
            for a,d,lo,hi in slots:window(f,(a+d)*.5,(lo+hi)*.5,d-a,hi-lo,2)
            ribbon(k,n)
            coping(t,n)
        barrier(c,ES,FAC,STEP,CEILING,.248,.121)


def sidelight(p,frame,width,lo,bar,hi,door=False):
    """A single glazed bay, viewed from the exterior."""
    frame.box(.022,.029,(hi+lo)*.5,.061,.122,hi-lo,STEEL)
    frame.box(width-.018,.03,(hi+lo)*.5,.04,.107,hi-lo,STEEL)
    for z in (hi-.025,bar):
        frame.box(width*.5,.033,z,width-.041,.118,.059,STEEL)
    p.wall(width*.5,.047,(hi+bar)*.5,width-.053,hi-bar-.032,"curtain")
    if door:
        frame.box(width*.5,.032,lo+.009,width-.006,.231,.018,"brushed")
        return
    frame.block(0.,width,.017,.224,lo,lo+.357,"seven_reveal")
    for z in (lo+.361,lo+1.28):
        frame.box(width*.5,.036,z,width-.024,.084,.048,STEEL)
    frame.box(width*.5,.028,(lo+.356+bar)*.5,.041,.103,bar-lo-.356,STEEL)
    p.wall(width*.5,.048,(lo+.358+bar)*.5,width-.036,bar-lo-.356,"curtain")


def storefront(c):
    with room(c,"entrance","front_frames","corner","spandrel") as (p,f,g,k):
        # Faces turn clockwise from the stair to the northern return.
        for i in range(1,w.N):
            a,d=w.chord(i)
            passage=i in (w.ENTRY,w.EXIT)
            lintel=w.BAR+(.136 if passage else .0)
            with facade(a,d,p,f,k) as n:
                k.block(0.,n,-.012,.229,w.HEAD,b.SOFFIT,DRAW)
                sidelight(p,f,n,STEP,lintel,w.HEAD,passage)
            if not passage:barrier(c,a,d,STEP,b.SOFFIT,.135,.063)
        east=w.chord(w.N-1)[1]
        a=(.076,LIMIT)
        with facade(east,a,g) as n:
            g.block(0.,n,.0,.217,STEP,b.SOFFIT,DRAW)
        barrier(c,east,a,STEP,b.SOFFIT)
        # Recessed returns contain the extra ground floor windows north
        # of the portico. The sill here is partly hidden behind a planter.
        with facade(a,ES,g,f) as n:
            holes=[(.366,2.998,GSILL,GHEAD),(3.915,6.397,GSILL,GHEAD)]
            breaks(g,.0,n,STEP,b.SOFFIT,holes)
            for u,v,h,H in holes:window(f,(u+v)*.5,(h+H)*.5,v-u,H-h)
        barrier(c,a,ES,STEP,b.SOFFIT,.223,.122)
        west=w.chord(1)[0]
        with facade(ARC[-1],west,p,f,k) as n:
            k.block(0.,n,-.012,.229,w.HEAD,b.SOFFIT,DRAW)
            sidelight(p,f,n,STEP,w.BAR,w.HEAD)
        barrier(c,ARC[-1],west,STEP,b.SOFFIT,.155,.077)


def turning(c):
    with room(c,"west_turn","loft_windows","curve_edge","curve_bands") as (p,f,k,t):
        pairs=list(zip(ARC,ARC[1:]))
        for j,(a,d) in enumerate(pairs):
            # The two adjacent central apertures under the turquoise
            # awning serve as one double entrance on the upper floor.
            da=ARCHES[-j-2]
            door=w.DOOR+4.25<da<w.DOOR+12.
            with facade(a,d,p,f,k,t) as n:
                low=LEVEL if door else SILL
                edge=.068 if door else min(.17*n,.231)
                lo,hi=edge,n-edge
                # Door head is below the transom band.
                pane=9.995 if door else HEAD
                slots=[(lo,hi,low,pane)]
                if door:slots.append((lo,hi,pane+.079,HEAD))
                if j<10:slots.append((lo,hi,GSILL,GHEAD))
                breaks(p,0.,n,STEP,CEILING,slots)
                for u,v,h,H in slots:
                    if h==LEVEL:continue
                    window(f,(u+v)*.5,(h+H)*.5,v-u,H-h,2)
                if not door:ribbon(t,n)
                else:
                    t.block(0.,n,-.016,.01,HEAD+.018,HEAD+.227,LINE)
                    f.box(n*.5,.086,pane+.023,n,.226,.063,STEEL)
                    for x in (lo+.031,hi-.031):
                        f.box(x,.063,(low+pane)*.5,.064,.149,pane-low,STEEL)
                coping(k,n)
            barrier(c,a,d,STEP,LEVEL-.143,.242,.103)
            if not door:barrier(c,a,d,LEVEL,CEILING,.221,.095)
