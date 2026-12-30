"""The two blue court groups at #32. V272.70, V274 and V125.

All placements in metres relative to the gym. Keep the playing surfaces
separate from the paving, backstops, lights and instanced equipment.
"""
from math import pi,hypot,sin,cos
from geometry import GRID,rect,ring
from civic import xyz
from west_court_frame import (ORIGIN,BASKET,ROWS,COLUMN,STEP,WEST,EAST,NORTH,SOUTH,
        NET,DOORS,SPAN,HOOP_EDGE,HOOP_GATE,PLAY,SMALL)

def part(s,name,label,lod=0):
    return s.site('06_sport','west_'+name,'西运动场 | '+label,*ORIGIN,level=lod,tags=(32,))


def copies(s,name,label,pts,lod=0):
    p=s.part('06_sport','west_'+name,'西运动场 | '+label,level=lod,tags=(32,),proto=True)
    for x,y in pts:p.add(*xyz(ORIGIN,x,y,0.),GRID)
    return p


def light(m,x,y,h,sign=1):
    m.cylinder('alum',x,y,-.042,.249,.123,8)
    m.tube('alum',(x,y,.17),(x,y,h),.086,.048,n=7)
    for k in (-1,1):
        m.beam('alum',(x,y,h-.29),(x+sign*.187,y+k*.386,h),.056)
        m.box('steel',x+sign*.204,y+k*.324,h-.015,.437,.564,.093)
        m.box('opal',x+sign*.211,y+k*.324,h-.064,.408,.533,.014)


def fence(m,k,a,b,h=3.96,wind=False,finish=True):
    """Framed mesh with optional fabric at the bottom. Openings have no proxy."""
    d=hypot(b[0]-a[0],b[1]-a[1])
    if d<.019:return
    def loc(t,z):
        return a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,z
    count=max(1,round(d/3.181))
    z0=2.064 if wind else .084
    m.beam('post_dark',loc(0,h),loc(1,h),.058)
    m.beam('post_dark',loc(0,.071),loc(1,.071),.058)
    for i in range(count+int(finish)):
        m.tube('post_dark',loc(i/count,-.082),loc(i/count,h+.061),.046,n=6)
    if wind:
        for i in range(count):
            m.wall('backstop',loc(i/count,.0)[:2],loc((i+1)/count,0.)[:2],.079,z0,.024)
            m.beam('back_seam',loc(i/count,z0),loc((i+1)/count,z0),.051)
            k.beam('back_seam',loc(i/count,.115),loc((i+1)/count,.115),.013)
    for i in range(1,max(2,round((h-z0)/.166))):
        t=z0+i*(h-z0)/max(2,round((h-z0)/.166))
        k.beam('post_dark',loc(0,t),loc(1,t),.0065)
    n=round(d/.166)
    for i in range(1,n):
        l=(i-.024)/n;r=(i+.024)/n
        k.poly('post_dark',[loc(l,z0),loc(r,z0),loc(r,h),loc(l,h)])


def gate(m,k,u,y,j,sign):
    # Both leaves are open 90 degrees. Keep a clear 2.65 m between posts.
    for x in (u,u+SPAN):
        m.box('cloud',x,y,1.248,.076,.078,2.586)
        m.box('cloud',x,y-sign*1.321,1.213,.052,.064,2.463)
        for z in (.088,1.331,2.436):
            m.box('cloud',x,y-sign*.671,z,.048,1.348,.041)
        for i in range(1,10):
            yy=y-sign*(1.346*i/10)
            k.box('iron',x,yy,1.231,.009,.009,2.339)
    m.box('cloud',u+SPAN/2,y,2.526,SPAN+.052,.102,.111)
    m.box('post_dark',u+SPAN/2,y,3.932,SPAN+.043,.064,.083)
    for i in range(1,17):
        k.box('post_dark',u+SPAN*i/17,y,3.236,.01,.01,1.391)
    for i in range(1,8):
        k.box('post_dark',u+SPAN/2,y,2.543+i*.17,SPAN,.013,.011)
    # Plaque and a seven-segment numeral on the outside of each gate.
    x=u+SPAN+.326
    m.box('lane_blue',x,y+sign*.047,1.592,.388,.054,.45)
    for index in ('bc','abdeg','abcdg','bcfg','acdfg','acdefg')[j]:
        i='abcdefg'.index(index)
        off=((0,.125),(.072,.062),(.072,-.062),(0,-.125),(-.072,-.062),
             (-.072,.062),(0.,0))[i]
        horizontal=i in (0,3,6)
        k.box('white',x-sign*off[0],y+sign*.078,1.592+off[1],
              .143 if horizontal else .028,.014,.023 if horizontal else .115)


def partition(m,k,x,n,s):
    # Back-screens are opaque only near the base. The centre remains porous.
    for a,b in [(n,n-6.792),(s+6.792,s)]:
        fence(m,k,(x,a),(x,b),wind=True,finish=False)
    fence(m,k,(x,n-6.792),(x,s+6.792),finish=False)
    for y in (n-9.681,s+9.681):light(m,x,y,6.99)


def tennis(s):
    pts=[(x,NET) for x in COLUMN]
    m=copies(s,'serve','网球 | 五片双打场地',pts)
    k=copies(s,'serve_lines','网球 | 标线、网眼和扣带',pts,1)
    m.box('court_key',0.,0.,-.049,11.09,23.91,.062)
    k.path('line',rect(0.,0.,10.97,23.77),.066,.009,-.005,True)
    k.box('line',0.,0.,-.01,.054,12.808,.011)
    for sign in (-1,1):
        k.box('line',4.115*sign,0.,-.01,.054,23.802,.011)
        k.box('line',0.,6.4*sign,-.01,8.242,.054,.011)
        k.box('line',0.,11.84*sign,-.01,.054,.132,.011)
        m.cylinder('post_dark',sign*6.12,0.,-.061,1.091,.058,10)
        m.cylinder('cloud',sign*6.12,0.,1.072,1.106,.061,10)
        k.box('steel',sign*6.186,0.,.913,.105,.059,.117)
    m.box('white',0.,0.,.445,.056,.043,.952)
    weave(m,k,6.12,.892,1.045)


def weave(m,k,w,low,high):
    def q(t,z):
        h=low+(high-low)*(2.*t-1.)**2
        return (2.*t-1.)*w,0.,.035+z*(h-.035)
    n=round(w*22.4)
    for i in range(18):
        for z,tone,r in [(1.,'line',.053),(0.,'net_strand',.021)]:
            m.beam(tone,q(i/18,z),q((i+1)/18,z),r*.56,r)
        for j in range(1,10):
            k.beam('net_strand',q(i/18,j*.1),q((i+1)/18,j*.1),.0047)
    for i in range(1,n):
        k.poly('net_strand',[q((i-.03)/n,0.),q((i+.03)/n,0.),q((i+.03)/n,1.),
                             q((i-.03)/n,1.)])

def cages(s):
    # The two dark blue courts have an enclosed perimeter and one service T
    # each side. Use a 20 x 10 m padel layout as a working hypothesis.
    pts=[(x,-103.91) for x in PLAY]
    p=copies(s,'mini_south','南端 | 深蓝小场和侧门',pts)
    k=copies(s,'mini_south_mesh','南端 | 小场格网和标线',pts,1)
    p.box('court_small',0.,0.,-.049,10.01,20.02,.062)
    for sign in (-1.,1.):
        k.box('line',0.,6.95*sign,-.011,10.,.056,.011)
        p.box('white',sign*4.933,0.,.469,.065,.076,.99)
        light(p,sign*5.,sign*4.87,6.97,-sign)
        for j in range(5):
            p.box('clear',-4.+j*2.,sign*10.,1.48,1.982,.022,2.997)
        for x in (-5.,-3.,-1.,1.,3.,5.):
            p.box('alum',x,sign*10.,1.987,.046,.069,4.102)
        for z in (.08,2.965,3.983):p.box('alum',0.,sign*10.,z,10.02,.057,.048)
        for i in range(1,6):k.box('post_dark',0.,sign*10.,2.994+i*.157,10.,.01,.011)
        for i in range(-29,30):
            k.box('post_dark',i*.168,sign*10.,3.472,.011,.012,.989)
        for end in (-1,1):
            x=5.*end
            p.box('clear',x,sign*8.,1.48,.027,3.991,2.997)
            p.box('alum',x,sign*8.,1.491,.052,.048,3.031)
            p.box('alum',x,sign*8.,2.986,.055,4.,.045)
            fence(p,k,(x,sign*6.),(x,sign*1.623),h=2.982)
            p.box('alum',x,sign*.822,2.37,.065,1.657,.074)
    k.box('line',0.,0.,-.01,.054,14.239,.011)
    weave(p,k,4.93,.864,.902)


def little(s):
    pts=[(125.,y) for y in SMALL]
    p=copies(s,'mini_north','北端 | 三片小场和边线',pts)
    k=copies(s,'mini_north_mesh','北端 | 标线及垂网',pts,1)
    p.box('court_key',0.,0.,-.049,6.242,13.53,.062)
    k.path('line',rect(0.,0.,6.096,13.411),.054,.009,-.006,True)
    for i in (-1.,1.):
        k.box('line',0.,i*2.134,-.01,6.107,.054,.011)
        k.box('line',0.,i*4.421,-.01,.051,4.595,.011)
        p.cylinder('post_dark',i*3.364,0.,-.033,.965,.049,8)
    weave(p,k,3.364,.842,.892)


def north(s,park):
    from tech_court import basketball
    m=part(s,'basketball','北场 | 六片篮球场及东侧小场')
    k=part(s,'hoop_fence','北场 | 围网',1)
    l,b,r,t=HOOP_EDGE
    s.avoid(m,rect(96.85,132.,68.133,77.1))
    s.avoid(m,rect(96.21,97.413,70.095,10.32))
    m.slab('court_margin',l,b,r,t,-.144,-.022)
    m.slab('court_margin',r,b,129.867,t,-.144,-.022)
    m.slab('court_margin',r,94.631,129.867,b,-.144,-.023)
    m.slab('walk',l-2.44,92.649,r,96.31,-.134,-.034)
    m.slab('walk',l-2.44,96.31,l,170.04,-.14,-.031)
    m.slab('walk',l,t,r,171.639,-.14,-.029)
    for a,d in ((b,133.75),(135.72,t)):
        m.slab('white',99.859,a,101.446,d,-.041,-.018)
        m.slab('court_ochre',99.979,a+.106,101.338,d-.103,-.039,-.012)
        fence(m,k,(100.61,a),(100.61,d))
    for x in (l,r):fence(m,k,(x,b),(x,t),finish=False)
    for y in (b,t):
        a=l
        for j,u in enumerate(HOOP_GATE):
            fence(m,k,(a,y),(u,y))
            gate(m,k,u,y,j+(3 if y==t else 0),1 if y==t else -1)
            a=u+SPAN
        fence(m,k,(a,y),(r,y),finish=False)
    for j,x in enumerate(HOOP_GATE):
        m.slab('walk',x-.159,96.294,x+SPAN+.179,b,-.14,-.024)
    for i,x in enumerate((63.76,82.28,100.63,120.251)):
        for y in (110.33,125.18,144.75,159.82):
            light(m,x,y,7.482,1 if not i or i==2 else -1)
    pts=[(x,y) for y in ROWS for x in BASKET]
    p=copies(s,'hoops','北场 | 篮架与地胶',pts)
    q=copies(s,'hoop_lines','北场 | 三分线、篮网',pts,1)
    basketball(p,q,0.,0.,'court_key','court_margin')
    little(s)
    for y in (104.86,123.894,143.427,163.884):
        light(m,129.83,y,6.27,-1)
    for y in (103.72,163.942):
        fence(m,k,(r,y),(124.263,y))
        fence(m,k,(126.538,y),(129.863,y))
    fence(m,k,(129.863,103.72),(129.863,163.942))
    for x in (65.375,77.753,86.46,89.44,98.93,101.32,114.285,117.549):
        tree(m,park,x,98.59,.845,1)


def tree(m,park,x,y,k,c):
    m.prism('grass_dark',ring(x,y,1.031,1.022,13),-.139,-.018)
    a=x*.371
    park.local(m,'tree',x,y,-.042,a,k=k,conf=c,mode='sapling')
    for j in range(3):
        th=a+j*2*pi/3
        m.tube('cedar',(x+.891*cos(th),y+.924*sin(th),-.084),
               (x+.093*cos(a)+.11*cos(th),y+.093*sin(a)+.11*sin(th),1.524*k),.037,.031,n=6)
    m.circlewall('steel',x+.093*cos(a),y+.093*sin(a),.163,.163,.025,1.461*k,1.559*k,n=12)

def south(s,park):
    m=part(s,'tennis','南场 | 五片双打网球场及北侧出入口')
    k=part(s,'tennis_fence','南场 | 分隔、网眼和连接扣',1)
    s.avoid(m,rect((WEST+EAST)/2,NET+3.575,EAST-WEST+.55,46.04))
    s.avoid(m,rect(172.,-101.663,24.91,27.68))
    m.slab('court_margin',WEST,SOUTH,EAST,NORTH,-.138,-.022)
    m.slab('walk',WEST-.84,NORTH,EAST,NORTH+3.169,-.138,-.023)
    m.slab('court_apron',EAST,-114.141,183.853,NORTH+3.169,-.145,-.023)
    m.slab('walk',WEST-.84,NORTH+3.169,183.853,NORTH+4.846,-.146,-.027)
    tennis(s)
    for j,u in enumerate(DOORS):
        l=WEST+j*STEP;r=l+STEP
        fence(m,k,(l,NORTH),(u,NORTH),wind=True)
        fence(m,k,(u+SPAN,NORTH),(r,NORTH),wind=True,finish=False)
        fence(m,k,(l,SOUTH),(r,SOUTH),wind=True,finish=False)
        gate(m,k,u,NORTH,j,1)
        partition(m,k,l,NORTH,SOUTH)
    partition(m,k,EAST,NORTH,SOUTH)
    m.tube('post_dark',(EAST,SOUTH,-.03),(EAST,SOUTH,4.014),.049,n=8)
    cages(s)
    # Low planted shoulders in front of the enclosure. Keep the crown centres
    # and stakes off the five door axes. The pedestrian strip remains continuous.
    trees=[(70.483,-78.173),(73.801,-87.0),(77.495,-87.31),(84.7,-87.095),
           (95.814,-85.57),(102.105,-87.788),(108.969,-88.333),
           (147.124,-88.284),(152.171,-88.63),(157.405,-88.469),
           (163.473,-86.873),(167.804,-88.573),(173.341,-86.647)]
    for j,(x,y) in enumerate(trees):
        tree(m,park,x,y,.737+.121*cos(x*4.25),j%4)
    for j,x in enumerate((87.923,88.753,89.627,112.413,113.325,114.216,115.118,
                          130.721,131.653,132.67,133.678,136.182,137.212)):
        park.local(m,'bike',x,NORTH+1.277,-.023,.532*pi+.127*sin(j*.939))
    for x in (93.292,110.714,156.137):
        park.local(m,'bench',x,NORTH+1.397,-.024,pi)


def build(s,park):
    north(s,park)
    south(s,park)
    s.meta['blue_courts']=dict(tennis=5,basketball=6,small_north=3,small_south=2,
            verticals=DOORS,door_span=SPAN,axis='gym',north=HOOP_EDGE,
            south=(WEST,SOUTH,EAST,NORTH))
