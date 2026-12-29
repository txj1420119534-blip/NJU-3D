"""Wide south stair and inset tree islands above the auditorium.

E2 shows the staggered triangular beds, A15 the alternating grass strips
and the red wall. F69–74 resolve the centre lights and short flights. The
exact levels, number of lower steps and side paths remain estimates.
"""
from math import pi,cos,sin
from random import Random

import shapely as sh

from portico import AXIS,INNER,OUTER,POST,TAGS
from geometry import ring

DECK=5.435
RISE=DECK/36
# Centres chosen against the independently fitted NS surface.
CENTRES=(162.59,159.48,156.31,152.95,149.41,145.81,142.36,138.64,134.21)
NOSES=tuple(d+(.5*3-i)*.454 for d in CENTRES for i in range(4))
LOW_L,LOW_R=AXIS-INNER,AXIS+INNER
HIGH_L,HIGH_R=-12.837,11.847
TREE_BEDS=((-5.38,132.044),(5.31,135.838),(-5.46,139.54),
           (5.45,143.04),(-5.44,146.59),(5.45,150.18))
CLOSE_X=3.491


def level(d):
    return RISE*sum(d<=n for n in NOSES)


def slab(m,a,b,d,D,z,mat='step'):
    """The stair is a thin suspended plate, open underneath."""
    m.slab(mat,a,-d,b,-D,z-.422,z)
    m.slab('alabaster',a,-d-.012,b,-d+.009,z-RISE+.004,z-.017)
    m.slab('stone',a,-d-.018,b,-d+.049,z-.024,z+.003)
    m.slab('joint',a,-d+.048,b,-d+.067,z-.014,z+.002)


def platform(s):
    m=s.east('ridge_stand','运动场北看台 | 宽阶与主平台',tags=TAGS)
    detail=s.east('stand_tiles','运动场北看台 | 灯带、嵌草、滴水边',tags=TAGS,level=1)
    # The paving at d=164 spans the small gap at the edge of the ground cut.
    m.slab('walk',-13.08,-164.012,13.14,-NOSES[0]+.011,-.314,.001)
    # The first four risers pass between the posts, stopping before the
    # bases. The two side flights start further back but join the same deck.
    for j,(d,D) in enumerate(zip(NOSES,NOSES[1:]+(130.,))):
        z=(j+1)*RISE
        a,b=(AXIS-CLOSE_X,AXIS+CLOSE_X) if j<4 else (LOW_L,LOW_R)
        if d<149.74:a,b=HIGH_L,HIGH_R
        if D<149.74<d:
            slab(m,a,b,d,149.74,z)
            m.slab('step',HIGH_L,-149.74,HIGH_R,-D,z-.422,z)
        else:
            slab(m,a,b,d,D,z)
        # Alternating pin lights on the vertical face, with recessed bezel.
        for u in ([.406*(-1 if j%2 else 1),-5.208,5.208] if 4<=j<17 else [.358*(-1 if j%2 else 1)]):
            x=AXIS+u if j<17 else u
            detail.box('steel',x,-d-.018,z-.075,.194,.028,.103)
            detail.box('light',x,-d-.037,z-.073,.138,.012,.067)
        # Align the longitudinal stone joints but stop at grassed treads.
        for i in range(-9,10):
            x=1.35*i+.672
            if not a+.118<x<b-.118 or (abs(x)>2.2 and j>=15 and j%4!=3):continue
            detail.slab('joint',x-.006,-d+.066,x+.006,-D,z-.006,z+.002)
        if 15<=j<35 and j%4!=3:
            # An open centre aisle continues all the way between the beds.
            for side in (-1,1):
                l=side*2.224
                r=a+.294 if side<0 else b-.194
                m.slab('lawn',l,-d+.083,r,-D-.013,z+.001,z+.036)
                detail.slab('moss',l,-d+.055,r,-d+.105,z+.003,z+.022)
        if j%4==3 and j<35:
            for r in (1,2):
                y=-(d+(D-d)*r/3.)
                detail.box('joint',(a+b)/2,y,z+.001,b-a-.09,.009,.002)
    for side in (-1,1):
        l=AXIS+side*CLOSE_X
        r=LOW_L if side<0 else LOW_R
        edge=-13.063 if side<0 else 13.121
        m.slab('step',l,-NOSES[0],edge,-POST+.451,-.316,.002)
        m.slab('stone',r,-POST+.448,edge,-149.727,-.272,.006)
        # Four risers on each short return. Keep an actual landing around
        # each post and return into the main treads above.
        d=POST-.452
        m.slab('step',l,-d,r,-d+.262,-.016,RISE)
        m.slab('step',l,-d+.262,r,-d+.524,RISE-.082,2*RISE)
        m.slab('step',l,-d+.524,r,-d+.786,2*RISE-.082,3*RISE)
        m.slab('step',l,-d+.786,r,-NOSES[4],3*RISE-.082,4*RISE)
        m.slab('step',r,-d,AXIS+side*(OUTER+.221),-d+.44,-.212,RISE)
        m.slab('step',r,-d+.44,AXIS+side*(OUTER+.221),-157.39,-.117,2*RISE)
        # Slender guard above the slot on each side, tied back to the wall.
        x=HIGH_L+.231 if side<0 else HIGH_R-.18
        end=130.28 if side<0 else 134.003
        dates=[149.78,147.408,145.103,142.166,139.76,137.11,134.003]
        if side<0:dates.extend([132.56,end])
        for i,(a,b) in enumerate(zip(dates,dates[1:])):
            p,q=(x,-a,level(a)),(x,-b,level(b))
            m.rail(p,q,1.087,1.66,glass=True)
            m.beam('alum',(x,-a,p[2]+1.093),(x,-b,q[2]+1.093),.096,.081)
            m.beam('stone',(x,-a,p[2]+.079),(x,-b,q[2]+.079),.254,.482)
    # A continuous sloped soffit above the buried hall, independent of
    # the real stepped surfaces used by the collision system.
    from ridge import height
    for a,b in zip((130.,134.,138.,146.,155.),(134.,138.,146.,155.,164.)):
        x,X=-12.906,12.921
        h,H=height(a)-.239,height(b)-.239
        m.inclined('slate',[(x,-a),(x,-b),(X,-b),(X,-a)],[h,H,H,h],.448)
    s.meta['field_steps']=dict(noses_m=list(NOSES),rise_m=RISE,deck_m=DECK,beds=TREE_BEDS)


def hedges(p,m,park,x,d,z,rx,ry):
    # Low clipping hedge of the two islands at the foot of the stairs.
    for j in range(28):
        a=2*pi*j/28
        X=x+(rx-.221)*cos(a)
        Y=-d+(ry-.214)*sin(a)
        p.tube('bark',(X,Y,z),(X+.091*cos(a),Y+.08*sin(a),z+.922),.021,.014,5)
        park.local(m,'shrub',X,Y,z+.438,j*1.7,k=.377,conf=j%4,mode='spec')


def garden(s,park):
    m=s.east('stand_beds','运动场北看台 | 白色圆角树池及两处低矮花池',tags=TAGS)
    p=s.east('stand_trees','运动场北看台 | 树撑和细叶',level=1,tags=TAGS)
    rng=Random(81023)
    for side in (-1,1):
        x=AXIS+side*7.031
        d=159.728
        m.prism('cloud',ring(x,-d,1.931,1.553,36),.214,1.376)
        m.prism('moss',ring(x,-d,1.817,1.439,36),1.365,1.389)
        hedges(p,m,park,x,d,1.389,1.86,1.453)
    for j,(x,d) in enumerate(TREE_BEDS):
        # Rounded point faces the running track. Only the front four rows
        # have a definite tree in F70–74, the lowest beds use shrubs.
        w=2.244 if j<4 else 2.051
        u=.123 if j%2 else -.123
        if j==5:
            outline=sh.Point(x,-d).buffer(1.727,quad_segs=8)
        else:
            outline=sh.Polygon([(x-w,-d+.715),(x+u,-d-1.112),
                                (x+w,-d+.715)]).buffer(.703,quad_segs=6)
        top=level(d-1.32)+.357
        m.prism('cloud',list(outline.exterior.coords)[:-1],level(d+1.81)-.121,top)
        m.prism('moss',list(outline.buffer(-.109).exterior.coords)[:-1],top-.047,top+.016)
        for i in range(21):
            a,b=rng.uniform(x-w-.506,x+w+.506),rng.uniform(-d-1.5,-d+1.17)
            if not outline.buffer(-.255).contains(sh.Point(a,b)):continue
            park.local(m,'shrub',a,b,top+.015,rng.uniform(-pi,pi),
                       k=rng.uniform(.297,.436),conf=i%4,mode='spec')
        if j>=4:continue
        park.local(m,'tree',x,-d,top+.01,j*.92,k=(1.043,.999,1.016,.998)[j],conf=j,mode='sapling')
        for i in range(3):
            a=i*2*pi/3+1.594
            low=(x+1.125*cos(a),-d+1.125*sin(a),top+.021)
            high=(x+.132*cos(a),-d+.132*sin(a),top+2.973)
            p.tube('teak',low,high,.049,.04,7)
            p.tube('iron',low,tuple(l+(h-l)*.117 for l,h in zip(low,high)),.06,.054,8)
        for t in (2.714,2.864):
            p.circlewall('bark',x,-d,.185,.185,.027,top+t,top+t+.063,n=16)
    for j in range(15,35):
        if j%4==3:continue
        d,D=NOSES[j:j+2]
        z=RISE*(j+1)+.035
        for side in (-1,1):
            for k in range(220):
                x=side*rng.uniform(2.293,11.26 if j>16 else 8.41)
                y=-rng.uniform(D+.026,d-.101)
                w=rng.uniform(.006,.018)
                p.poly(rng.choice(('spring','fern','green','pale')),
                       [(x+w,y,z-.008),(x-w,y,z-.008),
                        (x+rng.uniform(-.033,.033),y-.019,z+rng.uniform(.024,.083))])


def display(s):
    """Replaceable group. Dated to the F aerial and checked at V127.

    Use separately typeset characters, never lettering cropped from a photo.
    Small metal supports reach the same tread on which the group stands.
    """
    from signs import relief
    m=s.east('stand_letters','运动场北看台 | 可撤换台阶排字',tags=TAGS)
    lines=[(-4.031,157.807,'团结奋斗争先进位',(2,6),.543,.838,.618),
           (4.982,154.647,'坐言起行应势而动',(3,7),.518,.811,.614),
           (-4.595,148.33,'心系国家事',(2,3,4),.613,.841,.871),
           (4.924,144.462,'肩扛国家责',(2,3,4),.609,.837,.869)]
    for x,d,words,red,h,H,pitch in lines:
        # The high text stands on two staggered landings in front of the trees.
        z=level(d)
        length=len(words)*pitch+(.537 if len(words)==8 else .13)
        for dx in (-.459,-.063,.459):
            a=x+length*dx
            m.box('steel',a,-d,z+.247,.043,.04,.487)
            m.box('alum',a,-d,z+.016,.115,.461,.032)
        m.box('cloud',x,-d,z+.487,length,.315,.097)
        for k,word in enumerate(words):
            u=x+(k-(len(words)-1)*.5)*pitch
            if len(words)==8:u+=(-1 if k<4 else 1)*.22
            t=H if k in red else h
            relief(m,'scarlet' if k in red else 'white',word,u,-d-.082,z+.519+t*.521,
                   .156,.863*t if t>.79 else t,t,source='stand-signs.json',south=True)
