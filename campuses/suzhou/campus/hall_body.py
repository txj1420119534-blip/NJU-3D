"""West auditorium, exterior and public-side vestibule.

Dimensions from the G02 / V124 / V125 adjustment. The stepped auditorium
proper is not surveyed; it remains a closed, editable mass behind the foyer.
"""
from math import pi,cos,sin
import shapely as sh
from geometry import rect,arc,lerp
from contour import extrude
from hall_frame import PROFILES,WIDTH,DEPTH,HEIGHT
from facade import glazed

DECK=4.398
LO=.048


def roof(m,park):
    # Three nested contours read in the aerial pair. The two lifted lips
    # cast real shadows on the outer sheets; no baked-in chevron pattern.
    edges=[[(x,y,h) for x,y in rect(0.,0.,w,d)] for w,d,h in PROFILES]
    for j in range(2):
        lower,upper=edges[j:j+2]
        drop=.381 if j==0 else .249
        seam=[(x,y,z-drop) for x,y,z in upper]
        for i in range(4):
            a,b=lower[i-1],lower[i]
            c,d=seam[i-1],seam[i]
            u,v=upper[i-1],upper[i]
            m.poly('roof',[a,b,d,c])
            m.poly('charcoal',[c,d,v,u])
            m.beam('slate',a,c,.207,.174)
            m.beam('alum',u,v,.183,.129)
            m.beam('gunmetal',a,b,.219,.147)
            n=round((WIDTH if j==0 else PROFILES[1][0])/.492)
            for k in range(1,n):
                first=lerp(a,b,k/n)
                last=lerp(c,d,k/n)
                m.beam('steel',first,last,.035,.046)
    m.box('slate',0,0,HEIGHT-.201,WIDTH-.12,DEPTH-.12,.302)
    m.box('teak',0,0,HEIGHT-.398,WIDTH-.49,DEPTH-.49,.122)
    for k in (-1,1):
        for j in range(83):
            f=(j-41)*.596
            m.box('charcoal',f,k*23.771,HEIGHT-.494,.057,2.821,.131)
            m.box('charcoal',k*23.939,f,HEIGHT-.493,2.798,.057,.133)
    w,d,h=PROFILES[2]
    # Small central light: twelve rows of four triangular fields divided by
    # diagonal ribs, with real panels. The glazing specification is estimated.
    n=12
    for i in range(n):
        x=(i+.5-n/2)*w/n
        for j in range(n):
            y=(j+.5-n/2)*d/n
            distance=abs(abs(i-5.5)-abs(j-5.5))
            mat='slate' if distance<.5 else 'alum' if distance<=1 else 'sky'
            m.box(mat,x,y,h+.029,w/n-.034,d/n-.034,.104)
    m.box('gunmetal',0.,0.,h-.027,w,d,.067)
    for side in (-1,1):
        m.beam('steel',(-w/2,side*d/2,h+.096),(w/2,-side*d/2,h+.096),.162,.138)
    for j in range(n+1):
        m.box('alum',w*(j/n-.5),0.,h+.071,.047,d,.08)
        m.box('steel',0.,d*(j/n-.5),h+.071,w,.042,.073)


def frame(m,park):
    # The centre remains a closed hall. Recess the column ring and lift the
    # west and east wings off the promenade to allow continuous passage.
    m.slab('limestone',-19.97,-22.16,19.97,9.842,.016,8.091)
    m.slab('walk',-31.32,-23.68,31.32,24.19,-.251,.034)
    m.slab('base',-20.11,-22.19,20.11,9.94,7.876,8.323)
    m.slab('stone',-21.58,9.17,21.58,18.48,8.06,19.37)
    for k in (-1,1):
        # Slender fins over a recessed pane beneath a planted roof.
        x=k*24.68
        m.box('inside',x,-1.12,10.,5.31,37.68,11.24)
        # The jamb and lintel leave a real opening to the external deck.
        m.slab('cloud',k*19.965,-20.465,k*23.175,13.273,4.554,17.134)
        m.slab('cloud',k*19.965,13.273,k*23.175,18.045,7.291,17.134)
        m.slab('stone',k*21.904,13.273,k*22.146,17.797,DECK,7.343)
        m.box('teak',x,-1.18,16.892,9.19,40.43,.255)
        m.box('slate',x,-1.18,17.143,9.237,40.51,.268)
        m.box('field_lawn',x,-1.18,17.316,8.656,39.594,.117)
        m.path('alum',rect(x,-1.18,9.097,40.123),.164,.394,17.47,True)
        for i in range(3):
            m.box('base',k*26.129,-15.2+11.8*i,17.403,1.14,1.03,.074)
        for z0,z1 in [(DECK,7.983),(8.18,16.689)]:
            glazed(m,(27.823*k,-20.66),(27.823*k,18.326),z0,z1,1.77,'graphite',
                   'charcoal',cross=2,splits=21)
        glazed(m,(k*21.116,-20.87),(k*27.84,-20.87),8.08,16.832,
               1.57,'vision','charcoal',cross=3)
        m.box('limestone',k*27.634,-1.189,8.075,2.111,40.457,.296)
        m.box('stone',k*21.681,-20.942,12.241,1.502,1.858,9.55)
        for i in range(22):
            y=-20.67+1.857*i
            m.box('gunmetal',28.146*k,y,12.47,.749,.154,8.431)
            m.box('iron',28.48*k,y,12.47,.107,.193,8.411)
        # Continuous low-level arcade and accessible north connection.
        m.slab('stone',k*19.941,-24.81,k*31.12,23.63,DECK-.561,DECK)
        for j in range(8):
            y=-23.8+j*6.559
            for u in (21.183,29.81):
                m.box('cloud',u*k,y,2.117,.669,.703,4.378)
                m.box('stone',u*k,y,.292,.817,.848,.643)
                m.box('base',u*k,y,3.894,.887,.913,.521)
            m.box('limestone',25.55*k,y,3.806,9.541,.435,.381)
            if j<7:
                m.box('opal',25.415*k,y+3.172,3.776,1.32,.34,.067)
        for a,b in [((31.014*k,23.47),(31.014*k,-24.644)),
                    ((31.014*k,-24.644),(20.55*k,-24.644)),
                    ((31.014*k,23.47),(20.51*k,23.47))]:
            m.rail((*a,DECK),(*b,DECK),1.146,1.48,'iron')
        for j in range(4):
            park.local(m,'human',29.536*k,16.02-10.61*j,DECK,k*1.61+.12*j,conf=j+1)
        m.wall('stone',(k*20.2,9.43),(k*20.2,-21.68),LO,DECK,.381)
        for j in range(5):
            glazed(m,(k*20.512,7.27-5.91*j),(k*20.512,3.42-5.91*j),
                   .916,3.18,1.29,'greyblue','anodized',cross=1)
    # On V124 the undercroft extends along the glass hall. The bow is
    # visible in both guides, with the step height unresolved.
    A=arc(-29.46,0.,8.24,23.786,.54*pi,1.46*pi,37)
    B=arc(-29.46,0.,4.682,22.66,.54*pi,1.46*pi,37)
    for a,b,c,d in zip(A,A[1:],B,B[1:]):
        m.prism('stone',[a,b,d,c],-.191,.071)
        m.prism('slate',[a,b,d,c],4.097,4.309)
        m.wall('ivory',a,b,3.954,4.242,.184)
        m.wall('vision',c,d,1.069,3.594,.12)
        m.wall('sand',c,d,.046,1.123,.293)
        m.wall('cloud',c,d,3.559,4.172,.295)
        m.box('steel',*c,2.31,.079,.137,3.289)
    for j in range(1,37,3):
        x,y=A[j]
        m.cylinder('white',x,y,.013,4.09,.169,12)
        m.cylinder('bluebrick',x,y,.044,.572,.216,12)
    for k in (-1,1):
        m.slab('walk',-32.774,21.37*k,-29.989,23.691*k,-.212,.047)
    m.slab('walk',-30.63,23.934,30.63,27.33,-.223,.039)
    for j in range(4):
        park.local(m,'human',25.13*(-1 if j%2 else 1),-15.+10.81*j,.034,.937*j,conf=2+j)


def lounge(m,park):
    # North entry hall, with a centre opening to the lower level.
    m.slab('terrazzo',-20.72,9.91,20.72,23.88,-.232,LO)
    m.slab('step',-21.03,23.88,21.03,33.76,-.153,.044)
    m.slab('stone',-23.037,33.76,23.037,36.65,-.219,.025)
    m.slab('limestone',-20.83,9.498,20.83,10.12,LO-.022,8.128)
    m.slab('oak',-19.72,9.94,19.72,10.18,.173,7.802)
    for j in range(133):
        m.box('teak',-19.342+j*.293,10.192,4.022,.063,.171,7.658)
    m.slab('teak',-20.56,10.,20.56,23.148,8.088,8.369)
    m.slab('stone',-20.66,17.25,20.66,23.42,8.333,8.61)
    for i in range(25):
        x=-19.122+1.592*i
        m.box('iron',x,16.526,8.061,.097,13.114,.126)
        m.box('opal',x+.612,16.304,8.032,.111,11.52,.089)
    m.slab('slate',-20.611,22.889,20.611,28.22,5.141,5.469)
    m.slab('teak',-20.577,22.91,20.577,28.171,5.031,5.186)
    m.slab('coalbrick',-20.61,21.814,20.61,22.181,8.347,18.872)
    for i in range(13):
        x=-19.29+i*3.215
        m.box('opal',x,25.431,5.,1.163,.167,.053)
        m.box('stone',x,22.132,13.423,.501,1.711,10.024)
    for k in (-1,1):
        glazed(m,(k*3.216,23.51),(k*20.349,23.51),LO,4.646,1.492,'clear','iron',cross=1)
        glazed(m,(k*.021,23.51),(k*20.349,23.51),4.65,8.416,1.686,'clear','iron',cross=2)
        glazed(m,(k*.021,22.774),(k*20.349,22.774),8.41,17.929,1.551,
               ('greyblue','vision'),'iron',cross=3)
        m.box('charcoal',k*3.189,23.47,2.554,.213,.448,5.)
        for x in (5.54,11.973,18.409):
            m.box('cloud',k*x,27.397,2.596,.427,.474,5.184)
            m.box('base',k*x,27.397,.411,.525,.579,.849)
        # The exterior deck is reached through the side opening upstairs.
        m.box('dovebrick',k*20.359,16.674,2.138,.43,13.419,4.398)
        for a,b in [(9.946,13.324),(18.726,23.54)]:
            glazed(m,(k*20.383,a),(k*20.383,b),DECK,8.21,1.151,
                   'clear','iron',cross=2)
        m.box('gunmetal',k*20.391,16.164,7.583,.539,5.34,1.113)
        for y in (13.42,18.65):
            m.box('gunmetal',k*20.379,y,5.713,.51,.211,2.659)
        m.box('steel',k*20.374,16.046,DECK+.002,.792,5.433,.017)
        # Gallery returns are cut around each staircase.
        x=k*14.316
        foot=21.334
        start=12.43
        flight=3.822
        rise=(DECK-LO)*.5
        middle=foot-flight
        between=start+flight
        m.stair('step',x,foot,LO,flight,3.418,rise,13,-pi/2,'limestone',.394)
        m.slab('terrazzo',x-1.709,between,x+1.709,middle,LO+rise-.394,LO+rise)
        m.stair('step',x,between,LO+rise,flight,3.418,rise,13,-pi/2,'limestone',.394)
        for side in (-1,1):
            X=x+side*1.628
            path=[(X,foot,LO),(X,middle,LO+rise),(X,between,LO+rise),(X,start,DECK)]
            for a,b in zip(path,path[1:]):
                m.rail(a,b,1.132,1.32,'brass',glass=True)
                m.beam('oak',(*a[:2],a[2]-.122),(*b[:2],b[2]-.122),.124,.51)
            m.box('teak',X,16.88,1.078,.17,.194,2.136)
        m.rail((k*16.299,12.48,DECK),(k*16.299,23.034,DECK),1.108,1.641,'brass',True)
        m.rail((k*.012,12.388,DECK),(k*12.493,12.388,DECK),1.11,1.512,'brass',True)
        for j in range(3):
            X=k*(3.764+j*2.571)
            m.box('oak',X,10.45,1.677,2.028,.457,3.412)
            m.box('teak',X,10.693,1.338,1.911,.151,2.563)
            m.box('brass',X-.712*k,10.806,1.135,.054,.063,.512)
            m.box('opal',X,10.68,2.917,1.49,.045,.073)
        for y in (14.586,19.552):
            m.box('oak',k*8.371,y,.23,3.664,.994,.489)
            m.box('stone',k*8.371,y,.51,3.811,1.079,.157)
            m.box('teak',k*8.371,y,.601,3.512,.803,.073)
            park.local(m,'human',k*10.55,y,LO,k*.445,conf=1+int(y)%5)
        for j in range(4):
            m.box('opal',k*18.21,12.192+j*2.973,3.882,.858,.103,.079)
        park.local(m,'human',k*18.16,21.264,DECK,k*1.116,conf=2)
    m.box('gunmetal',0.,23.511,4.371,6.44,.241,.62)
    for j in range(3):
        m.box('brass',0,23.645,4.245+j*.111,5.974,.037,.036)
    # Hall gallery and the side deck meet at the same elevation.
    shape=sh.union_all([sh.box(-20.144,9.925,20.144,12.43),
                        sh.box(-20.144,9.925,-16.225,23.295),
                        sh.box(16.225,9.925,20.144,23.295)])
    extrude(m,'terrazzo',shape,DECK-.441,DECK,edge='oak',base='teak')
    for y in (10.231,11.029,11.823):
        m.box('opal',0.,y,DECK-.465,39.813,.051,.048)
    for x,y in ((-3.114,14.95),(5.82,21.332),(4.08,31.02)):
        park.local(m,'human',x,y,LO,x*.63,conf=int(abs(x)))
    for i in range(7):
        m.box('base',0,25.758+i*1.196,.045,33.68,.046,.012)
