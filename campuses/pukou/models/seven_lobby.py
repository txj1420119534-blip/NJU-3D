"""Former #7 restaurant, under the south and east overhangs.

2-18 front/left + 2-08 left. Recessed double entrance, sign frames and
free-standing displays. No borrowed posters, logos or commercial names.
"""
from math import pi
from seven_shell import b,w,facade,room,barrier,axis,KEY,STEP,SE,ES
from details import sign

# Dimensions of the red frames. Outer face 156 mm off the facade.
FRAMES=(
    ((14.253,0.),(7.065,0.),7.074,8.488),
    ((1.497,0.),(-.067,0.),8.612,b.TOP+.049),
    ((0.,-.073),(0.,1.514),8.612,b.TOP+.049),
    ((0.,10.718),(0.,17.164),7.193,8.543))
# Separation from the glass and exact angle are estimated.
RACKS=(((15.036,2.596),(11.166,3.592),.961),
       ((5.701,8.438),(3.137,12.499),1.017))
AC=(((17.451,2.418),(16.495,2.702),.606),
    ((7.484,6.391),(6.584,6.153),.489),
    ((3.372,15.275),(3.021,16.176),.544))


def fascia(c):
    with room(c,"frames",("frame_seams",1)) as (p,d):
        for i,(a,q,z,h) in enumerate(FRAMES):
            with facade(a,q,p,d) as n:
                p.block(0.,n,-.156,-.013,z,h,"seven_menu")
                p.wall(n*.5,-.158,(z+h)*.5,n-.102,h-z-.094,"chalk")
                # The white field is bleached in the source. Indicate a few
                # faded folds only, without interpreting lost artwork as text.
                x=min(.78*n,1.012)
                z0=h-.097
                length=h-z
                for j in (-2,-1,0,1,2):
                    d.panel([(x+j*.153,-.161,z0-.429),(x+j*.153+.045,-.161,z0-.433),
                             (x+j*.077+.036,-.161,z0),(x+j*.077,-.161,z0)],"paper")
                for j in range(1,4):
                    xx=x-.366+j*.179
                    d.panel([(xx,-.161,z+.052),(xx+.04,-.161,z+.052),
                             (xx+.092,-.161,z+.23*length),(xx+.061,-.161,z+.25*length)],"paper")
                for j in range(1+int(n/.847)):
                    xx=.117+(n-.234)*j/max(1,int(n/.847))
                    for base in [z+.102,h-.102]:
                        d.box(xx,-.014,base,.046,.08,.067,"rail")
        for a,q in [((7.091,0.),SE),(SE,ES)]:
            with facade(a,q,p,d) as n:
                p.block(0.,n,-.043,.044,b.SOFFIT+.03,8.432,"seven_return")
                p.block(0.,n,-.064,.007,b.SOFFIT,8.39,"seven_face")
                count=round(n/1.188)
                for j in range(count+1):
                    d.box(j*n/count,-.071,7.774,.021,.025,1.285,"bronze")
                d.box(n*.5,-.069,7.161,n,.026,.042,"seven_reveal")
        # Column cladding expressed as actual joints on the exposed sides.
        for i in range(7):
            u=b.EDGE+(i-3)*b.SPAN if i>3 else b.EDGE
            v=b.EDGE if i>3 else b.EDGE+i*b.PITCH
            for j in range(1,12):
                z=STEP+.116+j*.254
                d.wall(-u,v-.214,z,.425,.006,"plaza")
                for side in (-1,1):
                    with d.at(-u+side*.214,v,z,side*pi*.5):
                        d.wall(0.,0.,.0,.425,.006,"plaza")


def thresholds(c):
    with room(c,"strips",("lobby_signs",1)) as (p,f):
        for i,title in ((w.EXIT,"就餐出口"),(w.ENTRY,"就餐入口")):
            a,d=w.chord(i)
            with facade(a,d,p,f) as n:
                y=-.089
                x=n*.5
                lintel=w.BAR+.136
                f.box(x,y,6.255,.949,.046,.368,"red")
                sign(f,title,x,y-.023,6.261,.159,"rig_yellow",spacing=1.249,thick=.009)
                for side in (-1,1):
                    f.box(x+.424*side,-.043,6.253,.024,.101,.295,"seven_frame")
                f.box(x,-.062,lintel,n-.09,.125,.058,"metal")
                # Strip curtains gathered at the jambs with a clear centre.
                for j in range(4):
                    for dx,sgn in ((.084,1.),(n-.084,-1.)):
                        u=dx+sgn*.045*j
                        h=lintel-STEP-.113-.017*(j%2)
                        a0=u+sgn*.011*(j%2)
                        side=-.076+(-1)**j*.039
                        p.panel([(a0-.035,side,lintel-h),(a0+.035,side,lintel-h),
                                 (u+.034,-.062,lintel),(u-.034,-.062,lintel)],"curtain")
                        p.tube((a0-.031,side,lintel-h),(u-.031,-.062,lintel),.0036,
                               "seven_frame",4)
            for u,v in (a,d):
                _,vx,vy=w.unit(a,d)
                offset=.13 if (u,v)==a else -.13
                cu,cv=u+vx*offset,v+vy*offset
                c.obstacle(KEY,*b.world(cu,cv),.262,.172,STEP,2.198,b.YAW+axis(a,d)[1])


def rack(c):
    """Small, individual display frames with simplified original pictograms."""
    tones=("rim_red","mural_lime","ginger","poppy","poppy","timber","terra")
    with room(c,"displays",("display_face",1)) as (p,d):
        for i,(a,q,h) in enumerate(RACKS):
            with facade(a,q,p,d) as n:
                gap=n/7
                for j in range(8):
                    x=gap*j
                    p.box(x,0.,STEP+.5*h,.032,.039,h,"metal")
                    p.box(x,0.,STEP+.054,.038,.273,.027,"rail")
                    p.box(x,0.,STEP+h,.058,.104,.032,"iron")
                    for s in (-.116,.116):
                        p.box(x,s,STEP+.021,.051,.047,.042,"ink")
                for j in range(7):
                    x=gap*(j+.5)
                    with p.at(x,0.,STEP),d.at(x,0.,STEP):
                        mat=tones[j] if not i else ("canopy_weathered","mural_teal","denim")[j%3]
                        p.box(0.,0.,.5*h+.026,gap-.014,.028,h-.183,"seven_frame")
                        p.wall(0.,-.016,.5*h+.026,gap-.053,h-.219,"white")
                        if i:d.wall(0.,-.019,h-.208,gap-.055,.164,mat)
                        # A broad filled glyph and a small abstract bowl.
                        d.wall(0.,-.023,h-.172,gap*.482,.02,"white" if i else mat)
                        d.wall(-.042,-.023,h-.211,gap*.337,.011,"chalk" if i else "seven_reveal")
                        z=h*.574
                        if not i:
                            r=.079+.017*(j%3)
                            d.tube((0.,-.026,z),(0.,-.022,z),r,mat,14)
                            d.tube((0.,-.029,z),(0.,-.025,z),r*.72,"cloth",12)
                            d.panel([(-r*.594,-.031,z+.013),(-r*.361,-.031,z-r*.415),
                                     (r*.361,-.031,z-r*.415),(r*.594,-.031,z+.013)],mat)
                        else:
                            for k in range(3):
                                d.wall(-.042+k*.042,-.026,z,.029,.137-.051*((j+k)%2),mat)
                        for k in range(5):
                            w0=gap*(.571+.053*((2*k+j)%4))
                            d.wall(w0*.5-gap*.358,-.021,z-.153-.031*k,w0,.009,"cool")
            barrier(c,a,q,STEP,STEP+h,.267)


def cabinets(c):
    """Stacked condenser units on feet rather than hanging facade brackets."""
    with room(c,"lobby_plant",("lobby_grilles",1)) as (p,f):
        for a,d,depth in AC:
            with facade(a,d,p,f) as n,p.at(z=STEP),f.at(z=STEP):
                x=n*.5
                for side in (-1,1):
                    p.box(x+side*.329,0.,.058,.074,depth+.098,.116,"rail")
                p.box(x,0.,.693,n,depth,1.176,"pearl")
                y=-depth*.5
                p.box(n-.158,y,.683,.257,.033,1.091,"wall")
                for z in (.393,.978):
                    p.box(x-.131,y-.009,z,.552,.039,.542,"seam")
                    f.tube((x-.131,y-.034,z),(x-.131,y-.014,z),.241,"car_gray",18)
                    for j in range(-6,7):
                        f.box(x-.131,y-.047,z+.039*j,.542,.026,.018,"seven_frame")
                    for j in (-1,0,1):
                        f.box(x-.131+j*.183,y-.058,z,.013,.017,.537,"metal")
                for x in (n-.143,n-.092):
                    f.tube((x,.5*depth,.136),(x,.5*depth+.059,.527),.017,"seven_reveal",6)
                    f.tube((x,.5*depth+.059,.527),(x,.5*depth,.623),.017,"seven_reveal",6)
            barrier(c,a,d,STEP,STEP+1.285,depth+.109)


def caution(c):
    p=c.part(KEY,"caution")
    for i in (-1,1):
        with p.at(0.,0.,0.,(i+1)*pi*.5):
            p.panel([(-.146,-.149,0.),(.146,-.149,0.),(.103,-.015,.47),(-.103,-.015,.47)],
                    "rig_yellow")
            for x in (-.106,.106):
                p.tube((x,-.151,.012),(x*.783,-.019,.468),.012,"rig_yellow",6)
            p.panel([(-.059,-.108,.163),(.059,-.108,.163),(0.,-.067,.307)],"poppy")
            p.panel([(-.036,-.105,.177),(.036,-.105,.177),(0.,-.082,.267)],"yellow")
    p.box(0.,0.,.476,.211,.045,.033,"rig_yellow")
    for u,v,yaw in [(18.352,2.45,-.021),(6.493,2.372,-.084)]:
        c.instance(p,*b.world(u,v),STEP,b.YAW+yaw)
        c.obstacle(KEY,*b.world(u,v),.299,.316,STEP,.491,b.YAW+yaw)


def trough(c):
    """2-18. A three-part turquoise hood over a pair of wash troughs."""
    from math import cos,sin
    from seven_shell import D,obstacle,LIMIT
    from random import Random
    base=b.FOOT
    lo,hi=1.909,7.618
    y=D-.726
    with room(c,"washbasins",("wash_taps",1),"porch_planter") as (p,f,bed):
        # Continuous toe slab accommodates a slight fall in the court.
        p.block(lo-.164,hi+.021,y-.17,D,base-.124,base+.032,"seven_reveal")
        for i in (0,1):
            a,d=lo+.493+2.403*i,lo+.493+2.403*(i+1)
            p.block(a,d,y,y+.524,base+.465,base+.495,"brushed")
            p.block(a,d,y,y+.044,base+.487,base+.743,"chrome_edge")
            p.block(a,d,y+.469,y+.529,base+.482,base+.817,"metal")
            f.box((a+d)*.5,y+.036,base+.735,d-a+.011,.062,.026,"chrome")
            for x in (a+.014,d-.014):
                p.box(x,y+.247,base+.587,.028,.435,.25,"metal")
                for k in (y+.047,y+.461):
                    p.box(x,k,base+.258,.031,.034,.456,"brushed")
                f.box(x,y+.246,base+.137,.031,.431,.032,"silver")
            f.box((a+d)*.5,y+.045,base+.125,d-a,.033,.034,"chrome")
            f.tube((a+.018,y+.387,base+.192),(d-.018,y+.387,base+.192),.029,"rail",9)
            f.tube((d-.22,y+.387,base+.035),(d-.22,y+.387,base+.491),.038,"ivory",9)
            for j in range(5):
                x=a+(.5+j)*(d-a)/5
                f.tube((x,y+.483,base+.802),(x,y+.25,base+.891),.019,"chrome",8)
                f.cyl(x,y+.247,base+.821,.026,.081,"metal",8)
                f.cyl(x,y+.432,base+.841,.023,.086,"rail",8)
                f.box(x,y+.432,base+.943,.095,.031,.036,"chrome",.62)
        # Blue sign. The three marks and table are too small to transcribe.
        p.box(4.67,D-.036,4.484,.63,.062,.469,"sky_glass")
        p.box(4.67,D-.039,4.821,.441,.067,.212,"guide_blue")
        for k in range(3):
            f.box(4.524+k*.146,D-.077,4.818,.063,.014,.089,"chalk")
        for k in range(7):
            f.box(4.413+k*.085,D-.071,4.499,.008,.012,.365,"seven_glass")
        def bend(x,t):
            return (x,D-.115-1.755*sin(t),5.831-1.13*(1.-cos(t)))
        for j in range(4):
            x=lo+(hi-lo)*j/3
            xs=x+(hi-lo)/3
            # Folded translucent sheet approximated in the exchange mesh
            # by coloured strips, with real curved seams on the four ribs.
            for n in range(11):
                a,d=n*.094,(n+1)*.094
                p.tube(bend(x,a),bend(x,d),.027,"brushed",7)
                if j==3:continue
                p.panel([bend(x,a),bend(x,d),bend(xs,d),bend(xs,a)],
                        "canopy_fold" if n==10 else "canopy_cyan")
                f.tube(bend(x,d),bend(xs,d),.012,"canopy_fold",5)
            p.box(x,D-.043,5.708,.061,.207,.362,"brushed")
            p.tube((x,D-.119,5.587),bend(x,.772),.022,"chrome",6)
        p.tube(bend(lo,1.034),bend(hi,1.034),.03,"metal",7)
        # A folded bracket reaches past the curve of the wall at the east end.
        p.tube((hi,D-.118,5.799),(hi,D+.286,5.799),.029,"metal",7)
        obstacle(c,-hi-.024,-lo+.164,y-.17,D,base,1.043)
        # Planter terminates the return of the three entrance treads.
        a,d=LIMIT+.024,D-.303
        bed.block(.028,1.141,a,d,base-.193,base+.436,"aggregate")
        bed.block(.016,1.152,a-.007,d+.008,base+.429,base+.48,"ash2")
        bed.block(.113,1.066,a+.07,d-.071,base+.479,base+.502,"soil")
        rng=Random(51813)
        for i in range(16):
            v=a+.231+(d-a-.462)*i/15.
            for k in range(2):
                bed.oval(.367+.468*k,v,base+.841,.312,.354,rng.uniform(.391,.457),
                         rng.choice(("hedge","pine","hedge2")),7,4,rng,.153)
        obstacle(c,-1.141,-.028,a,d,base,1.357)


def build(c):
    fascia(c)
    thresholds(c)
    rack(c)
    cabinets(c)
    caution(c)
    trough(c)
