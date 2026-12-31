"""Objects at the three entrances to Bamboo Hill. Photo period, approximate."""
from math import sin,cos,tau,pi,hypot
from random import Random

import numpy as np

import dining as d
import glade as g
import trail


def lantern(p,height,small):
    """Individual radial supports under a shallow metal reflector."""
    radius=.337 if small else .439
    z=height-(.437 if small else .513)
    p.frustum(0,0,-.367,.093,.073,1.167,"iron")
    p.cyl(0,0,.754,.081,.083,"rail")
    p.frustum(0,0,.801,.065,.051,z-.744,"rail",12)
    for h in (.192,.857,z-.127):p.cyl(0,0,h,.069,.025,"brushed")
    p.frustum(0,0,z-.063,.061,.142,.116,"iron",18)
    p.frustum(0,0,z+.052,.142,.20,.042,"rail",18)
    p.cyl(0,0,z+.093,.107,.17,"frost")
    p.frustum(0,0,z+.26,.117,.091,.046,"pearl")
    for i in range(8):
        u,v=cos(i*tau/8),sin(i*tau/8)
        p.tube((.095*u,.095*v,z),(.968*radius*u,.968*radius*v,height-.061),
               .014,"iron",6,end=.018)
    p.frustum(0,0,height-.119,.15,radius,.055,"brushed",28)
    p.cyl(0,0,height-.067,radius,.034,"bronze" if small else "rail",28)
    p.frustum(0,0,height-.037,radius,.121,.037,"brass" if small else "cool",28)


def high_post(p,h):
    # Simplified exterior only. The small units and the cabinet have
    # no electrical parts, optics, orientation data or functions.
    p.box(0,0,-.189,.718,.72,.52,"aggregate")
    p.box(0,0,.085,.394,.399,.026,"brushed")
    for a in (-.143,.143):
        for b in (-.143,.143):
            p.cyl(a,b,.098,.025,.043,"rail",6)
    p.frustum(0,0,.091,.109,.092,.737,"pearl",20)
    p.cyl(0,0,.802,.111,.066,"porcelain")
    p.frustum(0,0,.841,.063,.042,h-1.217,"pearl",14)
    box=.726*h
    for z in (box-.131,box+.138):
        p.box(0,-.093,z,.099,.237,.054,"brushed")
    p.box(0,-.198,box,.434,.264,.494,"rail")
    p.box(0,-.337,box,.393,.027,.448,"porcelain")
    p.box(0,-.202,box+.251,.479,.318,.023,"metal")
    p.box(.169,-.357,box-.029,.017,.025,.075,"iron")
    for k in range(3):
        a=k*tau/3.
        f=lambda b:(.096*sin(b),-.359,box+.043+.096*cos(b))
        p.tube(f(a),f(a+tau/3.),.007,"rail",5)
    p.box(0,-.362,box+.056,.012,.011,.075,"iron")
    p.box(0,-.362,box,.014,.011,.014,"iron")
    for i in range(-3,4):p.box(i*.039,-.355,box-.093,.026,.009,.026,"rail")
    p.box(0,0,h-.415,1.074,.077,.076,"metal")
    for j in (-1,0,1):
        rise=.238 if j==1 else .081
        p.cyl(.465*j,0,h-.396,.018,rise,"brushed",9)
        with p.at(.465*j,0,h-.316+rise,.89*j):
            p.box(0,0,0,.156,.238,.142,"porcelain")
            p.box(0,-.022,.066,.165,.312,.023,"metal")
            p.box(0,-.123,-.005,.13,.014,.117,"ink")
            p.tube((0,-.121,0),(0,-.137,0),.048,"pane0",12)


def locker(p,i,w,t,h):
    base=.224 if i!=1 else .146
    p.box(0,0,(base-.447)*.5,w+.144,t+.152,base+.447,"aggregate")
    p.block(-.5*w,.5*w,-t*.5,t*.5,base-.009,h-.011,"cool")
    p.box(0,0,h-.026,w+.054,t+.079,.047,"clad")
    # One or two light panel doors with a louvred lower return.
    n=1 if i==2 else 2
    for k in range(n):
        x=w*((k+.5)/n-.5)
        y=-.5*t
        size=w/n-.038
        p.box(x,y-.005,(h+base)*.5,size,.026,h-base-.081,"metal")
        for j in range(6):
            p.box(x,y-.026,base+.089+j*.025,size*.573,.024,.013,"brushed")
        q=x+(.351 if k%2==0 else -.351)*size
        p.box(q,y-.024,.433*h+.113,.031,.029,.118,"rail")
        p.box(q,y-.047,.433*h+.136,.008,.033,.052,"bronze")
    if i==1:
        p.box(0.,-.5*t-.028,h-.207,.163,.004,.084,"white_tile")
        p.box(0.,-.5*t-.033,h-.211,.086,.008,.021,"red")


def mirror(p,h):
    p.cyl(0,0,-.319,.056,h+.317,"rail",14)
    p.cyl(0,0,h-.317,.078,.482,"brushed")
    p.tube((0,0,h),(0,-.193,h),.073,"iron")
    # A slightly convex metal disk and rolled outer lip. The offline
    # film and WebGL use a fixed finish here, not an extra reflection pass.
    n=60
    def vertex(i,r,y):
        u=i*tau/n
        return r*cos(u),y,r*sin(u)+h
    rings=[(.044,-.043),(.352,-.107),(.493,-.155),(.512,-.225),
           (.487,-.239),(.477,-.207),(.416,-.218),(.269,-.236),(.131,-.249)]
    for (a,b),(x,y),m in zip(rings,rings[1:],
            ("rail","smoke","iron","rail","iron","reflect","reflect","reflect")):
        for j in range(n):
            p.panel([vertex(j,a,b),vertex(j+1,a,b),vertex(j+1,x,y),vertex(j,x,y)],m)
    p.panel([vertex(j,*rings[-1]) for j in range(n)],"reflect")
    for k in range(-16,16):
        a=vertex((k+1)*.612+15,.499,-.173)
        b=vertex(k*.612+15,.499,-.173)
        p.panel([a,b,(b[0],-.315,b[2]),(a[0],-.315,a[2])],"bronze")


def bin_pair(p):
    """Waste separation kiosk with a gap under the shallow rounded cap."""
    for x,sign in ((-.315,"yellow"),(.315,"rear_teal")):
        p.box(x,0,.062,.508,.359,.153,"iron")
        p.box(x,0,.437,.517,.408,.651,"smoke")
        p.box(x,-.203,.437,.488,.048,.624,"cool")
        p.box(x,0,.773,.532,.419,.039,"rail")
        p.box(x,-.013,.789,.451,.307,.014,"ink")
        p.box(x,-.229,.557,.159,.007,.173,"metal")
        for i in range(3):
            u=i*tau/3
            a=(x+.048*sin(u),-.243,.58+.043*cos(u))
            b=(x+.048*sin(u+1.714),-.243,.58+.043*cos(u+1.714))
            p.tube(a,b,.011,sign,6)
            p.box(b[0],b[1],b[2],.026,.013,.026,sign)
        for j in range(2):
            p.box(x,-.237,.507-.015*j,.102-.034*j,.007,.008,"rail")
        for i in range(-6,7):
            for j in range(6):
                p.box(x+i*.027,-.229,.214+.031*j,.006,.004,.009,"iron")
    for x in (-.616,0,.616):p.box(x,0,.531,.054,.427,1.054,"ink")
    p.box(0,0,.512,.137,.408,1.012,"rail")
    for z in (.851,.987):
        for y,r,tone in ((-.221,.056,"brushed"),(-.226,.047,"ink")):
            p.tube((0,y+.014,z),(0,y,z),r,tone,16)
    p.box(0.,0.,1.078,1.336,.508,.049,"metal")
    for j in (-1,1):
        p.tube((-.667,j*.249,1.08),(.667,j*.249,1.08),.023,"brushed",9)


def bin_yellow(p):
    p.frustum(0,0,.003,(.367,.312),(.426,.38),.802,"sun_bin",4,pi/4)
    for i in (-1.,1.):
        p.box(i*.046,-.251,.42,.021,.061,.792,"yellow")
        for j in range(5):
            p.tube((i*.035,-.279,.069+j*.146),(-i*.032,-.279,.216+j*.146),
                   .008,"sun_bin",5)
    p.box(0,0,.821,.651,.561,.052,"sun_bin")
    p.frustum(0,0,.839,(.458,.382),(.392,.327),.054,"bin_lid",4,pi/4)
    p.box(.105,0,.9,.135,.048,.035,"yellow")


def covered(p):
    """Folded, tied red cover at the side of the bins."""
    p.cyl(0.,0.,-.128,.076,.249,"rail",14)
    p.cyl(0.,0.,.078,.119,.044,"iron")
    r=Random(6698)
    folds=[]
    for i,(h,w) in enumerate(((.101,.136),(.154,.156),(.221,.122),(.302,.127),
              (.483,.19),(.641,.226),(.794,.206),(.899,.16),(1.036,.084),(1.079,.023))):
        row=[]
        for j in range(21):
            t=tau*j/21.+h*1.67
            a=w*(1.+.101*sin(t*5.+6.*h)+r.uniform(-.085,.066))
            row.append((a*cos(t)-.048*h*h,a*.836*sin(t),h+.063*a*sin(t+.34*i)))
        if folds:
            for k in range(len(row)):
                p.panel((folds[k-1],folds[k],row[k],row[k-1]),
                        r.choice(("hydrant_red","hydrant_ruby","hydrant_red","hydrant_rose")))
        folds=row
    p.panel(folds,"hydrant_red")
    # Soft reflective band, slanting across the upper part.
    for j in range(22):
        def vertex(i,z):
            # Spiral seam on the front face.
            a=tau*i/22
            return -.024+.219*cos(a),.197*sin(a),z+.057*cos(a)
        p.panel([vertex(j,.694),vertex(j+1,.694),vertex(j+1,.726),vertex(j,.726)],"nickel_band")
        p.tube(vertex(j,.681),vertex(j+1,.681),.009,"hydrant_ruby",5)


def hatch(p,s):
    x,y=69.128,-58.153
    height=trail.station(s.hill_paths["Fork"],x,y)
    with p.at(x,y,height+.007,-.34):
        p.cyl(0,0,-.051,.343,.053,"rail",32)
        p.cyl(0,0,.001,.326,.005,"cinder",36)
        p.cyl(0,0,.005,.304,.004,"rear_tint6",36)
        for i in range(-7,8):
            for j in range(-7,8):
                u,v=i*.039,j*.036
                if hypot(u,v)>.292:continue
                p.box(u,v,.011,.018,.009,.005,"cinder",.65 if (i-j)%2 else -.65)
        for a in (-.191,.191):p.box(a,0,.013,.022,.066,.005,"rail")


def notice(p):
    for s in (-1,1):
        p.cyl(.335*s,0,-.327,.019,1.425,"chrome",8)
    p.box(0,0,.946,.748,.061,.337,"rail")
    p.box(0,-.035,.946,.713,.019,.291,"clinic_plaster")
    p.box(0,-.049,1.029,.706,.013,.106,"lake_rail")
    p.box(0,-.051,.824,.706,.015,.05,"lake_green")
    # Tiny printed areas stay abstract. Avoid fabricated directions or logos.
    for j in range(2):
        p.box(-.048,-.047,.899+j*.035,.42-.16*j,.011,.013,"teal")


def kerb(p,grade):
    # Interrupted by the stair and one service plinth. Split at short
    # stones so that each segment has its own contact with the grade.
    def x(y):return 72.242+.021*(y-165.)
    for start,end,n in ((155.463,163.711,10),(166.136,169.754,5),(170.652,174.524,5)):
        a=np.linspace(start,end,n+1)
        for lo,hi in zip(a,a[1:]):
            y=(lo+hi)*.5
            z=grade(x(y),y)
            p.box(x(y),y,z-.037,.128,hi-lo-.014,.256,
                  "hill_chip7" if y%1.2<.14 else "hill_rim",-.021)


def build(c,s):
    key=c.group(g.STREET,"竹山西坡 · 路灯、设施与转角镜","life","VR 2-11 / 2-12 / 3-10",
                d.world(68.21,46.34),"image-period fittings, estimated")
    grade=g.Grade(s)
    def put(name,x,y,w,t,h,a=0.,datum=None):
        z=grade(x,y) if datum is None else datum
        u,v,k=d.world(x,y,z)
        c.obstacle(key,u,v,w,t,k-.11,h+.117,a+d.ANGLE)
        return c.part(key,name).at(u,v,k,a+d.ANGLE)
    for kind,x,y,h in g.LAMPS:
        post=kind=="post"
        size=.236 if post else .176
        with put(kind,x,y,size,size,h,-.5*pi if post else 0.):
            p=c.part(key,kind)
            if post:high_post(p,h)
            else:lantern(p,h,kind=="path")
    for x,y,h in g.MARKS:
        with put("markers",x,y,.13,.106,h,.117):
            p=c.part(key,"markers")
            p.box(0,0,.5*h-.112,.13,.106,h+.223,"sun_bin")
            p.box(0,0,h-.019,.14,.116,.046,"bin_lid")
    for i,(x,y,w,l,h) in enumerate(g.CASES):
        with put("case",x,y,w+.144,l+.152,h,-.5*pi):
            locker(c.part(key,"case"),i,w,l,h)
    for x,y in g.BOARDS:
        with put("notice",x,y,.746,.093,1.122,-.5*pi):
            notice(c.part(key,"notice"))
    x,y,h=g.MIRROR
    with put("convex",x,y,.146,.121,h+.52,-.037):
        mirror(c.part(key,"convex"),h)
    # Two receptacles and a tied red cover, on one raised bed.
    x,y=g.COATS[0]
    z=grade(x,y)+.061
    a=1.214
    p=c.part(key,"bin_pad")
    with p.at(*d.world(x,y,z),a+d.ANGLE):
        p.box(0,.072,-.094,2.904,1.084,.187,"aggregate")
    for (x,y),name,draw,w,l,h in zip(g.COATS,("double","yellow","wrap"),
            (bin_pair,bin_yellow,covered),(1.33,.65,.449),(.51,.54,.39),(1.1,.88,1.08)):
        angle=a if name!="yellow" else 1.322
        with put(name,x,y,w,l,h,angle,z):
            draw(c.part(key,name))
    from forms import Part
    q=Part(key,"helper",0)
    covered(q)
    p=c.part(key,"spare_wrap")
    for x,y,scale,a in [(58.429,-60.372,.68,.08)]+g.bamboo_edge.RED:
        with put("spare_wrap",x,y,.348,.373,.751,a):
            base=len(p.vertices)
            p.vertices.extend(p.pos(scale*u,scale*v,scale*w) for u,v,w in q.vertices)
            p.faces.extend((ia+base,ib+base,ic+base) for ia,ib,ic in q.faces)
            p.materials.extend(q.materials)
    p=c.part(key,"hatch",1)
    with p.at(d.X,d.Y,d.Z,d.ANGLE):
        hatch(p,s)
    p=c.part(key,"kerb")
    with p.at(d.X,d.Y,d.Z,d.ANGLE):
        kerb(p,grade)
