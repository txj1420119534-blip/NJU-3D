"""Folded timber treads and the curved white stair in the public atrium.

All sections are in the local architectural frame. The two bridge tongues
attach to the actual outer edge, not to a second approximate flight axis.
"""
from math import cos, sin, pi, ceil

from arc_frame import WIDTH, EXITS, END, FLIGHTS, offset, stations


HALF=WIDTH*.5


def ribbon(m,station):
    """A single closed mesh. Keep the step nosings above a continuous soffit.

    Each cross-section has a pair of underside vertices and a pair on the
    incoming tread. A riser adds two vertices above that tread. Side walls
    split at that edge, so there are no T junctions at the next riser.
    """
    pairs=[(offset(y,-HALF),offset(y,HALF)) for y,z in station]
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
                t=k/(Y-y)
                left,right=[tuple(x*(1-t)+X*t for x,X in zip(p,q))
                            for p,q in zip(pairs[i],pairs[i+1])]
                m.beam('brass',(*left,Z+.0014),(*right,Z+.0014),.009,.003)
            if i%4==1:
                for side in (-1,1):
                    u,v=offset(y,side*.743),offset(y,side*.854)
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
    fascia(d,.066,-.355,1.197,'oak' if wood else 'white')
    fascia(d,.071,1.188,1.244,'teak' if wood else 'alabaster')
    fascia(d,.073,-.362,-.315,'alabaster')
    if wood:
        fascia(d-side*.037,.09,1.162,1.236,'oak')
        fascia(d-side*.071,.02,1.134,1.152,'teak')
    else:
        u=d-side*.157
        rail=[(u+.027*cos(i*pi/5),.975+.027*sin(i*pi/5)) for i in range(10)]
        sweep(m,rail,pts,'alum')
        for y,z in [*pts[1:-1:4],pts[-1]]:
            a,b=offset(y,d-side*.053),offset(y,u)
            m.tube('steel',(*a,z+.887),(*b,z+.887),.015,n=6)
            m.tube('alum',(*b,z+.886),(*b,z+.981),.013,n=6)
            m.tube('alum',(*a,z+.887),(*offset(y,d-side*.078),z+.887),.039,n=10)


def apron(m):
    import shapely as sh
    from contour import extrude
    # The broad, curved starts visible at the base in F92.7. Maintain a
    # flat connection on the south side and a walking lane past the well.
    for i in range(3):
        x=4.764+.284*i
        y=-97.71-.273*i
        pad=sh.box(x+.62,-98.428,6.238,y).buffer(.58,quad_segs=10)
        extrude(m,'oak',pad,.003+i*.148,.151+i*.148,edge='cedar')
        m.box('light',x+.799,y+.582,.077+i*.148,.194,.014,.031)
    pad=sh.box(7.82,-98.391,10.369,-96.613).buffer(.574,quad_segs=10)
    extrude(m,'oak',pad,-.022,.014,edge='teak')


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


def exits(s,station):
    """Attach both flight landings to the east corridor and actual doorways."""
    m=s.east('atrium_exits','南雍楼 | 悬梯出口与透明栏板')
    X=14.781
    for j,(a,b,z) in enumerate(EXITS):
        edge=[offset(y,HALF) for y,h in station if a-1e-6<=y<=b+1e-6]
        for (u,v),(U,V) in zip(edge,edge[1:]):
            m.inclined('walk',[(u,v),(X,v),(X,V),(U,V)],[z]*4,.322)
        south,north=edge[0][1],edge[-1][1]
        guard(m,edge[0],(X,south),z)
        guard(m,edge[-1],(X,north),z)
        y0,y1=-98.113,-57.954
        m.slab('white',X,y0,18.169,y1,z-.477,z-.042)
        m.slab('walk',X,y0,18.21,y1,z-.044,z)
        for u,v in ((y0,south),(north,y1)):
            guard(m,(X,u),(X,v),z)
        for y in (y0,y1):
            guard(m,(X,y),(18.13,y),z)
        for n in range(26):
            y=y0+.814+1.542*n
            m.cylinder('light',15.748,y,z-.503,z-.456,.076,12)
            for side in (-1,1):
                for h in (-.53,-.109):
                    m.tube('alum',(X-.031,y+side*.602,z+h),(X+.032,y+side*.602,z+h),.031,n=8)
        for n in range(5):
            m.box('alum',X-.021,(y0+y1)/2,z-.335+n*.031,.033,y1-y0,.017)
        m.box('opal',X-.024,(y0+y1)/2,z-.411,.038,y1-y0,.024)
    a,b=offset(END,-HALF),offset(END,HALF)
    guard(m,a,b,9.52)
    for y in (-93.396,-79.892,-65.546):
        m.cylinder('white',17.643,y,.012,4.781,.18,14)


def build(s):
    m=s.east('atrium_stair','南雍楼 | 四跑曲面悬梯、扶手与木平台')
    station=stations()
    ribbon(m,station)
    apron(m)
    start=FLIGHTS[0][0]-.641
    line=[(start,.016)]+[(y,z) for y,z in station if y>start]
    lining(m,line,-1)
    lining(m,[p for p in line if p[0]<=EXITS[0][0]+1e-6],1,True)
    lining(m,[p for p in line if EXITS[0][1]-1e-6<=p[0]<=EXITS[1][0]+1e-6],1)
    exits(s,station)
    s.meta['arc_stair']=dict(flights=FLIGHTS,exits=EXITS,width=WIDTH,
                              steps=sum(n for a,b,h,t,n in FLIGHTS))
