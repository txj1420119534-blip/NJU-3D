"""Channel and divided street immediately west of campus.

The two traffic streams use OSM geometry. Their widths, surface levels,
crossing lengths and light fittings are estimated. The narrow channel is
an interpretation of V125 and Sentinel-2, not a surveyed hydrographic line.
"""
from math import ceil
import numpy as np
import shapely as sh
from geometry import mapxy,GRID,SCALE
from side_frame import (CHANNEL,CROSSINGS,PORTS,ROAD,CITY,AXES,half,line,
                        bank,street,waterline)

ROAD_Z=.032
WALK_Z=.042
CYCLE_Z=.038
MOUTHS=(564.83,586.66)
CUT=(676.54,722.14)
LINK=(567.93,583.67)
SPORT=(447.86,458.38)
SPORT_CROSS=456.786
ROAD_IDS={i for q in AXES for i in q}


def nodes():
    return np.unique(np.r_[np.array(CHANNEL)[:,0],np.arange(301.,1031.,8.),
                           [335.,413.,563.,639.,689.,743.,933.,1012.]])


def water():
    v=nodes()
    west=np.stack(waterline(v,-bank(v)),axis=1)
    east=np.stack(waterline(v,bank(v)),axis=1)
    return sh.Polygon(np.vstack([west,east[::-1]]))


def halfpanel(m,mat,v,q,a,b,z,thick=.114):
    m.inclined(mat,[a(v),b(v),b(q),a(q)],[z]*4,thick)


def canal(s):
    m=s.part('08_land','west_canal','西门外河道 | 护岸与支桥')
    def row(v,offset,z):
        return (*waterline(v,k*(bank(v)+offset)),z)
    vs=nodes()
    for v,q in zip(vs,vs[1:]):
        for k in [-1,1]:
            def lay(mat,x,X,h,H):
                strip=[row(v,x,h),row(q,x,h),row(q,X,H),row(v,X,H)]
                m.poly(mat,strip if k==1 else strip[::-1])
            lay('joint',-.21,.16,-1.47,-.632)
            lay('ash_west',.16,.35,-.632,-.564)
            lay('grass_dark',.35,1.422,-.564,-.079)
            lay('moss',1.422,3.436,-.079,-.103)
            if k==1:
                def off(d):return lambda v:waterline(v,bank(v)+d)
                for mat,a,b,z in [('base',3.44,3.57,-.005),('walk',3.57,6.244,-.009),
                                   ('base',6.244,6.429,-.006)]:
                    halfpanel(m,mat,v,q,off(a),off(b),z)
    for j,v in enumerate(PORTS):
        # The covered and open crossings are separate from the campus gate.
        # Low level and provisional end spans keep the towpath continuous.
        x,y=waterline(v)
        p=s.part('12_context','channel_span_'+str(j),'西侧水道 | 横跨构筑物 '+str(j+1),
                 base=(x,y,0.),theta=GRID,level=2)
        w=bank(v)+2.18
        d=(2.01,3.35,5.81,2.35)[j]
        p.box('stone',0.,0.,-.175,w*2,d,.34)
        p.box('grey_tile',0.,0.,.014,w*2,d-.08,.061)
        for k in (-1,1):
            p.box('base',(w-1.861)*k,0.,-1.04,1.031,d+.194,1.54)
            p.box('walk',k*(w+2.834),0.,-.076,5.668,d,.189)
            if j==1 or j==3:
                p.box('post_green',0.,k*d*.442,.89,2*w,.08,1.814)
                for n in np.linspace(-w,w,12):
                    p.box('pearl',n,k*d*.459,.958,.081,.098,1.916)
                p.box('dovebrick',0.,k*d*.393,.927,2*w,.052,.066)
            else:
                p.rail((-w,k*(d*.5-.14),.045),(w,k*(d*.5-.14),.045),1.22,1.837,'alum')
        if j in (1,3):
            p.box('post_green',0.,0.,1.934,2*w+.33,d+.274,.208)
    # Power-line poles visible against the roofs on the opposite bank.
    last=None
    for v in np.arange(326.6,1030.,28.53):
        x,y=waterline(v,bank(v)+2.3)
        m.tube('stone',(x,y,-.348),(x,y,7.836),.166,.091,n=8)
        for h in (6.92,7.51):m.box('steel',x,y,h,1.71,.082,.096,GRID)
        if last:
            for k in [-1,1]:
                def point(t):
                    a,b=np.add(last,np.subtract((x,y),last)*t)
                    return a+.624*k,b,7.597-1.578*t*(1.-t)
                for t in np.arange(0,1,.25):
                    m.tube('iron',point(t),point(t+.25),.017,n=4,cap=False)
        last=(x,y)
    s.meta['west_channel']=dict(area=round(water().area,3),profile=CHANNEL,ports=PORTS)


def sample():
    pins=sorted(set([*ROAD[0][:,1],*ROAD[1][:,1],*MOUTHS,*CUT,*LINK,*SPORT,
                     355.,365.,371.,417.42,454.55,459.243,531.,547.,553.,
                     *[v+d for v in CROSSINGS for d in (-2.17,2.17)],
                     677.,680.,686.17,710.88,721.74,1034.41,1037.97,1050.4,
                     1068.48,303.11,263.]))
    pins=np.unique(np.round(pins,8))
    return np.r_[np.concatenate([np.linspace(a,b,ceil((b-a)/3.877),endpoint=False)
                                 for a,b in zip(pins,pins[1:])]),pins[-1]]


def arterial(net,m):
    s=net.s
    q=sample()
    for j,P in enumerate(ROAD):
        x=q[(q>=P[0,1])&(q<=P[-1,1])]
        xy=np.column_stack(street(j,x))
        path=sh.LineString(xy)
        key='west_main'+('_other' if j else '')
        w=float(np.median(half(x))*2.)
        net.routes.append((key,path,w,'main',0,False))
        net.info.append(dict(key=key,label='西门外道路'+('北向' if j else '南向'),
                        source=AXES[j][-1],sources=AXES[j],width=w,kind='main',
                        length=round(path.length,3),
                        points=np.c_[xy,np.full(len(x),ROAD_Z)].tolist()))
        carriage(m,j,x)
    median(m,q)
    crossings(s)
    canal(s)
    return m

def squeeze(v):
    # Keep .35 m to the back wall of the Yanxi parking bays. In this
    # pinch there is one shared path instead of two separated paths.
    raw=(253.-line(1,v))*SCALE-half(v)-91.077
    gain=np.clip(np.minimum((v-354.)/17.,(549.-v)/18.),0.,1.)
    return 1.-gain*(1.-np.clip(raw/8.461,.232,1.))


def carriage(m,j,ticks):
    sign=2*j-1
    for i,(v,q) in enumerate(zip(ticks,ticks[1:])):
        mid=(v+q)*.5
        north=263.<mid<303.11
        south=mid>1034.41+2.72*j
        gym=j==1 and SPORT[0]<mid<SPORT[1]
        gate=j==1 and MOUTHS[0]<mid<MOUTHS[1]
        zebra=676.54<mid<722.14 or 454.55<mid<459.243
        def strip(mat,a,b,z,h=.137):
            def offset(t):return lambda p:street(j,p,sign*(half(p)+t*(squeeze(p) if j and t>0 else 1.)))
            halfpanel(m,mat,v,q,offset(a),offset(b),z,h)
        def carriageway(r):return lambda p:street(j,p,sign*r*half(p))
        halfpanel(m,'asphalt',v,q,carriageway(-1.),carriageway(1.),ROAD_Z,.287)
        if south:continue
        if not gate and not gym and not zebra:
            strip('line',-.401,-.256,ROAD_Z+.004,.026)
        if not zebra:
            halfpanel(m,'line',v,q,carriageway(-.951),carriageway(-.925),ROAD_Z+.005,.012)
            if i%3==0:
                halfpanel(m,'line',v,q,carriageway(-.013),carriageway(.013),ROAD_Z+.006,.017)
        if gate:
            strip('asphalt',-.036,8.346,.036)
            continue
        if gym:
            strip('asphalt',-.062,8.461,.046)
            continue
        if j and 355.<mid<547.:
            strip('walk',0.,8.461,WALK_Z)
            strip('base',0.,.256,.047)
            strip('base',8.282,8.461,.047)
            strip('ochre',6.41,6.87,.045)
            continue
        if zebra:strip('asphalt',-.093,2.168,.035)
        else:
            strip('base',0.,1.687,.113)
            strip('fern' if not north else 'step',.195,1.471,.147)
        strip('asphalt',1.687,5.323,CYCLE_Z)
        strip('walk',5.323,8.454,WALK_Z)
        strip('base',5.323,5.492,.047)
        strip('ochre',6.457,6.781,.045,.019)
        strip('base',8.337,8.461,.049,.051)
        if i%2==0 and not zebra:strip('line',3.375,3.487,CYCLE_Z+.004,.014)


def median(m,ticks):
    def off(j,d):return lambda v:street(j,v,(-1)**j*(half(v)+d))
    for v,q in zip(ticks,ticks[1:]):
        y=(v+q)*.5
        if y<183. or y>1034.41:continue
        if LINK[0]<y<LINK[1] or CUT[0]<y<CUT[1] or 417.42<y<459.243:
            halfpanel(m,'asphalt',v,q,off(0,-.018),off(1,-.019),.034)
        else:
            halfpanel(m,'base',v,q,off(0,0.),off(1,0.),.164)
            halfpanel(m,'grass_dark',v,q,off(0,.213),off(1,.213),.209)
            if 264.<y<301.:continue
            halfpanel(m,'fern',v,q,off(0,.467),off(1,.467),.493,.319)
    # The northern bridge outline is an independent map object. The road
    # deck stays within its own pair of road sections and carries the footways.
    from contour import extrude
    extrude(m,'base',sh.Polygon(CITY[1396080205]),-.678,-.198)
    for j in (0,1):
        sign=2*j-1
        def at(v):return (*street(j,v,sign*(half(v)+8.246)),.046)
        a,b=(265.14,301.76) if not j else (263.28,299.84)
        m.beam('stone',(*at(a)[:2],-.29),(*at(b)[:2],-.29),2.74,.525)
        m.rail(at(a),at(b),1.294,1.471,'steel')
        for h in (.391,.824):m.beam('alum',(*at(a)[:2],h),(*at(b)[:2],h),.057,.052)
        for v in (a+1.548,b-1.481):
            m.box('stone',*street(j,v),-1.473,12.871,1.521,2.348,GRID)


def crossings(s):
    m=s.part('09_roads','west_crossings','西侧道路 | 南北横道与过轨板')
    from gym_lane import WEST,ENTRY,Z
    from gym_frame import ORIGIN
    link=s.site('09_roads','west_gym_throat','西侧道路 | 体育馆支路横道',*ORIGIN)
    link.inclined('asphalt',[(-91.46,WEST-ENTRY),(-86.472,WEST-ENTRY),
                  (-86.472,WEST+ENTRY),(-91.46,WEST+ENTRY)],[.048,Z,Z,.048],.159)
    for x in np.arange(-121.842,-91.521,.922):
        h=.047 if x>-96.437 else .036
        link.box('line',x,(452.-SPORT_CROSS)*SCALE,h,.486,3.951,.009)
    # The very visible pair in V125 lies south of the actual entry.
    for v in CROSSINGS:
        u,U=line(0,v),line(1,v)
        x0=u-(half(v)+5.127)/SCALE
        x1=U+(half(v)+5.127)/SCALE
        for x in np.arange(x0,x1,.957/SCALE):
            m.box('line',*mapxy(x,v),.039,.444,4.219,.009,GRID)
        k=int(v>700)
        for j in (0,1):
            d=5.279*(-1 if k==0 else 1)
            m.box('line',*street(j,v+d),.034,2.*half(v+d)-.532,.363,.009,GRID)
            pole(m,*street(j,v+d,(2*j-1)*(half(v+d)+5.744)),1.-2*j,.64)
    # The top of the road crossing is below the 38 mm tram railheads.
    # All four axes pass through the shared OSM nodes.
    # One continuous shallow apron in the tram median.
    a,b=[ROAD[j][-4:,1] for j in (0,1)]
    for j in range(3):
        p,q=street(0,a[j],-5.247),street(1,b[j],5.247)
        r,t=street(1,b[j+1],5.247),street(0,a[j+1],-5.247)
        m.inclined('asphalt',[p,q,r,t],[.034]*4,.143)
    for j in (0,1):
        sign=2*j-1
        v=1034.41+2.72*j
        v1=ROAD[j][-4,1]
        halfpanel(m,'asphalt',v,v1,lambda t:street(j,t,-sign*half(t)),
                  lambda t:street(j,t,sign*half(t)),.048)
        for dx in range(-5,6):
            m.box('line',*street(j,v+2.96,.942*dx),.049,.452,3.329,.009,GRID)
    # Each arm is offset from the opening itself, as in the aerial.
    for j in (0,1):
        for v in np.arange(313.61,1034.,29.67):
            if 556.<v<591. or 667.<v<731. or j and 354.<v<548.:continue
            sign=2*j-1
            pole(m,*street(j,v,sign*(half(v)+.833)),float(-sign))
    for side,v in ((1,563.97),(1,587.44),(-1,566.73)):
        pole(m,*street(1,v,side*(half(v)+.918)),float(-side))


def pole(m,x,y,side,scale=1.):
    def pt(u,z):
        return x+u*side*scale,y,z*scale
    h=8.716
    m.cylinder('stone',x,y,-.14,.568,.207,9)
    m.tube('alum',pt(0.,.51),pt(0.,h),.137,.074,n=8)
    for k,run in [(1.,2.816),(-1.,1.592)]:
        a=h if k==1. else h-1.019
        m.tube('alum',pt(0.,a-.631),pt(k*.572,a-.088),.081,n=6)
        m.tube('alum',pt(k*.572,a-.088),pt(k*run,a+.073),.072,.057,n=6)
        p=pt(k*run,a+.063)
        m.box('pearl',*p,.879,.336,.142)
        m.box('opal',p[0],p[1],p[2]-.085,.781,.289,.061)
