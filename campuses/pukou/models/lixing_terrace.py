"""Lixing Hall. Exterior granite stairs and sloping south apron."""
from math import pi
import lixing as a

BOTTOM=.814


def loft(p,x0,x1,lo,hi,z0,z1,z2,z3,mat,base=BOTTOM):
    """A closed slab with an inclined top."""
    if min(x1-x0,hi-lo,min(z0,z1,z2,z3)-base)<=0:raise ValueError(("Sloping apron",x0,x1,lo,hi,z0,z1))
    p.add(((x0,lo,base),(x1,lo,base),(x1,hi,base),(x0,hi,base),
           (x0,lo,z0),(x1,lo,z1),(x1,hi,z2),(x0,hi,z3)),
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def wedge(p,x0,x1,lo,hi,z0,z1,mat,base=BOTTOM):
    loft(p,x0,x1,lo,hi,z0,z0,z1,z1,mat,base)


def edge(p,x,y,w,z,top="flag_grey"):
    """Narrow stone nosing and two grooves, visible from the lawn."""
    p.box(x,y-.003,z-.032,w,.024,.063,top)
    for d in (.036,.054):p.top(x,y+d,z+.0017,w,.005,"socle")


def lower(p,q):
    # The two flanks meet at an inside corner. Do not put an extra
    # block at their intersection: it would seal the first step.
    front=a.Y0-9*a.DY
    foot=a.LOW_Y
    def block(u,v,lo,hi,z,col="flag_hint"):
        p.block(u,v,lo,hi,BOTTOM,z,col)
    def south(u,v,k,z):
        if k:
            lo=a.Y0-k*a.DY
            block(u,v,lo,lo+a.DY,z,"flag_dusk")
        else:lo=a.Y0
        edge(q,(u+v)*.5,lo,v-u-.004,z)
    block(a.X0-a.DX,a.TERRACE,a.Y0,a.FOOT,a.BASE,"aggregate")
    block(a.X0-3*a.DX,a.X0-a.DX,a.Y1,a.FOOT,a.BASE,"aggregate")
    # The second stair begins further north.
    block(a.RIGHT,a.TERRACE,a.FOOT,a.TOE,a.BASE,"aggregate")
    block(a.LOW_X,a.RAMP,foot,front,a.LOWER,"flag_grey")
    block(a.LIMIT,a.LOW_EAST,foot,front,a.LOWER,"flag_grey")
    block(a.RAMP,a.LIMIT,foot,front-a.DY,a.LOWER,"flag_grey")
    for k in range(10):
        u=a.X0+k*a.DX
        v=a.Y0-k*a.DY
        z=a.BASE-k*a.DZ
        block(u-a.DX,u,a.WEST_Y,v,z,"flag_dusk")
        with q.at(u,(a.WEST_Y+v)*.5,yaw=pi*.5):
            edge(q,0.,0.,v-a.WEST_Y-.006,z)
        south(u-a.DX if k else u,a.RAMP,k,z)
        south(a.LIMIT,a.TERRACE,k,z)
    # Grooves across the inclined inset, true volume at the ends.
    start=front-a.DY
    wedge(p,a.RAMP,a.LIMIT,start,a.Y0,a.LOWER,a.BASE,"plaza2")
    for k in range(36):
        y=start+(k+.625)*(a.Y0-start)/36
        z=a.LOWER+(y-start)*a.DZ/a.DY
        wedge(q,a.RAMP+.021,a.LIMIT-.021,y,y+.009,z+.0021,z+.0021+.009*a.DZ/a.DY,
              "flag_light",z-.014)
    # The last three rises only reach the western road above the
    # stepped corner. Their east edge coincides with the top apron.
    for k in range(1,4):
        u=a.X0-a.DX*k
        v=a.Y1
        z=a.BASE+k*a.LAST
        block(u-a.DX if k<3 else a.WEST_END,u,a.WEST_Y,v,z,"flag_dusk" if k<3 else "aggregate")
        with q.at(u,(a.WEST_Y+v)*.5,yaw=pi*.5):
            edge(q,0.,0.,v-a.WEST_Y-.004,z)


def front(p,q,x0,x1,start,run,rise,top,finish):
    for i in range(8):
        y=start+i*run
        z=a.BASE+(i+1)*rise
        p.block(x0,x1,y,y+run,BOTTOM,z,"flag_grey")
        edge(q,(x0+x1)*.5,y,x1-x0-.006,z,"flag_light")
    y=start+8*run
    wedge(p,x0,x1,y,finish,top,a.UPPER,"pale")
    edge(q,(x0+x1)*.5,y,x1-x0-.005,top)
    for side in (x0,x1):
        left,right=(side-.243,side) if side==x0 else (side,side+.243)
        wedge(p,left,right,start,y,a.BASE+.56,top+.694,"flag0")
        if side==a.RIGHT:
            wedge(p,left,right,y,a.E_HEAD,top+.694,top+.694,"flag0")
        wedge(q,left-.013,right+.013,start,y,a.BASE+.581,top+.717,"flag_hint",a.BASE+.481)


def traverse(p):
    # The winter aerial shows a clear platform connecting all three
    # entrances. The two stair heads are at slightly different heights.
    wedge(p,a.SEAM,a.LEFT,a.HEAD,a.FIRST,a.MAIN,a.UPPER,"pale")
    p.block(a.SEAM,a.LEFT,a.FIRST,0.,BOTTOM,a.UPPER,"pale")
    for lo,hi in ((a.E_HEAD,a.FIRST),(a.FIRST,.0)):
        l,r=a.RIGHT,a.SIDE
        loft(p,l,r,lo,hi,a.platform(l,lo),a.platform(r,lo),
             a.platform(r,hi),a.platform(l,hi),"pale")
    wedge(p,a.END,a.BRINK,a.E_HEAD,0.,a.SMALL,a.UPPER,"pale")


def upper(p,q):
    traverse(p)
    front(p,q,a.LEFT,a.RIGHT,a.FOOT,a.GO,a.RISE,a.MAIN,a.FIRST)
    front(p,q,a.SIDE,a.END,a.TOE,a.RUN,a.UP,a.SMALL,0.)
    for j in range(3):
        y=a.FIRST+j*a.TREAD
        h=a.UPPER+a.LIFT*(j+1)
        x=a.BAY+a.PIER-.048
        w=a.BAY-a.PIER+.096
        p.block(x,x+w,y,y+a.TREAD,BOTTOM,h,"stair")
        edge(q,x+.5*w,y,w-.003,h)
    for l,r in [(a.LEFT,x),(x+w,a.RIGHT)]:
        p.block(l,r,a.FIRST,0.,BOTTOM,a.UPPER,"pale")
    p.block(x,x+w,a.FIRST+3*a.TREAD,a.VESTIBULE,BOTTOM,a.DOOR,"marble_warm")
    p.block(0.,x,0.,a.INNER,BOTTOM,a.UPPER,"terrace_sand")
    p.block(x+w,a.WIDTH,0.,a.INNER,BOTTOM,a.UPPER,"terrace_sand")


def build(c,key):
    p=c.part(key,"landings")
    q=c.part(key,"nosings",1)
    with p.at(a.X,a.Y,0,a.ANGLE),q.at(a.X,a.Y,0,a.ANGLE):
        lower(p,q)
        upper(p,q)
