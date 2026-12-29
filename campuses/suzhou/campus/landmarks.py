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
    t=s.site('03_central','administration','行政楼 | 主楼、青砖双翼与中央塔',636,619,tags=(1,))
    s.avoid(t,rect(0,0,86,31))
    t.box('walk',0,-20,-.081,86.,26,.18)
    t.box('step',0,0,.347,75.,29,.83)
    t.stair('stone',0,-17.84,.01,3.37,20.8,.76,5,pi/2,'walk')
    # Three principal storeys. Lower punched masonry, upper continuous band.
    for j in (-1,1):
        x=19.12*j
        block(t,x,0,26.71,23.54,.763,2,4.74,'tower','lightbrick','vision',4.09)
        for side in (-1,1):
            y=11.72*side
            t.box('coalbrick',x,y,5.69,26.98,.75,.41)
            t.box('coalbrick',x,y,10.44,27.11,1.11,.44)
            glazed(t,(x-13.33,y),(x+13.33,y),10.62,14.29,1.68,'graphite','redwood',cross=1)
            t.box('bluebrick',x,y,14.71,27.02,.68,.94)
            t.box('redwood',x,y,15.07,27.23,.96,.28)
            t.box('redwood',j*31.44,y,8.22,.48,.82,14.82)
        glazed(t,(j*32.43,-11.78),(j*32.43,11.77),10.6,14.24,1.59,'graphite','redwood',cross=1)
        t.box('bluebrick',j*32.46,0,14.71,.81,23.55,.96)
        for y in (-10.8,10.8):
            t.box('redwood',j*32.64,y,8.1,.66,.41,14.43)
        # Two outer, taller staircases behind glass.
        t.box('bluebrick',j*33.05,0,8.36,2.8,18.16,15.2)
        glazed(t,(j*34.53,-6.7),(j*34.53,6.7),.81,15.36,1.9,'bronze','redwood',cross=4)
        hip(t,x,0,30.6,24.9,15.65,2.39,1.93)
        t.box('redwood',x,0,15.23,32.48,26.35,.47)
        t.box('base',j*31.74,0,16.4,2.41,12.98,.28)
    # A projecting central glazed bay, four outer corner piers and a
    # ventilated lantern under a deep, nearly square eave.
    for x in (-5.6,5.6):
        for y in (-12.7,8.9):
            t.box('lightbrick',x,y,13.75,2.14,4.7,26.15)
            t.box('coalbrick',x,y,23.88,2.31,4.89,.42)
            t.box('coalbrick',x,y,16.63,2.31,4.89,.34)
    for x in (-5.93,5.93):
        t.box('bluebrick',x,-1.88,14.91,1.28,20.84,22.93)
        glazed(t,(x*1.13,-8.41),(x*1.13,5.49),17.8,25.4,2,'bronze','redwood',cross=1)
    for y in (-14.46,10.31):
        glazed(t,(-4.67,y),(4.67,y),.79,25.91,1.4,'graphite','charcoal',cross=6)
        t.box('stone',0,y,17.33,11.2,1.27,1.42)
        t.box('slate',0,y,25.88,13.52,1.62,1.69)
        t.box('steel',0,y+(-.61 if y<0 else .61),17.98,11.63,.46,.21)
    t.box('roof',0,-2.11,26.91,13.61,26.13,.83)
    hip(t,0,-2.11,13.66,26.41,27.62,3.55,2.17,detail=False)
    for j in range(24):
        t.box('teak',-6.67+j*.58,-15.83,26.98,.132,3.47,.16)
    t.box('iron',0,-17.11,5.01,16.,6.92,.43)
    t.box('steel',0,-17.11,5.28,16.14,7.03,.18)
    for x in (-6.42,6.42):
        t.box('iron',x,-19.3,2.44,.26,.31,5.)
    t.box('step',0,-16.84,.253,15.42,6.98,.57)
    t.stair('stone',0,-23.09,.008,2.81,16.,.52,4,pi/2,'walk')
    # The front photo clearly shows a five-pointed star on the gable.
    for i in range(10):
        def point(j,d):
            a=pi/2+j*pi*.2
            radius=1.085 if j%2==0 else .461
            return (radius*cos(a),-17.37+d,29.09+radius*sin(a))
        u,v=point(i,0),point(i+1,0)
        t.poly("scarlet",[(0,-17.37,29.09),u,v])
        t.poly("rouge",[u,point(i,.151),point(i+1,.151),v])
    t.beam("charcoal",(0,-17.23,28.63),(0,-13.82,28.63),.182,.261)
    # Side wings share a smaller courtyard. Keep the four breezeways clear.
    for side in (-1,1):
        x=side*46.84
        block(t,x,-32.41,20.71,55.1,.42,3,4.27,'tower','lightbrick','graphite',3.9)
        t.box('step',x,-32,.13,24.44,57.92,.54)
        hip(t,x,-32.41,21.,55.72,13.88,2.38,1.82,detail=False)
        t.box('roof',38.2*side,-2.1,4.79,12.32,7.8,.27)
        glazed(t,(side*34.,1.2),(side*43.,1.2),.01,4.72,1.7,'jade','iron',cross=1)
        s.avoid(t,rect(x,-32.41,24.67,59))
        for y in (-27,-56):
            park.local(t,'tree',31.1*side,y,-.08,side,k=.95,mode=0)
        if side==1:t.box('walk',0,-51.2,-.07,71.99,4.24,.164)
    t.box('lawn',0,-44.41,-.09,70.7,43.11,.136)
    t.box('walk',0,-43.5,-.055,14.2,45,.165)
    t.stair('step',0,-68.13,.009,4.81,19.6,.73,5,pi/2,'line')
    t.box('step',0,-62.03,.316,19.6,2.58,.836)
    t.stair('step',0,-55.92,.008,4.81,19.6,.73,5,-pi/2,'line')
    for x in (-9.61,9.61):
        t.rail((x,-68.13,.02),(x,-63.32,.74),1.07)
        t.rail((x,-63.32,.74),(x,-60.74,.74),1.07)
        t.rail((x,-60.74,.74),(x,-55.92,.02),1.07)
    # Young staked specimen trees in low-lipped lawns flank the open approach.
    # The front lawn, side connector and white paving are visible in the 2025 series.
    for side in (-1,1):
        X=side*21.63
        t.box('lawn',X,-34.9,.012,27.9,20.4,.082)
        t.box('walk',X,-46.43,.031,28.92,2.76,.093)
        for y in (-24.61,-45.22,-48.36,-63.9):
            t.box('stone',X,y,.079,27.68,.21,.227)
        t.box('walk',side*8.62,-44.29,.037,2.68,40.92,.086)
        for y in (-32.02,-57.42):
            x=side*19.13
            t.circlewall("stone",x,y,.94,.94,.12,-.059,.131,n=22)
            t.cylinder("earth",x,y,-.089,.119,.82,21)
            park.local(t,'tree',x,y,.097,y*.95,k=.68,conf=2,mode='spec')
            for i in range(3):
                a=i*pi*2/3
                t.tube("teak",(x+.86*cos(a),y+.86*sin(a),.046),
                       (x+.072*cos(a),y+.072*sin(a),1.43),.044,.033,7)
        for j in range(20):
            x=side*(11.5+j*1.138)
            park.local(t,"shrub",x,-24.7,.048,.5*j,k=.792,conf=j%2)
        for j in range(15):
            x=side*34.37
            park.local(t,"shrub",x,-44.4+j*1.19,.061,j*.79,k=.79,conf=(j%3)+1)
        for y in (-41.1,-36.81,-53.12,-61.32):
            t.box("iron",10.04*side,y,.284,.157,.157,.48)
            t.box("pearl",10.04*side,y,.571,.159,.159,.099)
            t.box("slate",10.04*side,y,.644,.193,.193,.061)
    t.box("walk",0,-55.49,.028,18.3,1.08,.089)
    s.avoid(t,rect(0,-46.15,71.9,48.3))
    for j in range(7):
        park.local(t,'human',sin(j*3.37)*5.73,-25.-3.62*j,.026,j*.38)


def auditorium(s,park):
    m=s.site('03_central','auditorium','大礼堂 | 深远挑檐、舞台及临水展墙',636,749,tags=(2,))
    s.avoid(m,rect(0,0,82,83))
    m.slab('stone',-35.3,-35,35.3,34,-.15,.51)
    m.slab('limestone',-31.,-28.61,31.,28.1,.44,7.89)
    m.slab('cloud',-21.3,-23.35,21.3,26.35,7.72,23.98)
    m.slab('roof',-23.,-24,23.,27.12,23.86,24.34)
    for j in (-1,1):
        x=27.74*j
        m.box('ivory',x,-1.95,15.03,6.92,53.22,15.56)
        m.box('white',x,-28.91,15.97,7.34,2.69,16.5)
        m.box('slate',x,-28.91,23.56,7.29,2.73,.45)
        p=33.62*j
        glazed(m,(p,-23.3),(p,25.4),.46,19.48,1.8,'jade','charcoal',cross=4)
        m.box('slate',p,1.1,19.66,8.04,51.2,.28)
        for k in range(16):
            m.box('sand',p+.47*j,-22.7+3.07*k,10.42,1.73,.3,18.17)
    glazed(m,(-19.31,-27.21),(19.31,-27.21),10.43,22.7,1.25,'screen','charcoal',cross=3)
    for i in range(8):
        m.box('graphite',-17.51+5*i,-28.66,8.71,1.85,.258,2.06)
        m.box('sand',-17.51+5*i,-28.91,9.86,2.12,.795,.297)
    m.box('charcoal',0,-27.2,10.32,39.2,1.5,.45)
    m.box('teak',0,-27.19,22.91,46.45,4.72,.59)
    m.box('charcoal',0,0,24.12,74.8,66.16,.52)
    m.box('slate',0,0,24.56,77.74,68.36,.39)
    hip(m,0,0,71.,62.1,24.91,2.55,1.6,'roof',False)
    # Independent plinth and relief, no reproduction of commissioned artwork.
    m.box('stone',0,-34.91,3.39,41.87,1.49,6.81)
    m.box('cloud',0,-35.74,3.41,39.27,.26,6.21)
    for j in range(42):
        x=-18.5+j*37./41
        z=3.23+.59*sin(j*.43)
        m.box('clay',x,-35.89,z,.89,.44+.21*sin(j**1.3),2.47+sin(j*.5))
    for side in (-1,1):
        x=24.7*side
        m.stair('step',x,-37.42,-.074,8.1,7.49,.574,4,pi/2,'walk')
        for i in range(3):
            park.local(m,'tree',x+side*5.33,-35.+i*7.7,.51,i*.88,k=1.02,mode=0)
    m.slab('walk',-36.,24.3,36.,37.,-.14,.038)
    glazed(m,(-22.53,28.57),(22.53,28.57),.24,14.26,1.85,'vision','steel',cross=4)
    m.box('slate',0,31.13,6.17,43.81,6.2,.43)
    for x in (-19.97,-13.6,13.6,19.97):
        m.box('iron',x,33.57,3.14,.268,.292,6.2)
    for i in range(5):
        park.local(m,'human',sin(i*1.47)*14.,35.27+i*.42,.044,i*1.1)


def build(s,park):
    library(s,park)
    tower(s,park)
    auditorium(s,park)
