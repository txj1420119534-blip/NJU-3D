"""The south portico, jointly located with A13 and the dusk pass V127.

The arc is measured on A28 and E2. The posts and red cheek walls belong
to the same fitted frame. The back of the kiosk and all furniture are
interpretations. Keep the geometry editable and independent of signage.
"""
from math import pi,sqrt
from geometry import rect
from facade import glazed
from field_frame import PORTICO

FRONT,WIDTH,POST,PITCH,AXIS,TOP,SOFFIT,INNER,OUTER,WALL,H = PORTICO
BACK=153.423
HALF=13.08
SAG=7.77
BASE=.302
TAGS=(8,33)


def arc_edge(x):
    """d at the rear edge of the canopy, x measured from the opening axis."""
    radius=.5*(SAG+HALF*HALF/SAG)
    if abs(x)>=HALF:return BACK
    return BACK+SAG-radius+sqrt(radius**2-x*x)


def roof(s):
    m=s.east('field_canopy','南雍楼 | 体育场挑檐、弧形开口与金属包边')
    soff=s.east('field_light','运动场北 | 弧面灯带与板缝',tags=TAGS,level=1)
    # Faceted inner radius. Make the top and soffit meet exactly along the
    # curve. Build the flashing above the waterproof layer on both sides.
    xx=[-WIDTH]+[-HALF+2*HALF*i/64 for i in range(65)]+[WIDTH]
    for i,(x,X) in enumerate(zip(xx,xx[1:])):
        l,r=x+AXIS,X+AXIS
        y,Y=-arc_edge(x),-arc_edge(X)
        pts=[(l,-FRONT),(r,-FRONT),(r,Y),(l,y)]
        m.prism('gunmetal',pts,SOFFIT+.004,TOP-.136)
        m.prism('roof',pts,TOP-.136,TOP-.075)
        m.wall('smoke',(l,y),(r,Y),SOFFIT,TOP,.109,.017)
        m.wall('steel',(l,y),(r,Y),TOP-.051,TOP+.029,.149,.019)
        # A second course in the reveal, following the radiused opening.
        m.wall('grey_tile',(l,y-.137),(r,Y-.137),SOFFIT-.039,SOFFIT+.018,.113,.007)
    m.slab('anodized',AXIS-WIDTH,-FRONT,AXIS+WIDTH,-FRONT+.118,SOFFIT,TOP)
    m.slab('steel',AXIS-WIDTH,-FRONT-.014,AXIS+WIDTH,-FRONT+.139,TOP-.047,TOP+.017)
    m.slab('iron',AXIS-WIDTH,-FRONT+.034,AXIS+WIDTH,-FRONT+.546,SOFFIT-.017,SOFFIT+.161)
    for sign in (-1,1):
        x=AXIS+sign*WIDTH
        m.slab('anodized',x,-FRONT,x-sign*.105,-BACK,SOFFIT,TOP)
        m.slab('steel',x+.017,-FRONT,x-.017,-BACK,TOP-.043,TOP+.026)
    # Cut the ceiling into narrow ribs. V127 shows luminous channels
    # across the span, their side profile bending down towards the kiosks.
    n=48
    def station(x,i):
        y=(-FRONT+.482)*(1-i)-i*(arc_edge(x)+.22)
        z=SOFFIT-.06-.946*i*i
        return (AXIS+x,y,z)
    for i in range(n):
        x,X=[(2*j/n-1)*(WIDTH-.09) for j in (i,i+1)]
        if i%2==0:
            soff.slab('charcoal',AXIS+x-.007,-FRONT-.005,AXIS+x+.007,-FRONT+.003,
                      SOFFIT+.118,TOP-.082)
        for j in range(10):
            l,r=station(x,j/10),station(X,j/10)
            p,q=station(x,(j+1)/10),station(X,(j+1)/10)
            # End bays at the transitions are trimmed to the actual edge.
            soff.poly('iron' if (i//3)%5 else 'gunmetal',[p,q,r,l])
            soff.beam('smoke',l,p,.016,.027)
            if not j:soff.beam('iron',l,r,.147,.159)
            if j==9:
                a,b=(p[0],p[1]+.22,SOFFIT+.04),(q[0],q[1]+.22,SOFFIT+.04)
                soff.poly('smoke',[p,a,b,q])
                soff.beam('anodized',p,q,.106,.088)
            if i%3==0 and 0<i<n:
                a=(l[0],l[1],l[2]-.072)
                b=(p[0],p[1],p[2]-.072)
                soff.beam('steel',l,p,.205,.129)
                soff.beam('light',a,b,.099,.037)
            if j in (2,5,8):soff.beam('joint',l,r,.007,.014)
    # Unbroken soffit around the opening. The fascia behind the light
    # coves remains in the main mesh for lower-detail displays.
    for k in range(3):
        soff.box('iron',AXIS,-FRONT+.19,TOP-.314-.307*k,WIDTH*2,.027,.015)
    for side in (-1,1):
        for j in range(2):
            x=AXIS+side*(WIDTH-6.48-10*j)
            m.box('tar',x,-158.31,TOP-.069,9.12,8.84,.027)
            for q in range(5):
                m.box('iron',x,-154.38-q*1.95,TOP-.051,9.14,.034,.023)


def columns(s):
    # Single part containing exactly the eight cylindrical shafts. Check
    # both end rings after rebuilding and before projecting into each shot.
    p=s.east('field_posts','运动场北 | 八根前柱',tags=TAGS)
    d=s.east('field_fittings','运动场北 | 柱脚、泛光与后柱',tags=TAGS)
    for k in range(8):
        x=AXIS+(k-3.5)*PITCH
        p.cylinder('steel',x,-POST,0,SOFFIT,.162,24)
        d.cylinder('iron',x,-POST,0,.17,.184,20)
        d.cylinder('alum',x,-POST,.13,.167,.191,20)
        # Narrow black collar behind the smooth metal shaft.
        d.cylinder('anodized',x,-POST,SOFFIT-.345,SOFFIT+.272,.188,20)
        d.cylinder('iron',x,-POST,SOFFIT-.273,SOFFIT-.191,.248,20)
        for side in (-1,1):
            a=x+side*.546
            d.cylinder('anodized',a,-POST,.002,.023,.112,16)
            d.cylinder('light',a,-POST,.019,.025,.078,16)
        if k not in (3,4):
            u=154.49
            d.cylinder('iron',x,-u,.004,SOFFIT-.507,.164,18)
            d.cylinder('steel',x,-u,.007,.186,.198,18)


def flanks(s):
    wall=s.east('field_flanks','运动场北 | 两座红墙及收口',tags=TAGS)
    for side in (-1,1):
        lo,hi=sorted((AXIS+side*INNER,AXIS+side*OUTER))
        back=149.74
        wall.slab('vermilion',lo,-WALL,hi,-back,BASE,H)
        wall.slab('rouge',lo-.043,-WALL-.037,hi+.043,-back+.029,H-.092,H+.046)
        for k in range(5):
            z=BASE+k*(H-BASE)/5
            Z=z+(H-BASE)/5-.021
            wall.slab('scarlet',lo,-WALL-.023,hi,-WALL,z+.009,Z)
            wall.slab('vermilion',lo,-WALL-.03,hi,-WALL-.02,Z,Z+.023)
            for sign,x in [(-1,lo),(1,hi)]:
                wall.slab('scarlet',x,-WALL,x+sign*.021,-back,z+.009,Z)
                wall.slab('redwood',x,-WALL,x+sign*.022,-back,Z,Z+.022)
        for q in (.25,.5,.75):
            y=-(WALL+(back-WALL)*q)
            for sign,x in [(-1,lo),(1,hi)]:
                wall.box('rouge',x+sign*.023,y,(H+BASE)/2,.009,.013,H-BASE)
        x=(lo+hi)/2
        wall.box('rouge',x,-WALL-.03,(H+BASE)/2,.012,.013,H-BASE)
        wall.box('stone',x,-(back+WALL)/2,.145,hi-lo+.054,WALL-back+.021,.31)


def kiosk(m,detail,park,side):
    # Two rectangular service rooms on the E2 plan. The door is on the
    # inner return, in the shade. Contents and exact use are unknown.
    cx=AXIS+side*26.412
    front,back=161.405,155.65
    inner=cx-side*4.871
    outer=cx+side*4.871
    lo,hi=sorted((inner,outer))
    m.slab('stone',lo-.14,-front-.077,hi+.14,-back+.075,-.013,.086)
    m.slab('iron',lo-.14,-front-.09,hi+.14,-back+.102,5.842,6.096)
    m.slab('inside',lo,-front,hi,-back,6.082,6.917)
    m.slab('pearl',lo,-front,hi,-back,5.761,5.854)
    for i in range(7):
        a,b=lo+i*(hi-lo)/7,lo+(i+1)*(hi-lo)/7
        m.slab('graphite' if i%4==0 else 'vision',a,-front,b,-front+.054,.109,5.84)
        m.slab('steel',a-.043,-front-.088,a+.043,-front+.082,.066,5.865)
        m.slab('ink',a,-front-.008,b,-front,5.384,5.803)
        for h in (2.901,5.373):
            m.slab('iron',a,-front-.047,b,-front+.045,h,h+.055)
    m.slab('steel',hi-.063,-front-.085,hi+.062,-front+.073,.087,5.881)
    glazed(m,(outer,-front),(outer,-back),.071,5.812,1.443,'graphite','iron')
    glazed(m,(inner,-back),(outer,-back),.072,5.812,1.39,'jade','iron')
    for a,b in ((front,159.47),(157.43,back)):
        glazed(m,(inner,-a),(inner,-b),.063,5.787,1.12,'clear','iron')
    m.box('iron',inner,-158.45,2.993,.139,2.18,.224)
    glazed(m,(inner,-159.47),(inner,-157.43),3.103,5.822,1.0,'clear','iron')
    m.box('walk',inner,-158.45,.043,.359,2.038,.09)
    # Lockers, stone bench and lights inside the covered entry.
    for i in range(5):
        x=outer-side*1.396
        y=-156.514-i*.956
        detail.box('slate',x,y,1.391,1.207,.935,2.61)
        for j in range(3):
            t=x-side*.622
            detail.box('steel',t,y,.569+j*.827,.028,.881,.806)
            detail.box('iron',t-side*.026,y+.314,.616+j*.827,.054,.066,.186)
    for k in (-1,1):
        detail.box('light',cx+2.43*k,-158.35,5.731,.151,4.78,.069)
    detail.box('oak',cx,-160.83,.543,4.58,.49,.109)
    for dx in (-1.995,.0,1.995):
        detail.box('charcoal',cx+dx,-160.83,.305,.321,.277,.446)
    # Visible at the west edge of V127, type intentionally omitted.
    if side<0:
        x=inner+.51
        detail.box('iron',x,-160.743,1.24,.919,.301,2.448)
        detail.box('scarlet',x,-160.912,1.27,.841,.046,2.017)
        for j in range(6):
            detail.box('paper',x,-160.939,1.89-j*.139,.547,.016,.029)
    for j in range(2):
        park.local(m,'bench',cx+2.72*side*(1-2*j),-154.47,.009,pi)


def build(s,park):
    roof(s)
    columns(s)
    flanks(s)
    m=s.east('field_rooms','运动场北 | 两端玻璃亭与平台',tags=TAGS)
    detail=s.east('field_lockers','运动场北 | 亭内家具与灯',level=1,tags=TAGS)
    m.slab('walk',-52.54,-169.296,52.54,-163.969,-.171,.001)
    m.inclined('walk',[(-52.54,-169.913),(52.54,-169.913),
                       (52.54,-169.296),(-52.54,-169.296)],
               [-.039,-.039,.001,.001],.148)
    for side in (-1,1):
        # Flared end of the 4.03 m north_track walkway. Let the apron
        # rise from its actual street grade, on both sides of the stand.
        m.inclined('walk',[(side*x,-d) for x,d in
                   [(54.48,166.23),(54.48,169.77),(52.539,169.77),(52.539,166.23)]],
                   [-.057,-.057,.001,.001],.136)
        kiosk(m,detail,park,side)
        # Keep the buried auditorium open beneath the stair.
        m.slab('step',side*13.1,-164.06,side*35.01,-148.03,-.181,.008)
        m.slab('slate',side*12.97,-164.06,side*13.14,-148.03,-.234,.008)
        for i in range(3):
            park.local(m,'tree',side*(54.+i*4.5),-169+i*4.9,-.07,i,k=.88)
        for i in range(2):
            x=side*(36.62+4.27*i)
            m.slab('moss',x-1.72,-163.88,x+1.87,-150.29,-.16,.016)
            for j in range(3):
                park.local(m,'tree',x,-161.79+j*4.56,.01,.72*i,k=.764,conf=(i+j)%3)
    s.avoid(m,rect(.4,-156,91.,35))
    s.meta['field_portico']=dict(fitted=list(PORTICO),rear_m=BACK,hole_m=[2.*HALF,SAG])
