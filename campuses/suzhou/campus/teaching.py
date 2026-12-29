"""Teaching A & B and the glazed street. Grid coordinate system of civic.py."""
from math import pi,sin,cos,sqrt
import numpy as np
import shapely as sh

from contour import extrude
from facade import glazed, ribbon
from geometry import arc,rect
from school_lounge import part,LEVEL
import school_lounge

FLANK=24.576
CROWN=25.185
END=60.27
FIRST=6.27


def classroom(m,k):
    """Splayed ribbon of teaching windows, sheltered ground floor."""
    y=k*62.72
    south=lambda t:k*t
    # Classroom volumes enclose the north and south sides of the atrium.
    m.slab('walk',-124.08,k*27.18,-39.92,y,-.231,.046)
    m.slab('alabaster',-123.45,k*27.18,-40.31,k*55.22,.042,LEVEL)
    for a,b in [(-123.38,-99.274),(-99.274,-69.764),(-69.764,-40.21)]:
        glazed(m,(a,k*55.259),(b,k*55.259),.405,4.729,1.753,
               ('graphite','sky','vision','graphite'),'gunmetal',cross=1)
        m.wall('bluebrick',(a,k*55.259),(b,k*55.259),0.,.493,.45)
    m.slab('ivory',-124.08,k*27.18,-39.92,y,LEVEL-.377,LEVEL+.039)
    for i in range(12):
        x=-123.732+7.588*i
        m.box('alabaster',x,south(61.85),2.434,.687,.722,4.839)
        m.box('stone',x,south(61.85),.12,.763,.759,.152)
        if i<11:
            m.box('opal',x+3.83,south(59.562),4.461,2.714,.137,.061)
    m.slab('walk',-124.762,south(56.),-39.06,south(66.67),-.21,.027)
    for i in range(2):
        m.wall('steel',(-124.03,south(63.82+.217*i)),(-40.,south(63.82+.217*i)),.026,.031,.09)
    # Four storeys above the arcade. A stair bay interrupts the top three.
    z0=LEVEL
    fh=(FLANK-1.104-LEVEL)/4
    m.slab('stone',-123.682,k*27.376,-40.241,k*59.391,z0,FLANK-1.103)
    ribbon(m,(-124.,k*27.218),(-124.,k*59.41),z0,4,fh,'cloud','greyblue',2.57)
    ribbon(m,(-40.032,k*59.41),(-40.032,k*27.218),z0,4,fh,'cloud','graphite',2.57)
    ribbon(m,(-123.91,k*27.218),(-107.08,k*27.218),z0,4,fh,'cloud','greyblue',2.05)
    for i in range(4):
        z=z0+fh*i
        span=[(-124.08,-39.92)] if not i else [(-124.08,-95.517),(-87.483,-39.92)]
        for a,b in span:
            m.slab('pearl',a,y,b,k*59.12,z-.29,z+.147)
            m.wall('alabaster',(a,k*59.744),(b,k*59.744),z,z+.892,.724)
            glazed(m,(a,k*59.717),(b,k*59.717),z+.86,z+fh-.111,2.096,
                   ('greyblue','vision','graphite','sky','vision','graphite','bronze'),
                   'anodized',cross=1,mull=.088)
            n=round((b-a)/4.262)
            for h in range(n+1):
                x=a+.118+(b-a-.236)*h/n
                m.box('gunmetal',x,k*60.411,z+fh*.509,.115,1.53,fh-.091)
                m.box('pearl',x,k*61.128,z+fh*.52,.117,.122,fh-.047)
            m.wall('pearl',(a,k*61.897),(b,k*61.897),z+fh-.8,z+fh-.531,.772)
            m.wall('slate',(a,k*60.131),(b,k*60.131),z+fh-.497,z+fh-.232,1.42)
            m.wall('pearl',(a,k*62.611),(b,k*62.611),z-.264,z+.723,.181)
            m.wall('winery',(a,k*62.59),(b,k*62.59),z+.728,z+.883,.15)
            m.rail((a,k*62.59,z),(b,k*62.59,z),1.063,2.53,'gunmetal',True)
    # Semicircular stair glazing and its green roof.
    x=-91.5
    arc0=arc(x,k*60.37,3.914,k*3.97,0.,pi,22)
    for j,(a,b) in enumerate(zip(arc0,arc0[1:])):
        m.wall('merlot',a,b,LEVEL+fh+.152,FLANK-.633,.155)
        m.wall('rosemetal' if j%4 else 'winery',a,b,FLANK-.71,FLANK,.174)
        m.box('rosemetal',*a,16.894,.131,.169,14.781)
        for h in (14.26,19.04):
            m.wall('winery',a,b,h-.159,h+.132,.259)
    m.prism('pearl',arc0,LEVEL+fh,LEVEL+fh+.276)
    m.prism('fern',arc0,FLANK-.447,FLANK-.155)
    for dx in (-4.083,4.083):
        m.box('cloud',x+dx,k*61.04,16.981,.43,3.46,14.974)
        m.box('pearl',x+dx,k*62.706,16.87,.302,.315,14.671)
    m.slab('pearl',-124.08,k*27.18,-39.92,y,FLANK-1.373,FLANK-1.001)
    m.slab('roof_plant',-123.694,k*27.522,-40.451,k*62.28,FLANK-.998,FLANK-.839)
    for Y in (27.342,62.558):
        m.slab('cloud',-124.08,k*(Y-.162),-39.92,k*(Y+.162),FLANK-1.229,FLANK)
        m.slab('pearl',-124.13,k*(Y-.218),-39.87,k*(Y+.218),FLANK-.066,FLANK+.021)
    for X in (-123.918,-40.082):
        m.slab('cloud',X-.162,k*27.18,X+.162,y,FLANK-1.,FLANK)
        m.box('stone',X,k*44.95,12.383,.319,35.54,24.374)
    for X,Y,W,D,H in [(-43.72,48.32,6.416,7.512,2.767),(-98.71,30.613,6.937,5.635,2.091)]:
        m.box('ivory',X,k*Y,FLANK-.907+H/2,W,D,H)
        m.box('roof_plant',X,k*Y,FLANK-.911+H,W+.037,D+.079,.158)
        m.box('gunmetal',X-W*.5-.041,k*Y,FLANK+.245,.148,1.352,2.077)
    for i in range(3):
        m.slab('lawn',-123.02,k*(30.196+i*12.04),-50.11,k*(30.37+i*12.04),
               FLANK-.86,FLANK-.832)


def west_gate(p):
    # Forecourt paving ties the longitudinal walk to the lounge door.
    p.slab('walk',-132.48,-27.35,-96.465,27.35,-.186,.034)
    p.slab('stone',-107.438,-26.48,-96.474,26.48,.034,.048)
    for sign in (-1,1):
        y=sign*2.362
        glazed(p,(-95.874,y),(-95.874,sign*26.395),.03,4.417,1.847,
               'clear','gunmetal',cross=1)
        p.box('brass',-95.963,y,2.327,.477,.269,4.616)
        for i in range(3):
            p.box('cloud',-106.315,sign*(5.91+i*9.64),2.433,.56,.56,4.822)
        p.box('winery',-108.632,sign*4.106,2.387,.515,.486,4.724)
        for j in range(3):
            p.slab('cloud',-108.643,sign*18.33,-93.123,sign*27.211,
                   LEVEL*(j+1)-.251,LEVEL*(j+1)+.09)
            glazed(p,(-108.62,sign*18.33),(-108.62,sign*27.111),
                   LEVEL*(j+1),LEVEL*(j+2)-.18,2.111,'bronze','iron')
    p.slab('pearl',-109.132,-25.867,-93.073,25.867,4.348,4.815)
    p.slab('alabaster',-108.892,-25.957,-94.182,25.957,4.802,5.328)
    glazed(p,(-95.95,-26.562),(-95.95,26.562),4.32,22.242,1.865,
           'clear','gunmetal',cross=7)
    for j in range(15):
        y=-25.7+j*3.674
        p.box('pearl',-98.629,y,23.716,9.447,.322,.48)
        p.beam('anodized',(-97.933,y,4.807),(-97.933,y,23.634),.285,.247)
        p.box('teak',-98.103,y,12.832,.074,.203,15.832)
    for z in (9.684,14.539,19.511):
        p.slab('ivory',-98.72,-26.27,-95.89,26.27,z-.186,z+.218)
    # Enclose the upper void, keeping a low east-west strip of daylight.
    for k in (-1,1):
        p.slab('ivory',-108.23,k*12.561,-43.161,k*27.24,21.879,22.38)
        p.slab('tar',-108.23,k*12.561,-43.161,k*27.24,22.347,22.511)
        p.slab('roof_plant',-93.22,k*22.42,-43.511,k*26.81,22.489,22.67)
        p.slab('rosemetal',-91.391,k*12.593,-43.331,k*12.881,22.265,23.526)
        p.slab('cloud',-91.461,k*12.534,-43.275,k*12.944,23.501,23.583)
        for x in (-81.941,-53.616):
            p.box('rosemetal',x,k*19.914,22.979,8.81,.51,1.627)
    p.slab('clear',-103.,-12.67,-43.23,12.67,22.515,22.674)
    for x in (-103.056,-43.207):
        p.box('alum',x,0.,22.238,.373,25.57,.96)
    for i in range(23):
        x=-102.65+i*2.699
        p.box('gunmetal',x,0.,22.461,.123,25.61,.275)
        if i%3==0:
            p.box('steel',x,0.,21.857,.173,25.809,.174)
            for j in range(11):
                p.beam('steel',(x,-12.63+2.292*j,22.392),
                       (x,-11.47+2.292*j,21.806),.069)
                p.beam('steel',(x,-11.47+2.292*j,21.806),
                       (x,-10.32+2.292*j,22.392),.069)
    for j in range(11):
        p.box('iron',-72.999,-12.51+2.498*j,22.632,60.034,.11,.165)
    p.slab('vision',-108.72,-18.31,-108.47,18.31,5.202,22.37)
    # Side walls at the two ends.
    for k in (-1,1):
        p.slab('alabaster',-108.782,k*26.739,-96.032,k*27.245,4.715,22.416)
        p.slab('cloud',-108.417,k*11.903,-103.017,k*12.656,5.3,22.443)
    p.slab('alabaster',-108.89,-12.744,-102.893,12.74,22.208,22.514)
    p.slab('pearl',-109.12,-26.703,-108.72,26.703,21.93,23.798)


def shift(y):
    return -7*(1-(y/END)**2)


def street(p):
    # Each section has a curved opaque crown and a forward-leaning glass
    # screen. Cross ties support it above a continuous exterior promenade.
    yy=np.linspace(-END,END,43)
    def peak(y,t):
        return (-24.3-4.32*t+shift(y),y,FIRST+t*(CROWN-FIRST))
    def inside(y):
        return (-37.72+shift(y),y)
    for a,b in zip(yy,yy[1:]):
        high,low=peak(a,1.),peak(a,0.)
        h,l=peak(b,1.),peak(b,0.)
        p.prism('pearl',[inside(a),high[:2],h[:2],inside(b)],CROWN-.981,CROWN)
        p.wall('cloud',inside(a),inside(b),CROWN-.756,CROWN+.012,.172)
        p.inclined('clear',[low[:2],l[:2],h[:2],high[:2]],
                   [FIRST,FIRST,CROWN,CROWN],.242)
        p.wall('alabaster',low[:2],l[:2],FIRST-.975,FIRST,.52)
        p.wall('gunmetal',low[:2],l[:2],FIRST-.128,FIRST+.062,.21)
        p.wall('pearl',high[:2],h[:2],CROWN-.466,CROWN,.389)
        p.prism('walk',[(-43.09,a),low[:2],l[:2],(-43.09,b)],-.217,.041)
        for i in range(1,13):
            p.beam('alum',peak(a,i/13),peak(b,i/13),.097,.101)
    for j,y in enumerate(yy):
        x,Y,z=peak(y,0.)
        p.beam('pearl',peak(y,0.),peak(y,1.),.193,.663)
        if j%3==0:
            if j!=21:
                p.box('alabaster',x-.94,y,z/2,.58,.54,z)
                p.box('stone',-39.109,y,12.223,.639,.671,24.358)
            p.beam('pearl',(x-.96,y,z-.41),(x-5.276,y,CROWN-.739),.313,.37)
            p.beam('cloud',(*inside(y),CROWN-1.038),(x-5.23,y,CROWN-1.07),.305,.338)
            for i in range(12):
                u,t,h=peak(y,i/12)
                p.beam('steel',(u,t,h-.21),(u-1.33,t,h+1.247),.106)
            p.box('opal',x-3.759,y,5.334,3.91,.177,.131)
            p.beam('pearl',(-39.11,y,5.705),(x,y,5.705),.27,.497)
    # End section of the glazed street shown in the two drone views.
    for k in (-1,1):
        y=END*k
        p.slab('gunmetal',-39.789,y-.12,-37.704,y+.12,FIRST-.478,CROWN-.174)
        trap=[(-37.715,y,FIRST-.36),(-24.3,y,FIRST-.36),
              (-28.62,y,CROWN-.04),(-37.715,y,CROWN-.04)]
        p.solid('greyblue',[(trap[i][0],y+d,trap[i][2]) for lo,hi in ((0,1),(3,2))
                            for i,d in ((lo,-.072),(hi,-.072),(hi,.072),(lo,.072))])
        for j in range(16):
            x,_,z=peak(y,j/16)
            p.box('pearl',(x-37.844)/2,y+k*.123,z,x+37.844,.264,.123)
        p.box('pearl',-37.816,y,12.733,.449,.601,24.63)
        x,_,z=peak(y,0.)
        p.beam('pearl',(x,y,z-.221),peak(y,1.),.481,.758)
    for a,b in zip(yy,yy[1:]):
        p.wall('gunmetal',inside(a),inside(b),
               22.147 if abs(a+b)<54.27 else 23.355,CROWN-.374,.27)
    # Wings and interior lobby meet the glass street inside a covered strip.
    p.slab('stone',-43.371,-27.15,-38.146,27.152,-.232,.038)
    p.slab('ivory',-43.369,-27.13,-38.398,27.129,21.791,22.212)
    for k in (-1,1):
        p.slab('ivory',-40.002,27.46*k,-37.922,60.253*k,23.329,23.601)


def plaza(m,park):
    """Hardscape based on V124. Leave the central walk clear to the street."""
    from lecture import X,Y,OUT
    m.slab('walk',-39.53,-66.69,18.07,66.69,-.219,.033)
    m.slab('walk',18.07,-57.74,34.427,57.74,-.212,.033)
    m.slab('terrazzo',-42.62,-2.641,-2.961,2.631,.014,.043)
    for k in (-1,1):
        m.wall('stone',(-42.73,2.23*k),(32.07,2.23*k),.032,.039,.27)
        m.wall('steel',(-42.73,2.592*k),(32.07,2.592*k),.032,.039,.068)
    def point(r,t):
        return (5.73+r*cos(t),r*sin(t))
    angles=np.linspace(-1.094,1.094,17)
    for j,a in enumerate(angles):
        for r in (20.41,24.37):
            if j!=8:
                m.box('gunmetal',*point(r,a),1.832,.117,.117,3.597,a)
                m.box('alum',*point(r,a),.237,.162,.162,.402,a)
        if j==8:continue
        m.wall('alum',point(20.108,a),point(24.749,a),3.422,3.679,.163)
    for j,(a,b) in enumerate(zip(angles,angles[1:])):
        for r in (20.39,22.615,24.47):
            m.wall('gunmetal',point(r,a),point(r,b),3.461,3.644,.112)
        m.prism('clear',[point(20.171,a),point(24.689,a),point(24.689,b),point(20.171,b)],
                3.619,3.697)
        if j in (0,1,14,15):
            for t in np.linspace(a,b,9,endpoint=False):
                m.wall('anodized',point(20.221,t),point(24.726,t),3.732,3.861,.174)
    for k in (-1,1):
        for a,b in [(.167,.706),(.856,1.211)]:
            site=sh.Polygon([point(r,t*k) for r,q,w in [(10.,a,b),(19.72,b,a)]
                             for t in np.linspace(q,w,16)])
            extrude(m,'lawn',site,.025,.067)
            for r,u,v in [(12.7,a+.069,b-.013),(18.491,a+.017,b-.092)]:
                m.circlewall('stone',5.73,0.,r,r,.54,.047,.474,k*u,k*v,9)
                m.circlewall('white',5.73,0.,r+.034,r+.034,.618,.47,.537,k*u,k*v,9)
            park.local(m,'tree',*point(15.917,k*(a+b)/2),.063,.68*k,k=.73,conf=2,mode='sapling')
        for j,x in enumerate((-14.733,-6.87,1.222,9.466)):
            y=k*(Y+sqrt((OUT+5.575)**2-(x-X)**2))
            m.box('fern',x,y,.062,4.271,2.611,.081)
            park.local(m,'tree',x,y,.091,.21*j,k=.77,conf=j%3,mode='sapling')
        for j,y in enumerate((25.172,33.66,42.746,51.121)):
            x=22.774-.02*(y-29.996)**2
            m.box('lawn',x,y*k,.063,4.72,5.947,.076)
            park.local(m,'tree',x,y*k,.083,.11*j,k=.9,conf=j%3,mode='sapling')
    for j,(x,y) in enumerate(((-23.,-5.64),(-18.5,4.2),(-30.21,5.91),
                              (-33.74,27.41),(-34.36,22.711),(-32.8,-19.58),
                              (12.812,-3.431),(23.73,6.418),(18.723,18.06))):
        park.local(m,'human',x,y,.033,j*2.114,conf=j%6)


def build(s,park):
    import lecture
    p=part(s,'west_school','A、B 两翼和突出梯间')
    for k in (-1,1):
        classroom(p,k)
    west_gate(part(s,'school_west_gate','西门叠廊与长天窗'))
    school_lounge.build(s,park)
    street(part(s,'west_hall','斜面采光顶与公共内街'))
    lecture.build(s,park)
    plaza(part(s,'school_garden','双厅间庭园、花架与坐凳'),park)
    s.avoid(p,rect(-50.21,0.,164.33,134.81))
