"""Stone steps, door apron and circulation below the two elevated links."""
from contextlib import contextmanager
from math import pi
from foresteps import slope
import yu as s
from yu import (WEST,INNER,BRIDGE,EDGE,REAR,BACK,END,FACE,BOTTOM,ABOVE,CENTRE,
                MIDDLE,CARPET,PAD,LAWN,GRADE,LANE,GLASS,LANDING,ROAD_END,
                JOIN,LABS,FRONT,DOWN,UP)

KEY="yuhui"


@contextmanager
def local(c,key,level=0):
    p=c.part(KEY,key,level)
    with p.at(s.X,s.Y,s.Z,s.ANGLE):
        yield p


def wall(c,l,r,a,b,z,h):
    if not (r>l and b>a and h>z):raise ValueError((l,r,a,b,z,h))
    c.obstacle(KEY,*s.world((l+r)*.5,(a+b)*.5),r-l,b-a,s.Z+z,h-z,s.ANGLE)


def pillar(c,p,x,y,z,hi,w=.771,d=.766,shade="white_tile"):
    p.box(x,y,(z+hi)*.5,w,d,hi-z,shade)
    wall(c,x-w/2,x+w/2,y-d/2,y+d/2,z,hi)


def wedge(p,l,r,a,b,h,t,depth,mat):
    with p.at(l,b,0.,-pi/2):
        slope(p,0.,b-a,0.,r-l,h-depth,t-depth,h,t,mat)


def steps(c):
    with local(c,"flights") as p,local(c,"stone_returns",1) as q:
        for a in s.FLIGHTS:
            lab=(a==LABS)
            base=min(a.bottom,a.top)-.239
            width=a.right-a.left
            for i in range(a.count):
                mark=a.start+i*a.going
                l=mark if a.rise>0 else mark-a.going
                r=l+a.going
                z=a.bottom+a.rise*(i+(a.rise>0))
                p.block(l,r,a.left,a.right,base,z,"tactile_gray" if lab else "terrace_tan")
                q.block(mark-.013,mark+.012,a.left+.004,a.right-.004,z-.028,z-.003,"weatherbar")
                n=round(width/1.431)
                for k in range(1,n):
                    y=a.left+k*width/n
                    q.block(l+.019,r-.015,y-.004,y+.004,z-.023,z+.0015,"smoke")
                if lab and i<5:
                    for k in (2,6,10,14,15):
                        y=a.left+(k+.5)*width/n
                        q.box(l-.002,y,z-.053,.009,.429,.026,"stone")
            # Sloping cut-stone cheeks. The broad lab stair has a raised
            # landing between two pairs of bent stainless tubes.
            u=a.start-.186
            v=a.last+.184
            trim=.672 if lab else .459
            height=.457 if lab else .206
            for y in (a.left-trim*.5,a.right+trim*.5):
                b,t=y-trim*.5,y+trim*.5
                lo,hi=a.bottom+height,a.top+height
                with q.at(u,t,0.,-pi/2):
                    slope(q,0.,trim,0.,v-u,base,base,lo,hi,"brown_granite")
                wedge(q,u,v,b-.023,t+.023,lo+.085,hi+.085,.09,"pink_granite")
                wall(c,u,v,b,t,base,max(lo,hi)+.085)
                if lab:
                    q.block(v,GLASS,b,t,base,hi+.01,"brown_granite")
                    q.block(v,GLASS,b-.019,t+.019,hi,hi+.084,"pink_granite")
                    wall(c,v,GLASS,b,t,base,hi+.09)
            if not lab:continue
            for mid in [CENTRE-4.33,CENTRE+4.33]:
                for j in (-1,1):
                    y=mid+j*.212
                    # Short horizontal returns and the sloping tube are
                    # joined by upright tubes rather than a solid wall.
                    for zoff in (.427,.921):
                        points=[(u-.083,y,GRADE+zoff),(u+.181,y,GRADE+zoff),
                                (v-.189,y,LANDING+zoff),(v+.274,y,LANDING+zoff)]
                        for i in range(3):q.tube(points[i],points[i+1],.034,"brushed",10)
                        for x,level in ((u-.083,GRADE),(v+.274,LANDING)):
                            if j<0:q.tube((x,y,level+zoff),(x,y+.424,level+zoff),.034,"brushed",10)
                    for i in (0,4,9,14):
                        x=LABS.start+i*LABS.going
                        z=GRADE+i*LABS.rise
                        q.cyl(x,y,z-.04,.027,.963,"brushed",9)
                        q.cyl(x,y,z+.137,.081,.027,"chrome",10)
                wall(c,u-.117,v+.32,mid-.241,mid+.241,base,LANDING+.97)


def approach(p,q,left,right,x,y,z1,z2,spacing,drains=False):
    """Continuous approach. Set each groove on the sloping plane."""
    wedge(p,x,y,left,right,z1,z2,.417,"concrete")
    m=max(1,round((y-x)/spacing))
    for j in range(1,m):
        t=j/m
        q.box(x+(y-x)*t,(left+right)/2,z1+(z2-z1)*t+.0022,
              .018,right-left-.052,.004,"seam")
    n=max(1,round((right-left)/spacing))
    for j in range(1,n):
        k=left+(right-left)*j/n
        q.panel([(x,k-.009,z1+.0029),(y,k-.009,z2+.0029),
                 (y,k+.009,z2+.0029),(x,k+.009,z1+.0029)],"seam")
    def z(u):
        return z1+(u-x)*(z2-z1)/(y-x)
    if drains:
        # Rectangular double castings on the roadway, visible in 1-23.
        for u,v in ((96.112,51.53),(96.446,43.632)):
            q.box(u,v,z(u)+.002,.576,.779,.016,"granite")
            q.box(u,v,z(u)+.009,.482,.632,.013,"chrome_edge")
            q.box(u,v,z(u)+.016,.441,.577,.007,"iron")
            q.box(u,v,z(u)+.021,.409,.075,.009,"smoke")
            for j in range(6):
                a=u+(j-2.5)*.072
                q.box(a,v,z(a)+.021,.042,.576,.01,"weatherbar")
    else:
        for t in (.188,.784):
            k=left+(right-left)*t
            q.cyl(x+1.46,k,z(x+1.46)+.002,.306,.013,"rail",16)


def floors(c):
    left,right=FRONT.left,FRONT.right
    with local(c,"apron") as p,local(c,"grooves",1) as q:
        approach(p,q,EDGE,INNER,ROAD_END,WEST,LANE,CARPET,4.187)
        approach(p,q,BOTTOM,ABOVE,ROAD_END,JOIN,LANE,GRADE,4.342,drains=True)
        p.block(WEST,BRIDGE+.065,EDGE-.021,INNER+.027,CARPET-.499,CARPET,"concrete")
        p.block(WEST+.17,BRIDGE,INNER+.027,s.MAIN_BACK-.117,CARPET-.486,CARPET,"concrete")
        p.block(JOIN,FACE+1.22,BOTTOM-.044,ABOVE+.046,GRADE-.438,GRADE,"concrete")
        for y in (BOTTOM+.35,ABOVE-.35):
            wedge(q,ROAD_END,JOIN,y-.185,y+.185,LANE+.007,GRADE+.007,.032,"stone")
        for j in range(5):
            x=WEST+4.211*j
            q.box(x,MIDDLE,CARPET+.0012,.016,INNER-EDGE-.081,.004,"seam")
        for j in range(1,5):
            q.box((WEST+BRIDGE)/2,EDGE+j*(INNER-EDGE)/5,CARPET+.0015,BRIDGE-WEST-.05,.022,.004,"seam")
        p.block(FRONT.last+FRONT.going,BRIDGE,left,right,CARPET-.14,PAD,"terrace_tan")
        for y in (left-.241,right+.241):
            p.box((BRIDGE+FRONT.last+.18)*.5,y,PAD-1.122/2,BRIDGE-FRONT.last-.18,.459,1.122,"sandstone")
            q.box((BRIDGE+FRONT.last+.18)*.5,y,PAD+.054,BRIDGE-FRONT.last-.18,.473,.109,"brown_granite")
        p.block(LABS.last+LABS.going,GLASS+.116,LABS.left,LABS.right,GRADE-.137,LANDING,"stair")
        for k in range(1,18):
            y=LABS.left+(LABS.right-LABS.left)*k/18
            q.box((LABS.last+LABS.going+GLASS)*.5,y,LANDING+.001,
                  GLASS-LABS.last-LABS.going,.008,.0023,"seam")
        # A long red retaining wall is visible north of the lab landing.
        for j,adj in enumerate((0.,.031,.039)):
            p.box(110.13,ABOVE+.771,j*.237+GRADE+.111,20.646,.474+adj,.234,"mahogany")
        for k in range(1,13):
            q.box(99.8+k*1.586,ABOVE+.507,GRADE+.324,.011,.013,.647,"oxblood")
        wall(c,99.8,120.45,ABOVE+.494,ABOVE+1.11,GRADE-.021,GRADE+.727)
    with local(c,"galleries") as p,local(c,"rims",1) as q:
        p.block(BRIDGE,REAR,EDGE,INNER,PAD-.652,PAD,"plaza")
        p.block(BACK,END-.232,EDGE,INNER,PAD-.66,PAD,"tactile_gray")
        p.block(REAR-.103,BACK+.113,EDGE+.012,INNER-.026,LAWN-.477,LAWN,"turf1")
        for a in (DOWN,UP):
            if a==DOWN:l,r=REAR,a.start-a.going
            else:l,r=a.last+a.going,BACK
            p.block(l,r,a.left,a.right,LAWN-.139,PAD,"terrace_tan")
            for u in (a.left-.23,a.right+.23):
                b,t=u-.23,u+.23
                p.block(l,r,b,t,LAWN-.16,PAD+.182,"brown_granite")
                wall(c,l,r,b,t,LAWN-.164,PAD+.182)
        for x in (BRIDGE+.117,REAR-.117,BACK+.117,END-.685):
            q.box(x,MIDDLE,PAD+.0018,.119,INNER-EDGE-.071,.005,"shadowline")
        for x in (BRIDGE,REAR,BACK):
            for i in (-1,1):
                # Keep the uncovered retaining edges visible along a
                # 426 mm drop. Block invisible shortcuts across this lip.
                height=CARPET if x==BRIDGE else LAWN
                d=6.528 if x==BRIDGE else 3.666
                l,r=(EDGE,MIDDLE-d) if i<0 else (MIDDLE+d,INNER)
                q.box(x,(l+r)*.5,PAD-.012,.226,r-l,.038,"sandstone")
                wall(c,x-.086,x+.086,l,r,height-.07,PAD+.02)
        for j in range(1,12):
            x=REAR+j*(BACK-REAR)/12
            q.box(x,s.NE-.276,LAWN+.001,.022,.552,.005,"seam")
        p.block(REAR,BACK,s.NE-.509,INNER,LAWN-.085,LAWN+.012,"plaza2")
        for j in range(14):
            x=REAR+.913+j*1.99
            q.box(x,EDGE+.083,LAWN+.009,1.963,.165,.021,"stone")
