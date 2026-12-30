"""The two flat roofs and the open, ribbed shelters in views 3-11_l,d."""
from math import pi

import sentry_site as q
from sentry import solid,leaf,BASE
from masonry import SchoolWalls


def sheet(p,a,b,l,r,high,low,tone,fold):
    # Walkable air below the sheet. Separate standing seams and edge trim.
    def roof(x):
        return high+(low-high)*(x-a)/(b-a)
    def panel(u,v,h,m):
        top=[(a,u,high),(b,u,low),(b,v,low),(a,v,high)]
        points=[(x,y,z-h) for x,y,z in top]+top
        p.add(points,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    panel(l,r,.052,tone)
    for y in (l+.025,r-.025):panel(y-.025,y+.025,.139,fold)
    for x in (a,b):
        p.box(x,(l+r)/2,roof(x)-.059,.059,r-l,.134,fold)
    n=round((r-l)/.208)
    for i in range(1,n):
        y=l+i*(r-l)/n
        p.tube((a,y,high+.006),(b,y,low+.006),.019,fold,5)
    return roof


def annexes(c,p,k):
    walls=SchoolWalls(c,q.KEY)
    def hut(a,b,l,r,top,doors):
        solid(c,a,b,l,r,top)
        s=q.patio(.5*(l+r))+.092
        p.block(a,b,l,r,BASE,s,"cool")
        p.block(a,b-.372,l,r,s,top,"white_tile")
        p.block(b-.372,b,l,r,s+2.232,top,"white_tile")
        lo=l
        for y in doors:
            p.block(b-.372,b,lo,y-.422,s,s+2.232,"white_tile")
            lo=y+.422
            walls.repeat(p,"smallDoor",(b,y,s,pi*.5),leaf,.844,detail=0)
            p.box(b+.122,y,s-.13,.264,1.037,.26,"stair")
        p.block(b-.372,b,lo,r,s,s+2.232,"white_tile")
        p.block(a-.072,b+.072,l-.072,r+.072,top,top+.171,"stone")
    a,b,l,r=q.HUTS
    hut(a,b,l,r,8.287,[-4.672])
    p.block(a,b,l,r,8.458,8.489,"cool_tile")
    for x in (a+.045,b-.045):
        p.box(x,(l+r)*.5,8.696,.114,r-l,.484,"wall")
        p.box(x,(l+r)*.5,8.94,.162,r-l,.078,"membrane")
    for y in (l+.051,r-.051):
        p.box((a+b)*.5,y,8.696,b-a-.218,.104,.484,"wall")
        p.box((a+b)*.5,y,8.94,b-a-.24,.142,.078,"membrane")
    sheet(k,b,-17.89,l-.044,r+.026,6.642,6.344,"cool_tile","clad")
    for y in (-7.565,-6.361,-5.147,-3.823):
        k.tube((b,y,6.12),(-17.976,y,6.262),.022,"rail",7)
        k.tube((b,y,6.572),(-17.976,y,6.262),.023,"rail",7)
    u,v,t=-31.196,-26.551,2.322
    hut(u,v,r,t,7.289,[-1.941,.224])
    p.block(u-.034,v+.034,r,t,7.46,7.487,"membrane")
    for x in (u+.067,v-.058):
        p.box(x,.5*(t+r),7.55,.131,t-r,.181,"membrane")
    for i in range(17):
        y=r+(i+.5)*(t-r)/17
        k.tube((u,y,7.496),(v,y,7.496),.031,"canopy_slip",6)
    for x,y,dx,dy,z in ((b-.279,r,.117,.12,8.926),(v-.116,t,.12,.118,7.602),
                         (a+.37,l,-.142,-.151,8.87)):
        k.cyl(x,y+dy,3.934,.054,z-3.934,"clad",8)
        for h in (4.53,6.113,z-.183):
            k.tube((x,y,h),(x,y+dy,h),.067,"steel_sheet",8)
        k.tube((x,y+dy,z-.08),(x+dx,y,z),.057,"clad",7)


def shelters(c,p,k):
    def posts(x,y,roof,l,r):
        h=roof(x)
        s=q.patio(y)
        p.box(x,y,(s+h-.166)/2,.083,.091,h-s-.014,"clad")
        p.box(x,y,s+.103,.164,.167,.258,"stone")
        solid(c,x-.069,x+.069,y-.069,y+.069,h)
        for d in (-.451,.451):
            if l+.02<y+d<r-.02:
                k.tube((x,y,h-.67),(x,y+d,h-.229),.032,"rail",6)
    def row(x,l,r,h):
        p.box(x,(l+r)*.5,h-.204,.098,r-l,.123,"rail")
    a,b=-31.108,-25.531
    l,r=2.307,11.917
    roof=sheet(k,a,b,l,r,7.613,7.148,"steel_sheet","sheet_fade")
    for x in (a+.291,b-.177):row(x,l,r,roof(x))
    for y in (2.565,5.618,8.706,11.628):
        for x in (a+.291,b-.177):posts(x,y,roof,l,r)
        p.tube((a,y,roof(a)-.11),(b,y,roof(b)-.11),.071,"denim",6)
    a,b=1.16,4.546
    l,r=-2.674,22.06
    roof=sheet(k,a,b,l,r,6.574,6.976,"cool_tile","clad")
    for x in (a+.203,b-.151):row(x,l,r,roof(x))
    for j in range(7):
        y=l+.496+j*(r-l-.992)/6
        for x in (a+.203,b-.151):posts(x,y,roof,l,r)
        p.tube((a,y,roof(a)-.11),(b,y,roof(b)-.11),.073,"rail",6)
    # Thin high fence toward the ball courts. Leave the passage open.
    x=b-.155
    for z in (4.242,5.114,6.061):
        p.box(x,(l+r)*.5,z,.052,r-l-.974,.06,"rail")
    for j in range(151):
        y=l+.571+j*(r-l-1.142)/150
        k.box(x,y,5.142,.024,.026,1.877,"membrane")
    solid(c,x-.048,x+.048,l+.496,r-.496,6.112)


def fence(c,p):
    from math import atan2,hypot
    # Light strip visible above the blue canopy in 3-11_l. The upper
    # edge behind the annex is estimated from the same x-plane.
    p.block(-31.413,-31.212,-3.736,12.127,BASE,6.914,"wall")
    p.block(-31.469,-31.169,-3.732,12.184,6.914,7.071,"stone")
    solid(c,-31.412,-31.21,-3.736,12.127,7.071)
    for y in (-3.43,1.366,6.362,11.487):
        p.box(-31.322,y,5.083,.307,.279,3.822,"stone")
    line=[(-19.224,-7.477),(-11.424,-7.611),(-8.20,-9.417)]
    for (x,y),(u,v) in zip(line,line[1:]):
        p.girder((x,y),(u,v),BASE,6.735,.191,"wall")
        p.girder((x,y),(u,v),6.735,6.894,.298,"membrane")
        c.obstacle(q.KEY,*q.world(.5*(x+u),.5*(y+v)),hypot(u-x,v-y),.234,
                   BASE,6.894-BASE,atan2(v-y,u-x)+q.YAW)
    for x,y in [*line[1:],(-.412,-9.467)]:
        p.box(x,y,4.997,.391,.391,3.926,"wall")
        p.box(x,y,6.973,.471,.471,.143,"membrane")
        solid(c,x-.218,x+.218,y-.218,y+.218,7.02)


def build(c):
    mass=c.part(q.KEY,"annex")
    small=c.part(q.KEY,"eaves")
    shed=c.part(q.KEY,"posts")
    roof=c.part(q.KEY,"sheds")
    with (mass.at(q.X,q.Y,0.,q.YAW),small.at(q.X,q.Y,0.,q.YAW),
          shed.at(q.X,q.Y,0.,q.YAW),roof.at(q.X,q.Y,0.,q.YAW)):
        annexes(c,mass,small)
        shelters(c,shed,roof)
        fence(c,mass)
    c.camera("XishanGable","东厢窗列 · 棚南侧",q.world(3.32,-4.117,5.637),q.world(.628,9.69,5.91),25.)
    c.camera("XishanWest","院角附屋和蓝色车棚",q.world(-16.763,2.692,5.764),q.world(-25.31,6.718,5.986),25.)
