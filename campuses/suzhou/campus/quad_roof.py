"""Four C-shaped banks, ridge louvres and a shorter roof over the centre."""
from math import atan2,hypot,pi
import shapely as sh
from contour import extrude
from quad_frame import W,D,EAVE,TOP,SW,SE,NORTH,SOUTH,THROAT,part,CORE,LEVELS


def wells():
    return sh.union_all([sh.box(-4.952,y-2.739,4.952,y+2.739)
                        for sign in (-1,1) for y in [sign*(11.32+7.25*i) for i in range(6)]])


def equipment(p,sign,side):
    h=NORTH if side>0 else SOUTH
    u=SE if sign>0 else SW
    cells=[(THROAT,D-11.656,W,D),(W-7.338,h+8.296,W,D-11.656),(u,h,W,h+8.296)]
    shape=sh.union_all([sh.box(sign*x,side*y,sign*X,side*Y) for x,y,X,Y in cells])
    boundary=shape.difference(shape.buffer(-.148,join_style='mitre'))
    # The plant loads sit on an opaque plenum, stepped in from the metal fascia.
    extrude(p,'slate',shape.buffer(-.069,join_style='mitre'),LEVELS[-1]-.072,EAVE+.041)
    extrude(p,'lab_mesh',boundary,EAVE,TOP)
    extrude(p,'lab_cap',shape.difference(shape.buffer(-.524,join_style='mitre')),TOP-.177,TOP)
    for x,y,X,Y in cells:
        n=max(1,round((X-x)/5.47))
        m=max(1,round((Y-y)/4.177))
        for i in range(n):
            a=sign*(x+(X-x)*(i+.5)/n)
            for j in range(m):
                b=side*(y+(Y-y)*(j+.5)/m)
                width=(X-x)/n-.64
                depth=(Y-y)/m-.71
                p.box('slate',a,b,EAVE+1.368,width,depth,3.027)
                p.box('steel',a,b,EAVE+2.924,width+.041,depth+.041,.116)
                for k in (-1,1):
                    v=b+depth*k*.243
                    r=min(.201*depth,.429*width)
                    p.cylinder('iron',a,v,EAVE+2.982,EAVE+3.11,r,12)
                    p.cylinder('smoke',a,v,EAVE+3.102,EAVE+3.134,r*.874,12)
                p.box('lab_cap',a,b,EAVE+4.878,width+.63,.164,.207)
        for i in range(n+1):
            a=sign*(x+(X-x)*i/n)
            for b in (y+.15,Y-.15):
                p.box('steel',a,side*b,(TOP+EAVE)*.5,.149,.16,TOP-EAVE)
            p.box('steel',a,side*(y+Y)/2,TOP-.592,.133,Y-y,.144)
            p.box('lab_cap',a,side*(y+Y)/2,TOP-.102,.146,Y-y,.178)
    line=sh.orient_polygons(shape).exterior.coords
    for a,b in zip(line,line[1:]):
        dx=b[0]-a[0];dy=b[1]-a[1]
        length=hypot(dx,dy)
        angle=atan2(dy,dx)
        # Twinned seams, shadow line and narrow rails on the tall plant walls.
        for i in range(1,max(2,round(length/3.622))):
            k=i/max(2,round(length/3.622))
            p.box('lab_cap',a[0]+dx*k,a[1]+dy*k,(TOP+EAVE)*.5,.079,.161,TOP-EAVE,angle)
        for i in range(1,6):
            z=EAVE+(TOP-EAVE)*i/6
            p.wall('lab_rib',a,b,z-.047,z+.027,.061)
        p.wall('lab_rib',a,b,EAVE-.061,EAVE+.143,.127)


def build(s):
    p=part(s,'quad_plant','屋面机房围屏及风机')
    for side in (-1,1):
        for sign in (-1,1):equipment(p,sign,side)
    q=part(s,'quad_roof','纵脊采光与中央平台')
    cap=sh.box(-CORE+.14,-57.632,CORE-.14,54.94)
    void=wells()
    extrude(q,'cloud',cap.difference(void),EAVE-.378,EAVE+.109)
    extrude(q,'alum',void.buffer(.267,join_style='mitre').difference(void),EAVE+.08,EAVE+.604)
    for side in (-1,1):
        for j in range(6):
            y=side*(11.32+7.25*j)
            q.box('clerestory',0.,y,EAVE+.587,10.13,5.669,.134)
            for x in (-4.,-2.,0.,2.,4.):
                q.box('pearl',x,y,EAVE+.646,.096,5.827,.214)
            q.box('slate',7.21,y,EAVE+.257,.688,7.247,.616)
            q.box('mist',-6.807,y,EAVE+.211,.437,7.249,.45)
    q.box('shell',0.,0.,EAVE+.016,19.21,15.317,.229)
    for x in (-1.,1.):
        q.box('mist',x*7.223,0.,EAVE+.837,3.071,4.617,1.552)
