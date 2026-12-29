"""West annexe of building 21, derived from the two official plan silhouettes.

The arch towards the hill, water edge and central recess can be picked
independently in M1 and M2. The narrow rim at the right of G18 supplies
one conditional height, not a complete elevation. Glazing, covered
entrance, seats, internal height and guards are hypotheses.
"""
from math import asin
from tech import part
from geometry import rect
from tech_cafe import X
from tech_crossing import MID,LIMIT,PLAZA


R=99.34
HALF=31.76
DECK=.057
RIVER=110.75
GATE=3.817
EAST=-79.369
DOCK=-107.24
EAVE=7.830296


def edge(y):
    if abs(y)<7.499:return -82.768
    return EAST if abs(y)<27.972 else -82.334


def basin(m):
    lo,hi=-60.26,40.87
    ys=[lo+j*(hi-lo)/68 for j in range(69)]
    curve=[(-X(RIVER,y),y) for y in ys]
    flat=-77.241
    # The surface must be higher than the older concentric paving.
    m.prism('pond',curve+[(flat,hi),(flat,lo)],-.113,.006)
    m.path('stone',curve+[(flat,hi),(flat,4.151)],.38,.285,.159)
    m.path('stone',[(flat,-4.151),(flat,lo),curve[0]],.38,.285,.159)
    for i in (-1,1):
        m.rail((flat,4.153*i,.16),(flat,hi if i>0 else lo,.16),1.012,1.881,'steel',True)
        m.rail((-82.722,GATE*i,DECK),(flat,GATE*i,DECK),1.071,1.557,'steel',True)
    for y in (hi,lo):
        m.rail((-X(RIVER,y),y,.158),(flat,y,.158),1.067,1.523,'steel',True)
    for p,q in zip(curve,curve[1:]):
        m.rail((*p,.157),(*q,.157),1.018,1.677,'steel')
    for y in (-50.767,-41.086,35.193):
        m.cylinder('ivory',-84.568,y,-.021,.274,.976,21)
        m.cylinder('gravel',-84.568,y,.262,.306,.834,21)


def landing(m):
    m.slab('cedar',DOCK,-2.343,-98.,2.343,-.162,DECK)
    for j in range(35):
        m.slab('teak',DOCK+j*.232,-2.341,DOCK+j*.232+.219,2.341,DECK-.02,DECK+.01)
    for i in (-1,1):
        m.rail((DOCK,i*2.287,DECK),(-98.781,i*2.287,DECK),1.081,1.51,'steel',True)
    m.rail((DOCK,-2.287,DECK),(DOCK,2.287,DECK),1.081,1.51,'steel',True)
    m.slab('terrazzo',-83.04,-GATE,-77.155,GATE,-.168,DECK)
    # The central link has a high return, unlike the lower curved wing.
    m.slab('pearl',-82.78,-GATE,-LIMIT,GATE,MID-.478,MID)
    m.slab('walk',-82.768,-GATE,-LIMIT,GATE,PLAZA-.513,PLAZA)
    from facade import glazed
    for i in (-1,1):
        a,b=(-82.768,i*(GATE-.183)),(-LIMIT,i*(GATE-.183))
        glazed(m,a,b,MID,PLAZA-.491,1.451,'jade','iron')
        m.rail((*a,PLAZA),(*b,PLAZA),1.187,1.424,'iron',True)
        m.rail((*b,PLAZA),(-LIMIT,i*7.427,PLAZA),1.187,1.424,'iron',True)
        m.box('carbon',-77.042,i*(GATE-.381),MID*.5,.59,.617,MID)
        m.box('cherry',-.5*(82.768+LIMIT),i*GATE,MID-.249,82.768-LIMIT,.149,.541)
    m.rail((-82.687,-GATE,PLAZA),(-82.687,GATE,PLAZA),1.177,1.463,'iron',True)
    m.slab('slate',-86.68,-GATE,-82.762,GATE,PLAZA-.321,PLAZA+.01)
    for p,q in (((-82.768,GATE),(-86.68,GATE)),((-86.68,GATE),(-86.68,-GATE)),
                ((-86.68,-GATE),(-82.768,-GATE))):
        glazed(m,p,q,EAVE,PLAZA-.32,1.328,'jade','iron',cross=0)


def pavilion(m,park):
    from facade import glazed
    n=19
    ys=sorted({j*HALF/n for j in range(-n,n+1)}|
              {i*t for i in (-1,1) for t in (2.041,7.499,27.972)})
    cap=EAVE-.183
    for k,(y,Y) in enumerate(zip(ys,ys[1:])):
        v=(y+Y)*.5
        a,b=(-X(R,y),y),(-X(R,Y),Y)
        e=edge(v)
        P=[a,b,(e,Y),(e,y)]
        m.prism('terrazzo',P,-.149,DECK)
        z,z0,h,glass=cap,DECK,.243,'clear'
        m.prism('pearl',P,z-.472,z)
        m.wall('alloy',a,b,z-.532,z+h,.309,.017)
        c,d=(e,y),(e,Y)
        if abs(v)>2.041:
            glazed(m,a,b,z0,z-.469,1.57,glass,'iron',cross=0)
            m.wall('iron',a,b,z-1.253,z-1.17,.118)
            r=R+.358
            if Y-y>1.08:
                m.box('ivory',-X(r,y),y,(z+z0-.478)*.5,.811,.087,z-z0-.468,-asin(y/r))
        else:
            m.wall('cherry',a,b,3.962,z-.455,.209)
        if abs(v)>2.964:
            glazed(m,c,d,z0,z-.465,1.592,glass,'iron',cross=0)
        else:
            m.wall('cherry',c,d,4.142,z-.436,.194)
        m.wall('carbon',c,d,z-.501,z+h,.216,.033)
        # Light band over narrow service zone.
        m.prism('roof',[(e-.132,y),(e-.132,Y),(e-6.918,Y),(e-6.918,y)],cap,cap+.127)
        m.wall('steel',a,b,cap+.213,cap+.383,.181)
        if Y-y>1.04:
            m.wall('alloy',(-X(R-.368,y),y),(e-7.046,y),cap+.036,cap+.146,.09)
    for i in (-1,1):
        for x,X0,y in ((EAST,-82.768,7.499),(EAST,-82.334,27.972),
                       (-82.334,-X(R,HALF),HALF)):
            m.slab('cherry' if i<0 else 'graphite',x,i*y-.16,X0,i*y+.16,DECK,cap+.223)
        m.slab('ivory',-82.334,i*31.5,-X(R,HALF),i*31.92,EAVE-.129,EAVE+.129)
        for j in range(6):
            y=i*(5.694+4.525*j)
            for x in (-84.65,-X(R-1.288,y)):
                m.cylinder('titanium',x,y,DECK,cap-.45,.202,11)
            m.box('opal',-88.89,y,cap-.496,5.947,.168,.066)
            if j<5:
                m.box('charcoal',-85.39,y,.273,.944,2.667,.397)
                for k in range(6):
                    m.box('oak',-85.827+k*.171,y,.512,.162,2.731,.094)
            if j%2==0:
                park.local(m,'human',-86.89,y+.263,DECK,i*j*.794)
        for j in range(3):
            m.box('scarlet',-82.636,i*(3.261+j*.366),2.13,.534,.124,4.222)
    m.slab('cherry',-82.829,-4.719,-80.677,4.719,3.937,4.231)


def build(s,park):
    m=part(s,'west','西侧弧楼、水庭和西向平台')
    s.avoid(m,rect(-94.,-9.714,36.,104.861))
    basin(m)
    landing(m)
    pavilion(m,park)
    s.meta['tech_west']=dict(radius=R,y_span=2*HALF,eave=EAVE,water_edge=RIVER,
                             landing=DOCK,level=DECK)
