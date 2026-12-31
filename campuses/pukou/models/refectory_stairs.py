"""Service access in the meal frame. Real treads under eased walking heights."""
from math import pi,ceil,hypot
import dining as d
import refectory_east as g
from dining_apron import KEY,Q,barrier,part
from foresteps import slope


def rail(q,x,y,z,u,v,h,panels=0,height=.613,base=0.,middle=True):
    """Stainless handrail with hollow reveals between the smaller rails."""
    n=panels or max(1,ceil(hypot(x-u,y-v)/1.227))
    for j in range(n+1):
        t=j/n
        a,b,c=x+(u-x)*t,y+(v-y)*t,z+(h-z)*t
        q.cyl(a,b,c-base-.012,.021,height+base+.012,"chrome",8)
        q.cyl(a,b,c-base-.011,.039,.037,"brushed",9)
    for rise,r in ((height,.031),(height*.661,.013),(height*.332,.013)):
        if not middle and r<.03:continue
        q.tube((x,y,z+rise),(u,v,h+rise),r,"brushed",9)


def stair(c,p,q,row):
    axis,centre,width,toe,run,count,end,foot,top=row
    _,go,rise=g.tread(row)
    s=1 if run>0 else -1
    a,b,angle=(centre,toe,0. if s==1 else pi) if axis else (toe,centre,-s*Q)
    def solid(x,y,w,l,z,h):
        u,v=(a+s*x,b+s*y) if axis else (a+s*y,b-s*x)
        c.obstacle(KEY,*d.meal_world(u,v),w,l,d.Z+z,h-z,d.ANGLE+angle)
    length=abs(end-toe)
    break_at=go*(count-1)
    w=width*.5
    wall=.175 if row not in (g.CAFE,g.TRUCK) else .209
    with p.at(a,b,0.,angle),q.at(a,b,0.,angle):
        for i in range(count):
            y=i*go
            h=foot+rise*(i+1)
            hi=length if i==count-1 else y+go
            p.block(-w+wall,w-wall,y,hi,foot-.158,h,"granite" if i%3 else "stone")
            q.block(-w+wall+.006,w-wall-.006,y-.018,y+.022,h-.028,h-.004,"chrome_edge")
            for v in (.037,.061):
                q.box(0.,y+v,h-.0023,width-2.*wall-.027,.012,.007,"smoke")
            for k in range(1,ceil((width-2*wall)/1.1)):
                x=(width-2*wall)*(k/ceil((width-2*wall)/1.1)-.5)
                q.box(x,.5*(y+hi),h-.002,.009,hi-y-.005,.006,"weatherbar")
        for i in (-1,1):
            x=i*(w-wall*.5)
            narrow=(row==g.NORTH and i==-1) or (row==g.GALLERY and i==-1)
            l,r=x-wall*.5,x+wall*.5
            stem=.066 if not narrow else .007
            # At the return door the half-wall stops at the upper
            # nosing. Fill that strip of the landing up to the jamb.
            h0,h1=foot+rise+stem,top+stem
            slope(p,l,r,0.,break_at,foot-.178,foot-.178,h0,h1,"shell")
            p.block(l,r,break_at,length,foot-.178,top if narrow else h1,"granite" if narrow else "shell")
            if narrow:continue
            band=.041
            slope(q,l-.01,r+.01,0.,break_at,h0-.014,h1-.014,h0+band,h1+band,"cool")
            q.block(l-.011,r+.011,break_at,length,h1-.015,h1+band,"cool")
            start,end_y=.046,break_at-.018
            def z(y):return h0+band+(h1-h0)*y/break_at
            rail(q,x,start,z(start),x,end_y,z(end_y),3,.542)
            rail(q,x,break_at+.021,h1+band,x,length-.072,h1+band,
                 2 if length-break_at>1.45 else 1,.542)
            solid(x,length*.5,wall+.009,length+.01,foot-.14,top+.751)
        if row==g.NORTH:
            # At the top of this flight turn left, not straight ahead.
            u=length-.069
            rail(q,-w+.043,u,top,w-wall*.5,u,top,2,.667)
            solid(.0,u,width,.086,foot-.115,top+.72)


def ramp(c,p,q):
    a,b=g.SPAN,g.RAMP_TOE
    x,y=d.DEPTH,g.EDGE
    width=.186
    slope(p,x,y-width,a,b,-.148,-.148,g.LEVEL,g.ROAD,"plaza2")
    h0,h1=g.LEVEL+.078,g.ROAD+.366
    slope(p,y-width,y,a,b,-.175,-.175,h0,h1,"shell")
    slope(q,y-width-.017,y+.017,a,b,h0-.026,h1-.026,h0+.052,h1+.052,"clad")
    rail(q,y-width*.5,a+.088,h0+.049,y-width*.5,b-.102,h1+.055,9,.586)
    barrier(c,y-width,y,a,b,-.135,g.LEVEL+.844)
    def z(v):return g.LEVEL+(g.ROAD-g.LEVEL)*(v-a)/(b-a)
    for i in range(1,16):
        v=a+(b-a)*i/16.
        slope(q,x+.004,y-width-.005,v-.006,v+.006,z(v-.006)-.007,
              z(v+.006)-.007,z(v-.006)+.001,z(v+.006)+.001,"weatherbar")
    p.block(x,g.CLEAR,-a,a,-.171,g.LEVEL,"plaza")
    p.block(g.CLEAR,g.EAST-.027,-g.ARCH,g.ARCH,-.171,g.LEVEL,"plaza")
    # Narrow comb at the foot. Keep the front edge flush with the yard.
    q.box(.5*(x+y),b-.063,g.ROAD+.009,y-x-.084,.095,.012,"ink")
    for j in range(42):
        q.box(x+.054+(y-x-.108)*j/41,b-.063,g.ROAD+.018,.043,.096,.009,"rail")


def build(c):
    for name,row in zip(("delivery","corner_step","north_step","cafe_steps","gallery_step"),g.FLIGHTS):
        with part(c,name) as p,part(c,"service_rails",1) as q:
            stair(c,p,q,row)
    with part(c,"service_ramp") as p,part(c,"ramp_edges",1) as q:
        ramp(c,p,q)
