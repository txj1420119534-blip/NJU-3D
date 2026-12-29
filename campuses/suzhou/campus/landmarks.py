"""West academic precinct, est. 2025–26. Local dimensions in metres.

The central axis uses the guide and aerial edges, not the printed number anchors.
Timber, ceramics and cast-metal sunshades are geometrical, not screen textures.
"""
from math import pi,sin,cos,sqrt
from geometry import rect,ring,arc,mapxy,rotate,SCALE,lerp
from facade import block,glazed,hip,local,red_bays,ribbon


def courtyard(m,x,y,w,d,inner,depth,z,h,mat='tar'):
    m.slab(mat,x-w/2,y+depth/2,x+w/2,y+d/2,z,z+h)
    m.slab(mat,x-w/2,y-d/2,x+w/2,y-depth/2,z,z+h)
    for i in (-1,1):
        m.box(mat,x+i*(inner+w)/4,y,z+h/2,(w-inner)/2,depth,h)


def library(s,park):
    # South court opens on a two-storey colonnade. The middle storeys form
    # an occupied ring around a light well. The parapet breaks for a top floor.
    p=s.site('02_library','library_base','图书馆 | 架空广场与四周柱廊',424,838,tags=(4,))
    s.avoid(p,rect(0,0,90,79))
    p.slab('step',-43,-38,43,38,-.14,.06)
    p.slab('walk',-17,-47,17,-38,-.15,.059)
    p.box('limestone',0,0,9.51,84,70,.42)
    p.box('pearl',0,0,9.92,85,71,.46)
    p.box('tar',0,0,10.25,84.7,70.7,.21)
    # Broad through-opening below the upper reading rooms.
    for side in (-1,1):
        for y in (-32,32):
            for j in range(10):
                x=side*(8.4+j*3.37)
                p.box('cloud',x,y,4.77,.85,.99,9.49)
                p.box('stone',x,y,.37,.96,1.08,.73)
                p.box('alum',x,y,9.01,1.12,1.28,.59)
            p.box('steel',side*24.3,y,8.9,33.1,1.16,.61)
        for y in range(-27,29,5):
            p.box('cloud',39.6*side,y,4.78,.92,.84,9.44)
        block(p,21.34*side,0,26.92,53.,.07,2,4.56,'glass','iron','jade',2.18)
        p.box('bronze',21.1*side,-26.8,6.83,25.51,.33,.18)
        for i in range(8):
            p.box('brass',side*(9.42+3.35*i),-27.,4.6,.136,.59,9.1)
    p.box('cloud',0,0,5.73,16.41,36.6,.39)
    for side in (-1,1):
        glazed(p,(-8.1,17.8*side),(8.1,17.8*side),5.89,9.44,1.4,'clear','iron',cross=1)
        p.box('stone',0,31.88*side,8.78,15.93,2.19,.31)
        for x in (-6.45,6.45):
            p.box('slate',x,16.6*side,2.91,.38,.41,5.79)
    # Curtain walls, independent louvers and clear central six-storey cut.
    p=s.site('02_library','library_screen','图书馆 | 深檐、横向百叶与中轴玻璃',424,838,tags=(4,))
    for j in range(7):
        courtyard(p,0,0,76.8,63.,23,20,10.39+4.06*j,.31,'slate')
    for side in (-1,1):
        for x in (-24.88,24.88):
            y=31.67*side
            glazed(p,(x-12.69,y),(x+12.69,y),10.65,34.9,1.69,'vision','iron',cross=11)
            for j in range(6):
                z=10.55+j*4.05
                p.box('sand',x,y+side*.51,z+.38,25.42,1.06,.73)
                p.box('steel',x,y+side*.53,z+.79,25.56,1.16,.14)
                for k in range(5):
                    p.box('alum' if k else 'pearl',x,y+side*.55,z+1.19+k*.54,25.49,1.01,.148)
            for j in range(9):
                p.box('steel',x-11.91+j*2.98,y+.77*side,22.93,.068,.35,24.62)
        y=30.48*side
        glazed(p,(-11.77,y),(11.77,y),10.49,35.44,1.98,
               ('sky','vision','sky','jade','vision'),'charcoal',cross=10,mull=.099)
        for x in (-11.84,11.84):
            p.box('charcoal',x,y+1.18*side,22.8,.69,3.59,25.13)
            p.box('alum',x,y+2.99*side,22.8,.25,.09,24.93)
        for h in (10.68,35.19):
            p.box('charcoal',0,y+1.18*side,h,24.4,3.69,.54)
        for x in (-38.,38.):
            p.box('limestone',x,y+1.36*side,23.19,2.59,2.02,25.55)
        x=38.*side
        ribbon(p,(x,-30.69),(x,30.69),10.43,6,4.07,'sand','jade',2.48,True)
        for j in range(19):
            p.box('steel',x+.39*side,-29.43+3.27*j,22.94,.88,.21,24.83)
        glazed(p,(-11.5,10.*side),(11.5,10.*side),10.63,35.11,1.89,'clear','alum',cross=6)
        glazed(p,(11.5*side,-10.),(11.5*side,10.),10.63,35.11,1.76,'clear','alum',cross=6)
    # Set-back top gallery, upper shadow band, soffit and shallow eave.
    courtyard(p,0,0,78.8,67.9,23,20,35.09,.75,'limestone')
    box=rect(0,0,64.2,53.2)
    for u,v in zip(box,box[1:]+box[:1]):
        glazed(p,u,v,35.7,40.48,1.37,'bronze','brass',cross=1)
    courtyard(p,0,0,67.9,56.,23,20,39.95,.41,'cedar')
    courtyard(p,0,0,77.3,66.8,23,20,40.25,.59,'charcoal')
    courtyard(p,0,0,80.9,70.7,23,20,40.82,.46,'slate')
    courtyard(p,0,0,81.25,71.,23,20,41.24,.24,'steel')
    for x in (-19,19):
        p.box('roof',x,0,41.62,7,31.81,.28)
        for i in range(10):
            p.box('alum',x,-14.3+3.15*i,42.06,4.84,1.87,.79)
    for side in (-1,1):
        p.box('tar',side*27.2,0,41.6,5.9,36,.3)
        p.box('alum',side*27.2,0,41.92,5.6,35.7,.38)
    p=s.site('02_library','library_walk','图书馆 | 南草坪与两侧长廊',424,838,tags=(4,46))
    p.slab('walk',-54,-58,54,-38,-.15,-.006)
    p.slab('lawn',-37.9,-197,37.9,-58,-.135,-.016)
    p.slab('walk',-38.3,-128,38.3,-123,-.15,.019)
    p.slab('stone',-18.5,-81.,18.5,-58.,-.076,.013)
    p.slab('slate',-17.9,-80.3,17.9,-58.6,.013,.024)
    p.slab('step',-11,-199,11,-187,-.16,.013)
    for side in (-1,1):
        x=side*41.67
        p.box('walk',x,-127.5,-.066,7.52,140.1,.184)
        p.box('stone',x+side*3.26,-127.5,.052,.29,140,.22)
        for j in range(14):
            y=-62.4-j*10.05
            park.local(p,'tree',x+5.4*side,y,-.09,j*.78,k=.74+.37*sin(j*7)**2,mode=0)
            if not j%2:park.local(p,'light',x+2.5*side,y,.04,pi if side>0 else 0,k=1.24)
        for y in (-61,-90,-120,-151,-181):
            park.local(p,'bench',x-3*side,y,0,pi/2)
            park.local(p,'human',x+.3,y-1.31,.026,side*1.57,k=.98)
        for i in range(5):
            park.local(p,'human',5.46*side,-35.+4.69*i,.064,.31+1.07*i)
        # Individual circulation bridges to the four public platforms.
        for y in (-22.,22.):
            p.box('iron',52.8*side,y,9.72,25.11,5.22,.35)
            p.box('walk',52.8*side,y,9.95,25,5,.14)
            for sign in (-1,1):
                p.rail((40.33*side,y+sign*2.4,10.),(65.3*side,y+sign*2.4,10.),glass=True)
    s.avoid(p,rect(0,-116,100,167))


def tower(s,park):
    import office
    office.build(s,park)


def build(s,park):
    library(s,park)
    tower(s,park)
    import auditorium
    auditorium.build(s,park)
