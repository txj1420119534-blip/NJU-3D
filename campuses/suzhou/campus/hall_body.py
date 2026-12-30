"""West auditorium, exterior and public-side vestibule.

Dimensions from the G02 / V124 / V125 adjustment. The stepped auditorium
proper is not surveyed; it remains a closed, editable mass behind the foyer.
"""
from math import pi,cos,sin
import shapely as sh
from geometry import rect,arc,lerp
from contour import extrude
from hall_frame import (PROFILES,WIDTH,DEPTH,HEIGHT,WX,WY,WV,WZ,FX,FY,FV,DECK,
                        LEDGE,HX,HY,HV)
from facade import glazed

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
            m.poly('hall_zinc',[a,b,d,c])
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


def sash(m,x,y,nx,ny,width,z,drop=1.565):
    """Top hung leaf. Local u runs along a facade, v points outside."""
    def p(u,v,h):return x-ny*u+nx*v,y+nx*u+ny*v,h
    w=width/2.
    a,b,c,d=(p(u,v,h) for u,v,h in [
        (-w,.032,z),(w,.032,z),(w,.517,z-drop),(-w,.517,z-drop)])
    depth=.627 if nx else .19
    for u in (-w,w):
        m.beam('rail19',p(u,-depth/2,z+.031),p(u,-depth/2,z-drop-.049),
               depth if nx else .064,.064 if nx else depth)
        m.beam('alloy',p(u,.019,z-.836),p(u,.439,z-drop+.244),.023,.028)
    for h in (z,z-drop):
        m.beam('anodized',p(-w,-depth/2,h),p(w,-depth/2,h),depth,.072)
    m.poly('inside',[p(u,-depth+.061,h) for u,h in [
        (-w,z-drop),(w,z-drop),(w,z),(-w,z)]])
    for s,t in [(a,b),(b,c),(c,d),(d,a)]:m.beam('alum',s,t,.061,.073)
    m.beam('opal19',c,d,.104,.059)
    m.poly('sky',[d,c,b,a])


def vents(m,k):
    # Close the gap above the planted roof. Inset apertures are cut out
    # of the outer skin. A separate dark return lies behind each opening.
    a,b=17.516,18.564
    x=22.129
    m.slab('stone',k*19.621,-21.999,k*(x-.312),20.861,16.999,19.387)
    m.slab('cloud',k*(x-.33),-22.003,k*x,20.866,16.916,a)
    m.slab('cloud',k*(x-.33),-22.003,k*x,20.866,b,19.377)
    edge=-22.003
    for y in (-13.47,-8.059,-2.641,2.776,8.193,13.61):
        m.slab('cloud',k*(x-.33),edge,k*x,y-.612,a,b)
        edge=y+.612
        m.slab('anodized',k*(x-.322),y-.62,k*(x-.206),y+.62,a-.01,b+.01)
        m.slab('graphite',k*(x-.212),y-.538,k*(x-.159),y+.538,a+.067,b-.077)
        m.box('alum',k*(x-.084),y,a+.023,.297,1.352,.069)
        m.box('gunmetal',k*(x-.125),y,(a+b)/2.,.068,.066,b-a)
    m.slab('cloud',k*(x-.33),edge,k*x,20.866,a,b)


def coping(m,a,b):
    m.wall('stone',a,b,DECK-.166,DECK+1.086,.379,.087)
    m.wall('cloud',a,b,DECK+1.06,DECK+1.142,.441,.135)
    m.wall('base',a,b,DECK-.119,DECK+.063,.403,.095)


def frame(m,park):
    # The centre remains a closed hall. Recess the column ring and lift the
    # north and south wings off the promenade to allow continuous passage.
    m.slab('limestone',-19.97,-22.16,19.97,9.842,.016,8.091)
    m.slab('walk',-31.32,-23.68,31.32,24.19,-.251,.034)
    m.slab('base',-20.11,-22.19,20.11,9.94,7.876,8.323)
    m.slab('stone',-21.58,9.17,21.58,18.48,8.06,19.37)
    for k in (-1,1):
        # Two-storey glass wings. The north side is inferred. The south
        # fascia and ledge each have their own surveyed extent.
        vents(m,k)
        m.slab('inside',k*22.917,FY+.317,k*(FX-.429),FV-.336,DECK+.047,WZ-.34)
        m.slab('cloud',k*19.965,-20.465,k*23.175,13.273,DECK,17.134)
        m.slab('cloud',k*19.965,13.273,k*23.175,18.045,DECK+2.39,17.134)
        m.slab('stone',k*21.904,13.273,k*22.146,17.797,DECK,DECK+2.517)
        m.slab('teak',k*20.44,WY-.016,k*(WX-.116),WV+.019,WZ-.487,WZ-.266)
        m.slab('slate',k*20.348,WY,k*WX,WV,WZ-.279,WZ)
        m.slab('field_lawn',k*20.673,WY+.344,k*(WX-.318),WV-.337,WZ-.012,WZ+.048)
        for x in (20.627,WX-.193):
            m.box('alum',k*x,.5*(WY+WV),WZ+.041,.224,WV-WY-.213,.234)
        for y in (WY+.197,WV-.202):
            m.slab('cloud',k*20.628,y-.114,k*(WX-.118),y+.114,WZ-.121,WZ+.152)
        for i in range(3):
            m.box('base',k*24.836,-12.751+11.964*i,WZ+.06,1.134,1.093,.069)
        for z0,z1 in [(DECK,LEDGE-.168),(LEDGE,WZ-.422)]:
            # FX is the outside face of the 45 mm glazing assembly.
            glazed(m,((FX-.0225)*k,FY),((FX-.0225)*k,FV),z0,z1,1.51,'greyblue' if z0==DECK else 'lab_bay',
                   'charcoal',cross=2,splits=22)
        glazed(m,(k*21.116,FY),(k*FX,FY),DECK,WZ-.343,
               1.57,'graphite','charcoal',cross=3)
        # A glazed head above the gallery opening, no pane at walking height.
        glazed(m,(k*20.449,FV),(k*22.146,FV),DECK+2.351,WZ-.343,
               1.23,'graphite','charcoal',cross=2)
        glazed(m,(k*22.146,FV),(k*FX,FV),DECK,WZ-.343,
               1.57,'graphite','charcoal',cross=3)
        m.slab('limestone',k*(FX-1.297),FY,k*(FX+.6),FV,LEDGE-.242,LEDGE)
        m.slab('stone',k*21.005,FY-.691,k*22.464,FY+.726,DECK,WZ-.123)
        for i in range(23):
            y=FY+(FV-FY)*i/22.
            m.box('gunmetal',(FX+.262)*k,y,(WZ+LEDGE)/2.,.643,.135,WZ-LEDGE-.167)
            m.box('iron',(FX+.553)*k,y,(WZ+LEDGE)/2.,.082,.174,WZ-LEDGE-.275)
            if i in (2,4,5,7,11,15,16):
                sash(m,k*(FX+.594),y+.506,k,0.,.699,13.616)
        # The clear opening is kept at each end of the street arcade.
        m.slab('stone',k*19.941,HY,k*HX,HV,DECK-.651,DECK)
        m.slab('opal19',k*19.96,HY+.046,k*(HX-.032),HV-.04,DECK-.735,DECK-.645)
        m.slab('walk',k*30.999,HY-1.37,k*(HX+.893),HV+3.383,-.208,.035)
        m.slab('walk',k*21.101,HY-1.421,k*(HX+.891),HY+.314,-.209,.036)
        for j in range(6):
            y=HY+.837+j*(HV-HY-1.72)/5.
            for u in (21.183,HX-.661):
                m.box('cloud',u*k,y,DECK/2.,.878,.894,DECK+.109)
                m.box('stone',u*k,y,.292,.959,1.01,.643)
                m.box('base',u*k,y,DECK-.939,.928,.967,.572)
            m.box('limestone',27.228*k,y,DECK-.921,12.387,.563,.487)
            m.box('stone',(HX-.563)*k,y,DECK-.904,.945,1.34,.652)
            if j<5:
                m.box('opal',27.171*k,y+3.342,DECK-.771,1.37,.437,.069)
        m.slab('cloud',k*(HX-.834),HY+.13,k*(HX-.086),HV-.118,DECK-1.319,DECK-.531)
        m.slab('stone',k*19.94,HY-3.286,k*30.117,HY+.121,DECK-.613,DECK-.003)
        m.rail((30.014*k,-23.292,DECK),(30.006*k,HY+.115,DECK),1.08,1.48,'iron',True)
        m.slab('stone',k*19.942,HV-.084,k*30.989,HV+3.213,DECK-.633,DECK-.002)
        x=(HX-.168)*k
        for y,dy,u in [(HY+.153,2.236,30.122),(HV-.151,-2.136,30.655)]:
            coping(m,(x,y),(k*u,y))
            coping(m,(x,y),(x,y+dy))
        m.rail((x,HV-2.269,DECK),(x,HY+2.359,DECK),1.147,1.475,'iron',True)
        for j in range(4):
            park.local(m,'human',30.658*k,16.02-10.61*j,DECK,k*1.61+.12*j,conf=j+1)
        m.wall('stone',(k*20.2,9.43),(k*20.2,-21.68),LO,DECK,.381)
        for j in range(5):
            glazed(m,(k*20.512,7.27-5.91*j),(k*20.512,3.42-5.91*j),
                   .916,3.18,1.29,'greyblue','anodized',cross=1)
    # The northern curved passage is a retained plan interpretation.
    A=arc(-32.98,0.,8.24,23.786,.54*pi,1.46*pi,37)
    B=arc(-32.98,0.,4.682,22.66,.54*pi,1.46*pi,37)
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
        m.slab('walk',-36.154,21.37*k,-29.989,23.691*k,-.212,.047)
    m.slab('walk',-30.63,23.934,30.63,27.33,-.223,.039)
    for j in range(4):
        park.local(m,'human',25.13*(-1 if j%2 else 1),-15.+10.81*j,.034,.937*j,conf=2+j)


def lounge(m,park):
    # East entry hall, with a centre opening to the lower level.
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
    # G07: a projecting east window above eight slender openings.
    # The lower vestibule remains accessible underneath the colonnade.
    m.slab('ivory',-20.683,18.121,20.683,23.494,DECK,19.369)
    m.slab('sand',-17.083,23.113,17.083,24.831,DECK,17.765)
    m.slab('stone',-20.623,23.347,20.623,25.918,DECK-.711,DECK)
    m.slab('charcoal',-16.42,24.79,16.42,27.621,16.998,17.201)
    m.slab('teak',-16.728,24.671,16.728,27.353,16.848,17.012)
    m.slab('lab_bay',-11.497,24.672,11.497,26.747,9.49,16.939)
    glazed(m,(-11.519,26.813),(11.519,26.813),9.547,16.866,1.23,'lab_bay','anodized',
           cross=3,splits=18)
    m.box('rail19',0.,26.732,9.494,23.286,.412,.213)
    for j in range(8):
        x=-10.481+j*2.998
        m.box('service_ink',x,24.916,7.231,1.257,.347,4.323)
        m.box('alloy',x,25.128,7.443,.051,.077,3.832)
    for j in (7,12,13,21,24,25):
        sash(m,-11.519+(j+.5)*23.038/27.,26.975,0.,1.,.506,13.811,1.681)
    m.slab('ivory',-16.769,23.459,16.769,24.082,17.749,19.354)
    for j,w in enumerate((2.521,2.813,.993,.976,1.984,3.142,1.643,2.996,.993,.978)):
        x=-13.709+j*3.037
        m.box('gunmetal',x,24.103,18.018,w,.104,.384)
        m.box('lab_bay',x,24.153,18.018,w-.093,.047,.294)
        m.box('alum',x,24.135,17.824,w+.094,.166,.066)
    for k in (-1,1):
        m.box('ivory',k*16.374,25.271,11.061,.669,3.071,12.06)
        m.box('limestone',k*18.536,23.676,11.773,3.616,1.016,13.302)
        m.box('charcoal',k*20.303,23.523,12.389,.257,.364,13.881)
    m.slab('stone',-30.732,25.341,30.732,31.557,DECK-.677,DECK)
    m.slab('brim19',-30.694,25.376,30.694,31.535,DECK-.801,DECK-.675)
    m.box('ivory',0.,31.242,DECK-.809,60.435,.514,.616)
    for x in (-30.641,30.641):
        m.rail((x,HV-.117,DECK),(x,28.817,DECK),1.146,1.472,'iron',True)
        coping(m,(x,28.808),(x,31.397))
        coping(m,(x,31.397),(.911*x,31.397))
    m.rail((-27.912,31.419,DECK),(27.912,31.419,DECK),1.146,1.451,'iron',True)
    for j in range(19):
        m.box('opal',-27.008+3.004*j,28.164,DECK-.817,1.163,.167,.053)
    for k in (-1,1):
        m.slab('walk',k*20.939,24.302,k*31.32,31.78,-.183,.032)
        glazed(m,(k*3.216,23.51),(k*20.349,23.51),LO,4.33,1.492,'clear','iron',cross=1)
        m.box('charcoal',k*3.189,23.47,2.254,.213,.448,4.525)
        for x in (5.54,11.973,18.409,26.714):
            m.box('cloud',k*x,30.994,2.336,.737,.728,4.701)
            m.box('base',k*x,30.994,.411,.827,.834,.849)
        # The exterior deck is reached through the side opening upstairs.
        m.box('dovebrick',k*20.359,16.674,2.517,.43,13.419,DECK)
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
        m.stair('step',x,foot,LO,flight,3.418,rise,15,-pi/2,'limestone',.394)
        m.slab('terrazzo',x-1.709,between,x+1.709,middle,LO+rise-.394,LO+rise)
        m.stair('step',x,between,LO+rise,flight,3.418,rise,15,-pi/2,'limestone',.394)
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
