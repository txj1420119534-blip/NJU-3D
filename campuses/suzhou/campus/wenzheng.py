"""Wenzheng. Entrance cross-section and rooms follow A29/A30.
The first floor label positions constrain partition lines, not occupancy.
"""
from math import pi

from geometry import rect
from facade import glazed

WEST, EAST = -23.10, 28.875
SOUTH, NORTH = 113.71, 134.365
FLOORS=(.038,4.42,8.71,13.)
CORES=(-14.47,16.23)
BAY=(EAST-WEST)/11


def slab(p,z,openings):
    if not openings:
        p.slab('roof' if z==FLOORS[-1] else 'walk',WEST,SOUTH,EAST,NORTH,z-.29,z)
        return
    p.slab('walk',WEST,SOUTH,EAST,124.96,z-.29,z)
    p.slab('walk',WEST,131.45,EAST,NORTH,z-.29,z)
    left=WEST
    for x in CORES:
        p.slab('walk',left,124.96,x-1.894,131.45,z-.29,z)
        left=x+1.894
    p.slab('walk',left,124.96,EAST,131.45,z-.29,z)


def core(m,x,start,end):
    mid=(start+end)*.5
    for sgn,low,top in ((-1,start,mid),(1,mid,end)):
        a,b=(125.,129.65) if sgn==-1 else (129.65,125.)
        u=x+sgn*.892
        m.stair('step',u,a,low,4.65,1.73,top-low,14,-pi/2*sgn,'stone',.293)
        for side in (-1,1):
            v=u+side*.811
            m.beam('base',(v,a,low-.24),(v,b,top-.24),.11,.28)
            m.rail((v,a,low+.073),(v,b,top+.073),1.,1.27,'iron')
    m.slab('step',x-1.866,129.65,x+1.866,131.49,mid-.247,mid)
    m.rail((x-1.76,131.402,mid),(x+1.76,131.402,mid),1.06)
    if end==FLOORS[-2]:
        m.rail((x-1.77,125.,end),(x-.032,125.,end))


def office(m,x,y,z,width,sgn):
    m.box('limestone',x,y,z+.38,width-.42,.72,.763)
    m.box('oak',x,y,z+.791,width-.3,.79,.067)
    for u in (x-width*.21,x+width*.21):
        m.box('iron',u,y,z+.986,.077,.096,.391)
        m.box('charcoal',u,y,z+1.195,.59,.068,.395)
        m.box('iron',u,y+.98*sgn,z+.221,.185,.146,.433)
        m.box('bluecoat',u,y+.98*sgn,z+.448,.499,.51,.1)
        m.box('bluecoat',u,y+1.24*sgn,z+.659,.509,.077,.47)


def rooms(m,z,top,extra):
    for sgn,y,end,xs in [
        (-1,119.63,SOUTH,[-23.1,-13.27,-8.,-4.,4.89,10.32,16.33,21.14,28.875]),
        (1,123.29,NORTH,[-23.1,-16.37,-12.57,-4.,4.89,14.33,18.13,28.875])]:
        for n,(x1,x2) in enumerate(zip(xs,xs[1:])):
            mid=(x1+x2)*.5
            stair=sgn==1 and any(abs(mid-x)<.2 for x in CORES)
            if n:
                m.wall('ivory',(x1,y),(x1,end),z,top,.139)
            if stair:
                for x in (x1,x2):
                    m.box('stone',x,y,z+1.371,.26,.282,2.73)
                m.slab('cloud',x1,y-.078,x2,y+.078,z+2.73,top)
                m.slab('base',x1,131.49,x2,131.68,z,top)
                continue
            if -3.<mid<4.:
                if sgn==1 or not extra:
                    continue
            u=x1+.372
            m.slab('ivory',x1,y-.072,u,y+.072,z,top)
            m.slab('ivory',u+1.276,y-.072,x2,y+.072,z,.028+z+2.42)
            m.slab('cloud',u,y-.072,x2,y+.072,z+2.446,top)
            m.slab('teak',u-.034,y-.092,u+.041,y+.092,z,z+2.43)
            m.slab('teak',u+1.24,y-.092,u+1.314,y+.092,z,z+2.43)
            m.slab('teak',u-.034,y-.092,u+1.314,y+.092,z+2.389,z+2.47)
            office(m,mid,end-sgn*1.22,z,x2-x1, -sgn)
    for x in (-20.,-11.27,-2.34,6.37,15.64,24.39):
        m.box('light',x,121.46,top-.06,2.16,.251,.069)


def build(s,park):
    p=s.east('wenzheng','文正楼 | 双侧用房和正门廊')
    walls=s.east('wenzheng_bays','文正楼 | 立面网格、出檐和西连廊',tags=(10,))
    m=s.east('wenzheng_study','文正楼 | 内廊与两部折返楼梯',tags=(10,))
    for i,z in enumerate(FLOORS):
        slab(p,z,i in (1,2))
    for i,(z,top) in enumerate(zip(FLOORS,FLOORS[1:])):
        for x in CORES:
            core(m,x,z,top)
        rooms(m,z,top-.289,i>0)
        for x in (WEST,EAST):
            walls.slab('bluebrick',x-.163,SOUTH,x+.163,NORTH,z,top+.04)
            for y in (116.49,124.33,131.96):
                walls.box('ink',x,y,z+2.1,.37,1.476,2.877)
        for y,sgn in ((SOUTH,-1),(NORTH,1)):
            if i==0:
                ranges=[(WEST,-3.54),(4.68,EAST)]
                glazed(walls,(-3.54,y),(4.68,y),z+2.95,top-.22,1.34,'clear','iron',cross=0)
                for x in (-3.54,4.68):
                    walls.box('iron',x,y,z+1.47,.097,.25,2.96)
            else:
                ranges=[(WEST,EAST)]
            for a,b in ranges:
                glazed(walls,(a,y),(b,y),z+.034,top-.136,1.36,
                       'clear' if i==0 else 'jade','anodized',mull=.076)
                walls.wall('alum',(a,y),(b,y),z,z+.15,.17)
            for j in range(12):
                x=WEST+BAY*j
                if i==0 and -3.54<x<4.68:continue
                walls.box('lightbrick',x,y+.162*sgn,(z+top)*.5,.39,.67,top-z)
            walls.wall('bluebrick',(WEST,y),(EAST,y),top-.376,top+.154,.796)
            walls.wall('alum',(WEST,y+sgn*.405),(EAST,y+sgn*.405),top+.161,top+.242,.193)
            for j in range(33):
                x=WEST+BAY*(j+.5)/3
                if i==0 and -3.54<x<4.68:continue
                walls.box('steel',x,y+sgn*.12,(z+top)*.5,.063,.201,top-z-.29)
    # Twelve columns read across the opening on A29. Their lower shafts remain
    # separate from the south wall and no opaque panel crosses the portico.
    p.slab('step',WEST-.12,108.89,EAST+.12,SOUTH,-.187,FLOORS[0])
    p.slab('base',WEST-.2,108.96,EAST+.21,SOUTH,4.156,4.49)
    p.slab('slate',WEST-.24,108.87,EAST+.25,109.175,4.19,4.78)
    for j in range(12):
        x=WEST+j*BAY
        p.box('bluebrick',x,109.644,2.164,.583,.753,4.328)
        p.box('base',x,109.644,.177,.684,.833,.379)
        p.box('stone',x,109.644,4.061,.663,.842,.245)
    p.slab('slate',-23.268,103.36,-18.81,109.28,4.13,4.51)
    p.slab('walk',-23.268,102.63,-18.81,109.28,-.182,.037)
    p.path('base',rect(2.88,124.,51.99,20.68),.33,.69,13.54,True)
    p.slab('steel',-15.62,126.1,-11.83,130.39,13.,14.12)
    p.slab('steel',14.32,126.1,18.14,130.39,13.,14.12)
    s.avoid(p,rect(2.9,121.76,53.3,26.74))
    park.local(p,'human',11.92,111.38,.037,1.02,conf=5)
    park.local(p,'human',-7.18,121.49,.038,.05,conf=2)
