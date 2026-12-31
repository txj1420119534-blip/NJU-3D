"""Lixing Hall at the upper edge of the long lawn.

The open porch and glazed threshold are based on 3-01, with an
estimated shallow backing behind the door. No inferred sports
interior or terrace access from the rear. See notes/gables.md.
"""
from math import pi
from random import Random

from details import sign
import lixing as a
import lixing_terrace as patio
import lixing_beds
from masonry import condenser

KEY="lixing"
TONE="pale"
EAVE=13.72
BROW=11.244
CAP=12.988
ROOF=14.133
BACK=3.74
HIGH_ROOF=17.73


def fence(c,x0,x1,y0,y1,z0,z1):
    pt=a.world((x0+x1)/2.,(y0+y1)/2.)
    c.obstacle(KEY,*pt,x1-x0,y1-y0,z0,z1-z0,a.ANGLE)


def core(p,c):
    # The core of the white porch stops behind the vestibule. The
    # apparent window reveals and colonnade are modelled separately.
    x=a.BAY+a.PIER-.048
    y=a.BAY*2.+.048
    p.block(0.,a.REAR,BACK,a.LENGTH,-1.351,ROOF,TONE)
    p.block(a.REAR,a.WIDTH,BACK,a.RETURN,-1.338,ROOF,TONE)
    fence(c,.002,a.REAR,BACK,a.LENGTH,-1.35,ROOF)
    fence(c,a.REAR,a.WIDTH,BACK,a.RETURN,-1.34,ROOF)
    p.block(0.,x,a.INNER,BACK,a.UPPER-.145,a.BEAM+.062,"wall")
    p.block(y,a.WIDTH,a.INNER,BACK,a.UPPER-.145,a.BEAM+.062,"wall")
    fence(c,.0,x,a.INNER,BACK,a.UPPER-.16,a.BEAM)
    fence(c,y,a.WIDTH,a.INNER,BACK,a.UPPER-.16,a.BEAM)
    p.block(x,y,a.VESTIBULE,BACK,1.24,a.DOOR,"pale")
    p.block(x,y,BACK-.043,BACK,a.DOOR,a.BEAM+.038,"shadowline")
    fence(c,x,y,a.VESTIBULE-.07,BACK,a.DOOR-.13,a.BEAM)
    # Recessed upper gallery behind the cutout and name panel.
    p.block(0.,a.WIDTH,.012,BACK,a.BEAM,10.141,TONE)
    p.block(.052,a.WIDTH-.069,2.61,BACK,10.141,ROOF,TONE)
    p.block(0.,x,0.,2.61,10.141,ROOF,TONE)
    p.block(y,a.WIDTH,0.,2.61,10.141,ROOF,TONE)
    p.block(x,y,0.,2.61,10.141,10.217,"plaza")
    p.block(a.EDGE,a.WIDTH,.023,a.EAST,ROOF,HIGH_ROOF,"wall")
    for i,u in enumerate((0.,a.BAY,a.BAY*2,a.BAY*3,a.BAY*4,a.WIDTH-a.PIER)):
        p.block(u,u+a.PIER,-.001,.69,a.UPPER-.012,a.BEAM,"pearl")
        fence(c,u,u+a.PIER,.0,.69,a.UPPER-.022,a.BEAM)
        if i in (1,2):
            p.block(u,u+a.PIER,.016,2.61,BROW-.312,CAP+.227,TONE)
    for l,r in [(a.PIER,a.BAY),(2*a.BAY+a.PIER,3*a.BAY)]:
        p.block(l,r,.013,.222,a.UPPER-.01,a.UPPER+.926,"wall")
        p.block(l-.001,r+.001,-.007,.24,a.UPPER+.926,a.UPPER+.956,"marble_cap")
        fence(c,l,r,.0,.226,a.UPPER-.02,a.UPPER+.96)
    p.block(.013,.271,.651,a.INNER,a.UPPER-.035,a.BEAM,"wall")
    fence(c,0.,.27,.651,a.INNER,a.UPPER-.035,a.BEAM)
    # Block shortcutting through the stepped planters.
    for l,r,lo,hi in ((a.SEAM,a.LEFT,a.FOOT,a.HEAD),(a.RIGHT,a.SIDE,a.TOE,a.E_HEAD),
                      (a.END,a.BRINK,a.TOE,a.E_HEAD),(-3.654,a.SEAM,a.Y1,a.FOOT)):
        fence(c,l,r,lo,hi,a.BASE-.5,a.UPPER+.647)
    for x in (3*a.BAY,4*a.BAY):fence(c,x-.228,x+.887,-.694,.012,a.UPPER,a.UPPER+1.818)


def window(p,x,z,w,h,shade="pane1",fan=.441,protect=False,bays=2):
    """Sill, aluminium trim, high transom, jamb shading and optional bars."""
    p.box(x,-.026,z,w+.132,.059,h+.127,"dryjoint")
    p.box(x,-.058,z,w+.019,.021,h+.018,shade)
    for side in (-1,1):
        p.box(x+side*w/2,-.079,z,.069,.098,h+.063,"metal")
        p.box(x,-.079,z+side*h/2,w-.068,.089,.062,"metal")
    p.box(x,-.116,z-h/2-.068,w+.222,.243,.089,"marble_cap")
    if fan:p.box(x,-.085,z+h/2-fan,w,.089,.073,"metal")
    for k in range(1,bays):
        p.box(x-w/2+k*w/bays,-.076,z-fan/2,.049,.076,h-fan,"metal")
    if protect:
        for j in range(1,13):
            p.box(x-w/2+j*w/13.,-.134,z,.019,.025,h+.018,"rail")
        for j in (-.16,.17):
            p.box(x,-.142,z+h*j,w+.018,.039,.031,"weatherbar")


def coping(p,x0,x1,z,rail=False):
    h=.681
    # A sloping tiled cap, without an image texture. Tiling joints
    # wander slightly between the older and newer stretches.
    rng=Random(round(x0*103.17))
    def surface(x,t):
        return (x,-.486+t*.492,z-h*(1.-t))
    p.panel([surface(x0,0),surface(x1,0),surface(x1,1),surface(x0,1)],"tile_maroon")
    p.block(x0,x1,-.487,-.016,z-h-.079,z-h,"roof_dark")
    for i in range(4):
        v=i/4
        _,y,top=surface(0,v)
        p.box((x0+x1)*.5,y-.007,top,x1-x0,.056,.049,"roof_rust")
    if rail:
        p.box((x0+x1)/2,.086,z+.293,x1-x0,.04,.044,"iron")
        count=max(2,round((x1-x0)/1.349))
        for i in range(count+1):
            p.box(x0+(x1-x0)*i/count,.086,z+.132,.034,.038,.331,"rail")
    n=max(1,round((x1-x0)/.141))
    for k in range(n):
        x=x0+(x1-x0)*(k+.5)/n
        p.tube(surface(x,0.),surface(x,1.),.019,rng.choice(("roof_rust","roof_dark","tile_maroon")),5)


def front(p,q):
    for i,x in enumerate((1.962,4.997,14.029,17.091,20.093,23.108,26.182,29.194)):
        window(q,x,(BROW+CAP)*.5,1.724,CAP-BROW,("pane1","pane0","pane2")[i%3],.53)
    with q.at(0.,2.603):
        window(q,a.CENTRE,12.132,3.327,1.118,"pane1",.0,False,4)
        coping(q,a.BAY+a.PIER,2*a.BAY,13.953,True)
    for i,x in enumerate((23.76,26.295,28.89)):
        window(q,x,15.854,1.623,1.901,"pane1",.2,True)
    for x1,x2,h in ((0.,a.PIER,a.LOW),(a.BAY,a.BAY+a.PIER,a.SIGN),
                     (2*a.BAY,2*a.BAY+a.PIER,a.SIGN),(3*a.BAY,3*a.BAY+a.PIER,a.LOW),
                     (a.EDGE,a.EDGE+.709,a.HIGH),(a.WIDTH-.49,a.WIDTH,a.HIGH)):
        p.block(x1,x2,-.023,.336,CAP-.112,h,TONE)
    for x0,x1,z in ((a.PIER,a.BAY,14.327),(2*a.BAY+a.PIER,3*a.BAY,14.327),
                    (3*a.BAY+a.PIER,a.EDGE,14.327),(a.EDGE+.709,a.WIDTH-.49,17.824)):
        coping(q,x0,x1,z,True)
    p.block(a.BAY+a.PIER,2*a.BAY,-.053,.236,CAP,a.SIGN,TONE)
    p.box(a.CENTRE,-.087,14.041,4.023,.072,1.199,"trunk_grey")
    sign(q,"力行馆",a.CENTRE,-.126,14.095,.749,"gilt",spacing=1.431,serif=True,thick=.029)
    # Tall opening over a roughly tiled canopy. Drip edge at the foot.
    x0,x1=a.BAY+.479,2*a.BAY+a.PIER-.454
    p.block(x0,x1,-1.466,.136,9.605,10.238,"cap_warm")
    p.block(x0-.041,x1+.041,-1.491,.212,10.238,10.32,"weatherbar")
    patio.wedge(p,x0+.137,x1-.132,-1.418,1.627,10.32,11.372,"tile_maroon",10.138)
    for i in range(31):
        x=x0+.186+i*(x1-x0-.368)/30.
        q.tube((x,-1.427,10.331),(x,1.626,11.386),.032,"roof_rust",6)
    # Irregular joints and deposits below the wet edges. No photo decal.
    rng=Random(7301)
    for l,r,y,h,colour in ((x0,x1,-1.469,10.241,"weatherbar"),
                          (a.BAY,2*a.BAY+a.PIER,-.056,a.SIGN,"stone")):
        for i in range(118):
            u=rng.uniform(l+.058,r-.058)
            d=rng.uniform(.012,.253)*rng.uniform(.38,1.)
            q.wall(u,y,h-d/2.,rng.uniform(.012,.063),d,colour)
        for i in range(1,9):
            q.wall(l+(r-l)*i/9.,y-.003,h-.291,.009,.554,"lintel")

def porch(p,q):
    # The viewer stops in front of the metal and glass door. Six
    # vertical modules are visible under a continuous high transom.
    x=a.CENTRE
    base=a.DOOR
    middle=a.VESTIBULE
    span=4.674
    u=x-span*.5
    for side in (-1.,1.):
        p.box(x+side*2.576,1.989,base+1.862,.449,2.69,3.724,"cap_warm")
    p.box(x,middle-.112,base+3.363,span+.236,.274,.429,"wall")
    p.box(x,BACK-.057,base+1.71,span,.023,3.376,"pane0")
    for side in (-1.,1.):
        p.box(x+side*1.611,middle+.294,base+1.609,.087,.179,3.218,"metal")
        p.box(x+side*2.495,middle+.14,base+1.743,.341,.538,3.486,"wall")
    p.box(x,middle+.213,base+2.801,span,.264,.089,"rail")
    for k in range(6):
        u0=u+(k+.5)*span/6
        p.wall(u0,middle-.128,base+1.107,span/6-.046,2.178,"curtain")
        p.wall(u0,middle-.128,base+2.768,span/6-.046,.812,"curtain")
        p.box(u0,middle-.122,base+2.264,span/6-.047,.024,.144,"chrome_edge")
    for k in range(7):
        p.box(u+k*span/6,middle-.137,base+1.565,.071,.106,3.172,"brushed")
    for h in (0.,2.183,2.357,3.154):
        p.box(x,middle-.139,base+h,span+.088,.119,.074,"brushed")
    for k in (-1.,1.):
        a0=x+k*.123
        for h in (1.034,1.441):
            p.box(a0,middle-.221,base+h,.029,.128,.023,"chrome")
        p.box(a0,middle-.291,base+1.237,.024,.037,.463,"chrome")
    with q.at(0.,a.INNER):
        for mid in (3.69,14.071,23.12,27.71):
            q.box(mid,-.082,a.UPPER+1.277,1.641,.156,2.548,"dark")
            for side in (-1,1):
                q.box(mid+side*.39,-.154,a.UPPER+1.203,.76,.052,2.389,"mahogany")
                q.box(mid+side*.07,-.221,a.UPPER+1.393,.044,.079,.256,"brass")
                for k in (.627,1.706):
                    q.box(mid+side*.39,-.199,a.UPPER+k,.603,.052,.894,"timber")
        for mid in (1.663,17.026,19.784,25.416):
            window(q,mid,a.UPPER+1.909,1.656,2.068,"pane1",.51,True)
    # Edge plaques are drawn without invented organisational lettering.
    for i in (1,2):
        u=i*a.BAY+a.PIER*.5
        z=a.UPPER+1.939
        for j in range(3 if i==1 else 2):
            q.box(u,-.024,z-.273*j,.604,.037,.249,"brass" if i==2 else "brushed")
        if i==1:
            q.box(u,-.032,z-1.025,.533,.051,.641,"court_green")
            q.box(u,-.062,z-1.231,.481,.036,.109,"pearl")
    for n in range(4):
        x=.5*a.PIER+a.BAY*(n+.5)
        q.box(x,1.348,a.BEAM-.057,.613,.573,.092,"rail")
        q.box(x,1.348,a.BEAM-.125,.527,.487,.051,"tube_light")
    for n in (3,4):
        x=n*a.BAY+a.PIER*.5
        for j in range(2):
            with q.at(x,-.003,a.UPPER+.392+.795*j):
                condenser(q)
        for u in (-.23,.23):
            q.box(x+u,-.254,a.UPPER+.163,.076,.465,.326,"stone")
        for z in (.338,1.13):q.box(x,-.268,a.UPPER+z,1.024,.636,.059,"rail")
        q.tube((x-.307,-.072,7.203),(x-.307,-.072,10.086),.028,"bronze",7)
        q.tube((x-.307,-.072,10.086),(x-.307,.119,10.206),.029,"rail",7)
        for z in (7.992,9.011,10.032):q.box(x-.307,-.046,z,.088,.121,.048,"stone")


def ring(p,q):
    for j in range(4):
        for i in range(5):
            if i not in (0,4) and j not in (0,3):continue
            x0=a.SKY_X+a.SKY_W*i/5.
            y0=a.SKY_Y+a.SKY_D*j/4.
            z=a.SKY_Z
            dx,dy=a.SKY_W/5.,a.SKY_D/4.
            p.block(x0+.015,x0+dx-.015,y0+.015,y0+dy-.015,ROOF,z-.011,"rail")
            x,y=x0+dx/2,y0+dy/2
            corners=[(x+u*(dx/2-.023),y+v*(dy/2-.023),z)
                     for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
            apex=(x,y,z+a.PEAK)
            for t,corner in enumerate(corners):
                r=corners[t-1]
                p.panel([r,corner,apex],"buff_glass")
                q.tube(r,corner,.037,"bronze",7)
                q.tube(corner,apex,.035,"brushed",6)
            q.cyl(x,y,z+a.PEAK-.015,.071,.077,"iron",10)


def parapet(p,q):
    rng=Random(6031)
    for x0,x1,y0,y1,z in [(0.,a.EDGE,2.61,a.LENGTH,ROOF),
                             (a.EDGE,a.WIDTH,0.,a.EAST,HIGH_ROOF),
                             (a.EDGE,a.REAR,a.RETURN,a.LENGTH,ROOF),
                             (a.EDGE,a.WIDTH,a.EAST,a.RETURN,ROOF)]:
        nx,ny=round((x1-x0)/3.84),round((y1-y0)/3.89)
        nx=max(1,nx)
        ny=max(1,ny)
        dx=(x1-x0)/nx
        dy=(y1-y0)/ny
        for i in range(nx):
            for j in range(ny):
                p.box(x0+dx*(i+.5),y0+dy*(j+.5),z+.023,dx-.016,dy-.016,.046,
                      rng.choice(("tile_dark","tile_dark","tile_dark","slope_dark")))
    # The rear facing 3-11 turns in on the right. Continue the tiled
    # band around both changes of direction.
    def length(x,y,turn,w,h,sloped=True):
        cap=h+.62
        with p.at(x,y,0,turn),q.at(x,y,0,turn):
            p.block(0.,w,.0,.278,h-.191,cap,"wall")
            p.block(-.027,w+.027,-.019,.311,cap,cap+.046,"slate")
            if sloped:
                count=max(1,round(w/6.2))
                for n in range(count):
                    left=w*n/count
                    span=w/count
                    p.box(left+.152,.16,cap-.165,.304,.329,.604,"stone")
                    coping(q,left+.296,left+span-.02,cap-.042)
                    p.box(left+span/2,.143,cap-.381,span-.373,.361,.45,"cap_warm")
    length(0.,a.LENGTH,-pi/2,a.LENGTH,ROOF,True)
    length(a.REAR,a.LENGTH,pi,a.REAR,ROOF)
    length(a.WIDTH,0.,pi/2,a.EAST,HIGH_ROOF)
    length(a.EDGE,a.EAST,-pi/2,a.EAST,HIGH_ROOF,False)
    length(a.WIDTH,a.EAST,pi,a.WIDTH-a.EDGE,HIGH_ROOF,False)
    length(a.WIDTH,a.EAST,pi/2,a.RETURN-a.EAST,ROOF)
    length(a.WIDTH,a.RETURN,pi,a.WIDTH-a.REAR,ROOF)
    length(a.REAR,a.RETURN,pi/2,a.LENGTH-a.RETURN,ROOF,False)
    for x,y in ((3.18,2.9),(18.434,9.282),(4.027,22.517),(10.4,28.85),
                (19.391,37.232),(25.668,27.74),(29.64,12.256),(26.715,5.812)):
        z=ROOF if x<22. or y>a.EAST else HIGH_ROOF
        q.box(x,y,z+.187,.413,.429,.357,"iron")
        q.box(x,y,z+.423,.614,.584,.123,"rail")


def ends(p):
    for x,y,turn,w,cols,high in ((0.,a.LENGTH,-pi/2,a.LENGTH-BACK,12,False),
                (a.REAR,a.LENGTH,pi,a.REAR,7,False),(a.REAR,a.RETURN,pi/2,a.LENGTH-a.RETURN,2,False),
                (a.WIDTH,a.RETURN,pi,a.WIDTH-a.REAR,2,False),
                (a.WIDTH,a.EAST,pi/2,a.RETURN-a.EAST,2,False),
                (a.WIDTH,BACK,pi/2,a.EAST-BACK,7,True)):
        with p.at(x,y,0,turn):
            for j in range(cols):
                a0=(j+.5)*w/cols
                if j%4!=1:window(p,a0,11.587,1.621,1.659,"pane1",.369)
                if j%3!=0:window(p,a0,7.545,1.61,1.941,"pane2",.51,True)
                if high:window(p,a0,15.756,1.652,1.764,"pane1",.0,True)
            p.box(w/2,-.009,5.675,w,.022,.084,"stone")


def cameras(c):
    for label,title,eye,aim,lens in (
        ("Porch","从平台看南廊",(9.409,-13.192,a.BASE+1.663),(a.CENTRE,0.,9.471),19.8),
        ("Lower","草坪边登高台",(7.084,-21.026,a.LOWER+1.66),(7.084,.064,9.08),20.1),
        ("Across","向西登宿舍路",(7.094,-18.613,a.LOWER+1.66),(-6.68,-18.613,5.114),22.8),
        ("Cross","花池后横穿平台",(22.255,-1.414,a.platform(22.255,-1.414)+1.66),
            (2.711,-1.414,7.035),22.4),
        ("EastWalk","东阶南下",(22.177,.803,a.UPPER+1.66),(22.177,-16.,4.793),22.87),
        ("Arris","草坪转角台阶",(6.827,-20.687,a.LOWER+1.634),(-1.342,-14.189,3.914),21.6),
        ("Entrance","登阶入廊",(9.724,-4.312,7.008),(a.CENTRE,2.477,6.963),19.6),
        ("Pediment","挑檐与匾额",(1.487,-8.643,a.BASE+1.704),(9.591,0.,11.852),27.3),
        ("Rear","北侧回望",(11.131,48.174,5.63),(12.276,39.7,9.),17.),
        ("East","东南立面",(35.861,-17.98,17.805),(14.09,1.188,9.227),20.98),
        ("West","西侧立面",(-5.632,-4.61,8.136),(-.41,15.43,9.82),21.8),
        ("Higher","从北侧看高跨与天窗",(33.,48.616,33.336),(14.906,22.305,14.451),26.6),
        ("Sky","采光顶近看",(9.434,8.443,17.092),(16.,18.,14.72),22.5),
        ("Lawn","向南看坡下",(9.286,-12.104,5.217),(11.,-34.,2.396),23.4)):
        c.camera("Lixing"+label,"力行馆 · "+title,a.world(*eye),a.world(*aim),lens)
    for key,label,ax,ay in (("South","南",0.,-1.),("North","北",0.,1.),
                            ("Left","西",-1.,0.),("Right","东",1.,0.)):
        limit=42.6 if ay else 69.24
        c.camera("Lixing"+key,"力行馆 · "+label+"立面",
                 a.world(12.12+ax*86.,9.24+ay*86.,8.56),a.world(12.12,9.24,8.56),54.,ortho=limit)


def build(c,s):
    c.group(KEY,"力行馆",ref="2024 guide · VR 3-01, 3, 3-12, 3-11",
            xy=a.world(15.,18.),confidence="optical facade fit, inferred sides, entrance only")
    patio.build(c,KEY)
    lixing_beds.build(c,KEY)
    for f,name in ((core,"hall"),(front,"front"),(porch,"porch"),(ring,"lights"),(parapet,"roof")):
        p=c.part(KEY,name)
        with p.at(a.X,a.Y,0.,a.ANGLE):
            if f==core:f(p,c)
            else:
                q=c.part(KEY,name+"_trim",1)
                with q.at(a.X,a.Y,0.,a.ANGLE):f(p,q)
    p=c.part(KEY,"returns")
    with p.at(a.X,a.Y,0.,a.ANGLE):ends(p)
    c.glazing(KEY)
    s.free(*a.world(a.WIDTH/2.,10.),a.WIDTH+2.418,64.58,a.ANGLE)
    cameras(c)
    c.camera("LixingTurn","力行馆 · 北坡与器材区",(-445.37,179.49,56.13),
             (-413.336,115.149,4.491),28.72)
    for name,title,x,y,v in (
            ("Bend","十一舍北下坡",-444.763,125.39,(-422.9,122.68,5.535)),
            ("Training","从器材区望后墙",-394.46,121.67,(-406.,107.835,7.748)),
            ("Fork","运动馆西侧分岔",-423.129,127.536,(-419.442,117.11,5.53)),
            ("Return","向南上宿舍环道",-385.931,88.732,(-386.631,67.753,4.893))):
        c.camera("Lixing"+name,"力行馆 · "+title,(x,y,s.z(x,y)+1.752),v,21.18)
