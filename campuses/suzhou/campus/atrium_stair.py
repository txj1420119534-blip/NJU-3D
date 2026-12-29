"""Folded timber treads and the curved white stair in the public atrium.

All sections are in the local architectural frame. The two bridge tongues
attach to the actual outer edge, not to a second approximate flight axis.
"""
from math import cos, sin, pi, ceil

from arc_frame import AXIS_X, TURN, RUN, LOW_X, LAND, SOUTH
from arc_frame import WIDTH, EXITS, END, FLIGHTS, offset, stations


HALF=WIDTH*.5


def ribbon(m,station,south=False):
    """A single closed mesh. Keep the step nosings above a continuous soffit.

    Each cross-section has a pair of underside vertices and a pair on the
    incoming tread. A riser adds two vertices above that tread. Side walls
    split at that edge, so there are no T junctions at the next riser.
    """
    at=(lambda y,d:(LOW_X-d,y)) if south else offset
    pairs=[(at(y,-HALF),at(y,HALF)) for y,z in station]
    nodes=[]
    for i,(y,z) in enumerate(station):
        top=station[min(i+1,len(station)-1)][1]
        levels=[z-.318,z]+([top] if top>z else [])
        nodes.append(m.verts((*pt,h) for h in levels for pt in pairs[i]))
    m.index(nodes[0],[(0,1,3,2)],'white')
    m.index(nodes[-1],[(0,2,3,1)],'white')
    for i,(a,b) in enumerate(zip(nodes,nodes[1:])):
        y,z=station[i]
        Y,Z=station[i+1]
        h=4 if Z>z else 2
        m.index(0,[(a,a+2,b+2,b),(a+1,b+1,b+3,a+3),
                   (a,b,b+1,a+1),(a+h,a+h+1,b+3,b+2)],
                ['white','white','white','oak'])
        if Z>z:
            m.index(0,[(a+2,a+4,b+2),(a+3,b+3,a+5),
                       (a+2,a+3,a+5,a+4)],['white','white','cedar'])
            # Recessed light and brass edge marker, both parallel to the riser.
            for k in (.031,.059):
                t=k/abs(Y-y)
                left,right=[tuple(x*(1-t)+X*t for x,X in zip(p,q))
                            for p,q in zip(pairs[i],pairs[i+1])]
                m.beam('brass',(*left,Z+.0014),(*right,Z+.0014),.009,.003)
            if not south and i<11:
                m.slab('oak',AXIS_X-HALF+.112,y-.011,AXIS_X+HALF-.112,y+.003,Z-.022,Z)
            if i%4==1:
                for side in (-1,1):
                    u,v=at(y,side*.743),at(y,side*.854)
                    m.beam('light',(*u,Z-.077),(*v,Z-.077),.018,.027)
        elif i%2==0:
            a,b=pairs[i]
            m.beam('teak',(*a,z+.0009),(*b,z+.0009),.005,.002)


def sweep(m,section,pts,mat):
    """Sweep a closed polygon in the plane normal to the plan tangent."""
    base=m.verts((*offset(y,d),z+h) for y,z in pts for d,h in section)
    n=len(section)
    h=(len(pts)-1)*n
    ends=[(0,k,k+1) for k in range(1,n-1)]
    ends.extend([(h,h+k+1,h+k) for k in range(1,n-1)])
    m.index(base,ends,mat)
    for a in range(0,h,n):
        m.index(base+a,[(i,i+n,j+n,j) for i,j in zip(range(n),[*range(1,n),0])],mat)


def lining(m,pts,side,wood=False):
    d=side*(HALF-.044)
    def fascia(x,r,b,t,mat):
        sweep(m,[(x-r,b),(x+r,b),(x+r,t),(x-r,t)],pts,mat)
    fascia(d,.066,-.355,1.343,'oak' if wood else 'white')
    fascia(d,.071,1.338,1.395,'teak' if wood else 'alabaster')
    fascia(d,.073,-.362,-.315,'alabaster')
    if wood:
        fascia(d-side*.037,.09,1.313,1.387,'oak')
        fascia(d-side*.071,.02,1.285,1.303,'teak')
    else:
        u=d-side*.157
        rail=[(u+.027*cos(i*pi/5),.975+.027*sin(i*pi/5)) for i in range(10)]
        sweep(m,rail,pts,'alum')
        for y,z in [*pts[1:-1:4],pts[-1]]:
            a,b=offset(y,d-side*.053),offset(y,u)
            m.tube('steel',(*a,z+.887),(*b,z+.887),.015,n=6)
            m.tube('alum',(*b,z+.886),(*b,z+.981),.013,n=6)
            m.tube('alum',(*a,z+.887),(*offset(y,d-side*.078),z+.887),.039,n=10)


def apron(s,approach):
    """The initial southbound stair meets each of four curved seat tiers.

    The crossing surface closes off the volume too low for standing. The
    wider rear edge takes the turn between the two flights on the same floor.
    """
    import shapely as sh
    from contour import extrude
    m=s.east('atrium_turn','南雍楼 | 四列扇形座阶与木台')
    west=LOW_X-HALF
    east=AXIS_X+HALF
    rear=-110.291
    # Faces approach the treads on their low edge. Round the exposed ends
    # in plan, leaving a straight joint at the flight, away from the aisle.
    for k in range(4):
        y,z=approach[k*3]
        Y,Z=approach[k*3+3]
        x=1.989+k*.606
        r=.596
        front=y+(west-x-r)*.214
        shape=sh.union(sh.Polygon([(west,y),(x+r,front),(x+r,TURN-.009),
                                   (west,TURN-.009)]),
                       sh.box(x,TURN-.009,x+r+.01,front-r))
        shape=sh.union(shape,sh.Point(x+r,front-r).buffer(r,quad_segs=10))
        extrude(m,'oak',shape,z-.012,Z-.022,edge='cedar')
        extrude(m,'oak',shape.buffer(.004,quad_segs=3),Z-.024,Z,edge='teak')
        xx=west-1.53+k*.214
        yy=y+(west-xx)*.214
        for mat,u,d,h in [('iron',.138,.026,.109),('opal',.12,.038,.058)]:
            m.beam(mat,(xx-u,yy+.214*u,z+.255),(xx+u,yy-.214*u,z+.255),d,h)
        m.beam('teak',(x+r,front,Z-.077),(west,y,Z-.077),.015,.029)
    # Short tread foundations and the dividing cheek. Continue the white
    # parapet down to the ground on the seating side only.
    for (y,z),(Y,Z) in zip(approach,approach[1:]):
        m.slab('cedar',west+.012,Y,LOW_X+HALF-.014,y,-.02,Z-.03)
    a=AXIS_X-HALF-.022
    # Close the triangular void between the opposed runs at the starter.
    # Only enclose the first return. There is clear headroom farther north.
    Y=FLIGHTS[0][1]
    top=FLIGHTS[0][3]
    m.solid('white',[(x,y,z if cap else -.024) for cap in (False,True)
                     for x,y,z in ((a-.012,TURN,LAND-.316),(east-.053,TURN,LAND-.316),
                                    (east-.053,Y,top-.316),(a-.012,Y,top-.316))])
    m.slab('oak',a-.011,Y,east-.053,Y+.029,.131,top-.327)
    m.slab('alum',a-.012,Y,east-.053,Y+.032,.0,.144)
    for i in range(4):
        m.box('brass',a+.258+.534*i,Y+.03,(top-.188)*.5,.014,.011,top-.479)
    for k in range(5):
        x=a-.197
        y,z=approach[k*3]
        m.tube('steel',(a,y,z+.849),(x,y,z+.849),.019,n=8)
        m.tube('steel',(x,y,z+.849),(x,y,z+.966),.017,n=8)
    m.tube('alum',(x,SOUTH[0],.985),(x,TURN,LAND+.969),.03,n=12)
    m.tube('alum',(x,TURN,LAND+.969),(x,TURN-.342,LAND+.969),.03,n=12)
    m.tube('alum',(x,TURN-.342,LAND+.969),(a+.286,TURN-.342,LAND+.969),.03,n=12)
    m.tube('alum',(a+.286,TURN-.342,LAND+.969),(a+.286,TURN,LAND+.975),.03,n=12)
    # The return is a single extruded, rounded platform, not overlapping
    # horizontal boxes. Respect the glass pier south of the break.
    x=3.836
    shape=sh.box(x+1.17,rear+1.17,east-1.17,TURN-1.17).buffer(1.17,quad_segs=10)
    shape=sh.union(shape,sh.box(x,TURN-1.27,east,TURN))
    extrude(m,'oak',shape,-.068,LAND-.217,edge='white')
    extrude(m,'oak',shape,LAND-.22,LAND,edge='cedar')
    for i in range(9):
        y=TURN-.456-i*.485
        m.box('teak',(x+east)/2,y,LAND,5.98,.004,.001)
    # Follow the rounded rear edge. Set the central section of the folding
    # screen back from the cap and finish the outside corner in darker oak.
    guard=shape.difference(shape.buffer(-.14)).intersection(sh.box(x-.1,rear-.1,east+.1,TURN-.29))
    guard=guard.difference(sh.box(x-.1,-107.35,x+.22,TURN))
    extrude(m,'oak',guard,LAND,LAND+1.344)
    extrude(m,'teak',guard,LAND+1.339,LAND+1.395)
    m.slab('oak',east-.107,TURN-.29,east,TURN,LAND,LAND+1.395)
    m.slab('teak',east-.195,-108.832,east+.021,TURN,LAND+1.311,LAND+1.391)
    m.slab('oak',east-.107,-108.814,east+.019,TURN,LAND-.022,LAND+1.312)
    m.slab('oak',x,-107.35,x+.14,TURN-.1,LAND,LAND+.431)
    for j in range(5):
        x0=5.86+.594*j
        m.wall('oxblood',(x0,rear+.014),(x0+.592,rear+.11),LAND+1.383,4.941,.049)
    # A dark reveal at the gallery side and a slender service enclosure.
    m.slab('brass',east-.056,-107.47,east+.012,-105.591,.012,LAND-.23)
    m.slab('base',east-.051,-107.48,east+.021,-105.58,.005,.116)
    m.slab('white',east-.142,-105.47,east,TURN,.053,LAND+.14)


def guard(m,a,b,z):
    """Frameless glass railing and an unbroken metal cap."""
    x,y=a
    X,Y=b
    n=max(1,ceil(((X-x)**2+(Y-y)**2)**.5/1.46))
    def at(t):
        return x+t*(X-x),y+t*(Y-y)
    m.beam('alum',(*a,z+1.151),(*b,z+1.151),.039,.045)
    m.beam('alum',(*a,z+.037),(*b,z+.037),.058,.074)
    for j in range(n):
        m.wall('clear',at((j+.004)/n),at((j+.996)/n),z+.05,z+1.143,.023)
        m.box('steel',*at(j/n),z+.581,.035,.035,1.136)
    m.box('steel',*b,z+.581,.035,.035,1.136)


def balcony(m,z,edge,upper):
    """A folded rim and a real opening at the stair exit. The inside edge
    widens at the southern end, over the timber turn in A26 and F93."""
    from contour import extrude
    from shapely.geometry import Polygon
    south,north=edge[0][1],edge[-1][1]
    west=11.025 if upper else 10.681
    X=12.195 if upper else 13.057
    y0,y1=(-110.86 if upper else -113.61),-57.954
    # Sloping plan from the cantilever to the more recessed landing.
    side=[(west,y0),(west,-99.38),(X,-94.61),(X,south),(X,north),(X,-66.197),
          (14.781,-62.72),(14.781,y1)]
    if not upper:
        side.insert(5,(X,-76.12))
    hull=Polygon([*side,(18.192,y1),(18.192,y0)])
    extrude(m,'white',hull,z-.481,z-.041)
    extrude(m,'walk',hull,z-.044,z)
    for (u,v),(U,V) in zip(edge,edge[1:]):
        m.inclined('walk',[(u,v),(X,v),(X,V),(U,V)],[z]*4,.322)
    for p in (edge[0],edge[-1]):guard(m,p,(X,p[1]),z)
    for y,x in ((y0,west),(y1,14.781)):
        guard(m,(x,y),(18.13,y),z)
    for i,(p,q) in enumerate(zip(side,side[1:])):
        if i==3:continue
        guard(m,p,q,z)
        x,y=p
        u,v=q
        h=.49 if upper else 1.411
        # A narrow vent under the white panel and a laminated outer return.
        m.wall('white',(x+.092,y),(u+.092,v),z-h,z+.037,.191)
        if not upper:
            m.wall('opal',(x-.018,y),(u-.018,v),z-1.28,z-1.253,.023)
            for j in range(6):
                t=z-1.211+j*.026
                m.wall('alum',(x-.021,y),(u-.021,v),t,t+.012,.026)
            m.wall('white',(x+.035,y),(u+.035,v),z+.031,z+.327,.078)
        n=max(1,round((v-y)/1.541))
        for j in range(n):
            A=[a+(b-a)*(j+.006)/n for a,b in zip(p,q)]
            B=[a+(b-a)*(j+.994)/n for a,b in zip(p,q)]
            m.wall('white',(A[0]-.016,A[1]),(B[0]-.016,B[1]),
                   z-(.468 if upper else 1.006),z+(.005 if upper else .338),.031)
            for sign in (-1,1):
                for k in (-.313,-.109) if upper else (-.75,.194):
                    t=(j+.5+sign*.396)/n
                    a=x+(u-x)*t
                    b=y+(v-y)*t
                    m.tube('alum',(a-.048,b,z+k),(a-.012,b,z+k),.027,n=8)
            m.cylinder('light',(A[0]+B[0])*.5+.827,(A[1]+B[1])*.5,z-.502,z-.462,.076,12)
        if not upper:
            m.wall('white',(x+.439,y),(u+.439,v),z-h,z-h+.099,.706)
    for i in range(round((y1-y0)/2.781)):
        y=y0+1.78+2.725*i
        m.cylinder('light',16.949,y,z-.502,z-.462,.076,12)


def exits(s,station):
    """Attach both flight landings to the east corridor and actual doorways."""
    m=s.east('atrium_exits','南雍楼 | 悬梯出口与透明栏板')
    for j,(a,b,z) in enumerate(EXITS):
        edge=[offset(y,HALF) for y,h in station if a-1e-6<=y<=b+1e-6]
        balcony(m,z,edge,j==1)
    guard(m,offset(END,-HALF),offset(END,HALF),9.52)
    for y in (-110.481,-101.443,-93.396,-79.892,-65.546):
        m.cylinder('white',17.643,y,.012,4.781,.18,14)


def build(s):
    m=s.east('atrium_stair','南雍楼 | 折返木阶、五跑悬梯与扶手')
    station=stations()
    ribbon(m,station)
    a,b,z,Z,n=SOUTH
    approach=[(a+(b-a)*i/n,z+(Z-z)*i/n) for i in range(n+1)]
    ribbon(m,approach,True)
    apron(s,approach)
    line=station
    lining(m,line,-1)
    lining(m,[p for p in line if p[0]<=EXITS[0][0]+1e-6],1,True)
    lining(m,[p for p in line if EXITS[0][1]-1e-6<=p[0]<=EXITS[1][0]+1e-6],1)
    exits(s,station)
    flights=(SOUTH,*FLIGHTS)
    s.meta['arc_stair']=dict(flights=flights,exits=EXITS,width=WIDTH,
                              steps=sum(n for a,b,h,t,n in flights))
