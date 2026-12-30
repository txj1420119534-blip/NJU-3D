"""The five-bay entrance plaza, flag garden and independent stair runs."""
from contextlib import contextmanager
from math import pi,sin,cos
import random
import plaza as s
from plaza import (TOE,HALF,EDGE,DECK,GROUND,MID,UPPER,CENTRE,EAST,LOWER,
                   TILE,BAND,DOCK,SIDE,PLANT,SOUTH_TOE,LIP,LAWN)
from details import sign

KEY="teaching"


@contextmanager
def local(c,key,level=0):
    p=c.part(KEY,key,level)
    with p.at(s.X,s.Y,s.Z,s.ANGLE):
        yield p


def obstacle(c,x,y,w,d,z,h,yaw=0.):
    c.obstacle(KEY,*s.world(x,y),w,d,s.Z+z,h,s.ANGLE+yaw)


def boxwall(c,u1,u2,v1,v2,lo,top):
    obstacle(c,(u1+u2)/2,(v1+v2)/2,u2-u1,v2-v1,lo,top-lo)


def slope(p,x1,x2,y1,y2,z1,z2,z3,z4,mat):
    # Both bottom and exposed planes can slope with v.
    if x2<=x1 or y2<=y1 or z3<=z1 or z4<=z2:raise ValueError("Invalid ruled slab")
    p.add([(x1,y1,z1),(x2,y1,z1),(x2,y2,z2),(x1,y2,z2),
           (x1,y1,z3),(x2,y1,z3),(x2,y2,z4),(x1,y2,z4)],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def kerb(p,c,l,r,a,b,z1,z2,h=.245,guard=True):
    foot=min(z1,z2)-.56
    slope(p,l,r,a,b,foot,foot,z1+h,z2+h,"wall")
    slope(p,l-.016,r+.016,a,b,z1+h,z2+h,z1+h+.054,z2+h+.054,"granite")
    if guard:boxwall(c,l,r,a,b,foot,max(z1,z2)+h+.054)


def tiers(c):
    with local(c,"flights") as p,local(c,"nosing",1) as q:
        for flight in s.FLIGHTS:
            left,right=flight.left,flight.right
            dt=flight.tread
            for j in range(flight.n):
                nose=flight.lo+j*dt
                lo=nose if flight.rise>0 else nose-dt
                hi=lo+dt
                if j==flight.n-1 and flight in (s.BOTTOM,s.MIDDLE):
                    # The last riser adjoins the first tile of the landing.
                    hi=lo+.036
                z=flight.z1+(j+(flight.rise>0))*flight.rise
                mat="terrace_tan" if flight==s.MAIN else "stair"
                base=min(flight.z1,flight.z2)-.233
                bounds=(left,right,lo,hi) if flight.axis else (lo,hi,left,right)
                p.block(*bounds,base,z+(.001 if flight in (s.BOTTOM,s.MIDDLE)
                                         and j==flight.n-1 else 0.),mat)
                # Thin drip and narrow joints on each separately replaceable
                # stone course. The upper tread remains the walking surface.
                a,b=(nose-.016,nose+.013)
                k,l=(left+.006,right-.006)
                q.block(*((k,l,a,b) if flight.axis else (a,b,k,l)),z-.029,z-.004,"weatherbar")
                n=max(2,round((right-left)/1.24))
                for i in range(1,n):
                    u=left+(right-left)*i/n
                    e=(u-.004,u+.004,lo+.006,hi-.006)
                    q.block(*(e if flight.axis else e[2:]+e[:2]),z-.018,z+.0018,"smoke")


def inlay(p,a,b,y1,y2,height,ochre=False):
    """Three pale stones to each 0.21 m dark grid strip."""
    stripe=TILE*.109
    def stripe_x(x,w,m):
        u,v=max(x-w/2,a),min(x+w/2,b)
        if v>u+.0001:p.top((u+v)/2,(y1+y2)/2,height+.0025,v-u,y2-y1,m)
    def stripe_y(y,w,m):
        u,v=max(y-w/2,y1),min(y+w/2,y2)
        if v>u+.0001:p.top((a+b)/2,(u+v)/2,height+.0038,b-a,v-u,m)
    for i in range(-16,27):
        mat="granite_wet" if not ochre else "socle"
        u=(i+.5)*TILE
        v=TOE-s.FIRST-i*TILE
        stripe_x(u,stripe,mat)
        stripe_y(v,stripe,mat)
        for j in (1,2):
            d=stripe*.5+(TILE-stripe)*j/3
            stripe_x(u-d,.011,"weatherbar")
            stripe_y(v-d,.011,"weatherbar")


def clipped_shrub(p,x,y,z,r,h,seed,palette=0):
    from arbor import spray
    rng=random.Random(seed)
    dense=r>2.
    p.cyl(x,y,z-.04,min(.062,.17*r),.29*h,"bark",8)
    depth=.69 if dense else .412
    center=.277 if dense else .589
    for j in range(5):
        t=j*2.401
        p.tube((x,y,z+.146*h),(x+.49*r*cos(t),y+.49*r*sin(t),z+.416*h),.041,"bark",6,end=.024)
    p.oval(x,y,z+h*center,r*.955,r*.945,h*depth,"leaf"+str(palette)+"_1",19,8,rng,.054)
    n=137 if dense else 39
    for i in range(n):
        a=i*2.399963
        f=(i+.5)/n
        k=1.216*f-.252 if dense else 1.963*f-.98
        q=(1-k*k)**.5
        v=x+q*r*.895*cos(a)
        w=y+q*r*.9*sin(a)
        zz=z+h*(center+k*depth*.908)
        leaf=rng.choice((1,2,2,2,3)) if f>.45 else rng.choice((0,1,1,2))
        p.oval(v,w,zz,r*.163,r*.171,h*.116,f"leaf{palette}_{leaf}",6,3,rng,.247)
        for j in range(9 if dense else 3):
            u=j*2.4+a
            tip=(v+r*.135*cos(u),w+r*.141*sin(u),zz+h*.108*sin(2.25*u))
            spray(p,rng,tip,u,leaf,palette,.164 if dense else .093)


def urn(f,x,y,z):
    # The east end of the main flight is flanked by white urns.
    f.cyl(x,y,z,.217,.052,"white",16)
    f.frustum(x,y,z+.049,.213,.13,.083,"white",16)
    f.frustum(x,y,z+.13,.125,.315,.14,"pearl",16)
    f.frustum(x,y,z+.254,.315,.39,.221,"white",18)
    f.cyl(x,y,z+.472,.427,.061,"ivory",18)
    f.cyl(x,y,z+.533,.357,.024,"soil",18)
    for k in range(13):
        a=k*2.4
        f.oval(x+.231*cos(a),y+.231*sin(a),z+.598,.124,.149,.092,
               "leaf3_"+str(k%2+1),7,4)
        f.oval(x+.216*cos(a),y+.216*sin(a),z+.692,.064,.04,.041,"oxblood",6,3)


def frontage(c):
    tiers(c)
    first=TOE+14*s.GO
    lo=GROUND-.333
    with local(c,"tiers") as p,local(c,"inlay",1) as f:
        def fill(a,b,u,v,h,mat="plaza2",lines=True):
            p.block(a,b,u,v,lo,h,mat)
            if lines:inlay(f,a,b,u,v,h)
        fill(BAND,EDGE,UPPER,TOE,0.,"plaza")
        # Lateral runs from the lower flags leave two seats in between.
        fill(-29.15,SOUTH_TOE,EAST,TOE,MID,"plaza")
        fill(SOUTH_TOE,EDGE,EAST,CENTRE,MID,"plaza")
        fill(SOUTH_TOE,BAND,PLANT[0],PLANT[1],0.,"turf2",False)
        fill(EDGE,SIDE,DOCK-3.41,DOCK+3.41,0.,"plaza",False)
        fill(-HALF,HALF,first+s.GO,.0,DECK,"light_walk",False)
        fill(-30.3,-HALF,TOE,0.,MID,"concrete",False)
        fill(HALF,s.SIDEWAY.hi,TOE,0.,GROUND,"concrete",False)
        with p.at(0.,0.,0.,-pi/2):
            slope(p,.01,-EAST,-34.1,-30.29,lo,lo,GROUND+.02,MID-.01,"turf1")
        slope(p,-30.28,-6.35,LOWER-.3,EAST,lo,lo,GROUND+.011,MID,"turf2")
        # Repaired areas of the tiled landing vary slightly in tone.
        for i in range(38):
            u=-HALF+(i+.5)*2*HALF/38
            f.top(u,first/2,DECK+.002,.012,-first,"weatherbar")
        for i in range(1,19):
            f.top(0.,first*i/19,DECK+.003,2*HALF,.014,"weatherbar")
        for i in (-1,1):
            f.top(i*6.364,first/2,DECK+.004,1.06,-first,"sand")
        f.top(0.,first/2,DECK+.004,.435,-first,"sand")
        for k in (-2,0,2):
            with f.at(k*2.63,first*.423,DECK+.005):
                for i in range(4):
                    f.top((i-1)*.38,i*.77-.87,.0003,.362,.741,"cap_warm")
        # Shared lower grade to the avenue and the A-block service lane.
        fill(-6.35,EDGE,LOWER-21.68,LOWER,GROUND,"concrete",False)
        with p.at(0.,0.,0.,-pi/2):
            slope(p,0.,-LOWER,s.SIDEWAY.hi,s.NORTH_WALL,lo,lo,GROUND,s.LANE,"concrete")
        a,b=s.SIDEWAY.hi,s.NORTH_WALL
        p.add([(a,LOWER-8.,GROUND-.03),(b,LOWER-8.,GROUND-.03),
               (b,LOWER,s.LANE),(a,LOWER,GROUND),(b,LOWER,GROUND-.03)],
              [(0,1,3),(1,2,3),(1,4,2)],"concrete")
        # Walkable surface at the approach to the recessed doors.
        fill(s.NORTH_WALL,s.DOOR.lo,s.DOCK-3.31,s.DOCK+3.31,s.LANE,"walk",False)
        fill(s.DOOR.hi+s.DOOR.tread,s.FOYER.lo-s.FOYER.tread,
             s.DOOR.left,s.DOOR.right,s.A_SILL,"stone",False)
        fill(s.FOYER.hi,s.FOYER.hi+.372,
             s.DOOR.left,s.DOOR.right,s.LANE,"stone",False)
        for u in (-6.14,EDGE-.126):
            f.top(u,LOWER-8.57,GROUND+.004,.095,16.53,"yellow")
        # The hatched bay belongs outside the stepped approach, west of
        # Central Avenue. Its placement is visible on the vertical 1_d.
        for u in (LOWER-1.16,LOWER-13.92):
            f.top(.46,u,GROUND+.007,13.21,.093,"yellow")
        for sign0 in (-1,1):
            f.box(.46,LOWER-7.54,GROUND+.004,.097,18.12,.011,"yellow",sign0*.794)
        for x,y,z in ((-6.69,TOE-.597,0.),(6.43,TOE-.583,0.),
                      (-5.976,EAST+.85,MID),(6.6,EAST+.918,MID),
                      (-5.94,LOWER-.53,GROUND),(6.62,LOWER-.48,GROUND)):
            urn(f,x,y,z)
            obstacle(c,x,y,.775,.777,z,.75)
        # Side parapets of the primary flight, including the flat return.
        for side in (-1,1):
            x0,x1=sorted([side*HALF,side*(HALF+.332)])
            kerb(p,c,x0,x1,TOE-.022,first,0.,DECK,h=.82)
            kerb(p,c,x0,x1,first,.19,DECK,DECK,h=.764)
        for y1,y2 in [(UPPER,DOCK-3.41),(DOCK+3.41,TOE)]:
            kerb(p,c,EDGE,EDGE+.299,y1,y2,0.,0.,h=.303)
        for x in (-6.64,EDGE):
            kerb(p,c,x,x+.284,LOWER,EAST,GROUND,MID,h=.048)
        kerb(p,c,EDGE,EDGE+.305,EAST,CENTRE,MID,MID,h=.257)
        kerb(p,c,EDGE,EDGE+.295,CENTRE,UPPER,MID,0.,h=.232)
        # Down the northern bank to A. Keep the gap along the whole flight.
        for a,b in ((LOWER,DOCK-3.41),(DOCK+3.41,TOE)):
            with p.at(0.,0.,0.,-pi/2):
                slope(p,-b,-a,EDGE+.261,s.SIDEWAY.hi,lo,lo,-.041,GROUND+.062,"turf2")
            for x in (a,b):
                with p.at(0.,0.,0.,-pi/2):
                    slope(p,-x-.09,-x+.09,EDGE+.279,s.SIDEWAY.hi,
                          lo,lo,.115,GROUND+.164,"stone")
                obstacle(c,(EDGE+s.SIDEWAY.hi)*.5,x,s.SIDEWAY.hi-EDGE,.18,GROUND,2.33)
        # Short planted strips framing the A wing opening.
        for a,b in ((LOWER,DOCK-2.74),(DOCK+2.74,TOE)):
            p.box(s.NORTH_WALL-1.,(a+b)/2,s.LANE+.185,1.39,b-a,.715,"hedge2")
            boxwall(c,s.NORTH_WALL-1.696,s.NORTH_WALL-.303,a,b,GROUND,s.LANE+.552)
        for a,b in ((EAST,TOE),):
            p.block(-30.31,-29.15,a,b,lo,MID+.27,"hedge")
            boxwall(c,-30.31,-29.15,a,b,lo,MID+.27)
        for i in range(4):
            u,v=PLANT
            a=u+.37+i*3.352
            p.box(BAND-.887,a+1.525,.228,1.847,3.074,.487,"hedge2")
            f.top(BAND-.887,a+1.525,.476,1.763,2.99,"leaf0_3")
        for x in (BAND,SOUTH_TOE):
            p.box(x,sum(PLANT)/2,.142,.18,PLANT[1]-PLANT[0],.394,"stone")
        p.box(SOUTH_TOE-.623,sum(PLANT)/2,MID+.45,1.21,PLANT[1]-PLANT[0]+.83,.958,"hedge")
        boxwall(c,SOUTH_TOE-1.28,BAND+.093,*PLANT,MID,.512)
        for x,y,r,h,k in [(-10.21,-12.91,3.416,4.638,561),(-19.6,-9.27,1.43,1.95,452),
                          (-27.24,-11.426,3.328,4.24,544)]:
            clipped_shrub(f,x,y,MID if x< -15 else -.036,r,h,k)
            obstacle(c,x,y,1.63*r,1.61*r,MID,h+.418)
        flag_walk(c,p,f)
        lower_garden(c,p,f)


def lower_garden(c,p,f):
    """Planters at the two edges of the forecourt against Central Avenue."""
    from arbor import topiary
    # Keep the west parking edge clear of the nine rising treads.
    y=LOWER-5.632
    p.block(-30.29,-6.512,y,LOWER,GROUND-.343,GROUND+.126,"turf0")
    p.block(-30.3,-6.512,y-.221,y,GROUND-.113,GROUND+.169,"stone")
    for side in (-1,1):
        for k in range(8):
            x=side*(7.932+(k%3)*.612)
            v=LOWER-1.726-k*2.01
            if side<0 and k<3:continue
            z=GROUND+.097
            with f.at(x,v,z,1.614*k):
                f.oval(0.,0.,.63,1.244,1.149,.851,"leaf0_2",9,5,random.Random(2936+k),.167)
            obstacle(c,x,v,1.926,1.841,GROUND,1.445)
        a,b=sorted((side*7.133,side*11.322))
        p.block(a,b,LOWER-17.666,y-.22,GROUND-.287,GROUND+.102,"turf2")
        p.box(side*7.312,LOWER-11.724,GROUND+.42,.442,11.401,.81,"hedge")
    for i,x in enumerate((-8.794,-13.186,-17.557,-21.798,-26.172)):
        with f.at(x,y+1.315,GROUND+.149,i*.722):
            topiary(f,random.Random(2335+i),i%3)
        obstacle(c,x,y+1.315,2.147,2.11,GROUND,1.686)
    # This access berm is steep. The main nine steps, not the soil banks,
    # are included in the walk profiles.
    for x in (-30.26,-6.644):
        kerb(p,c,x-.117,x+.117,y,LOWER,GROUND+.025,GROUND+.035,h=.083)
    p.box(-22.11,EAST-.631,MID-.168,.623,1.32,.168,"weatherbar")
    f.box(-22.11,EAST-.631,MID-.076,.519,1.205,.042,"socle")

def flag_walk(c,p,f):
    # Offset from the axis toward the small hedge garden, visible from 1-11_d.
    x,y=-19.34,-31.26
    with p.at(x,y,MID),f.at(x,y,MID):
        for i,(z,w,d,h) in enumerate(((0,3.8,3.78,.208),(.207,3.46,3.4,.193),
                                        (.4,3.08,3.02,.15),(.55,1.51,1.59,.593))):
            p.box(0.,0.,z+h/2,w,d,h,"oxblood" if i%2 else "mahogany")
        p.cyl(0.,0.,1.13,.437,.212,"silver",16)
        p.cyl(0.,0.,1.34,.229,.559,"chrome",16)
        # Top centre fitted independently in 1-10_f and 1-11_b.
        # Keep the garden base surveyed with the east front unchanged.
        tip=17.42-s.Z-MID
        p.frustum(0.,0.,1.89,.126,.073,tip-1.94,"chrome",16)
        p.oval(0.,0.,tip,.125,.125,.167,"bright_gold",12,6)
        p.tube((-.144,0.,1.58),(-.081,0.,tip-.114),.013,"smoke",6)
        def pos(u,v,offset=0.):
            t=u/3.08
            return (-u-.072,.22*sin(t*8.+v*.61)+.07*t+offset,
                    tip-.223-v-.71*t+.12*sin(t*8.-v*.61))
        for i in range(32):
            a,b=i*3.08/32,(i+1)*3.08/32
            for j in range(7):
                d,e=j*2.05/7,(j+1)*2.05/7
                q=[pos(a,d),pos(b,d),pos(b,e),pos(a,e)]
                f.panel(q,"red")
        for u,v,r,alpha in ((.515,.512,.302,pi/2),(.98,.205,.093,2.5),
                            (1.215,.414,.093,3.1),(1.215,.716,.093,3.42),(.99,.928,.093,3.68)):
            for off in (-.012,.012):
                star=[pos(u+r*(.37 if i%2 else 1.)*cos(alpha+i*pi/5),
                          v-r*(.37 if i%2 else 1.)*sin(alpha+i*pi/5),off) for i in range(10)]
                f.add([pos(u,v,off),*star],[(0,j+1,(j+1)%10+1) for j in range(10)],"bright_gold")
    boxwall(c,x-1.91,x+1.91,y-1.9,y+1.9,MID,MID+1.95)
    p.block(-28.88,-23.62,EAST+.38,TOE+.335,GROUND-.31,MID+.106,"turf2")
    for a in (-23.61,-28.864):
        p.box(a,(EAST+TOE)/2,MID+.302,.438,TOE-EAST,.716,"hedge")
        obstacle(c,a,(EAST+TOE)/2,.438,TOE-EAST,MID,.77)
    for j in range(13):
        b=EAST+2.11+3.166*j
        clipped_shrub(f,-25.48,b,MID+.057,.999+.088*(j%3),1.31,j+340,j%2)
    boxwall(c,-29.15,-23.51,EAST,TOE,GROUND,MID+1.35)
    # The white display and red heart are simple replaceable shapes.
    with p.at(-23.073,-47.78,MID,pi/2):
        p.box(0.,0.,.063,5.92,.563,.126,"white")
        p.box(0.,0.,.143,5.911,.471,.087,"pearl")
        sign(p,"I",-2.465,.094,.706,1.34,"ivory",serif=True,thick=.189)
        sign(p,"NJU",1.112,.094,.692,1.298,"white",spacing=.941,thick=.188)
        p.box(-1.41,.0,.236,.151,.121,.16,"silver")
        # Symbol faces the flagstone walk.
        def heart(k,y):
            a=-2*pi*k/48.
            return (-1.41+.631*sin(a)**3,y,.862+
                    .036*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a)))
        for i in range(48):
            a,b=heart(i,-.12),heart(i+1,-.12)
            d,e=heart(i,.107),heart(i+1,.107)
            p.panel([(-1.41,-.12,.862),a,b],"poppy")
            p.panel([(-1.41,.107,.862),e,d],"poppy")
            p.panel([a,d,e,b],"red")
    obstacle(c,-23.073,-47.78,.666,6.02,MID,1.69)
