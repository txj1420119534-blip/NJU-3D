"""The 500-seat hall beneath the field stand.

Seat section and stage edge follow A32. Width, room finishes and circulation
are provisional. Distances d run south along the local axis, z is campus Z.
"""
from math import pi
from geometry import AXIS,wing
from circulation import install_lift,cut_plate

FIRST,PITCH,LINK=126.243113,1.054576,2.224890
REAR,RISE,EXTRA=-4.102564,.297350,.364146
CX=.131
PITCH_X=.532
LANE=1.274
MIDDLE=7.5*PITCH_X
INNER=MIDDLE+LANE
OUTER=INNER+12*PITCH_X
W=12.706
AISLE=MIDDLE+LANE*.5
SIDE=12.094
LEFT=CX-W
RIGHT=CX+W
STAGE_D=146.248
STAGE=-7.241
BACK=155.06
SCREEN=154.204
ROOM=124.244
GALLERY=125.294
GALLERY_Z=2.356
CHAIR='report_seats'
LIFT_X=-10.079
LIFT_D=122.49
STAIR_W=2.328
STAIR_A=-3.641
STAIR_RUN=4.004
STAIR_MID=1.555
STAIR_B=STAIR_A+2*STAIR_RUN+STAIR_MID
CAB=(LIFT_X-1.18,-LIFT_D-1.34,LIFT_X+1.18,-LIFT_D+1.34)
SLOT=(STAIR_A,-LIFT_D-STAIR_W*.5,STAIR_B,-LIFT_D+STAIR_W*.5)
LOW_D=118.25


def row(j):
    return (FIRST+PITCH*j+LINK*(j>=6),REAR-RISE*j-EXTRA*(j>=6))


FLOOR=row(12)[1]
END=row(12)[0]+PITCH*.5
NORTH,SOUTH=row(5)[0]+PITCH*.5,row(6)[0]-PITCH*.5
CROSS=(NORTH+SOUTH)*.5
STEP=(RISE+EXTRA)/4
MID_Z=row(5)[1]-2*STEP
STAGE_RISE=(STAGE-FLOOR)/5


def ranges():
    for a,b in [(-OUTER,-INNER),(-MIDDLE,MIDDLE),(INNER,OUTER)]:
        yield a+CX,b+CX,True
    for a,b in [(-W,-OUTER),(-INNER,-MIDDLE),(MIDDLE,INNER),(OUTER,W)]:
        yield a+CX,b+CX,False


def treads():
    """Intervals across the four parallel gangways, split at half risers."""
    for j in range(13):
        d,z=row(j)
        a=d-PITCH*(.5 if j in (0,6) else .25)
        b=d+PITCH*(.5 if j in (5,12) else .25)
        yield a,b,z
        if j==5:
            for u,v,h in [(NORTH,NORTH+.374,z-STEP),
                          (NORTH+.374,SOUTH-.374,MID_Z),
                          (SOUTH-.374,SOUTH,MID_Z-STEP)]:
                yield u,v,h
        elif j!=12:
            yield b,b+.5*PITCH,z-.5*RISE


def seats():
    for j in range(13):
        d,z=row(j)
        for g,(a,b,n) in enumerate([(-OUTER,-INNER,12),(-MIDDLE,MIDDLE,15),(INNER,OUTER,12)]):
            for k in range(n):
                # The front row leaves three chair spaces on the west side.
                # The back row has a double space on either side of its middle bank.
                if (j==0 and g==1 and (k<2 or k>=n-2)) or (j==12 and g==0 and k>=n-3):continue
                yield j,CX+a+(b-a)*(k+.5)/n,d,z


def bowl(scene,m):
    from southwest import chair
    shared=chair(scene,CHAIR,'报告厅 | 吸声翻座',.517)
    counts=[0]*13
    for j,x,d,z in seats():
        shared.add(*wing(x,-d),z,AXIS-pi*.5)
        counts[j]+=1
    assert sum(counts)==500
    scene.meta['sunken_seats']=sum(counts)
    scene.meta['report_hall']=dict(seats=counts,levels=[row(j) for j in range(13)],
                                   stage=STAGE,front=FLOOR,landing=REAR)
    for a,b,bank in ranges():
        if bank:
            for j in range(13):
                d,z=row(j)
                y,Y=d-.5*PITCH,d+.5*PITCH
                m.slab('slate',a,-Y,b,-y,z-.346,z)
                m.slab('oak',a,-Y,b,-Y+.033,z-.294,z-.01)
                m.slab('bronze',a,-Y-.006,b,-Y+.016,z-.031,z+.001)
            # Full-width passage between the two flights.
            for d,D,z in treads():
                if NORTH-.00001<=d<SOUTH-.00001:m.slab('grey_tile',a,-D,b,-d,z-.245,z)
        else:
            last=REAR
            for d,D,z in treads():
                m.slab('grey_tile',a,-D,b,-d,z-.274,z)
                if last>z+.04:
                    m.slab('brass',a+.034,-d-.014,b-.034,-d+.044,last-.026,last+.002)
                    for x in (a+.133,b-.133):
                        m.box('light',x,-d-.004,last-.078,.15,.019,.032)
                last=z
    # Shallow side strip carries a handrail beside each outer gangway.
    for side in (-1,1):
        x=CX+side*(W-.124)
        for lo,hi in ((0,5),(6,12)):
            d,z=row(lo)
            D,Z=row(hi)
            m.tube('brass',(x,-d+.227,z+.891),(x,-D-.211,Z+.793),.038,n=10)
            for j in range(lo,hi+1,2):
                t,u=row(j)
                m.tube('iron',(x,-t,u+.842),(x+side*.16,-t,u+.842),.021)
    m.slab('teak',LEFT,-STAGE_D,RIGHT,-END,FLOOR-.339,FLOOR)
    m.slab('teak',LEFT,-BACK,RIGHT,-STAGE_D,FLOOR-.339,FLOOR)
    m.slab('oak',CX-9.65,-BACK,CX+9.65,-STAGE_D,FLOOR,STAGE)
    for side in (-1,1):
        x=CX+side*8.439
        m.stair('oak',x,-STAGE_D+1.51,FLOOR,1.51,1.986,5*STAGE_RISE,5,-pi/2,'brass')
        for xx in (x-1.,x+1.):
            m.rail((xx,-STAGE_D+1.507,FLOOR),(xx,-STAGE_D,STAGE),.926,1.668,'brass')
    for i in range(85):
        x=CX-7.179+i*.17
        m.box('cedar',x,-STAGE_D-.008,(FLOOR+STAGE)/2,.155,.051,STAGE-FLOOR-.028)
    m.box('light',CX,-STAGE_D+.021,STAGE-.06,14.63,.038,.022)
    for i in range(24):
        m.box('teak',CX,-STAGE_D-.332-i*.352,STAGE-.002,19.168,.007,.006)
    # Wing behind the east curtain continues at stage level.
    m.slab('oak',CX+9.65,-BACK,RIGHT,-149.6,FLOOR,STAGE)
    m.rail((CX+9.739,-149.56,STAGE),(RIGHT,-149.56,STAGE),1.14,1.6,'iron',True)


def entry(scene):
    """An estimated pair of flights behind the red folding wall."""
    q=scene.east('report_entry','南雍楼 | 报告厅双跑梯与前室')
    m=scene.east('report_doors','南雍楼 | 报告厅声闸与观摩窗')
    install_lift(scene,scene.east,'report','报告厅','南雍楼',LIFT_X,-LIFT_D,
                 (FLOOR,REAR,0.),('B2','B1','1'),wing(LIFT_X,-LIFT_D),AXIS)
    # Place the approach at the east end, below the existing ceiling.
    # A full width passage remains along both sides at the bottom.
    cut_plate(q,'terrazzo',LEFT,-ROOM,RIGHT,-LOW_D,REAR-.292,REAR,[CAB])
    q.slab('slate',LEFT,-LOW_D,RIGHT,-LOW_D+.18,FLOOR-.14,0.)
    q.slab('slate',RIGHT,-ROOM,RIGHT+.191,-LOW_D,FLOOR-.14,-.016)
    q.slab('slate',LEFT-.19,-ROOM,LEFT,-LOW_D,REAR-.25,-.018)
    a=STAIR_A
    mid=a+STAIR_RUN
    high=mid+STAIR_MID
    b=STAIR_B
    for x,z in [(a,REAR),(high,REAR/2)]:
        q.stair('walk',x,-LIFT_D,z,STAIR_RUN,STAIR_W,-REAR/2,13,0,'bronze',.221)
        q.inclined('white',[(x,-LIFT_D-h) for h in (-1.138,1.138)]+
                   [(x+STAIR_RUN,-LIFT_D-h) for h in (1.138,-1.138)],
                   [z-.018,z-.018,z-REAR/2-.018,z-REAR/2-.018],.225)
        for i in range(13):
            for side in (-1,1):
                q.box('light',x+STAIR_RUN*i/13-.002,-LIFT_D+side*.965,
                      z-(i+.51)*REAR/26,.018,.19,.031)
    q.box('walk',(mid+high)/2,-LIFT_D,REAR/2-.134,STAIR_MID,STAIR_W,.268)
    for side in (-1,1):
        y=-LIFT_D+side*STAIR_W*.5
        q.rail((a,y,0.),(b,y,0.),1.103,1.392,'iron',True)
        for (x,z),(X,Z) in [((a,REAR),(mid,REAR/2)),((mid,REAR/2),(high,REAR/2)),
                            ((high,REAR/2),(b,0.))]:
            q.rail((x,y,z),(X,y,Z),.965,1.392,'iron')
            q.beam('oak',(x,y,z+1.003),(X,y,Z+1.003),.075,.062)
        q.beam('oak',(a,y,1.139),(b,y,1.139),.096,.069)
    q.rail((a,-LIFT_D-STAIR_W*.5,0.),(a,-LIFT_D+STAIR_W*.5,0.),1.103,1.24,'iron',True)
    q.box('oak',a,-LIFT_D,1.139,.096,STAIR_W,.069)
    # Keep the low area underneath the landing out of the walking circuit.
    for y in (-LIFT_D-1.118,-LIFT_D+1.118):
        q.inclined('ivory',[(a,y-.04),(mid+.002,y-.04),(mid+.002,y+.04),(a,y+.04)],
                   [REAR-.066,REAR/2-.077,REAR/2-.077,REAR-.066],.154)
    q.slab('oak',mid-.19,-LIFT_D-1.157,high,-LIFT_D+1.157,REAR,REAR/2-.117)
    for x in (-7.21,7.21):
        q.box('oak',x,-LOW_D-.112,(REAR-.211)*.5,9.977,.071,-REAR-.283)
        q.box('light',x,-LOW_D-.166,-.416,9.89,.033,.047)
    q.slab('slate',LEFT,-FIRST+PITCH*.5,RIGHT,-ROOM,REAR-.336,REAR)
    for x,X in [(LEFT,CX-AISLE-1.23),(CX-AISLE+1.23,CX+AISLE-1.23),(CX+AISLE+1.23,RIGHT)]:
        m.slab('redwood',x,-ROOM-.109,X,-ROOM+.098,REAR-.165,-.227)
        n=round((X-x)/.375)
        for i in range(n):
            m.box('teak',x+(i+.5)*(X-x)/n,-ROOM-.13,-1.74,.088,.063,2.691)
            m.box('oxblood',x+(i+.5)*(X-x)/n,-ROOM+.125,-2.052,(X-x)/n-.018,.066,3.409)
    for sign in (-1,1):
        x=CX+sign*AISLE
        m.box('iron',x,-ROOM,-.762,2.467,.37,1.124)
        m.box('light',x,-ROOM+.206,-1.061,2.338,.084,.087)
        for j in (-1,1):
            m.box('oak',x+1.209*j,-ROOM,REAR+1.401,.122,.407,2.802)
            m.box('bronze',x+1.145*j,-ROOM,REAR+1.401,.03,.411,2.802)
    for x,X in [(LEFT,-3.121),(3.121,RIGHT)]:
        m.slab('charcoal',x,-GALLERY-.146,X,-GALLERY+.072,-.31,4.78)
        for j in range(24):
            m.box('cedar',x+(X-x)*(j+.5)/24,-GALLERY+.091,1.93,(X-x)/24-.019,.081,3.773)
    # Sight line from the ground floor, sealed by a glazed observation panel.
    m.slab('iron',-3.122,-GALLERY-.133,3.122,-GALLERY+.061,-.255,.732)
    m.slab('iron',-3.122,-GALLERY-.133,3.122,-GALLERY+.061,2.265,4.81)
    m.box('clear',0,-GALLERY-.016,1.499,6.246,.042,1.539)
    for x in (-3.12,-1.56,0.,1.56,3.12):
        m.box('steel',x,-GALLERY,1.51,.064,.137,1.614)
    m.box('oak',0,-GALLERY,.773,6.244,.291,.085)
    m.box('light',0,-GALLERY+.067,2.413,6.11,.037,.041)


def service(scene):
    """Step-free route from the lower landing to the stage behind its east wing."""
    m=scene.east('report_service','南雍楼 | 下层通道与台侧坡道')
    outer=-15.972
    u=LOW_D
    # West side gallery and the lift lobby beneath the rear passage.
    cut_plate(m,'grey_tile',outer,-ROOM,-5.189,-u,FLOOR-.32,FLOOR,[CAB])
    m.slab('grey_tile',outer,-149.61,LEFT,-ROOM,FLOOR-.32,FLOOR)
    m.slab('ivory',outer-.18,-149.71,outer,-u,FLOOR-.249,REAR-.109)
    from garage_frame import ROAD,HATCH
    for x,X in ((outer,ROAD-HATCH),(ROAD+HATCH,LEFT)):
        m.slab('ivory',x,-u,X,-u+.178,FLOOR-.249,REAR-.109)
    m.slab('ivory',ROAD-HATCH,-u,ROAD+HATCH,-u+.178,FLOOR+2.668,REAR-.109)
    m.box('light',ROAD,-u+.194,FLOOR+2.622,1.934,.086,.062)
    m.slab('ivory',outer,-149.804,LEFT,-149.61,FLOOR-.249,REAR-.109)
    m.slab('ivory',outer,-149.64,LEFT,-u,REAR-.378,REAR-.129)
    m.slab('slate',-5.189,-ROOM,-4.986,-u,FLOOR-.26,REAR)
    m.slab('slate',LEFT,-ROOM-.192,-5.189,-ROOM,FLOOR-.268,REAR)
    m.slab('iron',outer+.129,-149.406,outer+.155,-u+.129,FLOOR+.083,FLOOR+.162)
    for j in range(12):
        d=u+(j+.5)*2.589
        m.box('oak',outer+.018,-d,(FLOOR+REAR)*.5,.122,2.554,3.481)
        m.box('light',-14.19,-d,REAR-.429,.191,2.075,.108)
        m.box('brass',outer+.099,-d,FLOOR+1.012,.063,2.569,.066)
    # Entrance through a deliberate gap in the west perimeter. A separate
    # gap behind each curtain leads to the backstage ramp.
    m.slab('walk',LEFT,-160.425,-6.54,-BACK,FLOOR-.278,FLOOR)
    m.slab('walk',6.54,-160.425,RIGHT,-BACK,STAGE-.278,STAGE)
    m.inclined('walk',[(-6.54,-160.425),(6.54,-160.425),(6.54,-BACK),(-6.54,-BACK)],
               [FLOOR,STAGE,STAGE,FLOOR],.3)
    m.slab('inside',LEFT,-160.704,RIGHT,-160.425,FLOOR-.279,-.721)
    m.slab('inside',LEFT-.221,-160.425,LEFT,-BACK,FLOOR-.298,-.71)
    m.slab('inside',RIGHT,-160.425,RIGHT+.222,-BACK,FLOOR-.298,-.71)
    m.slab('white',LEFT,-160.428,RIGHT,-BACK,-3.145,-2.97)
    m.slab('wine_seam',CX-9.737,-BACK-.185,CX+9.737,-BACK,FLOOR-.328,-.801)
    for y in (-BACK-.238,-160.314):
        m.tube('steel',(-6.54,y,FLOOR+.97),(6.54,y,STAGE+.97),.049,n=9)
        for j in range(13):
            x=(j-6)*1.09
            z=FLOOR+(STAGE-FLOOR)*j/12
            m.box('steel',x,y,z+.465,.049,.038,.938)
    for j in range(9):
        m.box('light',(j-4)*2.774,-157.693,-3.219,2.27,.315,.127)
        m.box('oak',(j-4)*2.774,-160.4,-5.232,2.758,.067,3.659)
    m.box('light',-7.669,-122.21,REAR-.432,1.404,2.938,.101)


def envelope(s):
    """Soffit is separate from the stepped exterior. No shared flat cap."""
    from ridge import height
    q=s.east('report_envelope','南雍楼 | 报告厅侧墙与台口')
    a=s.east('report_linings','南雍楼 | 报告厅吸声构件与折面顶棚',level=1)
    # A32 has a short horizontal stretch before the sloping hall ceiling.
    # The ground-floor slab ends behind the first row, not above tier one.
    q.slab('iron',LEFT,-GALLERY-.02,RIGHT,-ROOM,-.389,-.25)
    q.slab('iron',LEFT,-129.757,RIGHT,-GALLERY,GALLERY_Z+.105,GALLERY_Z+.36)
    for j in range(5):
        for x in (CX-8.27,CX,CX+8.27):
            y=-GALLERY-.444-.884*j
            a.box('teak',x,y,GALLERY_Z+.054,8.178,.848,.108)
            a.box('light',x,y-.404,GALLERY_Z-.016,7.779,.049,.034)
    def soff(d):
        return GALLERY_Z+.165-.1538*max(0.,d-131.49)
    # Narrow light slots separate the bands of the large ceiling.
    for j in range(10):
        d=129.711+2.547*j
        D=d+2.547
        for n in range(-2,3):
            x=CX+n*4.972
            l,r=x-2.477,x+2.477
            z=soff(d)-abs(n)*.102
            Z=soff(D)-abs(n)*.102
            q.inclined('iron',[(l,-d),(r,-d),(r,-D),(l,-D)],
                       [z+.12,z+.12,Z+.12,Z+.12],.129)
            a.inclined(('cedar','oak','teak')[abs(n)],[(l,-d-.051),(r,-d-.051),
                       (r,-D+.101),(l,-D+.101)],[z,z,Z+.104,Z+.104],.168)
            a.box('light',x,-D+.104,Z-.096,4.911,.086,.086)
            for k in range(-3,4):
                X=x+k*.703
                a.beam('oak',(X,-d-.063,z-.172),(X,-D+.108,Z-.067),.052,.048)
            if j%2==0:
                for h in (-1,1):
                    a.cylinder('iron',x+1.577*h,-d-1.176,z-.487,z-.204,.194,14)
                    a.cylinder('light',x+1.577*h,-d-1.176,z-.5,z-.461,.136,14)
    for side in (-1,1):
        x=CX+side*W
        # Close to the real soffit. The narrow western gallery joins the
        # hall only in the clear flat area before the proscenium.
        for j in range(16):
            d=ROOM+(BACK-ROOM)*j/16
            D=ROOM+(BACK-ROOM)*(j+1)/16
            z=height(D)-.72 if d>=129.7 else GALLERY_Z+.34
            z=max(z,soff(d)+.13)
            opening=(side<0 and 142.<d<146.)
            low=FLOOR+3.029 if opening else FLOOR-.266
            q.slab('inside',x,-D,x+.222*side,-d,low,z)
            # Pointed return on each panel gives changing specular highlights.
            X=x-side*.043
            for h in range(3):
                l=low+.016+(z-low)*h/3
                r=low-.016+(z-low)*(h+1)/3
                a.wall(('teak','cedar','redwood')[h],(X,-d-.027),(X-side*.08,-D+.027),l,r,.046)
                a.box('light' if h==1 else 'brass',X-side*.139,-D+.054,(l+r)/2,.062,.049,r-l)
                if h==1:
                    for i in range(6):
                        u=(i+.5)/6
                        a.box('oak',X-side*(.039+.079*u),-d-(D-d)*u,(l+r)/2,.047,.043,r-l)
        # A folded side curtain and paired speaker stacks frame the projection.
        # The ramp ceiling behind is lower. Close the plenum over both wings.
        x=CX+side*11.18
        q.box('teak',x,-154.928,-2.067,3.055,.283,2.267)
        q.box('brass',x,-154.782,-3.232,3.021,.077,.09)
        q.box('light',x,-154.831,-3.299,2.816,.096,.054)
        for i in range(-8,9):
            a.box('redwood',x+i*.17,-154.747,-2.364,.104,.116,1.587)
        for j in (-1,1):
            a.box('teak',x+j*1.308,-154.889,-5.318,.169,.305,4.186)
        # A narrow timber edge below the rim of the stepped stand.
        xx=CX+side*12.467
        q.inclined('teak',[(xx-.219,-129.714),(xx+.219,-129.714),
                           (xx+.219,-155.146),(xx-.219,-155.146)],
                   [2.404,2.404,-1.331,-1.331],.259)
        x=CX+side*8.347
        q.box('iron',x,-154.62,-4.291,2.859,.439,6.266)
        for i in range(29):
            X=CX+side*(6.782+i*.103)
            d=153.707+.158*(i%2)
            a.wall('winery' if i%2 else 'upholstery',(X,-d),
                   (X+side*.103,-(153.865 if not i%2 else 153.707)),STAGE-.02,-1.537,.064)
        for i in range(5):
            a.box('inside',CX+side*7.872,-151.94,-1.749-i*.339,.846,.674,.328)
            a.box('coalbrick',CX+side*7.872,-151.596,-1.782-i*.339,.749,.028,.247)
        for i in range(5):
            v=CX+side*7.872-.313+i*.157
            a.box('iron',v,-151.573,-2.444,.013,.049,1.61)
        for i in range(2):
            a.tube('steel',(CX+side*7.872+.26*(-1)**i,-151.94,-1.715),
                   (CX+side*7.872+.26*(-1)**i,-151.94,-.842),.017)
    q.slab('charcoal',CX-6.968,-154.756,CX+6.968,-SCREEN,STAGE,-1.339)
    q.slab('white',CX-6.166,-SCREEN-.008,CX+6.166,-SCREEN+.063,-5.204,-1.736)
    for x in (CX-6.262,CX+6.262):
        q.box('brass',x,-SCREEN+.048,-3.47,.066,.094,3.74)
    for i in range(92):
        a.box('teak',CX+(i-45.5)*.141,-SCREEN+.074,-6.271,.087,.044,1.793)
    # The upper inspection strip sits behind the opening, outside the B1 doors.
    for k in (-1,1):
        for i in range(30):
            x=CX+k*(3.251+i*.305)
            a.box('teak',x,-GALLERY-.177,.972,.263,.137,2.471)
        a.box('brass',CX+k*7.796,-GALLERY-.223,-.229,9.331,.204,.086)
        a.box('light',CX+k*7.796,-GALLERY-.235,-.337,9.193,.098,.041)
    podium(a)


def podium(m):
    x=CX+5.256
    y=-150.626
    m.box('iron',x,y,STAGE+.038,1.348,.775,.076)
    m.box('teak',x,y,STAGE+.527,1.126,.591,1.049)
    m.box('redwood',x,y+.292,STAGE+.631,1.217,.078,.963)
    m.box('oak',x,y,STAGE+1.108,1.462,.841,.103)
    m.box('brass',x,y+.334,STAGE+.89,1.197,.016,.022)
    for side in (-1,1):
        p=(x+side*.389,y+.196,STAGE+1.143)
        q=(x+side*.236,y-.071,STAGE+1.426)
        m.tube('iron',p,q,.018)
        m.tube('iron',q,(q[0],q[1]-.086,q[2]+.032),.037)
    for j in (-1,1):
        x=CX+j*3.528
        m.box('steel',x,-146.733,STAGE+.22,.916,.486,.43)
        m.box('coalbrick',x,-146.49,STAGE+.231,.882,.026,.398)


def build(s):
    hall=s.east('sunken_theatre','南雍楼 | 五百席地下报告厅')
    bowl(s,hall)
    entry(s)
    service(s)
    envelope(s)
