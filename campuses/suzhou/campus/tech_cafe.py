"""East dining pavilion of the innovation precinct. M1, M2, V195.

The three curved fascias are geometric. The dining arrangement downstairs
is illustrative. It shares the table design of canteen 16 but is a separate
prototype in the innovation assembly.
"""
from math import atan2,sqrt,sin
from canteen16 import lunch
from geometry import rect,rotate,GRID,mapxy
from facade import glazed
from tech_frame import CENTER
from tech import GROUP

RADII=(108.403346,103.880946,97.657503)
EAVES=(6.466368,11.367041,16.643059)
WEST=80.367
YMAX=38.22
FLOOR=.051
STATIONS=[(j-24)*YMAX/24 for j in range(49)]


def X(r,y):
    return sqrt(r*r-y*y)


def arcwall(m,r,z,bottom,level):
    radius=(104.921,100.122,95.117)[level]
    for k,(y,Y) in enumerate(zip(STATIONS,STATIONS[1:])):
        a=(X(radius,y),y)
        b=(X(radius,Y),Y)
        if level==0 and abs((y+Y)*.5)<2.337:
            m.wall('gunmetal',a,b,3.786,z,.146)
            m.wall('scarlet',a,b,3.776,3.926,.182)
        elif k in (0,1,46,47):
            m.wall('cherry',a,b,bottom,z,.315,.03)
        else:
            glazed(m,a,b,bottom,z,2.431,'clear' if not level else 'jade','iron',cross=0)
            m.wall('iron',a,b,z-1.13,z-.982,.129)
        if level:
            guard=RADII[level-1]-.513
            u,v=(X(guard,y),y),(X(guard,Y),Y)
            m.rail((*u,bottom),(*v,bottom),1.102,2.117,'steel',True)
        if k%5==1:
            x=X(radius-.563,y)
            m.cylinder('titanium',x,y,bottom,z,.237,12)
            m.box('pearl',x,y,z-.311,.748,.582,.468)
    for side in (-1,1):
        y=side*YMAX
        edge=X(radius,y)
        m.slab('vermilion',WEST,y-.186,edge,y+.186,bottom,z)
        m.slab('winery',WEST,side*(YMAX-3.168),WEST+.428,y,bottom,z)
        for j in range(5):
            x=WEST+1.314+j*1.069
            m.box('rouge',x,y+side*.241,(bottom+z)*.5,.168,.299,z-bottom)
        free=not level
        u=3.177 if free else .001
        a,b=(WEST,u*side),(WEST,side*(YMAX-3.11))
        glazed(m,a,b,bottom,z,1.821,'clear' if free else 'graphite','iron')
        for k in range(5):
            m.box('carbon',WEST+.255,side*(5.667+6.823*k),(bottom+z)*.5,.712,.733,z-bottom)
    if not level:
        m.box('charcoal',WEST,0.,(z+4.147)*.5,.155,6.427,z-4.147)
        m.slab('cherry',WEST-2.26,-3.891,WEST+.55,3.891,4.099,4.32)
        for i in (-1,1):
            m.box('iron',WEST,3.191*i,2.132,.166,.147,4.212)


def canopy(m,level,z,r):
    for y,Y in zip(STATIONS,STATIONS[1:]):
        p,q=(X(r,y),y),(X(r,Y),Y)
        # Vertices at the lower outer edge remain extractable in the asset.
        m.prism('pearl',[(WEST-.864,y),p,q,(WEST-.864,Y)],z,z+.277)
        m.wall('ivory',p,q,z,z+.302,.136,.021)
        m.wall('anodized',p,q,z-.102,z+.039,.193,.01)
        if level<2:
            pts=[(WEST,y),(X(r-.171,y),y),(X(r-.171,Y),Y),(WEST,Y)]
            m.prism('stone',pts,z+.268,z+.362)
        else:
            pts=[(WEST,y),(X(r-.246,y),y),(X(r-.246,Y),Y),(WEST,Y)]
            m.prism('cloud',pts,z+.268,z+.371)
    if level==2:
        for i in range(4):
            m.box('roof',84.376,-20.361+13.487*i,z+.542,4.927,4.184,.376)
            for j in range(8):
                m.box('alum',84.376,-22.149+13.487*i+.51*j,z+.779,4.337,.204,.117)


def dining(s,m,park):
    table=s.part(GROUP,'tech_tables','科创大厦餐厅 | 木桌椅及桌饰',
                 proto=True,tags=(21,40))
    lunch(table)
    a,b=mapxy(*CENTER)
    for side in (-1,1):
        for i in range(9):
            y=side*(5.72+i*3.344)
            for j in range(3):
                x=(88.814,93.171,X(102.207,y))[j]
                if j==2 and x<96.1:continue
                u,v=rotate(x,y,GRID)
                table.add(a+u,b+v,FLOOR,GRID+(atan2(y,x) if j==2 else 0.))
            for X0 in (89.2,96.729):
                m.box('opal',X0,y,5.737,2.952,.224,.086)
                for end in (-1,1):m.box('steel',X0+end*1.123,y,6.125,.033,.038,.737)
        for k in range(4):
            y=side*(8.006+k*6.926)
            x=84.113
            m.box('oak',x,y,.581,2.486,5.581,1.137)
            m.box('terrazzo',x+.033,y,1.162,2.659,5.692,.153)
            m.box('teak',x,y,3.341,2.947,6.124,.379)
            m.box('charcoal',x+1.517,y,3.331,.123,4.816,.801)
            for i in range(4):
                yy=y-1.843+i*1.257
                m.box('clear',x+.791,yy,1.608,.041,1.256,.783)
                m.box('lcd',x+1.586,yy,3.316,.033,1.031,.624)
                m.box('steel',x+.194,yy,1.279,.663,.829,.129)
                m.box('amber',x+.194,yy,1.331,.558,.706,.058)
                for j in (-1,1):m.box('iron',x,yy+j*.573,2.21,.069,.063,2.063)
            m.box('alum',x+.79,y,2.038,.117,5.116,.112)
            m.box('opal',x,y,3.124,1.983,5.392,.054)
    for j in range(8):
        park.local(m,'human',86.474+sin(j)*.268,-29.+j*8.16,FLOOR,j*.44)
    s.meta['tech_dining']=dict(tables=len(table.transforms),seats=len(table.transforms)*4,
                               level=FLOOR,upper_z=EAVES,radii=RADII)


def skywalk(s):
    # M1/M2 show a narrow transverse link at y~24 m to the east façade
    # of building D. Its level and glazing are unverified.
    from tech_crossing import LIMIT,PLAZA
    m=s.site(GROUP,'tech_dining_link','科创大厦 | D 座至弧楼连桥',*CENTER,tags=(21,40))
    x0,x1=LIMIT-.821,WEST+.143
    y=24.334
    a,b=y-1.994,y+1.994
    floor=EAVES[0]+.362
    m.slab('base',x0,a,x1,b,floor-.513,floor)
    m.slab('pearl',x0,a,x1,b,PLAZA-.321,PLAZA)
    for i in (-1,1):
        k=y+1.906*i
        glazed(m,(x0,k),(x1,k),floor,PLAZA-.302,1.497,'jade','iron',cross=0)
        m.slab('scarlet',x0,k-.14,x1,k+.14,floor-.521,floor+.107)
        m.slab('carbon',x0,k-.162,x1,k+.162,PLAZA-.35,PLAZA+.084)


def build(s,park):
    m=s.site(GROUP,'innovation_cafe','科创大厦餐厅 | 三层弧檐与围护',*CENTER,tags=(40,))
    k=s.site(GROUP,'tech_eat','科创大厦餐厅 | 一层餐台与吊灯',*CENTER,tags=(21,40))
    s.avoid(m,rect(94.18,0.,30.68,78.12))
    for i,(z,r) in enumerate(zip(EAVES,RADII,strict=True)):
        arcwall(m,r,z,FLOOR if not i else EAVES[i-1]+.362,i)
        canopy(m,i,z,r)
    for y,Y in zip(STATIONS,STATIONS[1:]):
        pts=[(WEST-.612,y),(X(110.372,y),y),(X(110.372,Y),Y),(WEST-.612,Y)]
        m.prism('terrazzo',pts,-.132,FLOOR)
    m.slab('step',110.175,-3.196,117.336,3.196,-.141,.038)
    dining(s,k,park)
    skywalk(s)
