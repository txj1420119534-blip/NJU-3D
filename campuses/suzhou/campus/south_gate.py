"""South entrance. Narrow glazed sentry booths, light piers and two islands."""
from math import pi
import shapely as sh

from geometry import rect
from civic import uv
from library_frame import CENTER
from south_frame import BASE,HALF,W,D,TOP,FLOOR,MID,cameras
from facade import glazed
from contour import extrude


def cabin(m,k):
    x=k*HALF
    y=D*.5
    m.box('step',x,0.,FLOOR-.128,W+.811,D+.787,.256)
    # Low cap, planted central panel and distinctly white eave fascia.
    m.box('cloud',x,0.,TOP-.193,W,D,.386)
    m.box('roof_plant',x+k*.412,0.,TOP+.053,W-1.438,D-.756,.128)
    for j in (-1,1):
        m.box('pearl',x,j*(y-.063),TOP+.037,W,.166,.132)
        m.box('pearl',x+j*(W/2-.063),0.,TOP+.037,.166,D-.164,.132)
    m.box('light',x,-y+.327,TOP-.434,W-.944,.119,.104)
    for j in range(8):
        u=x+k*(W/2-.536-j*1.278)
        for side in (-1,1):
            t=side*(y-.668)
            m.box('ivory',u,t,1.746,.362,.834,3.384)
            m.box('slate',u,t,.155,.402,.885,.212)
            m.box('alum',u,t,TOP-.512,.431,.915,.253)
    a,b=x-k*5.424,x+k*4.883
    for side in (-1,1):
        v=side*2.214
        m.wall('stone',(a,v),(b,v),FLOOR,.754,.195)
        glazed(m,(a,v),(b,v),.748,TOP-.353,1.268,'greyblue','anodized',cross=1)
    m.wall('stone',(b,-2.264),(b,2.264),FLOOR,TOP-.38,.4)
    for side in (-1,1):
        m.slab('gunmetal',a-.273,side*2.271,a+.273,side*.946,FLOOR,.903)
        glazed(m,(a,side*2.274),(a,side*.946),.891,TOP-.379,.678,'clear','iron',cross=1)
        m.slab('oak',a+k*.62,side*.986,a+k*2.481,side*2.244,.861,.977)
        m.slab('charcoal',a+k*1.648,side*1.232,a+k*1.854,side*1.876,FLOOR,.897)
    glazed(m,(a,-.946),(a,.946),2.621,TOP-.391,1.,'clear','anodized',cross=0)
    for j in range(3):
        m.box('opal',x+k*(2.3*j-2.333),0.,TOP-.492,.161,3.417,.118)
    # Raised access poles. Set hinges clear of the walking lines.
    u=k*25.194
    m.box('steel',u,-.585,.698,.438,.756,1.294)
    m.box('scarlet',u,-.585,.85,.499,.794,.173)
    m.beam('pearl',(u,-.585,1.213),(u-k*.96,-.585,6.211),.149,.168)
    for j in range(5):
        a=.09+.19*j
        m.beam('scarlet',(u-k*.96*a,-.585,1.213+4.998*a),
               (u-k*.96*(a+.075),-.585,1.213+4.998*(a+.075)),.157,.173)


def island(p,y0,y1,planted):
    footprint=sh.box(-MID+1.814,y0+1.814,MID-1.814,y1-1.814).buffer(1.814,quad_segs=7)
    extrude(p,'cloud',footprint,-.028,.218,edge='stone')
    extrude(p,'meadow' if planted else 'lawn',footprint.buffer(-.314),.214,.269)


def floor(m):
    m.slab('walk',-41.601,-18.342,41.601,14.136,-.127,FLOOR)
    m.slab('grey_tile',-42.44,-31.783,42.44,-18.229,-.194,.037)
    m.slab('walk',-40.691,25.281,40.691,35.567,-.134,.046)
    # The pale forecourt runs continuously from the two cabins to the
    # lawn. Preserve the road's centre vertices beneath the raised paving.
    m.slab('stone',-41.521,14.107,41.521,25.431,-.129,.052)
    for i in range(20):
        u=(i-9.5)*4.092
        m.box('lab_ash',u,19.697,.053,.036,11.003,.004)
    for k in (-1,1):
        a=k*41.517
        b=k*45.431
        m.inclined('slate',[(a,15.963),(b,15.963),(b,23.694),(a,23.694)],
                   (.052,-.042,-.042,.052),.173)
        for j in (-1,1):
            v=19.827+j*3.771
            m.slab('walk',a,19.827+j*5.162,b,v,-.117,.047)
    m.slab('stone',-16.78,-.948,16.78,4.795,.041,.068)
    for i in range(6):
        x=-14.164+i*5.656
        m.box('charcoal',x,-16.64,.274,2.064,1.238,.46)
        m.box('fern',x,-16.64,.66,1.823,.988,.384)
    for k in (-1,1):
        x=k*18.167
        # Raised crossing over the west loop onto the library walk.
        a,b=x-2.826,x+2.826
        m.slab('walk',a,13.914,b,25.431,-.224,.059)
        for j in range(8):
            v=16.021+1.067*j
            m.box('line',x,v,.059,4.651,.448,.01)
        for j in range(5):
            u=(j*1.514+14.34)*k
            for y in (-14.384,12.984):
                if abs(u-x)<1.12:continue
                m.cylinder('steel',u,y,FLOOR,.873,.083,10)
                m.cylinder('pearl',u,y,.731,.794,.088,10)
        for j in (-1,1):
            u=k*21.943+j*3.03
            m.slab('line',u-.079,-17.655,u+.079,13.328,FLOOR-.013,FLOOR+.004)
        for j in range(5):
            m.box('brass',x+(.11*j-.22),-1.99,FLOOR+.003,.039,31.25,.007)
    island(m,-10.111,-.696,True)
    island(m,5.254,14.306,False)


def build(s,park):
    p=s.site('10_places','gate_46','南门 | 双岗与中轴门庭',*uv(CENTER,*BASE),tags=(46,))
    floor(p)
    for k in (-1,1):
        cabin(p,k)
        for j in range(5):
            park.local(p,'shrub',k*(15.76-j*1.312),-1.817,.271,.621*j,
                       k=1.152-.072*j,conf=j%4)
        for j in (-1,1):
            x=k*35.422
            v=j*10.263
            p.box('stone',x,v,.171,10.472,7.136,.277)
            p.box('fern',x,v,.412,10.109,6.726,.258)
            for i in (-1,1):
                park.local(p,'tree',x+i*3.053,v,.522,.469*i,k=1.354,conf=(j+k+i+4)%4,mode='sapling')
        park.local(p,'human',k*26.044,1.719,FLOOR,.832*k,conf=1+k)
    s.avoid(p,rect(0.,1.996,88.745,69.15))
    cameras(s)
