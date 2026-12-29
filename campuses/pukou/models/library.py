"""Siyuan in local metres. Outer masonry and glazing are separate from
the continuous stair, portal, basement and reading level. See notes/library.md.
"""
from contextlib import ExitStack
from math import pi,cos,sin,ceil,hypot,atan2
from shapely.geometry import Polygon,box
from inscription import title
import siyuan as s
from siyuan import (EAST,H,LINTEL,DEPTH,WIDTH,FOOT,GO,RISE,LEVEL,LAND,LEFT,
                    DOOR,AISLE,CLEAR,FACADE,WING,TAIL)
from library_interior import rooms

KEY="siyuan"
SOFFIT=(9.46,14.89)
WEST=[(-92.2,9.4),(-99.16,16.45),(-99.4,24.27),(-91.69,24.)]
ARCH=(-46.03,-13.46,6.1,24.01)
PLINTH=23.43
REAR=61.86


def barrier(c,x,y,w,d,z,h,yaw=0.):
    c.obstacle(KEY,*s.world(x,y),w,d,s.Z+z,h,yaw+s.ANGLE)


def segment(c,a,b,d,z,h):
    dx=b[0]-a[0]
    dy=b[1]-a[1]
    barrier(c,(a[0]+b[0])/2,(a[1]+b[1])/2,hypot(dx,dy),d,z,h,atan2(dy,dx))


def ruled(p,curve,a,b,d,e,z,h,mat):
    """Closed wall strip bounded by two consistently sampled curves.

    Arc parameter increases to the left, inset increases towards the room.
    Use exactly the same edge coordinates at adjacent window openings.
    """
    u,v,w,t=curve(b,d),curve(a,d),curve(a,e),curve(b,e)
    p.add([(*xy,k)for k in (z,h)for xy in (u,v,w,t)],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def joint(p,curve,a,b,z,h,mat="seam",inset=-.008):
    p.panel([(*curve(i,inset),k)for i,k in [(b,z),(a,z),(a,h),(b,h)]],mat)


def shell(p,f):
    # Flat east pier. Large jointed stone panels interrupted by grey belts.
    p.block(-EAST,0.,0.,.55,-.47,H,"ash1")
    bands=[(.04,.47),(4.52,5.29),(8.61,9.49),(13.53,14.39),
           (LINTEL,s.LOW),(s.TOP,22.89),(24.11,H)]
    last=0.
    for lo,hi in bands:
        p.block(-EAST,0.,-.024,.004,lo,hi,"cool")
        n=max(1,round((lo-last)/.66))
        for j in range(n+1):
            z=last+(lo-last)*j/n
            f.wall(-EAST/2,-.028,z,EAST,.026,"seam")
        f.wall(-EAST/2,-.031,hi,EAST,.029,"seam")
        last=hi
    for j in range(1,11):
        f.wall(-EAST+j*EAST/11,-.029,H/2,.021,H,"seam")
    title(f)
    for j in range(5):
        # Discreet fittings behind individual letters.
        z=s.FIRST-j*s.PITCH
        for dx in (-.2,.2):f.tube((-s.NAME+dx,.01,z),(-s.NAME+dx,-.065,z),.063,"bronze",7)
    # Lintel around the whole arc. Machine-cut, recessed window lights.
    edges=[0.]
    for i,u in enumerate(s.SLOTS):
        if i:edges.append(u-s.STEP/2.)
        edges.extend([u-.209,u+.209])
    edges.append(s.END)
    for j,(a,b) in enumerate(zip(edges,edges[1:])):
        def wall(d,e,z,h,mat):ruled(p,s.facade,a,b,d,e,z,h,mat)
        wall(0.,.57,LINTEL,s.LOW,"cool")
        wall(0.,.57,s.TOP,22.89,"cool")
        wall(0.,.57,22.89,24.11,"ash2")
        wall(0.,.57,24.11,H,"cool")
        for z in (LINTEL+.061,s.LOW,s.TOP,22.89,24.11):
            joint(f,s.facade,a,b,z-.014,z+.014,"smoke")
        if j%3==1:
            wall(.265,.319,s.LOW,s.TOP,"pane1" if j%4 else "pane2")
            for z in (s.LOW+.06,s.LOW+.79,s.TOP-.69,s.TOP-.04):
                ruled(f,s.facade,a,b,.196,.266,z-.029,z+.029,"iron")
            for u in (a,b-.024):
                ruled(f,s.facade,u,u+.024,.175,.277,s.LOW,s.TOP,"rail")
        else:
            wall(0.,.57,s.LOW,s.TOP,"ash3")
            for k in range(1,5):
                z=s.LOW+k*(s.TOP-s.LOW)/5
                joint(f,s.facade,a,b,z-.014,z+.014)
        if j%3!=1:
            joint(f,s.facade,a,a+.026,LINTEL,H,"seam",-.011)
        else:
            joint(f,s.facade,a,a+.026,s.TOP,H)
            joint(f,s.facade,a,a+.026,LINTEL,s.LOW)


def flank(c,p,f):
    # Lower four tiers curve before the upper one. Each window actually
    # penetrates the wall. Glazing is set behind the outer edge.
    floors=[(.76,5.26),(6.,9.56),(10.35,13.69),(14.57,LINTEL)]
    for j in range(s.BAYS):
        spans=[j-.5,j-.238,j+.238,j+.5]
        for k,(a,b) in enumerate(zip(spans,spans[1:])):
            def wall(d,e,z,h,mat):ruled(p,s.reading,a,b,d,e,z,h,mat)
            z=-.86
            for level,(lo,hi) in enumerate(floors):
                wall(0.,.63,z,lo,"cool" if level else "stone")
                joint(f,s.reading,a,b,lo-.031,lo,"smoke")
                z=hi
                if k==1:
                    wall(.45,.495,lo,hi,"pane"+str(1+(j*11+level*5)%3))
                    for u in (lo+.17,lo+.96,hi-1.05,hi-.08):
                        ruled(f,s.reading,a,b,.377,.463,u-.027,u+.027,"rail")
                    ruled(f,s.reading,j-.012,j+.012,.391,.467,lo,hi,"iron")
                    for u in (lo+.44,lo+.75,lo+1.06):
                        joint(f,s.reading,a,b,u,u+.036,"metal",.15)
                else:
                    wall(0.,.63,lo,hi,"ash1" if (j+k)%3 else "ash2")
                    for i in range(1,5):
                        h=lo+(hi-lo)*i/5
                        joint(f,s.reading,a,b,h-.009,h+.009)
            if k==0:joint(f,s.reading,a,a+.007,0.,LINTEL)
        segment(c,s.reading(j-.5,.285),s.reading(j+.5,.285),.67,-.53,LINTEL+.53)
    start=s.reading(-.5)
    # Close both cheeks between the curved reading rooms and the portico.
    p.prism([start,(LEFT,10.75),(LEFT,11.46),s.reading(-.5,.68)],-.6,LINTEL,"stone")
    segment(c,start,(LEFT,11.05),.77,-.48,LINTEL+.48)
    end=s.reading(s.BAYS-.5)
    p.prism([end,s.reading(s.BAYS-.5,.66),(-105.52,34.26),(-106.34,34.26)],
            -.71,LINTEL,"ash2")
    segment(c,end,(-106.04,34.18),.72,-.65,LINTEL+.65)
    # North-west service shaft and northwest return.
    p.block(-WIDTH,-105.48,s.RADIUS-.14,DEPTH,-.79,H,"stone")
    p.block(-WIDTH,-95.82,49.8,DEPTH,-.77,H,"clad")
    barrier(c,-(WIDTH+105.48)/2,(s.RADIUS-.14+DEPTH)/2,WIDTH-105.48,DEPTH-s.RADIUS+.14,-.79,H+.79)
    barrier(c,-102.5,56.03,13.41,12.45,-.74,H+.74)
    for j in range(5):
        z=.54+j*4.49
        with f.at(-WIDTH-.012,0,0,-pi/2):
            for u in (38.3,42.56,46.82,52.2,55.84,59.48):
                f.wall(-u,0,z+1.65,1.81,3.15,"pane1")
                f.box(-u,-.07,z+2.21,1.804,.171,.078,"rail")
                f.box(-u,-.07,z+1.65,.083,.16,3.14,"rail")
            f.box(-47.9,-.031,z-.17,28.41,.14,.36,"cool")

def elevation(p,f,x,y,angle,length,n,*,low=-.55,high=H,levels=None,back=False,wide=False):
    """Window heads, sill beams, jambs and recessed glass in a local plane."""
    if levels is None:
        levels=[(.61,4.59),(5.64,9.01),(9.94,13.34),(14.26,17.62),(18.53,22.02)]
    with p.at(x,y,0,angle),f.at(x,y,0,angle):
        z=low
        for k,(lo,hi) in enumerate(levels):
            p.block(0,length,0,.59,z,lo,"cool" if not wide else "slate")
            z=hi
        if high>z:p.block(0,length,0,.59,z,high,"clad" if not wide else "cool")
        w=length/n
        width=w*(.791 if wide else .635 if back else .512)
        for i in range(n):
            u=(i+.5)*w
            for dx in (-1,1):
                p.box(u+dx*(width+w)/4,.294,(high+low)/2,
                      (w-width)/2,.608,high-low,"stone" if not wide else "smoke")
            for k,(lo,hi) in enumerate(levels):
                mat="pane"+str(1+(k*3+i*11)%4)
                if back and k==1 and 1.<u<48.:
                    p.wall(u,.382,(lo+hi)/2,width,hi-lo,"curtain")
                else:
                    p.box(u,.418,(lo+hi)/2,width,.078,hi-lo,mat)
                f.box(u,.301,(lo+hi)/2,.058,.21,hi-lo,"rail")
                for h in (lo+.29,lo+.96,hi-.94):
                    f.box(u,.319,h,width,.168,.068,"iron" if wide else "rail")
                if wide:
                    f.box(u+.27*width,.232,(lo+hi)/2,.064,.184,hi-lo,"rail")
                    f.box(u,.284,hi-.26,width-.07,.137,.40,"ash3")
                elif k<4:
                    f.box(u,.008,lo+.571,width,.17,.873,"cool" if back else "ash1")
                    f.box(u,-.018,lo+.996,width,.088,.064,"rail")
            f.wall(u+w/2,-.022,high/2,.027,high,"seam")
        if high>23.:
            p.block(0,length,-.061,.61,22.,22.91,"cool")
            p.block(0,length,-.073,.64,24.14,high,"cool")
            for i in range(n*2):
                f.wall((i+.5)*length/(n*2),-.019,23.5,.022,1.25,"smoke")


def conditioner(p,x,y,z,angle=0.,double=False):
    """Wall unit, two fans for the taller towers."""
    h=1.41 if double else .74
    with p.at(x,y,z,angle):
        p.box(0,0,h/2,.965,.462,h,"ash2")
        for k in range(2 if double else 1):
            v=.355+k*.676
            p.tube((-.09,-.228,v),(-.09,-.272,v),.292,"iron",14)
            p.tube((-.09,-.274,v),(-.09,-.291,v),.087,"metal",9)
            for i in range(7):
                d=(i-3)*.075
                p.box(-.09,-.293,v+d,2*(.287**2-d*d)**.5,.027,.024,"metal")
        for side in (-1,1):
            p.box(side*.347,.111,-.03,.097,.82,.084,"rail")
            p.box(side*.347,.431,.21,.097,.109,.561,"rail")


def elevations(c,p,f):
    # East trunk, south annex, rear row and two sides of the stair.
    elevation(p,f,0.,0.,pi/2,DEPTH,17)
    barrier(c,-.32,DEPTH/2,.727,DEPTH,-.54,H+.54)
    elevation(p,f,0.,DEPTH,pi,95.82,27,back=True)
    barrier(c,-47.91,DEPTH-.31,95.82,.64,-.68,H+.68)
    barrier(c,-EAST/2,.245,EAST,.49,-.69,H+.69)
    p.block(-EAST,-EAST+.54,.41,5.92,-.34,LINTEL,"ash2")
    barrier(c,-EAST+.28,DOOR/2,.62,DOOR,-.44,LINTEL+.44)
    levels=[(5.504,9.051),(9.92,13.323),(14.228,LINTEL)]
    elevation(p,f,-EAST,DOOR,-pi/2,DOOR-5.89,9,high=LINTEL,levels=levels)
    elevation(p,f,LEFT,10.74,pi/2,DOOR-10.74,7,high=LINTEL,levels=levels)
    barrier(c,LEFT-.298,(DOOR+10.74)*.5,.628,DOOR-10.74,-.48,LINTEL+.48)
    # The blind zone below the first side windows meets the apron at a
    # half-level. The upper solid return does not obstruct the foyer.
    p.block(LEFT-.52,LEFT+.016,10.75,DOOR,LINTEL,PLINTH,"cool")
    p.block(-EAST,-EAST+.57,.58,DOOR,LINTEL,PLINTH,"ash2")
    for u in (2.17,5.68,9.16,12.81,16.5,20.14,31.09,34.7,38.22,42.19,45.66,49.47):
        for i,h in enumerate((.67,5.7,10.4,14.39,18.61)):
            if u>FACADE and i<3 or int(u*9+i)%4:continue
            conditioner(f,.45,u,h,pi/2)
    for u in (7.,10.42,13.77,28.3,32.09,35.18,42.04,48.82,52.23,73.96,84.25):
        conditioner(f,-u,DEPTH+.33,10.21 if int(u)%2 else 14.47,pi)
    # East annex. The 1-09 image constrains its front and two-storey grid.
    bays=[(.44,4.26),(5.21,9.46)]
    elevation(p,f,.34,FACADE,0.,WING-.34,5,high=11.22,levels=bays,wide=True)
    elevation(p,f,WING,FACADE,pi/2,TAIL-FACADE,11,high=11.22,levels=bays,wide=True)
    elevation(p,f,WING,TAIL,pi,WING,5,high=11.22,levels=bays,wide=True)
    barrier(c,WING/2,(FACADE+TAIL)/2,WING,TAIL-FACADE,-.58,11.84)
    p.block(0.,WING,FACADE,TAIL,10.24,10.79,"smoke")
    for j in range(20):
        p.box((j+.5)*WING/20,(FACADE+TAIL)/2,10.844,.055,TAIL-FACADE-.81,.115,"rail")
    for i in range(10):conditioner(f,.623,18.72+i*4.1,10.82,pi/2)
    for x,z in [(2.,5.31),(9.46,5.29),(9.46,.22),(12.91,.22)]:
        conditioner(f,x,FACADE-.391,z,0.,True)
    p.block(.11,6.61,FACADE-1.41,FACADE+.02,4.06,4.37,"cool")
    p.block(.01,.72,FACADE-.78,FACADE+.65,-.34,10.48,"smoke")
    # Low service ramp, parapet and steps to doors. Operational state unknown.
    y=FACADE-2.82
    for j in range(4):
        p.block(.66,3.03,y+j*.37,y+(j+1)*.37,-.11,.138*(j+1),"stair")
    p.block(.66,3.21,y+1.48,FACADE+.21,-.11,.552,"stair")
    u=FACADE-1.28
    p.add([(x,w,h)for h0 in (-.16,.552)for x,w in
           [(3.21,u),(6.91,u),(6.91,FACADE),(3.21,FACADE)]
           for h in [h0 if h0<0 or x==3.21 else .025]],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"concrete")
    f.tube((.81,u,1.495),(3.21,u,1.495),.048,"metal",9)
    f.tube((3.21,u,1.495),(6.91,u,.956),.048,"metal",9)
    for x in (.81,2.,3.21,4.65,6.91):
        v=.552-max(0.,x-3.21)*.1424
        f.cyl(x,u,v,.038,.95,"metal",8)
    barrier(c,3.775,FACADE-1.419,6.47,2.86,-.12,1.72)

def plate():
    # South end of the overhang runs tangent to the curved panels.
    west=[s.facade(s.BEND+(s.END-s.BEND)*i/85) for i in range(86)]
    return Polygon([(0,.01),*west,(-WIDTH,s.RADIUS),(-WIDTH,DEPTH),(0,DEPTH)])


def slabs(p,f):
    x1,x2,y1,y2=ARCH
    shape=plate()
    well=Polygon(WEST)
    # Well above the four lower storeys. No opaque sheet beneath the raised
    # arch. A smaller opening at the soffit leads up into the whole plenum.
    p.prism(shape.difference(well).difference(box(x1,y1,x2,y2)),PLINTH-.41,PLINTH,"tar")
    p.prism(shape.difference(well).difference(box(x1,SOFFIT[0],x2,SOFFIT[1])),
            LINTEL,LINTEL+.35,"porcelain")
    for a,b in zip(WEST,WEST[1:]+WEST[:1]):
        p.girder(a,b,LEVEL-.12,PLINTH+.51,.253,"stone")
        p.girder(a,b,PLINTH+.51,PLINTH+.601,.303,"iron")
    p.girder((-96.27,13.48),(-96.3,24.04),LEVEL+.15,PLINTH-2.35,.221,"seam")
    # Four floors in the deep wings. The lobby at reading level is open.
    edge=[s.reading(-.5+i*.5,.53) for i in range(s.BAYS*2+1)]
    plan=Polygon([(-.51,.53),(-EAST+.38,.53),(-EAST+.38,DOOR+.26),
                  (LEFT-.37,DOOR+.26),(LEFT-.37,11.32),*edge,(-105.83,34.42),
                  (-105.83,DEPTH-.54),(-.51,DEPTH-.54)])
    for z in (0.,LEVEL,9.564,13.82):
        layer=plan if z<=LEVEL else plan.difference(well)
        p.prism(layer,z-.26,z,"concrete" if not z else "ash2")
    # Occupied roof excluded. Join wall tops over the rear glazing.
    p.block(-105.58,-.44,DEPTH-.71,DEPTH-.29,22.,H,"cool")
    # Soffit lighting and cladding on the two sides of the transverse light.
    for i in range(31):
        x=-EAST-i*1.14
        for a,b in ((.42,SOFFIT[0]),(SOFFIT[1],DOOR)):
            f.box(x,(a+b)/2,LINTEL-.006,.014,b-a,.012,"seam")
    for j in range(19):
        y=.33+j*1.625
        if SOFFIT[0]-.21<y<SOFFIT[1]+.21:continue
        f.box(-31.,y,LINTEL-.013,35.5,.017,.015,"seam")
        if j%2:continue
        for i in range(9):
            x=-15.21-3.421*i
            f.cyl(x,y+.45,LINTEL-.047,.153,.045,"smoke",12)
            f.cyl(x,y+.45,LINTEL-.056,.096,.023,"beam",12)
    for y in SOFFIT:
        f.box((x1+x2)/2,y,LINTEL-.076,x2-x1,.137,.157,"rail")
    for i in range(21):
        x=x1+(x2-x1)*i/20
        f.box(x,sum(SOFFIT)/2,LINTEL+.169,.09,SOFFIT[1]-SOFFIT[0],.334,"metal")
    for a,b in zip(SOFFIT,SOFFIT[1:]):
        for j in range(5):
            f.box((x1+x2)/2,a+(b-a)*j/4,LINTEL+.153,x2-x1,.073,.113,"brushed")
    # West lightwell parapet and underside of the lower portico.
    for i in range(5):
        p.box(-30.67,DOOR-3.51+.853*i,13.98,34.46,.866,.46,"ash2")
    p.block(LEFT,-EAST,DOOR-3.91,DOOR-.15,14.19,LINTEL+.04,"stone")


def canopy(p,f):
    x1,x2,y1,y2=ARCH
    def arc(t):
        return y1+(y2-y1)*t,PLINTH+.8+5.26*t*(1.-t)
    # Roll-formed, slightly convex sheet with sides and diagonal end panes.
    # The soffit opening and its roof glazing each admit light.
    for j in range(16):
        y,z=arc(j/16)
        v,h=arc((j+1)/16)
        p.panel([(x1,y,z),(x2,y,z),(x2,v,h),(x1,v,h)],"curtain")
        for side,x in ((1,x2),(-1,x1)):
            q=[(x,y,PLINTH),(x,v,PLINTH),(x,v,h),(x,y,z)]
            p.panel(q if side>0 else q[::-1],"sky_glass")
            f.box(x,y,(PLINTH+z)/2,.096,.081,z-PLINTH,"rail")
        f.box((x1+x2)/2,y,z+.027,x2-x1,.059,.056,"brushed")
        for i in range(21):
            x=x1+(x2-x1)*i/20
            f.tube((x,y,z+.015),(x,v,h+.015),.048,"brushed",7)
    for y in (y1,y2):
        for i in range(20):
            x=x1+(i+.5)*(x2-x1)/20
            p.box(x,y,PLINTH+.42,1.36,.14,.87,"ash2")
            p.box(x,y,PLINTH+.11,1.59,.17,.23,"smoke")
    # West strip and narrow east-west strip in front of the mechanical bays.
    for x,y,w,d,h in [(-72.63,5.29,21.43,3.73,.93),(-49.19,15.56,6.13,12.86,.91),
                      (-55.16,44.71,80.37,5.53,.54)]:
        p.box(x,y,PLINTH+h/2,w,d,h,"rail")
        p.box(x,y,PLINTH+h,w+.05,d+.05,.09,"clerestory")
        for i in range(ceil(w)+1):
            f.box(x+w*(i/ceil(w)-.5),y,PLINTH+h+.07,.043,d,.061,"seam")
        for i in range(ceil(d)+1):
            f.box(x,y+d*(i/ceil(d)-.5),PLINTH+h+.07,w,.04,.063,"seam")
    p.box(-72.54,31.64,PLINTH+.52,23.7,15.88,1.04,"smoke")
    for j in range(7):
        for i in range(6):
            x=-82.695+3.387*j
            y=25.04+2.644*i
            p.box(x,y,PLINTH+1.065,3.339,2.59,.122,("slate","smoke","seam")[(i*i+j*7)%3])
            if (3*i+4*j)%6==0:
                f.oval(x,y,PLINTH+1.126,1.117,.632,.01,"shade",7,3)
    for y in (23.84,39.44):p.box(-72.56,y,PLINTH+1.16,24.19,.18,.44,"rail")
    # Lower service trench behind the north baffle, condenser fans,
    # independent supports and insulated conduits.
    for y in (47.82,61.93):
        p.box(-56.8,y,PLINTH+.91,82.46,.293,1.85,"stone")
        p.box(-56.8,y,PLINTH+1.91,82.52,.44,.187,"rail")
    for i in range(7):
        x=-91.52+10.89*i
        for j in range(3):
            u=x+2.21*j
            p.box(u,55.55,PLINTH+.78,1.96,2.26,1.56,"clad")
            for dy in (-.49,.49):
                f.cyl(u,55.55+dy,PLINTH+1.55,.481,.033,"iron",15)
                f.cyl(u,55.55+dy,PLINTH+1.58,.135,.061,"metal",10)
                for k in range(3):
                    f.box(u,55.55+dy,PLINTH+1.596,.894,.057,.024,"rail",k*pi/3)
        for dx in (0,.33):
            f.tube((x+dx,54.56,PLINTH+.68),(x+dx,49.19,PLINTH+.68),.112,"bronze",7)
    for y in (19.03,21.19,41.12,49.19,50.81):
        for j in range(3):
            x=-54.15 if y<21 else -22.71
            f.tube((-90.11,y+.28*j,PLINTH+.673),(x,y+.28*j,PLINTH+.673),.115,
                   ("copper","bronze","rail")[j],7)
        for i in range(ceil((90+x)/2.95)):
            f.box(-90.+2.95*i,y+.28,PLINTH+.275,.139,1.18,.55,"iron")
    for x in (-89.84,-57.38,-18.14):
        y=15.34 if x<-50 else 26.04
        for j in range(2):
            f.tube((x+.233*j,y,PLINTH+.568),(x+.233*j,47.69,PLINTH+.568),.105,"bronze",7)
        for i in range(ceil((47.6-y)/2.91)):
            f.box(x+.117,y+2.91*i,PLINTH+.231,.721,.161,.462,"iron")
    for x,y in [(-49.,5.01),(-55.,9.62),(-80.91,11.7),(-64.,8.93),(-55.,32.6),
                (-23.,30.83),(-22.,32.39),(-23.18,41.83),(-45.96,37.14)]:
        conditioner(f,x,y,PLINTH+.08,pi/2)

def apron(c,p,f,court):
    # The west side of the first flight fans out in plan. Separate nosings,
    # landings and short converging parapets follow the actual tread cuts.
    court.block(-82.39,-12.54,-32.8,FOOT,-.46,0.,"plaza2")
    # A separate foundation fills the open gap below the curved reading rooms.
    outline=[(-82.39,FOOT),(-82.39,1.864),(-78.65,.77),(-67.,.71),(-61.,2.59),
             (-50.34,11.25),(LEFT,11.08),(LEFT,DOOR+.29),(-EAST,DOOR+.29),(-EAST,FOOT)]
    p.prism(outline,-.24,0.,"plaza2")
    for v,base,n in s.FLIGHTS:
        for j in range(n):
            y=v+j*GO
            h=(base+j+1)*RISE
            a,b=s.margin(y),s.margin(y+GO)
            foot=[(a,y),(-EAST,y),(-EAST,y+GO),(b,y+GO)]
            p.prism(foot,-.14,h,"stair" if j%3 else "plaza2")
            f.wall((-EAST+a)*.5,y-.003,h-RISE*.51,-EAST-a,RISE-.006,"aggregate")
            f.wall((-EAST+a)*.5,y-.007,h-.031,-EAST-a,.039,"light_walk")
            f.wall((-EAST+a)*.5,y-.008,h-.063,-EAST-a,.015,"socle")
            f.top((-EAST+a)*.5,y+.062,h+.0017,-EAST-a-.3,.027,"smoke")
            f.top((-EAST+a)*.5,y+.113,h+.0017,-EAST-a-.3,.011,"socle")
            for x in (-46.19,-42.07,-38.2,-34.49,-30.685,-26.89,-23.1,-19.297,-15.494):
                f.top(x,y+GO/2,h+.0018,.014,GO,"weatherbar")
        y=v+n*GO
        stop=DOOR+.33 if base==25 else s.FLIGHTS[1 if base==0 else 2][0]
        edges=[y]+[u for u in (s.EDGE[2],s.FY) if y<u<stop]+[stop]
        for lo,hi in zip(edges,edges[1:]):
            a,b=s.margin(lo),s.margin(hi)
            p.prism([(a,lo),(-EAST,lo),(-EAST,hi),(b,hi)],-.14,h,"light_walk")
            for i in range(20):
                f.top(-46.72+i*1.7,(lo+hi)/2,h+.002,.017,hi-lo,"weatherbar")
            for i in range(1,ceil((hi-lo)/1.38)):
                f.top((LEFT-EAST)*.5,lo+i*1.38,h+.002,-EAST-LEFT,.021,"weatherbar")
    # The short return at the second landing keeps a walker above the
    # side area. Guardrails along the cordoned east bay are individual rods.
    for a,b in ((FOOT,FOOT+15*GO),(FOOT+15*GO,s.EDGE[2]),(s.EDGE[2],s.FY),
                (s.FY,s.FLIGHTS[1][0]+10*GO),(s.FLIGHTS[1][0]+10*GO,s.FLIGHTS[2][0]),
                (s.FLIGHTS[2][0],LAND)):
        x,u=s.margin(a),s.margin(b)
        z,h=s.rise(a)+.903,s.rise(b)+.903
        w=.362
        p.add([(l,y,n)for low in (True,False)for l,y,t in
               [(x-w,a,z),(x,a,z),(u,b,h),(u-w,b,h)]for n in (-.12 if low else t,)],
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"clad")
        f.tube((x-w/2,a,z),(u-w/2,b,h),.224,"stone",4)
        segment(c,(x-w*.5,a),(u-w*.5,b),.398,-.2,max(h,z)+.23)
        for j in range(ceil(hypot(b-a,u-x)/1.15)):
            t=j/ceil(hypot(b-a,u-x)/1.15)
            f.cyl(x+(u-x)*t,a+(b-a)*t,z+(h-z)*t-.88,.014,.881,"slate",6)
    for i in range(4):
        y=5.61+i*2.49
        z=s.rise(y)
        f.cyl(-13.902,y,z-.07,.039,1.061,"metal",8)
        if i:
            f.tube((-13.902,y-2.49,s.rise(y-2.49)+.99),(-13.902,y,z+.99),.05,"metal",9)
    for y in (.97,10.42):
        z=s.rise(y)
        for j in range(5):f.cyl(-18.19+j*1.12,y,z-.091,.036,1.067,"rail",8)
        for h in (.43,.974):
            f.tube((-18.19,y,z+h),(-13.71,y,z+h),.041,"rail",9)
        f.box(-15.86,y-.067,z+.706,1.32,.049,.447,"white")
        f.box(-15.86,y-.089,z+.858,1.29,.028,.091,"red")
        barrier(c,-15.95,y,4.61,.107,z-.084,1.06)
    # The actual joint at each pier is found by its intersection with the
    # solid stair blocks. No duplicate column or foundation on the upper step.
    for x in s.POSTS:
        p.cyl(x,s.FRONT,-.23,s.R,LINTEL+.23,"ash2",48)
        barrier(c,x,s.FRONT,2*s.R,2*s.R,-.16,LINTEL+.16)
        for i in range(22):
            h=LINTEL-.76*i
            f.cyl(x,s.FRONT,h-.012,s.R+.005,.019,"dryjoint",48)
        p.block(x-s.FIN/2,x+s.FIN/2,s.FY,9.89,-.16,LINTEL+.03,"clad")
        barrier(c,x,(s.FY+9.89)/2,s.FIN,9.89-s.FY,-.27,LINTEL+.27)
        for i in range(20):
            h=LINTEL-i*.78
            f.wall(x,s.FY-.004,h,s.FIN,.015,"seam")
            for side in (-1,1):
                f.box(x+side*s.FIN*.5,(s.FY+9.89)/2,h,.012,9.89-s.FY,.014,"seam")
    # Directory at the upper landing. No speculative official lettering.
    for i in range(2):
        x=-43.57+2.952*i
        p.box(x,18.83,LEVEL+1.219,2.83,.167,2.13,"oxblood")
        f.wall(x,18.733,LEVEL+1.113,2.65,1.752,"cloth")
        f.box(x,18.83,LEVEL+.083,2.887,.525,.224,"rail")
        for j in range(6):
            f.wall(x,18.717,LEVEL+1.799-.24*j,2.28,.018,"weatherbar")
    barrier(c,-42.09,18.83,5.98,.49,LEVEL,2.35)
    # Plaza paving. The bold doubled bands stay on the pavers.
    f=court
    for i in range(55):
        f.top(-81.47+i*1.25,-17.322,.002,.014,30.91,"granite")
    for i in range(30):
        f.top(-47.5,-32.15+i*1.028,.002,69.64,.018,"granite")
    for x in (-79.44,-67.17,-54.59,-42.31,-30.51,-19.02):
        for d in (-.16,.16):
            f.top(x+d,-17.315,.006,.138,30.956,"socle")
    for y in (-31.68,-19.41,-7.71):
        for d in (-.16,.16):
            f.top(-47.5,y+d,.0069,69.71,.144,"socle")
        for i in range(146):
            f.top(-82.08+i*.477,y,.007,.035,.21,"bronze")


def yard(c,p,f):
    # Temporary service and parking layout from the east station, excluding
    # the turn at the annex. No parking designation is implied.
    p.block(-.01,18.42,-29.03,FACADE,-.37,0.,"concrete")
    p.block(18.42,20.49,-29.03,TAIL,-.45,-.03,"plaza2")
    for j in range(16):
        f.top(.61+j*1.138,-6.13,.002,.015,45.394,"smoke")
    for j in range(45):
        f.top(9.21,-28.48+j*1.011,.002,18.42,.014,"smoke")
    for x in (.59,6.22,12.38,18.04):
        f.top(x,-10.13,.005,.113,36.33,"white")
    f.top(9.17,-6.379,.006,.291,44.974,"iron")
    for i in range(15):
        y=8.04-2.57*i
        for x in (3.42,15.22):
            f.top(x,y,.006,5.766,.102,"white")
    for x in (1.48,9.05,17.93):
        f.top(x,11.54,.009,.126,6.32,"court_yellow")
    for y in (8.44,14.63):f.top(9.704,y,.009,16.57,.129,"court_yellow")
    for x,u in [(1.48,9.05),(9.05,17.93)]:
        for a,b in ((8.44,14.63),(14.63,8.44)):
            f.girder((x,a),(u,b),.002,.012,.119,"court_yellow")
    for j in range(4):
        x,y=6.11,8.14-j*2.575
        p.box(x,y,.041,.412,.412,.082,"bronze")
        p.frustum(x,y,.081,.177,.046,.62,"poppy",10)
        p.frustum(x,y,.356,.125,.087,.162,"chalk",10)
        if j:f.tube((x,y,.525),(x,y+2.575,.525),.017,"red",5)
    barrier(c,6.11,4.28,.31,8.15,0.,.74)
    p.block(-12.54,0.,-29.37,-.015,-.231,-.029,"turf1")
    for a in (-12.54,-.028):
        p.box(a,-14.69,.024,.16,29.36,.15,"cinder")
    for x,y in ((-3.47,-3.57),(-7.69,-4.51),(-10.87,-4.29),(-7.36,-9.12)):
        p.cyl(x,y,-.031,.83,.059,"soil",16)

def cameras(c):
    def cam(name,title,eye,aim,lens=24.,ortho=None):
        c.camera("Library"+name,"思源 · "+title,s.world(*eye),s.world(*aim),lens,ortho)
    cam("","字墙与柱廊",(-6.12,-32.36,1.665),(-24.27,2.,12.83),19.6)
    cam("Eye","广场望入口",(-27.35,-31.389,1.61),(-25.22,0.,10.81),19.2)
    cam("Court","东附楼", (10.96,-8.041,1.68),(8.71,16.52,5.313),24.)
    cam("East","东立面",(44.,-28.,21.6),(-9.77,24.2,10.42),26.)
    cam("West","西侧弧面",(-49.37,-23.78,1.669),(-72.51,4.55,9.5),25.)
    cam("Turn","弧面转角",(-117.18,-18.06,20.3),(-87.3,12.16,12.142),27.2)
    cam("Roof","采光顶",(-134.,-52.,80.),(-49.4,29.,16.11),32.)
    cam("North","后墙推定",(-84.31,88.33,5.84),(-49.,62.3,9.51),20.)
    cam("Steps","平台上望",(AISLE,4.636,s.rise(4.636)+1.66),(-26.49,22.,10.8),19.)
    cam("Glass","采光井",(-33.76,6.01,s.rise(6.01)+1.66),(-27.05,12.6,18.21),19.)
    cam("Doors","门厅界面推定",(AISLE,18.1,LEVEL+1.66),(AISLE-.86,30.,LEVEL+2.73),22.)
    cam("Porch","三柱间回望",(-26.61,20.2,LEVEL+1.66),(-23.,-6.,4.69),19.)
    cam("Inside","借阅区推定",(-25.592,32.11,LEVEL+1.66),(-32.4,34.355,LEVEL+1.29),21.)
    cam("Read","阅览室推定",(-24.578,40.174,LEVEL+1.66),(-33.6,49.16,LEVEL+1.18),22.)
    cam("Stacks","书架推定",(-39.425,40.192,LEVEL+1.62),(-39.512,36.512,LEVEL+1.25),20.)
    cam("Class","改作教室推定",(-14.32,58.51,LEVEL+1.66),(-11.585,42.093,LEVEL+1.46),20.)
    cam("Desk","课桌与过道推定",(-8.711,54.714,LEVEL+1.48),(-11.161,49.32,LEVEL+1.091),24.)
    for k,title,eye,target,w in (
            ("Ortho","南立面",(-46.,-96.),(-46.,.12),144.),
            ("BackOrtho","北立面推定",(-46.,168.),(-46.,50.),144.),
            ("SideOrtho","西立面推定",(-203.,30.),(-67.,30.),92.),
            ("EastOrtho","东立面推定",(112.,30.),(-3.,30.),92.)):
        cam(k,title,(*eye,12.18),(*target,12.18),ortho=w)


def library(c,site):
    c.group(KEY,"思源图书馆",ref="w89782158 · VR 1-09 / 1-19 / 3-12 / 3-05",
            xy=s.world(-55.,32.))
    def part(name,detail=0):
        p=c.part(KEY,name,detail)
        return stack.enter_context(p.at(s.X,s.Y,s.Z,s.ANGLE))
    with ExitStack() as stack:
        shell(part("slot_band"),part("joints",1))
        flank(c,part("arcade"),part("mullions",1))
        elevations(c,part("elevations"),part("outer_trim",1))
        slabs(part("sections"),part("soffit",1))
        canopy(part("skylights"),part("plant",1))
        apron(c,part("stairs"),part("nosings",1),part("court"))
        yard(c,part("parking"),part("paving",1))
        rooms(c,part("interior"),part("fitout",1),barrier)
    c.glazing(KEY)
    site.free(*s.world(-43.,12.),136.,91.,s.ANGLE)
    cameras(c)
