"""Two square roofs joined by the common diagonal valley, Pukou.

Positive Y is north. The columns at the two inner corners are distinct.
Only the inner eastern return is left open, as seen from station 2-08.
"""
from math import sin,cos,pi,tau,atan2,hypot
from shapely.geometry import Polygon
import century as c

R,B=c.R,c.B
BEAM=c.BEAM-c.DECK
UPPER=c.CAP-c.DECK
KEY="century"


def deck(p,d):
    plan=Polygon(c.ring())
    for extra,base,high,mat in ((.171,-1.18,-.291,"plum_stone"),
                                (.219,-.297,-.212,"mahogany"),
                                (.189,-.213,-.039,"pavilion_sill"),
                                (.224,-.071,-.011,"ash3"),
                                (.161,-.031,0.,"red_lacquer")):
        p.prism(plan.buffer(extra,join_style="mitre"),base,high,mat)
    # Thin flush board joints. Avoid moving the finished level.
    for q in range(-12,13):
        u=q*.287
        if u< -R or u>B+R:continue
        lo=-R if u<B-R else -B-R
        hi=R if u<R else R-B
        d.top(u,(lo+hi)*.5,.0012,.006,hi-lo,"satin_wood")


def column(p,d,u,v):
    with p.at(u,v),d.at(u,v):
        p.box(0,0,.082,.344,.344,.175,"ash2")
        p.frustum(0,0,.156,.228,.186,.123,"pink_granite",8,pi/8)
        p.frustum(0,0,.267,.167,.146,BEAM-.226,"rose_column",8,pi/8)
        for z,w,mat in ((.272,.184,"porcelain"),(.307,.163,"pink_granite"),
                        (BEAM-.169,.162,"satin_wood"),(BEAM-.116,.19,"bronze")):
            d.cyl(0,0,z,w,.057,mat,8)
        p.box(0,0,BEAM-.038,.375,.375,.113,"satin_wood")
        p.box(0,0,BEAM+.058,.451,.451,.125,"chestnut")
        for i in range(4):
            with d.at(yaw=i*pi/2):
                d.box(0,-.236,BEAM-.014,.135,.308,.117,"chestnut")
                d.box(0,-.349,BEAM+.075,.195,.291,.118,"satin_wood")
                d.tube((0,-.135,BEAM-.36),(0,-.439,BEAM-.052),.064,"chestnut",6)


def rail(p,d,w):
    """A seat and sloping back, on the outside of the bays."""
    p.box(0,-.004,.259,w,.354,.341,"pavilion_sill")
    p.box(0,.046,.444,w+.011,.477,.087,"chestnut")
    p.box(0,.045,.393,w+.015,.464,.033,"satin_wood")
    for k in range(4):
        d.box(0,-.147+.117*k,.492,w-.098,.108,.019,"chestnut" if k%2 else "chaise")
    p.box(0,-.255,.889,w+.015,.097,.087,"satin_wood")
    p.box(0,-.154,.58,w-.079,.059,.057,"chestnut")
    n=round((w-.274)/.188)
    for j in range(n+1):
        u=(j/n-.5)*(w-.285)
        d.tube((u,-.118,.491),(u,-.257,.892),.027,"chestnut",6)
        if j<n:
            mid=u+(w-.285)/n
            d.tube((u,-.151,.587),(mid,-.233,.83),.018,"chaise",5)
    for side in (-1,1):
        for x in (side*(w*.5-.151),side*w*.175):
            p.box(x,.021,.151,.135,.398,.296,"satin_wood")
            d.tube((x,-.103,.491),(x,-.259,.885),.044,"satin_wood",6)
    for k in range(1,5):
        d.box(w*(k/5-.5),-.185,.249,.068,.013,.059,"bronze")


def lintel(p,d,width):
    z=BEAM-.012
    p.box(0,0,z+.164,width+.098,.242,.27,"satin_wood")
    p.box(0,.008,z-.124,width-.084,.121,.324,"chestnut")
    for a in (-1,1):
        for h in (-.289,.035):
            d.box(0,.073*a,z+h,width-.095,.067,.044,"satin_wood")
        # Repeated key fret in relief, no copied lettering.
        n=round((width-.301)/.27)
        step=(width-.298)/n
        for j in range(n):
            x=(j-(n-1)*.5)*step
            with d.at(x,.078*a,z-.13,0 if a<0 else pi):
                for x0,x1,y0,y1 in [
                    (-.49,-.36,-.49,.28),(-.49,.247,.2,.331),
                    (.131,.25,-.146,.305),(-.176,.182,-.202,-.09),
                    (-.205,-.098,-.461,-.132),(-.146,.49,-.48,-.351),
                    (.371,.49,-.42,.492)]:
                    d.block(x0*step,x1*step,-.019,.012,y0*.296,y1*.296,"fret_gold")
        for x in (-width*.372,width*.372):
            d.box(x,a*.086,z-.202,.094,.05,.211,"satin_wood")


def frame(p,d):
    ring=c.ring()
    for x,y in ring:column(p,d,x,y)
    for j,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
        dx,dy=b[0]-a[0],b[1]-a[1]
        yaw=atan2(dy,dx)
        transform=((a[0]+b[0])*.5,(a[1]+b[1])*.5,0.,yaw)
        with p.at(*transform),d.at(*transform):
            if j!=6:rail(p,d,hypot(dx,dy))
            lintel(p,d,hypot(dx,dy))
    # The connector is open all the way down to the planked floor.
    p.girder(ring[2],ring[6],BEAM+.083,BEAM+.311,.239,"satin_wood")


def tip(p,d):
    p.cyl(0,0,UPPER-.631,.205,.236,"jade_ridge",20)
    p.frustum(0,0,UPPER-.448,.293,.142,.153,"jade_lite",20)
    p.cyl(0,0,UPPER-.302,.137,.266,"jade_ridge",18)
    p.oval(0,0,UPPER,.229,.229,.274,"jade_ridge",20,11)
    p.frustum(0,0,UPPER+.251,.074,.023,.102,"jade_lite",12)
    for i in range(12):
        a=i*tau/12
        d.tube((.145*cos(a),.145*sin(a),UPPER-.161),
               (.201*cos(a),.201*sin(a),UPPER+.054),.013,"jade_lite",5)


def roof(p,d,side,west):
    # Stop every surface exactly at u-v=B, the diagonal of symmetry.
    # The other half is the same ruled surface rotated 180 degrees.
    high=UPPER-.418
    low=BEAM+.205
    count=32
    segments=15
    yaw=side*pi/2
    cs,sn=round(cos(yaw)),round(sin(yaw))
    def ray(k):
        # In the original (unrotated) roof frame.
        dx,dy=B*(k*cs+sn),B*(k*sn-cs)
        stop=1./max(1.,(dx-dy)/B)
        return dx,dy,stop
    def point(k,t,h=0.):
        dx,dy,stop=ray(k)
        f=.054+(stop-.054)*t
        return dx*f,dy*f,low+(high-low)*(1-f)**1.68+.432*f**3.16*k**4+h
    # Inner boards below the tiles, barrel tiles on top.
    for i in range(count):
        a,b=2*i/count-1,2*(i+1)/count-1
        for j in range(segments):
            t,s=j/segments,(j+1)/segments
            p.panel([point(a,t),point(a,s),point(b,s),point(b,t)],
                    ("jade_shadow","jade_roof","jade_roof")[i%3])
            p.panel([point(a,t,-.116),point(b,t,-.116),point(b,s,-.116),point(a,s,-.116)],
                    "chestnut" if i%3 else "satin_wood")
        # An exposed outer edge, or the internal valley shared by both roofs.
        outer=ray(.5*(a+b))[2]>=1.
        if outer:
            p.panel([point(a,1.,-.116),point(b,1.,-.116),point(b,1.),point(a,1.)],"satin_wood")
            p.tube(point(a,1.,-.082),point(b,1.,-.082),.059,"chestnut",7)
            d.tube(point(a,1.,-.012),point(b,1.,-.012),.027,"jade_lite",7)
            dx,dy,_=ray(a)
            A=point(a,1.,.012)
            d.tube(A,(A[0]+.026*dx,A[1]+.026*dy,A[2]-.011),.049,"jade_lite",9)
            d.oval(A[0]+.027*dx,A[1]+.027*dy,A[2]-.017,.035,.035,.036,"jade_ridge",8,4)
        elif west:
            p.tube(point(a,1.,.017),point(b,1.,.017),.065,"jade_ridge",7)
        if i%4==0:
            # Sparse braces under the roof can be seen from the benches.
            for j in range(6):
                p.tube(point(a,j/6,-.145),point(a,(j+1)/6,-.145),.059,"satin_wood",6)
        if i==0:continue
        for j in range(segments):
            t,s=j/segments,(j+1)/segments
            d.tube(point(a,t,.022),point(a,s,.022),.009+.037*t,
                   "jade_lite" if i%5 else "jade_ridge",6,end=.009+.037*s)
    # A continuous raised ridge, upturned on the three exposed corners.
    for j in range(segments):
        t,s=j/segments,(j+1)/segments
        p.tube(point(-1.,t,.045),point(-1.,s,.045),.078,"jade_ridge",8)
        d.tube(point(-1.,t,.116),point(-1.,s,.116),.033,"jade_lite",7)
    if ray(-1.)[2]>=1.:
        u,v,z=point(-1.,1.,.062)
        a=(u+.068*u,v+.068*v,z+.093)
        b=(u+.108*u,v+.108*v,z+.253)
        p.tube((u,v,z),a,.082,"jade_ridge",8,end=.064)
        p.tube(a,b,.067,"jade_ridge",8,end=.023)
        p.oval(*b,.039,.039,.069,"jade_lite",8,5)


def build(campus,site):
    key=campus.group(KEY,"百年纪念亭 · 双顶","bld","2024 map, NJU VR 2 / 2-04 / 2-08 / 2-09 / 2-17",
                     c.place(B*.5,-B*.5))
    p=campus.part(key,"squares")
    d=campus.part(key,"timber",1)
    tile=campus.part(key,"canopy")
    ribs=campus.part(key,"tiles",1)
    with p.at(c.X,c.Y,c.DECK,c.ANGLE),d.at(c.X,c.Y,c.DECK,c.ANGLE):
        deck(p,d)
        frame(p,d)
    for offset,turn in ((0.,0.),(B,pi)):
        x,y=c.place(offset,-offset)
        with tile.at(x,y,c.DECK,c.ANGLE+turn),ribs.at(x,y,c.DECK,c.ANGLE+turn):
            for i in range(4):roof(tile,ribs,i,offset==0.)
            tip(tile,ribs)
            tile.box(0,0,UPPER-.742,.369,.369,.289,"jade_ridge")
            tile.cyl(0,0,BEAM+1.873,.146,1.03,"satin_wood",12)
            for a in range(4):
                tile.tube((0,0,BEAM+2.19),(.905*cos(a*pi/2),.905*sin(a*pi/2),BEAM+1.057),.065,"chestnut",8)
    for u,v in c.ring():
        campus.obstacle(key,*c.place(u,v),.308,.308,c.DECK,BEAM,c.ANGLE)
    site.free(*c.place(B*.5,-B*.5),10.5,10.5)
