"""South elevation and double stair of Zhou Yiqing Hall, Pukou.

Photo-based proportions. Door hardware, joints, palettes, lighting and
landscape planting details are estimates. No photographic texture atlases.
"""
from math import sin,cos,pi
from random import Random

from details import sign
from forecourt import (GLASS,WEST,HEIGHT,SOFFIT,OFFSET,GLASS_TOP,PIER,TITLE,
                       APRON,LANDING,GROUND,FLIGHTS,LOWER,UPPER)

LEFT=-GLASS-WEST
RIGHT=LEFT+50.60


def cladding(c,key):
    """Silver stone flanks and darker header courses every fourth panel."""
    shell=c.part(key,"shell")
    stone=c.part(key,"stonework",1)
    fa=c.part(key,"panelwork")
    for x0,x1,count in ((LEFT,-GLASS,7),(GLASS,RIGHT,21)):
        mid=(x0+x1)*.5
        width=x1-x0
        shell.block(x0,x1,-OFFSET+.075,.08,SOFFIT+.03,HEIGHT-.102,"cool")
        fa.box(mid,-OFFSET+.072,(HEIGHT+SOFFIT)*.5,width,.069,HEIGHT-SOFFIT-.072,"weatherbar")
        # Panelling in 4 lifts, around a narrow inverted channel between
        # them. Side returns in 1-18_f are distinctly visible.
        for j in range(16):
            panel=(HEIGHT-SOFFIT-.09)/16
            base=SOFFIT+.028+j*panel
            band=j in (3,7,11)
            for k in range(count):
                x=x0+(k+.5)*width/count
                tint=("ash3","ash2","ash1","ash2","ash1","ash3","ash2")[(j*5+k*9+j*k)%7]
                stone.box(x,-OFFSET+.024,base+panel*.5,width/count-.015,.048,
                          panel-.014,tint)
                if band:
                    stone.box(x,-OFFSET-.009,base+panel-.13,width/count-.017,.023,.205,"cool")
                    stone.box(x,-OFFSET-.021,base+panel-.023,width/count-.017,.021,.021,"weatherbar")
            for s in (-1,1):
                for k in range(2):
                    stone.box(mid+s*(width*.5-.017),-OFFSET+(k+.5)*OFFSET*.5,
                              base+panel*.5,.052,OFFSET*.5-.019,panel-.018,"ash1")
                if band:
                    stone.box(mid+s*(width*.5+.012),-OFFSET*.5,base+panel-.13,
                              .02,OFFSET-.025,.205,"cool")
        fa.box(mid,-OFFSET+.034,HEIGHT-.045,width+.04,.27,.09,"brushed")
        fa.box(mid,-OFFSET+.045,SOFFIT+.008,width+.045,.168,.059,"rail")
        fa.box(mid,-OFFSET*.49,SOFFIT+.018,width,OFFSET,.057,"weatherbar")
        # The two opaque side bands of glass differ from the open atrium.
        fa.box(mid,.01,1.216,width,.182,2.426,"slate")
        for i in range(count):
            u=x0+(i+.5)*width/count
            fa.wall(u,-.094,1.259,width/count-.054,2.351,"frost" if i%4 else "pane2")
            fa.box(u+width/count*.5,-.144,1.246,.047,.121,2.407,"shadowline")
        fa.box(mid,-.148,.074,width,.107,.121,"iron")
        fa.box(mid,-.15,2.39,width,.108,.116,"shadowline")
    # Two-colour extruded lettering. Reflected surface and dark return are
    # separate solids. Baselines are estimated, not traced calligraphy.
    p=c.part(key,"lettering",1)
    x,z,step=TITLE
    for txt,xx,zz,size,advance,vertical in (("科学会堂",x,z,2.03,step,False),
                                          ("周亦卿楼",-16.33,11.354,.622,.793,True)):
        sign(p,txt,xx,-OFFSET+.003,zz,size,"chrome_edge",spacing=advance/size,
             serif=False,vertical=vertical,thick=.121)
        sign(p,txt,xx,-OFFSET-.116,zz,size,"mirror" if not vertical else "rail",
             spacing=advance/size,serif=False,vertical=vertical,thick=.024)


def foyer(c,key):
    """Single plane glass panes, two revealed piers and three paired doors.
    Both centre leaves stand open and give the camera a genuine through route.
    """
    fa=c.part(key,"panelwork")
    mullions=c.part(key,"curtain_wall",1)
    glass=c.part(key,"glazing")
    inside=c.part(key,"vestibule",1)
    bay=GLASS/6
    heights=(0,2.626,5.252,7.878,10.504,GLASS_TOP)
    for j,(z0,z1) in enumerate(zip(heights,heights[1:])):
        for i in range(12):
            x=(i-5.5)*bay
            if j==0 and i in (5,6):
                continue
            part=fa if j==4 else glass
            part.wall(x,-.032,(z0+z1)*.5,bay-.018,z1-z0-.05,
                      "clerestory" if j==4 else "curtain")
        for k in (z1,):
            fa.box(0,-.121,k,GLASS*2+.037,.29,.264 if j else .185,"brushed")
            mullions.box(0,-.276,k-.121,GLASS*2,.056,.028,"rail")
            for i in (-4,0,4):
                mullions.box(bay*i,-.273,k,.017,.025,.226,"rail")
    for j in range(-6,7):
        z0=heights[1] if not j else .036
        mullions.box(j*bay,-.026,(GLASS_TOP+z0)*.5,.043,.122,GLASS_TOP-z0,"shadowline")
        mullions.box(j*bay,-.098,(GLASS_TOP+z0)*.5,.024,.032,GLASS_TOP-z0,"metal")
    # Thin paired steel uprights of the lobby piers. Cream joint covers.
    for s in (-1,1):
        x=s*PIER
        fa.box(x,.615,6.34,.789,.74,12.68,"pale")
        for u in (-1,1):
            fa.box(x+u*.208,.211,6.294,.369,.082,12.592,"ivory")
        fa.box(x,.163,6.282,.034,.033,12.559,"seam")
        fa.box(x,.569,.118,.803,.842,.239,"stone")
        c.obstacle(key,x,.615,.808,.793,0,12.68)
        for z in (2.594,5.218,7.855,10.481):
            mullions.box(x,-.032,z,.129,.438,.141,"rail")
        for side in (-1,1):
            # Red drapery visible in the doorway, with a clear centre aisle.
            for i in range(14):
                u=s*(4.83+i*.118)+.115*side
                inside.box(u,2.773+side*.102+.077*cos(i*2.46),2.16,
                           .144,.086,4.225,"oxblood" if i%3 else "felt")
            inside.box(s*5.59,2.753,4.271,2.08,.387,.212,"wood")
        # Open leaves pivot about the jambs. Do not put a glass plane across
        # the entrance to fake a see-through opening.
        with glass.at(s*bay,0,0,s*pi/2),mullions.at(s*bay,0,0,s*pi/2):
            glass.wall(.67,0,1.147,1.333,2.243,"curtain")
            for x0 in (.013,1.331):
                mullions.box(x0,0,1.145,.051,.074,2.29,"brushed")
            for h in (.052,1.22,2.276):
                mullions.box(.666,0,h,1.369,.068,.051,"metal")
            mullions.tube((1.216,-.115,.72),(1.216,-.115,1.52),.025,"chrome",8)
            for h in (.762,1.479):
                mullions.tube((1.216,-.015,h),(1.216,-.115,h),.023,"chrome",8)
        # Closed lateral pairs with handles and a matching low rail.
        for k in (-1,1):
            x=s*4*bay+k*.11
            mullions.tube((x,-.238,.69),(x,-.238,1.48),.024,"brushed",10)
            for h in (.76,1.41):
                mullions.tube((x,-.065,h),(x,-.238,h),.019,"chrome",8)
        for h in (.061,1.22,2.27):
            mullions.box(s*bay*3.5,-.119,h,5*bay,.082,.062,"brushed")
        mullions.box(s*bay*.997,.636,2.352,.244,1.222,.081,"rail")
        inside.box(s*5.31,1.013,.008,4.566,1.731,.016,"tread")
    inside.box(0,1.03,.009,2.43,1.73,.018,"charcoal")
    fa.box(0,0,2.294,2.72,.155,.11,"brushed")
    glass.wall(0,-.025,2.426,2.689,.264,"curtain")
    # Shallow suspended glass canopy with anchor bolts, edge and pin lights.
    awning=c.part(key,"canopy",1)
    for i in range(12):
        x=(i-5.5)*bay
        awning.box(x,-1.11,2.722,bay-.032,2.11,.053,"sky_glass")
    for j in range(13):
        x=bay*(j-6)
        awning.box(x,-1.138,2.625,.076,2.191,.166,"brushed")
        if j not in (0,12):
            for u in (-1,1):
                awning.cyl(x+.096*u,-1.99,2.677,.046,.091,"chrome",10)
                awning.cyl(x+.096*u,-.454,2.677,.046,.091,"chrome",10)
            awning.cyl(x,-1.65,2.473,.073,.081,"rail",10)
            awning.cyl(x,-1.65,2.453,.066,.024,"beam",10)
        awning.box(x,-.232,2.643,.177,.442,.158,"metal")
    awning.box(0,-2.22,2.702,16.334,.108,.103,"brushed")
    awning.box(0,-2.245,2.646,16.309,.068,.029,"rail")


def cheek(p,x,w,a,b,z0,z1):
    """Solid stone coping, sloped along Y, with a shadow rebate below."""
    for level,thick,span,m in ((-.151,.254,w-.055,"stone"),(.009,.087,w,"marble_warm")):
        v=[(x+u*span*.5,y,z+level+k*thick)
           for k in (0,1) for u,y,z in ((-1,a,z0),(1,a,z0),(1,b,z1),(-1,b,z1))]
        p.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)


def flight(c,key,p,individual,spec):
    cx,w,y,t,n,z0,z1=spec
    step=(z1-z0)/n
    for i in range(n):
        z=z0+(i+1)*step
        b=y+i*t
        p.block(cx-w/2,cx+w/2,b,b+t,GROUND-.21,z,"pink_granite")
        # Nosing and a narrow dark joint underneath. Individual block
        # spacing comes from the photo, including the half-module offset.
        p.box(cx,b-.017,z-.017,w+.014,.047,.032,"sandstone")
        individual.box(cx,b-.004,z-.049,w+.005,.014,.012,"weatherbar")
        for j in range(18):
            x=cx+(j-8.5)*1.196+(.19 if i%2 else -.19)
            if abs(x-cx)<w*.5-.032:
                individual.wall(x,b-.002,z-.091,.009,.094,"weatherbar")
                individual.top(x,b+t*.49,z+.0015,.009,t*.975,"edge")
        if i==0:
            for dx in (-6.2,-.02,6.2):
                individual.box(cx+dx,b-.011,z-.095,.181,.032,.108,"iron")
                for k in range(4):
                    individual.box(cx+dx,b-.031,z-.131+.024*k,.157,.014,.008,"rail")
    for s in (-1,1):
        x=cx+s*(w*.5+.226)
        for i in range(n):
            p.block(x-.197,x+.197,y+i*t,y+(i+1)*t,GROUND-.238,z0+i*step+.073,"stone")
        cheek(p,x,.466,y-.152,y+n*t,z0+.13,z1+.149)
        c.obstacle(key,x,y+n*t*.5,.408,n*t,z0,z1-z0+.26)


def paving(f,xmin,xmax,ymin,ymax,z,columns,rows,accents,seed):
    """Dark bed and individual granite squares. Joints have a real width."""
    g=Random(seed)
    dx=(xmax-xmin)/columns
    dy=(ymax-ymin)/rows
    f.block(xmin,xmax,ymin,ymax,z-.032,z-.0038,"smoke")
    for i in range(columns):
        x=xmin+(i+.5)*dx
        for j in range(rows):
            y=ymin+(j+.5)*dy
            if i in accents:
                tone=g.choice(("tactile_gray","tactile_gray","flag0","flag1"))
            else:
                tone=g.choice(("brown_granite","terrace_sand","terrace_tan","terrace_rose"))
            f.top(x,y,z,dx-.009,dy-.008,tone)


def sapling(p,x,y,z,k,shade,seed):
    """Open forks and tufts above the terrace hedge. Heights are estimates."""
    g=Random(seed)
    with p.at(x,y,z,seed%13):
        crown=(.14*k,0,1.68*k)
        p.tube((0,0,-.22),crown,.098*k,"bark",9,end=.052*k)
        for i in range(8):
            a=2.399*i
            d=(1.-i*.087)*k
            xx,yy=d*cos(a),d*sin(a)
            h=(1.65+i*.147+g.uniform(-.26,.27))*k
            bend=(.67*xx,.72*yy,h-.6*k)
            p.tube((.082*k,0,(.73+i*.114)*k),bend,.045*k,"bark",6,end=.03*k)
            p.tube(bend,(xx,yy,h),.031*k,"bark",5,end=.012*k)
            for j in range(6):
                t=j*2.399
                u=xx+.386*k*cos(t)
                v=yy+.381*k*sin(t)
                w=h+g.uniform(-.33,.41)*k
                col=f"leaf{shade}_{g.randint(1,3)}"
                p.oval(u,v,w,.44*k,.412*k,.365*k,col,6,3,g,.84)
                for n in range(10):
                    b=t+2.399*n
                    q,r=(g.uniform(.36,.61)*k,g.uniform(.34,.62)*k)
                    l=w+g.uniform(-.31,.27)*k
                    u0,v0=u+q*cos(b),v+r*sin(b)
                    p.panel([(u,v,w),(u0-.091*k*sin(b),v0+.091*k*cos(b),l),
                             (u0+.123*k*cos(b),v0+.123*k*sin(b),l-.088*k),
                             (u0+.091*k*sin(b),v0-.091*k*cos(b),l-.035*k)],col)


def terrace(c,key):
    f=c.part(key,"steps")
    joints=c.part(key,"pavement",1)
    plants=c.part(key,"terrace_garden",1)
    for spec in FLIGHTS:
        flight(c,key,f,joints,spec)
    lower_end=LOWER[2]+LOWER[3]*LOWER[4]
    upper_end=UPPER[2]+UPPER[3]*UPPER[4]
    f.block(-11.365,10.875,lower_end-.022,UPPER[2]+.027,GROUND-.16,LANDING-.029,"plaza")
    paving(joints,-11.365,10.875,lower_end,UPPER[2],LANDING,37,11,{3,12,22,31},117)
    f.block(-17.28,31.57,upper_end-.031,.012,GROUND-.19,0,"plaza")
    for i in range(73):
        joints.top(-16.96+i*.657,upper_end*.5,.003,.012,-upper_end,"weatherbar")
    for i in range(1,6):
        joints.top(7.1,upper_end*i/6,.002,48.25,.011,"weatherbar")
    # The longitudinal grey band under the camera is east of the door axis.
    paving(joints,-17.45,24.55,-32.57,LOWER[2],APRON+.012,70,27,{34},218)
    for s in (-1,1):
        x=-.17+s*12.648
        f.block(x-1.903,x+1.903,UPPER[2]-.037,upper_end,GROUND-.16,.032,"stone")
        f.box(x,-5.579,.084,3.91,3.33,.119,"marble_warm")
        f.box(x,-5.574,.185,3.632,3.08,.124,"soil")
        for i in range(8):
            for j in range(3):
                u=x+(i-3.5)*.47
                v=-6.71+j*1.08
                plants.oval(u,v,.437+.05*cos(i*1.14+j),.422,.659,.291,
                            ("hedge2","leaf1_2","leaf0_2","leaf1_3")[(i+j)%4],8,4)
        # Pairs of slim planters sit above the lower retaining wall.
        x=-.25+s*13.195
        f.block(x-1.861,x+1.861,lower_end-.045,UPPER[2]+.029,GROUND-.157,LANDING+.1,"stone")
        f.box(x,-10.31,LANDING+.154,3.806,6.49,.133,"marble_warm")
        f.box(x,-10.28,LANDING+.216,3.62,6.216,.136,"soil")
        c.obstacle(key,x,-10.31,3.788,6.412,GROUND,LANDING+.203-GROUND)
        c.obstacle(key,-.17+s*12.648,-5.56,3.81,3.24,GROUND,.154-GROUND)
        for j in range(8):
            for k in (-1,0,1):
                plants.oval(x+k*1.13,-13+j*.76,LANDING+.467+.05*(j%2),.721,.583,.407,
                            ("hedge2","leaf0_2","leaf2_2")[(j+k)%3],10,4)
    # East bank in NJU 421611. Keep a real unplanted section beneath the
    # lettering, then the raised pavement and four clipped crowns at the edge.
    f.block(14.457,31.57,-12.55,upper_end,GROUND-.15,0,"plaza2")
    f.box(23.03,-12.55,-.089,17.19,.162,.216,"stone")
    for i in range(17):
        joints.top(15+i,-8.282,.002,.012,8.49,"seam")
    for j in range(8):
        joints.top(23.05,-4.51-j,.003,17.04,.015,"seam")
    for i in range(22):
        x=14.85+i*.767
        f.panel([(x,-16.301,APRON+.101),(x+.767,-16.301,APRON+.101),
                 (x+.767,-12.62,-.118),(x,-12.62,-.118)],"turf0" if i<9 else "base")
    f.box(23.282,-16.33,APRON+.014,16.93,.218,.158,"stone")
    for x in (14.876,31.722):
        f.panel([(x,-16.301,GROUND-.04),(x,-12.62,GROUND-.04),
                 (x,-12.62,-.118),(x,-16.301,APRON+.101)],"stone")
    for j,(x,y,k) in enumerate([(16.48,-13.09,1.12),(19.54,-13.17,1.23),
                                 (22.91,-13.04,1.018),(26.82,-13.063,.747)]):
        sapling(plants,x,y,-.118+(12.62+y)*.644,k,j%2,419+j)
    for s in (-1,1):
        sapling(plants,-.24+s*12.54,-8.694,LANDING+.253,.964,6,143+s)
        sapling(plants,-.35+s*14.09,-10.868,LANDING+.253,.745,6,302+s)
    for i in range(8):
        plants.oval(-15.77-i*.668,-13.61,-1.97,.76,.86,.69,"leaf0_2" if i%2 else "leaf1_3",9,4)


def service(c,key):
    """Close the gap between inferred side doors and the ground.

    Positions are inferred and deliberately kept distinct from the two
    measured front flights. No opening into the seating rake is claimed.
    """
    from math import atan2
    from details import stairs
    from service import EXITS
    structure=c.part(key,"service_steps")
    details=c.part(key,"service_rails",1)
    for i,j,u,v,w,l,n,d,z,top in EXITS:
        yaw=atan2(i,-j)
        length=n*d+l
        rise=(top-z)/n
        stop=.545 if j else .351
        c.obstacle(key,u+i*stop*.5,v+j*stop*.5,w,stop,top,2.69,yaw)
        with structure.at(u,v,0,yaw),details.at(u,v,0,yaw):
            p=structure
            stairs(p,0,-length,z,w,n,d,rise,base=GROUND-.37,curbs=False)
            p.block(-w*.5,w*.5,-l,.111,GROUND-.37,top,"plaza2")
            # Avoid bright floating sills at the exposed concrete base.
            p.box(0,-.181,GROUND*.5,w+.21,.311,-GROUND+.015,"slate")
            rail=details
            for side in (-1,1):
                x=side*(w*.5+.089)
                p.box(x,-l*.5,GROUND*.5+.073,.193,l,-GROUND+.146,"stone")
                for k in range(n):
                    y=-length+k*d
                    p.block(x-.094,x+.094,y,y+d,GROUND-.14,z+(k+1)*rise+.102,"stone")
                    if k%2==0 or k==n-1:
                        rail.cyl(x,y+d*.5,z+(k+1)*rise+.063,.028,.909,"rail",8)
                rail.cyl(x,-.404,top+.123,.028,.881,"rail",8)
                for h,r,m in ((.478,.016,"chrome"),(.721,.016,"chrome"),(.957,.044,"brushed")):
                    a=(x,-length+.04,z+h+rise*.65)
                    b=(x,-l-d*.5,top+h)
                    rail.tube(a,b,r,m,9)
                    rail.tube(b,(x,-.328,top+h),r,m,9)
                c.obstacle(key,u+x*(-j)+i*length*.5,v+x*i+j*length*.5,.19,
                           length,GROUND,-GROUND+1.,yaw)
            rail.box(0,-.58,top+.008,2.439,.621,.016,"charcoal")
            for k in range(n):
                y=-length+k*d
                for dx in (.057,.081):
                    rail.top(0,y+dx,z+(k+1)*rise+.0013,w-.074,.013,"socle")
            # The approach is a closed emergency exit. Door leaves remain
            # closed at the landing. Join the landings to the side paths.
            p.box(0,-length-1.462,z-.111,w+.393,2.956,.222,"stair")
            for a in (-1,0,1):
                rail.top(a*w/3,-length-1.478,z+.001,.009,2.925,"seam")
    # Two paved walks return behind the hall and meet the north lane.
    # Pull the eastern path inwards at the northeast guardhouse. A straight
    # line from door to lane used to cross the western wall of the booth.
    for centers in (((-27.17,-8.344),(-27.17,92.966)),
                    ((43.36,-8.344),(43.36,76.31),(40.09,83.57),(40.09,92.966))):
        for (x,y),(u,v) in zip(centers,centers[1:]):
            structure.prism([(x-1.802,y),(x+1.802,y),(u+1.802,v),(u-1.802,v)],
                            -2.818,-2.596,"walk")
            for side in (-1,1):
                ox=side*1.767
                details.girder((x+ox,y),(u+ox,v),-2.712,-2.576,.102,"edge")
            count=round((v-y)/1.51)
            for k in range(count):
                f=(k+.39)/count
                details.top(x+f*(u-x),y+f*(v-y),-2.595,3.445,.014,"seam")
    structure.box(6.49,92.007,-2.706,70.76,3.328,.227,"walk")
    for k in range(46):
        details.top(-27.76+k*1.512,92.007,-2.591, .014,3.312,"seam")
    # The loading vestibule and its apron cannot be walked through.
    c.obstacle(key,8.1,85.26,10.28,5.55,GROUND,3.024)
