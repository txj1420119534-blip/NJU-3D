"""Shell, joints and reference frame of teaching block III. See notes/atrium.md."""
from contextlib import contextmanager
from math import atan2,hypot,pi
from random import Random
import shapely as sh
import octagon as o
from octagon import M,HEIGHT
from masonry import SchoolWalls

SOFFIT=o.SOFFIT-o.FLOOR
HIGH=o.HIGH-o.FLOOR
ROOF=o.ROOF-o.FLOOR
TILES=ROOF-.208
TOP=o.TOP-o.FLOOR
NORTH=79.468-o.U                     # contact with the modelled north block
ALL=range(4)
UP=HEIGHT
TIP=.16

@contextmanager
def local(c,name,level=0):
    part=c.part(o.KEY,name,level)
    with part.at(*o.world(0.,0.,o.FLOOR),o.s.ANGLE):
        yield part

def reserve(c,p,x,y,w,d,z0,z1,yaw=0.):
    c.obstacle(o.KEY,*p.pos(x,y)[:2],w,d,p.pos(0.,0.,z0)[-1],z1-z0,
               yaw+atan2(p.matrix[-1],p.matrix[-2]))

def barrier(c,p,a,b,z0,z1,width):
    x,y=a
    u,v=b
    reserve(c,p,(x+u)/2,(y+v)/2,hypot(u-x,v-y),width,z0,z1,atan2(v-y,u-x))

def edges(points):
    return zip(points,points[1:]+points[:1])

def diamond(radius,cut=.0):
    if not cut:return sh.Polygon([(radius,0.),(0.,radius),(-radius,0.),(0.,-radius)])
    k=radius+cut
    return sh.Polygon([(k,0.),(0.,k),(-k,0.),(0.,-k)]).intersection(
        sh.box(-radius,-radius,radius,radius))

def cross():
    core=sh.union_all([sh.box(-M,-M,M,M)]+[sh.Polygon(o.chamber(i,o.ARM)) for i in ALL])
    cells=sh.union_all([sh.Polygon(o.chamber(i)) for i in ALL])
    roofs=sh.union_all([sh.Polygon(o.chamber(i,o.CELL)) for i in ALL])
    assert cells.intersection(core).area<1.e-7
    assert cells.union(core).symmetric_difference(roofs.union(diamond(M))).area<1.e-7
    return core

def seam(p,area,z,pitch,angle=0.,mat="smoke",width=.009):
    """Clip the scoring to the usable surface, including the atrium opening."""
    from shapely import affinity
    work=affinity.rotate(area,-angle,(0.,0.),use_radians=True)
    l,b,r,t=work.bounds
    for a in (0,1):
        def xy(x,y):return (x,y) if a==0 else (y,x)
        i,j,k,m=(l,b,r,t) if a==0 else (b,l,t,r)
        with p.at(0.,0.,0.,angle):
            for n in range(int(i//pitch)+1,int(k//pitch)+1):
                x=n*pitch
                span=sh.LineString([xy(x,j-.1),xy(x,m+.1)]).intersection(work)
                for s in sh.get_parts(span):
                    if s.geom_type=="LineString" and s.length>.044:
                        p.girder(s.coords[0],s.coords[-1],z-.006,z+.0015,width,mat)

def flat(p,f,poly,angle,salt):
    """One physical roof panel with independent masonry, expansion joint and tile grid."""
    p.prism(poly,TILES-.351,TILES,"cap_slab")
    safe=poly.buffer(-.044,join_style=2)
    seam(f,safe,TILES,.551,angle,"tar",.017)
    # Number of panels and repairs is illustrative. The breaks on the
    # four planes in 2-07 turn with their individual eaves.
    rng=Random(salt)
    from shapely import affinity
    work=affinity.rotate(safe,-angle,(0.,0.),use_radians=True)
    x,y,u,v=work.bounds
    with f.at(0.,0.,0.,angle):
        seen=set()
        for _ in range(318):
            a=.551*round(rng.uniform(x,u)/.551)
            b=.551*round(rng.uniform(y,v)/.551)
            if (a,b) not in seen and work.contains(sh.box(a,b,a+.551,b+.551)):
                seen.add((a,b))
                f.top(a+.2755,b+.2755,TILES+.002,.53,.53,rng.choice(
                    ("cap_slab1","cap_slab2","cap_slab3","cap_slab4")))
    lip=poly.difference(poly.buffer(-.043,join_style=2))
    p.prism(lip,TILES-.021,TILES+.057,"tar")

def rooms(c):
    walls=SchoolWalls(c,o.KEY)
    for i in ALL:
        name=str(o.NUMBERS[i])
        points=o.chamber(i)
        with local(c,"room_"+name) as p,local(c,"eaves_"+name,1) as f:
            floors=sh.Polygon(points)
            for z in (0.,HEIGHT):
                p.prism(floors,z-.297,z,"stone")
            # The room shape is real geometry. Doors are closed. Inside,
            # the second floor is independent from the circulation slab.
            for j,(b,a) in enumerate(edges(points)):
                if j in (4,5,6):continue
                x,y=a
                u,v=b
                theta=atan2(v-y,u-x)
                w=hypot(u-x,v-y)
                n=1 if w<4. else 2
                bays=[((k+.5)*w/n,w/n-.683,3 if n==1 else 2) for k in range(n)]
                walls.face(p,x,y,theta,0.,w,-.404,ROOF,
                           [(.963,2.701),(HEIGHT+.967,HEIGHT+2.693)],bays,
                           skirting=.344,sash="iron",seed=41*i+7*j,depth=.294)
                with p.at(x,y,0.,theta):
                    reserve(c,p,w/2,.152,w,.304,-.39,ROOF)
                    # Close the possible wedges at a bevel.
                    p.cyl(.046,.046,-.303,.123,ROOF+.285,"white_tile",8)
                    p.box(w/2,.025,HEIGHT-.088,w,.126,.133,"stone")
                with f.at(x,y,0.,theta):
                    for z in (.907,HEIGHT+.915):
                        for centre,width,_ in bays:
                            f.box(centre,-.022,z,width+.151,.197,.089,"stone")
                    if j in (1,7):
                        f.cyl(.228,-.058,-.116,.057,ROOF-.067,"rail",9)
                        for z in (.52,2.11,4.09,6.21,8.009):
                            f.box(.23,-.038,z,.181,.157,.052,"metal")
                    if j in (0,2):walls.ac(f,w*.62,0.,3.338)
            roof=sh.Polygon(o.chamber(i,o.CELL))
            flat(p,f,roof,(1-i*2)*pi/4,882+i)
            # Narrow parapet across exterior returns where rooms have a
            # diagonal wall but the roof of the corridor stops square.
            for j in (1,2,3,4):
                verts=o.chamber(i,o.CELL)
                a,b=verts[j:j+2]
                f.girder(a,b,ROOF-.048,ROOF+.036,.126,"weatherbar")
