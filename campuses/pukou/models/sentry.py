"""Small courtyard between the west basketball hill and Xishan Road."""
from math import pi,atan2,hypot
import shapely as sh

import sentry_site as q


def forecourt(c,s):
    p=c.part(q.KEY,"yard")
    a=q.THROAT-q.WIDTH*.5
    b=a+q.WIDTH
    v=q.MOUTH
    patch=sh.Polygon([(a,v),(b,v),(b,v+.436),(-.924,-7.936),(-.677,-5.863),
          (-.677,-4.29),(4.922,-4.29),(4.922,24.72),
          (-31.183,24.72),(-31.183,-7.338),
          (-11.42,-7.338),(-9.815,-7.78),(a,-9.323)])
    with p.at(q.X,q.Y,q.TARMAC,q.YAW):
        p.prism(patch,-.673,0.,"concrete")
    p.vertices[:]=[(x,y,z+q.patio(q.local(x,y)[1])-q.TARMAC) for x,y,z in p.vertices]
    s.free(*q.world(-13.503,9.145),38.051,40.628,q.YAW,margin=1.243)
    c.camera("XishanAir","篮球场西侧 · 俯瞰坡脚院子",q.world(12.,-34.,31.731),q.world(-13.,9.53,4.623),34.)
    c.camera("XishanRoad","十一舍西路北行",(-480.724,135.544,6.108),q.world(-7.32,-1.11,5.913),28.)
    c.camera("XishanEnd","西山路 · 东厢屋脊与白墙",q.world(-7.665,-7.377,5.64),q.world(-4.,4.78,6.42),26.)


def build(c,s):
    c.group(q.KEY,"保卫处 · 西山路折角院","bld","校图 2024 · 全景 3-11 · 3 · 3-05",
            q.world(-14.928,8.241),"Courtyard heights, back and use estimated. Public exterior only.")
    forecourt(c,s)
    import sentry_roof
    sentry_roof.build(c)
    block(c)
    import sentry_sheds
    sentry_sheds.build(c)

FLOOR=q.FLOOR
HEAD=q.EAVE-.264
L=-q.W+.436
R=-.437
FRONT=.217
BEND=q.TAIL+.439
BACK=q.H-.436
WJ=q.LEFT-.436
EJ=-q.EAST+.437
CUT=q.SHORT+.22
BASE=3.08


def solid(c,a,b,l,r,h=HEAD):
    c.obstacle(q.KEY,*q.world((a+b)*.5,(l+r)*.5),b-a,r-l,BASE,h-BASE,q.YAW)


def leaf(p,width):
    # Shallow inset, flush timber and separate weather strip.
    p.box(0.,.264,1.116,width,.063,2.232,"ink")
    p.box(0.,.166,1.083,width-.091,.066,2.113,"dark")
    for j in (-1,1):
        p.box(j*(width-.043)/2,.112,1.127,.049,.178,2.224,"rail")
    for z in (.031,2.193):
        p.box(0.,.104,z,width,.198,.074,"rail")
    for j in (-1,1):p.box(j*.319,.123,1.093,.017,.018,1.864,"tar")
    p.box(width*.34,.092,.961,.065,.06,.137,"steel_sheet")
    p.tube((width*.34,.045,.964),(width*.21,.045,.964),.017,"metal",7)


def block(c):
    from math import cos,sin
    from masonry import SchoolWalls
    walls=SchoolWalls(c,q.KEY)
    outline=sh.Polygon([(R,FRONT),(R,BACK),(L,BACK),(L,CUT),(WJ,CUT),
                        (WJ,BEND),(EJ,BEND),(EJ,FRONT)])
    p=c.part(q.KEY,"facades")
    trims=c.part(q.KEY,"thresholds")
    k=c.part(q.KEY,"pipes",1)
    solid(c,L,R,BEND,BACK)
    solid(c,EJ,R,FRONT,BEND)
    solid(c,L,WJ,CUT,BEND)
    slots=[]
    def port(x,y,yaw,w=1.68,panels=3,id=0,door=False):
        a,b=cos(yaw),sin(yaw)
        bottom=FLOOR if door else FLOOR+.912
        height=2.233 if door else 1.832
        cell=sh.Polygon([(x+a*u-b*v,y+b*u+a*v)
                         for u,v in [(-w*.5,-.049),(w*.5,-.049),(w*.5,.372),(-w*.5,.372)]])
        slots.append((cell,bottom,bottom+height))
        if door:
            walls.repeat(p,"darkDoor",(x,y,FLOOR,yaw),leaf,w,detail=0)
            with trims.at(x,y,0.,yaw):
                trims.box(0.,-.156,FLOOR-.112,w+.201,.347,.224,"stair")
                trims.box(0.,-.328,FLOOR-.019,w+.201,.047,.038,"stone")
        else:
            with p.at(x,y,0.,yaw):
                walls.window(p,0.,bottom,w,height,guard=True,panels=panels,sash="rail",seed=id)
    with (p.at(q.X,q.Y,0.,q.YAW),k.at(q.X,q.Y,0.,q.YAW),
          trims.at(q.X,q.Y,0.,q.YAW)):
        for i,v in enumerate(q.CENTRES):
            port(R,v,pi*.5,id=i)
        for v in (3.686,7.816,11.782,15.891):
            walls.ac(p,R,v,FLOOR+2.337,pi*.5)
        for v in q.DOORS:port(WJ,v,pi*.5,.988,door=True)
        for i,v in enumerate((1.835,5.72,9.868,13.928,17.881)):
            port(EJ,v,-pi*.5,.988 if i in (1,4) else 1.68,id=i,door=i in (1,4))
        for i,x in enumerate((-20.858,-17.403,-13.883,-10.52,-8.176)):
            port(x,BEND,0.,.988 if i in (0,4) else 1.68,id=i+2,door=i in (0,4))
        for i in range(7):port(-27.16+4.029*i,BACK,pi,id=i%3)
        for i in range(3):port(L,CUT+2.484+4.123*i,-pi*.5,id=i+1)
        levels=sorted({BASE,FLOOR+.894,HEAD,*(j for _,a,b in slots for j in (a,b))})
        for a,b in zip(levels,levels[1:]):
            cuts=[t for t,l,r in slots if l<.5*(a+b)<r]
            section=outline.difference(sh.union_all(cuts)) if cuts else outline
            p.prism(section,a,b,"cool" if b<FLOOR+.91 else "white_tile")
        # Keep a shadow line and independently editable downpipes.
        edge=outline.buffer(.096,join_style="mitre")
        trims.prism(edge.difference(outline),HEAD-.109,HEAD-.014,"stone")
        for x,y,u,v in [(R,.578,1.,0.),(R,18.994,1.,0.),(EJ,11.114,-1.,0.),
                        (-28.551,BACK,0.,1.),(-12.063,BACK,0.,1.),
                        (WJ,12.511,1.,0.),(-14.999,BEND,0.,-1.)]:
            a,b=x+u*.094,y+v*.094
            k.cyl(a,b,3.873,.048,HEAD-3.873,"clad",9)
            for h in (4.637,6.199,7.271):
                k.tube((x,y,h),(a,b,h),.064,"steel_sheet",8)
            k.tube((a,b,HEAD-.078),(x+u*.423,y+v*.423,q.EAVE-.068),.049,"clad",8)
