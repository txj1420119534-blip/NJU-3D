"""Former Eighth Dining Hall. Four unequal wings on a split-level site.

The 3-06 porch is open through to a sunken courtyard. The western
service apron belongs to the upper storey. No interior in the wings is
claimed. Local u points north along the east facade, v points uphill.
"""
from contextlib import contextmanager
from math import atan2,cos,dist,pi,sin
from random import Random

from shapely import affinity
from shapely.geometry import box,Polygon

from lixing_hall import window,coping
import upper as a

KEY=a.KEY
TONE="pale"
PLAN=Polygon(a.OUTLINE,[a.COURT])
TOWER=box(a.TOWER[0],a.TOWER[2],a.TOWER[1],a.TOWER[3])
VOID=Polygon([(-a.EDGE,-.1),(a.OUTER,-.1),(a.OUTER,4.84),
              (a.OUTER+.43,4.84),(a.OUTER+.43,8.9),(5.1,12.34),
              (-5.379,12.34),(-a.OUTER,9.13),
              (-a.OUTER,4.98),(-a.EDGE,4.98)])
SHOP=box(a.OUTER,-.136,a.EDGE,3.25)
LOW=PLAN.difference(VOID.union(SHOP))


def campus(shape):
    return affinity.affine_transform(shape,(0.,-1.,1.,0.,a.X,a.Y))


@contextmanager
def edge(p,i,points=a.OUTLINE):
    u,v=points[i]
    x,y=points[(i+1)%len(points)]
    with p.at(u,v,0.,atan2(y-v,x-u)):
        yield dist((x,y),(u,v))


def fence(c,u0,u1,v0,v1,z0,z1):
    c.obstacle(KEY,*a.world((u0+u1)/2.,(v0+v1)/2.),v1-v0,u1-u0,z0,z1-z0)


def shell(c,p,q):
    if not PLAN.is_valid or not LOW.is_valid:raise ValueError("check court connections")
    p.prism(LOW,.982,a.SOFFIT,TONE)
    p.prism(PLAN,a.SOFFIT,a.ROOF-.181,TONE)
    p.prism(PLAN,a.ROOF-.181,a.ROOF,"tar")
    # Continuous parapet and inset membrane, both following the actual court.
    rim=PLAN.difference(PLAN.buffer(-.192,join_style="mitre"))
    for item in getattr(rim,"geoms",[rim]):
        p.prism(item,a.ROOF,a.CAP-.049,TONE)
        p.prism(item,a.CAP-.049,a.CAP,"cap_cold")
    for k in range(len(a.OUTLINE)):
        with edge(p,k) as w:
            if k!=3:p.block(.013,w-.011,-.023,.013,6.89,7.042,"wall")
            # Tangent barriers trace the angled wings. Keep the inner opening clear.
            if k!=3:
                u,v=a.OUTLINE[k]
                x,y=a.OUTLINE[(k+1)%len(a.OUTLINE)]
                ang=atan2(y-v,x-u)
                c.obstacle(KEY,*p.pos(w/2,.169,1.)[:2],w,.34,1.,a.CAP-1.,ang+pi/2)
    # The two south jambs enclose a recess with a gate at its far end.
    for l,r in ((-12.06,-a.EDGE),(a.OUTER,12.112)):
        fence(c,l,r,0.,7.1,1.,a.SOFFIT)
    fence(c,-a.EDGE,-a.OUTER,4.91,5.21,1.,a.SOFFIT)
    for side in (-1,1):
        center=side*(a.INNER+a.PIER/2)
        for start in (0.,4.48):
            p.block(center-a.PIER/2,center+a.PIER/2,start,start+.539,
                    a.FLOOR-.125,a.SOFFIT,"pearl")
            fence(c,center-a.PIER/2,center+a.PIER/2,start,start+.539,1.,a.SOFFIT)
        p.block(center-.206,center+.206,.012,7.739,a.SOFFIT-.108,a.SOFFIT,TONE)
    p.block(a.INNER,a.OUTER,.533,4.521,a.FLOOR-.128,a.SOFFIT,TONE)
    fence(c,a.INNER,a.OUTER,.512,4.514,a.FLOOR,a.SOFFIT)
    # Enclose the court. Upper wall faces are retained over the entry.
    for l,r in ((-6.173,-5.819),(6.277,6.701)):
        fence(c,l,r,14.69,25.11,1.,a.CAP)
    fence(c,-5.84,6.305,25.125,32.179,1.,a.CAP)
    pts=list(LOW.exterior.coords)
    for (x,y),(u,v) in zip(pts,pts[1:]):
        if not (-8.1<x<8.5 and -8.1<u<8.5 and 3.<v<26. and 3.<y<26.):continue
        c.obstacle(KEY,*a.world((x+u)/2.,(y+v)/2.),dist((x,y),(u,v)),.074,1.,a.CAP-1.,
                   pi/2+atan2(v-y,u-x))
    for side in (-1,1):
        q.box(side*4.24,4.37,5.346,.098,.182,3.141,"wall")


def transom(p,x,z,w,h,n,protect=False):
    rng=Random(round((w+h+x)*47.43))
    p.box(x,-.027,z,w+.131,.067,h+.111,"dryjoint")
    bar=z+h*.172
    for j in range(n):
        u=x-w*.5+w*(j+.5)/n
        p.box(u,-.066,z,w/n-.012,.048,h,
              rng.choice(("pane0","pane1","pane1","pane2","pane3")))
        p.box(u,-.097,(z+h/2+bar)/2,w/n-.011,.026,z+h/2-bar,
              rng.choice(("pane0","pane1","pane3")))
        if j%3==0:p.box(u,-.104,z-h*.424,w/n-.052,.03,.047,"metal")
    for j in range(n+1):
        u=x-w*.5+w*j/n
        p.box(u,-.079,z,.08 if j%2==0 else .046,.151,h+.086,"metal")
    for h0 in (z-h/2,z+h/2,bar):
        p.box(x,-.105,h0,w+.037,.121,.063,"metal")
    p.box(x,-.119,z-h/2-.072,w+.185,.229,.088,"cap_cold")
    if protect:
        bars=round(w/.117)
        for j in range(bars):
            p.box(x-w/2+(j+.5)*w/bars,-.207,z,.017,.026,h,"weatherbar")
        for j in (-.29,.31):p.box(x,-.221,z+h*j,w,.036,.034,"rail")


def east(c,p,q):
    side=a.EDGE-a.OUTER
    for cen,w,n in ((-(a.EDGE+a.OUTER)*.5,side,4),(0.,a.INNER*2.,10),
                    ((a.EDGE+a.OUTER)*.5,side,4)):
        transom(q,cen,(a.SILL+a.HEAD)/2.,w,a.HEAD-a.SILL,n)
    for k in (0,2,4,6):
        with edge(q,k) as w:
            transom(q,w/2,9.918,w-.807,2.16,8 if k in (0,6) else 3)
            if k!=6:transom(q,w/2,6.127 if k==0 else 5.711,w-.803,2.15,8 if k==0 else 3,k==0)
    for k in (0,3,6,7,21):
        with edge(q,k) as w:
            n=3 if k in (7,21) else 1
            for j in range(n):coping(q,w*j/n+.289,w*(j+1)/n-.289,a.CAP-.063)
            for j in range(n+1):
                u=min(w-.151,max(.151,w*j/n))
                q.box(u,-.071,a.CAP-.411,.299 if j in (0,n) else .479,.388,.936,TONE)
    # Fine scored horizontal courses on the retained rendered wall.
    for z in (4.927,6.933,8.767,11.103):
        for l,r in ((-12.069,-a.EDGE),(a.EDGE,12.108)):
            p.block(l,r,-.014,.016,z,z+.022,"seam")
        if z>8.:
            q.box(0.,-.012,z+.005,16.,.031,.017,"cool")
    for u in (-11.745,11.911):
        q.cyl(u,-.126,a.BASE,.064,a.CAP-a.BASE,"weatherbar",9)
        for j in range(6):q.cyl(u,-.126,3.899+j*1.565,.085,.104,"stone",10)
    for k in (7,21):
        with edge(q,k) as w:
            for i in range(3):
                x=w*(i+.5)/3
                transom(q,x,9.886,w/3-.52,2.126,6)
                transom(q,x,5.875,w/3-.514,1.918,6,k==21)
    # A south-facing recessed screen and the inset double doors.
    width=a.EDGE-a.OUTER
    q.box(-.5*(a.OUTER+a.EDGE),4.951,5.123,width-.25,.124,2.789,"dark")
    for i in (-1,1):
        x=-.5*(a.OUTER+a.EDGE)+i*.697
        q.box(x,4.863,5.103,1.366,.132,2.661,"bronze")
        q.box(x,4.785,5.409,1.243,.061,1.891,"pane0")
        q.box(x-i*.488,4.713,4.95,.039,.097,.511,"metal")
    q.box(-a.EDGE+.028,2.047,5.466,.062,2.966,1.208,"rail")
    q.box(-a.EDGE+.064,2.047,5.466,.048,2.836,1.065,"stone")
    for v in (1.361,5.84):
        for x in (-2.806,2.806):
            q.cyl(x,v,a.SOFFIT-.112,.186,.112,"rail",12)
            q.cyl(x,v,a.SOFFIT-.118,.159,.014,"beam",12)

def walkplate(c,p,q):
    # Four splayed treads, capped with darker stone and a narrow bullnose.
    from lixing_terrace import wedge
    p.prism([(-6.944,a.TOE+.012),(6.944,a.TOE+.012),(8.183,a.TOE+1.195),
             (8.183,.112),(-8.286,.112),(-8.286,a.TOE+1.34)],1.417,a.BASE,"foundation")
    for i in range(4):
        g=a.TOE+i*a.STEP
        h=a.BASE+a.RISE*(i+1)
        foot=a.HALF+.986-i*.243
        poly=[(-foot,g),(foot,g),(a.EDGE+.21,g+1.158),(a.EDGE+.21,.084),
              (-a.EDGE-.328,.084),(-a.EDGE-.328,g+1.305)]
        if i==3:
            poly[3]=(a.EDGE+.21,.467)
            poly[4]=(-a.EDGE-.328,.467)
        # Stacked laminae avoid coplanar faces at the two oblique returns.
        p.prism(poly,h-a.RISE-.001,h-.019,"bluebrick3")
        p.prism(poly,h-.019,h,"granite")
        q.box(0.,g-.0007,h-.042,2*foot,.0027,.018,"pearl")
    # A parallel incline on the south edge. Only its existence and side
    # are visible, so no implied compliance with accessibility standards.
    wedge(p,-9.653,-8.31,-3.948,.014,a.BASE,a.FLOOR,"concrete",2.577)
    p.block(-9.653,-8.307,.014,.153,2.519,a.FLOOR,"concrete")
    for u in (-9.581,-8.399):
        q.tube((u,-3.914,a.BASE+.04),(u,.032,a.FLOOR+.041),.056,"edge",7)
    # The shop sill and rear court are on one continuous slab.
    floor=Polygon([(-8.36,0.),(8.273,0.),(8.61,10.381),(8.58,14.01),
                   (6.416,14.712),(6.409,25.411),(-6.08,25.411),
                   (-6.18,14.999),(-8.141,13.021)])
    p.prism(floor,2.628,a.FLOOR-.018,"plaza2")
    p.prism(floor,a.FLOOR-.018,a.FLOOR-.002,"flag_grey")
    for i in range(-12,13):
        v=.15+i*.633
        if v>0.:q.top(0.,v,a.FLOOR-.001,7.799,.008,"joint")
    for i in range(-6,7):
        q.top(i*.637,4.,a.FLOOR,.008,7.971,"seam")
    # Central flight clears the roof by more than two metres at the lip.
    half=a.WIDTH/2.
    for j in range(a.FLIGHT):
        z=a.FLOOR+a.LIFT*(j+1)
        v=a.FOOT+j*a.TREAD
        trailing=v+a.TREAD if j+1<a.FLIGHT else a.RETURN
        p.block(-half,half,v,trailing,a.FLOOR-.116,z-.041,"stair")
        p.block(-half-.004,half+.004,v-.019,trailing,z-.041,z,"flag_grey")
        q.box(0.,v+.047,z+.001,a.WIDTH-.052,.024,.003,"edge")
        q.box(0.,v-.011,z-.047,a.WIDTH,.018,.009,"foundation")
    # Solid landing wall at the western end. The side walkways enter
    # the open courtyard on either side of this stair.
    p.block(-half-.104,half+.104,a.RETURN,a.RETURN+.238,a.FLOOR-.021,9.487,TONE)
    p.block(-half-.144,half+.144,a.RETURN-.081,a.RETURN+.274,9.486,9.603,"stone")
    q.box(0.,a.RETURN-.05,8.029,1.22,.114,1.175,"pane0")
    for j in (-1,0,1):q.box(0.,a.RETURN-.112,8.031+.467*j,1.231,.061,.051,"rail")
    fence(c,-half-.118,half+.118,a.RETURN,a.RETURN+.244,1.,9.627)
    for side in (-1,1):
        x=side*(half-.025)
        fence(c,x-.083,x+.083,a.FOOT,a.LAND,a.FLOOR,a.UP)
        rail=lambda v:a.UP+.923-max(0.,a.LAND-v)*a.LIFT/a.TREAD
        for j in range(0,a.FLIGHT,2):
            v=a.FOOT+.071+j*a.TREAD
            h=a.FLOOR+a.LIFT*(j+1)
            q.cyl(x,v,h,.021,rail(v)-h,"rail",7)
        q.tube((x,a.FOOT+.023,rail(a.FOOT+.023)),(x,a.LAND,rail(a.LAND)),.041,"timber",10)
        # Side gallery ascends again toward a closed, inset side door.
        # The route stops on the landing. The rooms beyond remain closed.
        lo,hi=sorted((side*half,side*(half+1.838)))
        mid=(lo+hi)/2.
        p.block(lo,hi,a.LAND,a.RETURN+.047,a.UP-.382,a.UP,"light_walk")
        v0=9.152
        for j in range(7):
            v=a.LAND-j*(a.LAND-v0)/7
            end=a.LAND-(j+1)*(a.LAND-v0)/7
            h=a.UP+(j+1)*.153
            p.block(lo,hi,end,v,h-.382,h,"light_walk")
            q.box(mid,v+.007,h-.027,hi-lo,.015,.024,"cap_cold")
        top=a.UP+7*.153
        p.block(lo,hi,7.909,v0,top-.453,top,"flag_grey")
        with q.at(mid,7.969,0.,pi):
            q.box(0.,-.061,top+1.139,1.604,.149,2.284,"bronze")
            for d in (-1,1):q.box(d*.379,-.161,top+1.366,.688,.087,1.519,"pane1")
        for x in (lo+.032,hi-.032):
            for j in range(17):
                t=j/16
                v=a.LAND+(v0-a.LAND)*t
                h=a.UP+t*(top-a.UP)
                q.cyl(x,v,h-.026,.017,1.023,"rail",6)
            q.tube((x,a.LAND,a.UP+.985),(x,v0,top+.985),.043,"mahogany",9)
            q.tube((x,v0,top+.985),(x,7.944,top+.985),.043,"mahogany",9)
        x=side*(half+1.805)
        for j in range(9):
            q.cyl(x,a.LAND+j*(a.RETURN-a.LAND)/8,a.UP,.022,.985,"rail",6)
        q.tube((x,a.LAND,a.UP+.985),(x,a.RETURN,a.UP+.985),.042,"mahogany",9)
        q.box(mid,a.RETURN+.021,a.UP+.469,hi-lo,.106,.986,"wall")
        q.box(side*(half+1.609),a.RETURN-.172,(a.FLOOR+a.UP)/2,.363,.381,a.UP-a.FLOOR,TONE)
        fence(c,side*(half+1.609)-.181,side*(half+1.609)+.181,
              a.RETURN-.355,a.RETURN+.016,a.FLOOR,a.UP)
        fence(c,side*(half+.915)-.914,side*(half+.915)+.914,
              a.RETURN-.041,a.RETURN+.08,a.UP-.031,a.UP+1.004)
        fence(c,side*(half+1.813)-.052,side*(half+1.813)+.052,
              7.959,a.RETURN,a.UP-.032,a.UP+2.052)
    # Walkable lower floor is insulated from any sharp edge of the slope.
    fence(c,-a.EDGE,-a.OUTER,4.972,8.246,a.FLOOR,6.991)

def tower(c,p,q):
    """An open shaft with vertical slits facing north and south."""
    from lixing_terrace import wedge
    u,w,b,t,h=a.TOWER
    p.block(u,w,b,t,a.ROOF,15.746,TONE)
    p.block(u,w,b,t,15.746,15.766,"service")
    # Slightly pitched roofs beside the taller core.
    for side,span in ((-1,u+5.821),(1,6.284-w)):
        loc=u if side<0 else w
        with p.at(loc,(b+t)/2.,0.,side*pi/2),q.at(loc,(b+t)/2.,0.,side*pi/2):
            p.block(-(t-b)/2.,(t-b)/2.,-span,.018,a.ROOF,14.128,TONE)
            wedge(p,-3.514,3.514,-span-.051,0.,14.162,15.501,"roof_dark",14.001)
            for j in range(42):
                x=-3.481+.1691*j
                q.tube((x,-span-.055,14.188),(x,0.,15.52),.029,"tile_maroon",6)
            q.box(0.,-span-.081,14.141,7.098,.12,.165,"tile")
    for i,y in enumerate((b,t-.347)):
        p.block(u,w,y,y+.347,15.766,h,"wall" if i else TONE)
        p.block(u-.022,w+.022,y-.023,y+.372,h,h+.064,"cap_warm")
    for x in (u,w-.316):
        for start,end in ((b+.347,b+.941),(t-.931,t-.347)):
            p.block(x,x+.316,start,end,15.766,h,TONE)
        p.block(x,x+.316,b+.941,t-.931,18.773,h,TONE)
        p.block(x,x+.316,b+.941,t-.931,15.766,15.94,"cap_cold")
        n=4
        for j in range(1,n):
            y=b+.941+j*(t-b-1.872)/n
            p.box(x+.158,y,17.362,.316,.602,2.864,"pale")
        q.box(x+.157,(b+t)*.5,h+.025,.401,t-b-.654,.05,"cap_cold")
        for j in range(4):
            y=b+.939+(j+.5)*(t-b-1.872)/n
            q.box(x+.164,y,15.96,.334,.634,.067,"stone")
    # Weathered axial pipes and a louvre on the rear wall.
    with q.at(.141,t,0.,pi):
        for u in (-2.481,2.486):
            q.cyl(u,-.146,a.BACK,.091,10.759,"metal",10)
            for k in range(7):q.cyl(u,-.146,7.77+1.5*k,.124,.072,"seam",10)
        q.box(0.,-.072,13.533,1.421,.178,.915,"rail")
        for i in range(9):q.box(0.,-.19,13.154+i*.096,1.363,.109,.044,"metal")
    # The court elevation is seen through the opening on the west side.
    for i in (3,4,5):
        co=a.COURT
        first,second=co[(i+1)%len(co)],co[i]
        width=dist(first,second)
        with q.at(*first,0.,atan2(second[1]-first[1],second[0]-first[0])):
            for j in range(3):
                x=width*(j+.5)/3
                window(q,x,9.898,2.397 if i==4 else 2.252,1.833,"pane1",.331,False,3)
                if i!=4:window(q,x,5.841,2.063,1.63,"pane2",.347,j==0)
            if i==4:
                q.box(width/2.,-.094,5.141,2.375,.213,2.845,"dark")
                for side in (-1,1):
                    x=width/2.+side*.547
                    q.box(x,-.19,5.071,1.037,.059,2.606,"bronze")
                    q.box(x,-.23,5.265,.932,.063,1.748,"pane1")
                    window(q,width/2.+side*3.783,5.841,2.121,1.685,"pane2",.398,True)
            for x in (.234,width-.282):
                q.cyl(x,-.133,a.FLOOR,.077,8.576,"metal",8)


def roofs(c,p,q):
    from lixing_terrace import wedge
    with p.at(*a.BLUE[0],0.,-pi/4),q.at(*a.BLUE[0],0.,-pi/4):
        w,d=dist(a.BLUE[0],a.BLUE[1]),dist(a.BLUE[1],a.BLUE[2])
        # Replacement sheet roof over the south-east wing only.
        wedge(p,.047,w-.043,.181,d-.151,a.CAP-.26,a.CAP+.187,"pane3",a.ROOF)
        rng=Random(8023)
        for i in range(21):
            x=.16+i*(w-.32)/21
            y=.16
            coat=rng.choice(("steel_sheet","steel_sheet","sheet_fade"))
            span=(w-.32)/21
            low=a.CAP-.214
            wedge(q,x,x+span-.014,y,d-.182,low,low+.442,coat,low-.061)
            q.tube((x,y,low+.013),(x,d-.182,low+.453),.031,"sheet_fade",6)
        for i in range(1,11):
            v=.16+(d-.342)*i/11.
            q.box(w/2,v,a.CAP-.211+.442*i/11,w-.343,.026,.018,"pane3")
    # Six vent monitors and a flush strip of light on the north wing.
    layout=[(-23.802,33.047,3.938,6.648),(-16.241,25.901,3.688,6.093),
            (-10.226,25.755,3.452,2.977),(10.228,25.109,3.573,2.934),
            (17.257,25.169,3.918,6.603),(24.034,31.806,3.841,6.841)]
    for i,(u,v,w,d) in enumerate(layout):
        angle=-pi/4 if i<3 else pi/4
        with p.at(u,v,a.ROOF,angle),q.at(u,v,a.ROOF,angle):
            p.box(0.,0.,.365,w,d,.731,"wall")
            p.box(0.,0.,.866,w-.119,d-.148,.315,"pane0")
            p.box(0.,0.,1.092,w+.349,d+.322,.147,"asphalt")
            p.box(0.,0.,1.177,w+.207,d+.199,.033,"tar")
            for j in range(3):
                for n in (-1,1):q.box(n*w/2.,0.,.807+.077*j,.103,d,.039,"metal")
            for j in (-1,1):
                for n in (-1,1):q.box(j*w/2.,n*d*.493,.85,.143,.143,.413,"stone")
    for u,v in ((-11.71,20.746),(-11.848,19.372)):
        p.cyl(u,v,a.ROOF,.424,.547,"rail",12)
        p.cyl(u,v,a.ROOF+.51,.511,.242,"metal",12)
        q.cyl(u,v,a.ROOF+.727,.459,.041,"culm",12)
        q.cyl(u,v,a.ROOF+.757,.211,.11,"dark",12)
    # The patch in 3-13 has no confirmed skylight.
    q.box(.032,3.54,a.ROOF+.009,4.66,3.131,.027,"smoke")
    q.box(-.253,3.446,a.ROOF+.037,1.141,.843,.031,"asphalt")

def service(c,p,q):
    # Rear loading area. The west oblique shows only the upper storey
    # above ground. Three doors have different widths and colours.
    with edge(q,13) as w:
        for x,d in ((2.198,.849),(4.37,1.415),(6.881,1.321),(9.489,.901)):
            window(q,x,9.849,d,1.77,"pane2",.391,True)
        for i,x in enumerate((12.961,16.297,19.936)):
            span=1.746 if i!=1 else 2.217
            q.box(x,-.065,8.811,span+.129,.15,3.085,"rail")
            if i==1:
                q.box(x,-.169,8.92,span,.081,2.919,"dark")
                for j in range(9):q.box(x,-.22,9.404+.119*j,span,.075,.116,"sky_glass")
            else:
                for k in (-1,1):
                    u=x+k*span*.25
                    q.box(u,-.167,8.712,span/2-.02,.084,2.866,"slope_red")
                    q.box(u,-.246,9.724,span/2-.149,.087,.456,"weatherboard")
                    q.box(u-k*.293,-.276,8.542,.027,.158,.461,"rail")
            q.box(x,-.323,7.294,span+.13,.657,.108,"stone")
        for x in (.173,7.09,18.09,w-.126):
            q.cyl(x,-.217,6.824,.084,5.826,"stone",8)
            q.tube((x,-.221,12.63),(x,.12,12.813),.081,"metal",8)
    # Minor windows are interpolated between legible ones.
    for k,n in ((8,4),(9,9),(10,5),(11,1),(14,2),(17,7),(18,6),(19,7)):
        with edge(q,k) as w:
            for j in range(n):
                x=(j+.5)*w/n
                wide=min(w/n-.927,2.051 if k!=9 else 1.492)
                if k==9 and j==6:
                    q.box(x,-.096,8.99,1.796,.224,3.525,"rail")
                    q.box(x,-.238,9.113,1.527,.078,3.239,"pane1")
                    q.box(x,-.665,10.937,2.401,1.621,.128,"pearl")
                else:
                    if k==8 and j==2:wide=1.744
                    # Clear the edge of the high door and its landing wall.
                    center=x-.315 if k==8 and j==2 else x
                    window(q,center,9.783,wide,1.812,"pane1" if j%3 else "pane0",.427,k in (8,19))
                if k==8 or (k==19 and j>=4):
                    window(q,x,5.799,min(wide+.31,w/n-.586),1.881,"pane1",.429,True)
            if k not in (11,14):
                for x in (.17,w/2,w-.136):q.cyl(x,-.119,2.739,.064,9.826,"cap_cold",8)
            if k==9:
                # Only the lower level beside the return stays above grade.
                for center in (1.564,5.177):
                    q.box(center,-.094,4.621,1.217,.197,2.286,"rail")
                    q.box(center,-.217,4.637,1.044,.123,2.122,"pane0")
                    q.box(center,-.278,5.226,1.024,.044,.06,"stone")
                q.block(.189,6.821,-.896,.011,1.744,3.51,"wall")
    with edge(q,15) as w:
        for x in (1.525,5.554,10.618):
            q.box(x,-.062,8.722,1.771,.135,2.887,"rail")
            q.box(x,-.16,8.719,1.58,.099,2.681,"bronze")
            q.box(x,-.204,9.401,1.476,.119,.752,"pane2")


def cameras(c):
    for key,title,eye,aim,lens in (
            ("Front","创业园东面",(-.23,-31.431,4.352),(.41,.42,7.36),24.57),
            ("Approach","广场北望",(8.77,-14.141,4.869),(-3.11,2.142,6.311),20.3),
            ("Threshold","东阶上方",(-.413,-4.862,4.749),(-.37,5.416,6.47),16.932),
            ("Pass","穿廊",(-2.977,1.131,5.411),(-1.487,12.74,6.053),19.92),
            ("Stair","从内梯向上",(0.,4.447,5.421),(.008,11.729,7.252),17.84),
            ("Top","内梯回望",(.039,12.478,8.242),(-.271,6.76,5.371),16.857),
            ("Court","内院西望",(3.778,13.881,5.402),(-1.231,25.03,9.61),16.19),
            ("Shutter","西院货门",(6.611,55.83,8.927),(13.685,45.714,9.411),18.319),
            ("Deck","塔楼与背面",(-6.117,77.41,23.771),(3.34,23.718,8.01),21.226),
            ("Blue","东南斜翼",(-47.314,-23.414,21.937),(-11.411,19.046,8.418),28.21),
            ("NorthWing","北侧外墙",(48.026,1.052,14.461),(24.137,19.717,8.953),22.84),
            ("Dogleg","侧面室外折返梯",(33.062,10.633,4.938),(26.195,21.682,6.204),18.4),
            ("DoglegDoor","侧梯中间平台朝上",a.service(6.46,-5.612)+(6.815,),
             a.service(.09,-5.334)+(8.928,),22.04),
            ("Inner","树池旁回望餐厅",(-3.416,22.712,5.403),(2.831,13.496,8.314),16.512),
            ("Tables","门侧抬高的木台",(11.311,-4.878,4.831),(17.222,-.811,5.028),20.172),
            ("Counter","门廊商铺橱窗",(4.153,-3.091,5.384),(6.076,.671,5.439),21.356),
            ("Monitor","出屋面构件",(29.477,26.687,25.741),(3.3,28.419,12.86),23.27),
            ("Over","四翼与露天井",(8.46,-27.147,79.311),(2.61,26.49,6.972),27.71)):
        c.camera("Eighth"+key,"原八食堂 · "+title,a.world(*eye),a.world(*aim),lens)
    for k,title,u,v in (("East","东",0.,-1.),("West","西",0.,1.),
                        ("North","北",1.,0.),("South","南",-1.,0.)):
        c.camera("Eighth"+k+"Ortho","原八食堂 · "+title+"立面",
                 a.world(2.791+110*u,25.192+110*v,10.721),a.world(2.791,25.192,10.721),
                 54.,ortho=83.984 if v else 66.992)


def apron(c,s):
    from ribbons import cover
    p=c.part(KEY,"apron")
    # Low forecourt shares the dormitory road. Keep the surface below
    # the nosing. Rear yard approaches the bamboo lane on a higher cut.
    shape=Polygon(a.APRON)
    west=Polygon([(-16.118,45.42),(-11.731,62.564),(-7.893,68.871),
                  (15.799,68.019),(23.812,54.684),(24.309,43.761),
                  (13.055,39.347),(6.26,34.741),(5.79,31.412),
                  (-5.941,31.925),(-7.864,37.641)])
    for plate,offset in ((shape,.087),(west,.092)):
        area=campus(plate)
        cover(s,p,area,"concrete",offset)
        s.reserve.append(area.buffer(.911))
    # Both returns have their own ground. The back slab hides the
    # terrain break and the foot of the northwest steps is on fill.
    with p.at(a.X,a.Y,0.,pi/2):
        p.block(-6.05,6.41,31.91,41.854,4.107,a.BACK+.003,"concrete")
    low=Polygon([a.service(*pt) for pt in ((-.51,-.121),(8.994,-.121),
              (8.994,-19.51),(3.814,-23.861),(-.227,-22.301))])
    zone=campus(low)
    cover(s,p,zone,"concrete",.087)
    s.reserve.append(zone.buffer(.718))
    top=Polygon([a.service(*pt) for pt in ((20.105,-.16),(24.194,-.16),
             (24.32,-4.681),(21.179,-4.211))])
    cover(s,p,campus(top),"concrete",.089)


def build(c,s):
    c.group(KEY,"原八食堂 · 创业园（全景时期）",ref="w89782183 · VR 3-06, 3-13, 3-12, 2-17",
            xy=a.world(.213,25.17),confidence="optical, east porch and court. Service interiors unknown.")
    s.reserve.append(campus(Polygon(a.OUTLINE)).buffer(1.809))
    from eighth_shop import street
    for f in (shell,east,walkplate,tower,roofs,service,sideflight,street,garden):
        p=c.part(KEY,f.__name__)
        q=c.part(KEY,f.__name__+"_trim",1)
        with p.at(a.X,a.Y,0.,pi/2),q.at(a.X,a.Y,0.,pi/2):
            f(c,p,q)
    apron(c,s)
    cameras(c)
    c.glazing(KEY)

def sideflight(c,p,q):
    # 3-05 shows the return stair in front of a tree. The 3-12 and
    # 2-17 obliques constrain the new wall beside it more reliably.
    with p.at(*a.OUTLINE[9],0.,pi/4),q.at(*a.OUTLINE[9],0.,pi/4):
        left,right=8.834,11.905
        end=-19.391
        top=9.056
        p.block(left,right,end,.011,1.095,top-.282,TONE)
        p.block(left+.079,right-.078,end+.04,.017,top-.282,top-.241,"smoke")
        for x in (left+.071,right-.071):
            p.block(x-.071,x+.071,end,.021,top-.282,top-.004,"stone")
            q.tube((x,end+.079,top+.86),(x,-.073,top+.86),.036,"metal",8)
            for j in range(16):
                y=end+.079+(abs(end)-.152)*j/15.
                q.cyl(x,y,top-.046,.019,.908,"rail",7)
        p.block(left+.142,right-.142,end,end+.193,top-.298,top-.004,"stone")
        q.box((left+right)/2.,end+.079,top+.86,right-left-.12,.067,.072,"rail")
        # Exterior dogleg. The lower landing is on the east side of the hill.
        height=(a.BACK-a.BASE)/26.
        y0,y1,y2=-8.22,-6.257,-4.294
        x0=1.417
        go=.314
        x1=x0+12*go
        x2=x1+1.936
        mid=a.BASE+13*height
        p.block(x1,x2,y0,y2,mid-.273,mid,"light_walk")
        p.block(.017,x0,y1,y2,a.BACK-.286,a.BACK,"light_walk")
        for x in (x1+.178,x2-.177):
            for y in (y0+.17,y2-.171):
                p.box(x,y,(2.2+mid-.26)/2,.301,.301,mid-.26-2.2,"wall")
        for j in range(12):
            for i,(l,r,level) in enumerate(((y0,y1,a.BASE),(y1,y2,mid))):
                x=x0+j*go if i==0 else x1-j*go
                z=level+(j+1)*height
                p.block(x-go*i,x+go*(1-i),l,r,z-.321,z,"stair")
                y=l+.058 if i==0 else r-.058
                p.box(x+go*(.5-i),y,z+.269,go,.143,1.069,"wall")
                q.box(x+go*(.5-i),y,z+.835,go,.171,.063,"stone")
                q.cyl(x+go*(.5-i),y1-.077+.154*i,z-.101,.024,1.063,"rail",7)
        # Two separate handrails in the middle. A handrail shared
        # between the flights would have the wrong pitch on the return.
        for j,(lo,hi) in enumerate(((a.BASE,mid),(a.BACK,mid))):
            y=y1-.077+.154*j
            start=lo+height*(.5 if not j else -.5)+.963
            finish=hi+height*(-.5 if not j else .5)+.963
            inset=.05
            delta=(finish-start)*inset/(x1-x0)
            begin=(x0+inset,y,start+delta)
            endpost=(x1-inset,y,finish-delta)
            q.tube(begin,endpost,.045,"metal",9)
            for x,_,h in (begin,endpost):
                q.tube((x,y,h-.151),(x,y,h),.045,"metal",9)
        for x,z,ys in ((x2-.063,mid,(y0,y1,y2)),(x0*.5,a.BACK,(y1,y2))):
            if x>x1:p.block(x2-.142,x2,y0,y2,mid-.226,mid+.933,TONE)
            for y in (ys[0]+.078,ys[-1]-.078):
                l,h=(x1,x2) if x>x1 else (.018,x0)
                p.block(l,h,y-.078,y+.078,z-.019,z+.878,TONE)
                q.box((l+h)*.5,y,z+.897,h-l,.171,.045,"cap_cold")
        # Exterior doors at the high landing, opposing the NW return.
        with p.at(.026,y1+.97,0.,pi/2):
            p.box(0.,-.041,a.BACK+1.29,1.73,.178,2.644,"rail")
            for j in (-1,1):p.box(j*.393,-.149,a.BACK+1.412,.74,.103,1.986,"pane1")
        for l,r,lo,hi in ((left,right,end,0.),(.001,x2,y0,y2)):
            u,v=a.service((l+r)/2,(lo+hi)/2)
            c.obstacle(KEY,*a.world(u,v),r-l,hi-lo,1.,8.77,pi*.75)
        # The high door has a low sill beside an uphill grass bank.
        p.block(20.829,23.155,-.78,-.059,3.191,a.BACK+.095,"wall")
        for j in range(2):
            p.block(1.424,5.812,-1.533+.319*j,-1.214+.319*j,1.721,
                    a.BASE+.146*(j+1),"stair")
        for x in (1.42,5.81):
            q.cyl(x,-.169,3.491,.061,4.016,"stone",9)

def garden(c,p,q):
    """Registration against crown tips in 3-13 down and 3-12 left."""
    from court_tree import small
    from masonry import condenser
    center=(2.482,21.873)
    tree=c.part(KEY,"inner_tree")
    small(tree,Random(66813),2)
    tree.vertices[:]=[(x*1.112,y*.986,z*1.293) for x,y,z in tree.vertices]
    c.instance(tree,*a.world(*center),a.FLOOR+.187,-.441)
    with p.at(*center,a.FLOOR),q.at(*center,a.FLOOR):
        p.cyl(0.,0.,-.038,1.205,.254,"blue_stone",12)
        p.cyl(0.,0.,.216,1.263,.061,"cap_cold",12)
        p.cyl(0.,0.,.269,1.107,.024,"soil",12)
        rng=Random(67841)
        for i in range(46):
            t=i*2.399963
            r=rng.uniform(.341,.915)
            q.oval(r*cos(t),r*sin(t),.357,.164,.17,.134,
                   "leaf2_"+str(i%3),6,3,rng,.722)
    c.obstacle(KEY,*a.world(*center),2.318,2.318,a.FLOOR-.092,.408)
    c.obstacle(KEY,*a.world(*center),.484,.484,a.FLOOR-.092,3.844)
    # The court, unlike the west yard, has stained white walls and plumbing.
    for i,xy,z in ((3,1.648,4.824),(3,2.827,4.824),(5,8.361,5.113)):
        u,v=a.COURT[i+1]
        x,y=a.COURT[i]
        with q.at(u,v,0.,atan2(y-v,x-u)),q.at(xy,0.,z):condenser(q)
    # Three drains at the inside corners and a slim lower gallery frame.
    for u,v in ((5.883,14.94),(-5.558,14.86),(-5.562,24.757)):
        p.cyl(u,v,a.FLOOR,.087,a.CAP-a.FLOOR,"metal",8)
        for j in range(5):
            q.cyl(u,v,a.FLOOR+.466+j*1.925,.118,.087,"rail",8)
    for v in (1.6,3.842,6.615):
        for x in (3.258,-3.258):
            q.box(x,v,a.SOFFIT-.039,.074,1.664,.066,"cap_warm")
    p.box(2.889,15.645,a.FLOOR-.073,5.213,.261,.151,"foundation")
    q.box(2.889,15.645,a.FLOOR+.001,5.172,.206,.004,"rail")
    for j in range(103):q.box(.349+.0494*j,15.645,a.FLOOR+.003,.019,.224,.005,"stone")
