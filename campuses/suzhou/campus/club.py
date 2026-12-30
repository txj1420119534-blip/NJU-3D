"""Student activity centre. Exterior readings and inferred circulations are separate parts."""
from math import cos,sin,hypot,pi,atan2
import shapely as sh
from geometry import ring
from terrain import chaikin
from contour import extrude
from club_frame import ORIGIN,FLOOR,FLOORS,RIM,DECK,BOX,LOBE,POT,DRUM
from club_outline import outline,perimeter,openings,landings,water,SLOT,STRIP,WAY,FOOT,RUN,CROSS,WIDTH


def part(s,name,title,level=0):
    key='club_'+name if name else 'activities'
    return s.site('06_sport',key,'大学生活动中心 | '+title,*ORIGIN,level=level,tags=(31,))


def structure(s):
    m=part(s,'','裙房、三层回廊及场地')
    plan=outline()
    area=plan.buffer(7.444,quad_segs=6).intersection(sh.box(-58.278,74.,54.431,176.316))
    link=sh.box(31.706,74.43,56.151,92.283).union(sh.box(47.553,91.83,57.151,99.34))
    link=link.union(sh.box(54.175,92.722,61.753,96.13))
    strip=sh.Polygon([(-13.,86.671),(-9.369,64.773),(21.527,64.773),
                      (20.814,75.931),(41.,74.43),(38.438,96.823),(-9.,99.446)])
    area=sh.union_all([area,link,strip]).buffer(.087).simplify(.021)
    s.avoid(m,list(area.exterior.coords)[:-1])
    extrude(m,'walk',area,-.143,-.031)
    extrude(m,'terrazzo',plan.buffer(-1.552),-.094,FLOOR)
    # Floor openings provide daylight into the lobby, except at roof level.
    hall=sh.Polygon(ring(1.27,93.687,8.47,3.631,44))
    for i,z in enumerate(FLOORS[1:]):
        plate=plan.difference(SLOT)
        if i!=2:plate=plate.difference(hall)
        extrude(m,'club_deck' if i==2 else 'terrazzo',plate,z-.462,z,edge='iron',base='pearl')
        if i!=2:
            arc=list(hall.exterior.coords)
            for p,q in zip(arc,arc[1:]):
                m.rail((*p,z),(*q,z),1.181,1.753,'bronze',True)
    block=part(s,'central','内核与暖色墙带')
    core=sh.orient_polygons(plan.buffer(-11.967,quad_segs=4).simplify(.198))
    extrude(block,'club_wall',core,FLOOR,DECK-.394)
    for i,h in enumerate(FLOORS[:-1]):
        for k,z in enumerate((h+.216,h+3.817)):
            extrude(block,'redwood' if k else 'cedar',core.buffer(.083),z-.179,z+.181)
        path=core.buffer(.061).exterior
        for j in range(59):
            x,y=path.interpolate((j+.5)/59.,normalized=True).coords[0]
            if (j+2*i)%11<5:
                X,Y=path.interpolate((j+.501)/59.,normalized=True).coords[0]
                t=atan2(Y-y,X-x)
                block.box('redwood',x,y,h+1.864,2.118,.132,3.313,t)
                block.box('light',x,y,h+3.631,1.973,.273,.069,t)
                for sign in (-1,1):
                    block.box('brass',x+sign*.107*cos(t),y+sign*.107*sin(t),h+1.198,.067,.236,.739,t)
    return plan


def glass(s):
    p=part(s,'glass','暗色曲面、退廊与两侧开口')
    q=part(s,'trims','立柱、拉手与窗内遮蔽',1)
    for i,(a,b) in enumerate(zip(FLOORS,FLOORS[1:])):
        loop=perimeter(.186 if i else 1.794)
        doors=openings(loop)
        for j,u in enumerate(loop):
            v=loop[(j+1)%len(loop)]
            x,y=u
            t=atan2(v[1]-y,v[0]-x)
            gap=i==0 and (j in doors or j+1 in doors)
            if not gap:
                mat='clear' if i==0 or j%6 in (0,1) else 'club_pane'
                p.wall(mat,u,v,a-.012,b-.43,.031)
                p.box('iron',x,y,(a+b)*.5,.095,.157,b-a,t)
                p.wall('graphite',u,v,a+.018,a+.137,.122)
                q.wall('iron',u,v,a+3.411,a+3.497,.152)
                q.wall('lab_rib',u,v,b-.878,b-.442,.106)
                if i and j%11==0:
                    p.wall('club_post',u,v,a+.021,b-.063,.137)
            else:
                p.wall('clear',u,v,a+3.404,b-.416,.043)
                p.wall('anodized',u,v,a+3.344,a+3.491,.123)
                sign=1 if j+1 in doors else -1
                h=u if sign==1 else v
                k=(h[0]-sin(t)*1.068,h[1]+cos(t)*1.068)
                p.wall('clear',h,k,a+.026,a+3.336,.051)
                p.wall('alloy',h,k,a+.109,a+.217,.091)
                p.cylinder('alum',*h,a-.016,a+3.457,.055,10)
                p.cylinder('brass',*k,a+.716,a+1.746,.037,10)
            if j%4==0 and i==0 and all(abs(j-k)>1 for k in doors):
                p.cylinder('base',x+1.611*sin(t),y-1.611*cos(t),FLOOR-.052,b-.333,.234,12)
    # Full-height red blades punctuate the near-black curtain above the arcade.
    blades=perimeter(.041,1.716)
    for j,(x,y) in enumerate(blades):
        X,Y=blades[(j+1)%len(blades)]
        t=atan2(Y-y,X-x)
        zz=FLOORS[1]-.38
        if j%6!=1:
            p.box('club_post',x,y,(zz+RIM)*.5,.174,.366,RIM-zz,t)
            q.box('winery',x+.181*sin(t),y-.181*cos(t),(zz+RIM)*.5,.146,.037,RIM-zz,t)
    for j,(x,y) in enumerate(perimeter(4.761,7.6)):
        if 38.<x and FOOT-5.<y<CROSS+6.:continue
        if y<107.11 and -12.<x<15.92:continue
        if min(hypot(x-u,y-v) for u,v in [(-22.719,164.),(-46.,106.)])<2.:continue
        p.cylinder('club_fold',x,y,FLOOR,DECK-.395,.329,16)
        for z in FLOORS[:-1]:
            p.cylinder('bronze',x,y,z+.012,z+.262,.344,16)
            q.box('light',x+.384,y,z+4.272,.246,.468,.039)


def stair(s):
    m=part(s,'stairs','东侧折返楼梯')
    k=part(s,'stair_head','出屋面、采光和护栏')
    for i,a,mid,b in landings():
        for sign,start,z1,z2 in [(-1,FOOT,a,mid),(1,CROSS,mid,b)]:
            x=WAY+sign*WIDTH
            end=FOOT if sign>0 else CROSS
            m.stair('step',x,start,z1,RUN,2.114,z2-z1,16,-sign*pi/2,'cloud',.331)
            for side in (-1,1):
                u=x+side*1.018
                m.rail((u,start,z1+.143),(u,end,z2),1.031,1.17,'pearl',True)
        m.slab('walk',WAY-2.178,CROSS,WAY+2.178,CROSS+2.29,mid-.26,mid)
        m.rail((WAY-2.137,CROSS+2.23,mid),(WAY+2.137,CROSS+2.23,mid),1.124,1.2,'iron',True)
        for sign in (-1,1):
            u=WAY+sign*2.143
            m.rail((u,CROSS,mid),(u,CROSS+2.2,mid),1.08,1.121,'iron',True)
    L,B,R,N=STRIP
    for i,(a,b) in enumerate(zip(FLOORS,FLOORS[1:])):
        for x in (L,R):
            m.slab('cloud',x-.072,FOOT-.19,x+.072,N,a-.035,b-.277)
            m.slab('club_post',x-.164,FOOT-.266,x+.164,FOOT-.091,a,b-.308)
        m.slab('inside',L,N-.1,R,N,a,b-.304)
    for x in (L,R):
        k.slab('club_veil',x-.041,B+.514,x+.046,N,DECK-.054,DECK+2.884)
        k.slab('alum',x-.113,B+.514,x+.126,B+.646,DECK,DECK+2.93)
    k.slab('ink',L,N-.1,R,N,DECK,DECK+2.832)
    k.slab('club_red',L-.427,B+.139,R+.419,N+.428,DECK+2.762,DECK+3.105)
    k.slab('light',L+.363,B+.984,R-.361,B+1.222,DECK+2.715,DECK+2.768)

def deck(s,park,plan):
    m=part(s,'terrace','屋顶露台与草坡')
    k=part(s,'patio','树池、屋顶栏杆与座凳')
    # Outer curved rim reads as a dark fascia above the glazed wall.
    extrude(m,'lab_rib',plan.difference(plan.buffer(-.281)),DECK-.224,RIM)
    extrude(m,'alum',plan.difference(plan.buffer(-.324)),RIM-.045,RIM+.016)
    a=list(plan.buffer(-2.043,quad_segs=3).exterior.coords)
    m.path('joint',a,.133,.019,DECK+.009)
    m.path('cloud',a,.084,.026,DECK+.012)
    strip=sh.Polygon(chaikin([(-32.,138.),(-39.,122.),(-48.,111.),(-43.,98.),
              (-28.,96.),(-22.,99.),(-23.,115.),(-23.,121.),(-26.,130.),(-26.,151.),
              (-18.,159.),(13.,160.),(16.,164.),(17.,168.),(-28.,168.),(-33.,164.)],3,True))
    green=plan.buffer(-3.061).intersection(strip)
    extrude(m,'grass_dark',green.buffer(.31),DECK-.02,DECK+.233,edge='limestone')
    extrude(m,'moss',green,DECK+.196,DECK+.301)
    for i,(x,y) in enumerate([(-40.083,110.1),(-28.171,112.967),
                              (-27.82,139.4),(-29.1,157.886),(-14.713,161.49),(-2.,160.74)]):
        park.local(m,'shrub',x,y,DECK+.201,i*1.156,k=.636,conf=i%4)
    pond=water()
    extrude(m,'club_pond',pond,DECK+.021,DECK+.067,edge='iron')
    extrude(m,'bronze',pond.buffer(.123).difference(pond),DECK-.03,DECK+.128)
    for j,(x,y,r) in enumerate([(*POT,3.264),(-34.54,132.66,3.612)]):
        pit=sh.Polygon(ring(x,y,r,r,48))
        extrude(k,'earth',pit,DECK-.013,DECK+.51)
        extrude(k,'club_fold',pit.buffer(.062).difference(pit.buffer(-.506)),DECK+.066,DECK+.722)
        extrude(k,'cedar',pit.buffer(.162).difference(pit.buffer(-.689)),DECK+.659,DECK+.778)
        park.local(k,'tree',x,y,DECK+.467,j*.71,k=.671,conf=1+j,mode='sapling')
        for i in range(4):
            park.local(k,'shrub',x+1.39*cos(1.56*i),y+1.39*sin(1.56*i),DECK+.481,.9*i,k=.78,conf=i)
    for x,y in [(15.89,97.24),(-26.6,129.68)]:
        o=sh.Polygon(ring(x,y,4.58,2.17,48))
        extrude(m,'cloud',o.difference(o.buffer(-.387)),DECK-.105,DECK+1.343)
        extrude(m,'service_tint',o.buffer(-.331),DECK+.921,DECK+1.022)
        for j in range(-2,3):
            m.box('alloy',x+j*1.358,y,DECK+1.057,.086,3.583,.098)
    for x,y,t in [(40.5,114.,pi*.5),(31.15,141.3,.12),(20.471,161.322,.0),
                  # Keep both feet on the open deck south of the raised planter.
                  (-17.42,156.30,.0),(20.5,94.169,.22),(-11.19,92.641,-.31)]:
        park.local(k,'bench',x,y,DECK+.006,t)
    for j,(x,y) in enumerate([(27.88,132.29),(14.39,156.29),(-16.64,97.035),
                              (-20.,118.89),(44.16,122.133),(-4.527,90.008)]):
        park.local(k,'human',x,y,DECK+.003,1.782*j,conf=j)


def drum(s,park):
    p=part(s,'cylinder','南侧玻璃圆筒')
    k=part(s,'round_sills','圆筒水平带及天窗',1)
    x,y,h,r=DRUM
    outline=ring(x,y,r,r,72)
    p.cylinder('graphite',x,y,FLOOR-.103,FLOOR+.307,r+.045,72)
    p.cylinder('ink',x,y,FLOOR+.246,h-.24,r-.183,72)
    outer=sh.Polygon(ring(x,y,r,r,144))
    extrude(p,'lab_rib',outer.difference(outer.buffer(-.72)),h-.362,h)
    p.cylinder('club_deck',x,y,h-.794,h-.471,r-.97,48)
    for j,u in enumerate(outline):
        v=outline[(j+1)%len(outline)]
        p.wall('vision' if j%5==1 else 'club_pane',u,v,FLOOR+.252,h-.125,.041)
        if j%3==0:k.cylinder('anodized',*u,.147,h-.086,.042,8)
        for b in (4.989,10.426,14.568):
            k.wall('lab_rib',u,v,b-.082,b+.08,.12)
    for j in range(4):
        t=(-.171+j)*pi/2
        k.cylinder('pearl',x+r*.957*cos(t),y+r*.957*sin(t),h-.731,h+.043,.064,10)
    # The second, larger circle in the guide is not tall in the aerial view.
    for u,v,r in [(44.1,83.478,4.58),(26.114,86.644,2.54)]:
        shape=sh.Polygon(ring(u,v,r,r,42))
        extrude(k,'stone',shape.buffer(.254),-.104,.227)
        extrude(k,'lawn',shape,.171,.231)
        for j in range(7):
            t=2*j*pi/7.
            park.local(k,'shrub',u+.66*r*cos(t),v+.66*r*sin(t),.214,j*.735,k=r*.201,conf=j%4)
    for j,x in enumerate([-19.212,-11.518,21.253,26.362,55.239]):
        y=81.869 if j==0 else 79.179 if j<3 else 74.519
        mat=part(s,'garden_'+str(j),'外廊树池 '+str(j+1))
        mat.cylinder('pearl',x,y,-.115,.204,1.39,18)
        mat.cylinder('earth',x,y,.147,.211,1.268,18)
        park.local(mat,'tree',x,y,.161,j*1.076,k=.726,conf=j%3,mode='sapling')


def public_arcade(s,park):
    """Inferred furniture and wayfinding. No interpretation of room functions."""
    p=part(s,'arcade','门厅席位、环廊灯带及入口')
    q=part(s,'pendants','中空挂灯与格栅',1)
    # Align a low seat with the curved cut in the upper galleries.
    def slats(cx,cy,w,d,a,b,count,z):
        def pt(i,k):
            t=a+(b-a)*i/count
            return cx+(w+k)*cos(t),cy+(d+k)*sin(t)
        for i in range(count):
            for k,kind,h,depth in [(.0,'steel',.219,.407),(.38,'cedar',.434,.089)]:
                p.beam(kind,(*pt(i,k*.16),z+h),(*pt(i+1,k*.16),z+h),.526 if not k else .681,depth)
            u,v=pt(i,-.262),pt(i,.381)
            q.beam('bronze',(*u,z+.481),(*v,z+.481),.024,.009)
    slats(1.27,93.687,6.19,2.53,.467,2.459,19,FLOOR)
    for x,y in [(-2.391,96.988),(4.847,97.091)]:
        p.cylinder('ivory',x,y,FLOOR,.521,.551,16)
        p.cylinder('earth',x,y,.51,.553,.465,16)
        park.local(p,'shrub',x,y,.546,x,k=.719,conf=1)
    for x,y,t,k in [(-11.911,93.513,-.26,3),(15.038,98.424,2.,4),
                    (21.36,102.205,.96,2),(-4.518,90.629,-.11,6)]:
        park.local(p,'human',x,y,FLOOR,t,conf=k)
    for x,y,t in [(-15.93,97.236,-.311),(18.881,101.762,.439),
                  (28.531,104.414,.00),(-28.93,102.819,.07)]:
        for z in FLOORS[:3]:park.local(p,'bench',x,y,z,t)
    for i,z in enumerate(FLOORS[1:]):
        arc=ring(1.27,93.687,8.87,4.132,67)
        q.path('bronze',arc,.197,.105,z-.48,True)
        q.path('light',arc,.102,.023,z-.544,True)
        for j in range(20):
            x=-18.5+2.334*j
            y=93.759+.01618*(x+1.)**2
            if -9.8<x<10.22:continue
            q.box('light',x,y,z-.494,.133,2.59,.076,.016*x)
    for j in range(27):
        t=j*2*pi/27.
        x=1.27+5.26*cos(t)
        y=93.687+2.054*sin(t)
        z=6.271+1.986*sin(3*t+.404)
        q.cylinder('steel',x,y,z+.318,DECK-.451,.013,6)
        q.cylinder('brass',x,y,z+.221,z+.446,.133,8)
        q.cylinder('light',x,y,z-.473,z+.26,.114,10)
        q.cylinder('brass',x,y,z-.488,z-.46,.119,10)
    # Projecting brow over the doors and slats on the inside of its soffit.
    t=.378
    p.box('bronze',10.31,88.879,3.789,7.428,3.79,.361,t)
    for i in range(37):
        x=10.31+(i-18)*.192*cos(t)
        y=88.879+(i-18)*.192*sin(t)
        q.box('light' if i in (4,13,23,32) else 'cedar',x,y,3.592,.112,3.713,.094,t)
    for i in (-1,1):
        x,y=10.89+2.992*cos(t)*i,88.181+2.992*sin(t)*i
        p.cylinder('bronze',x,y,-.071,3.702,.156,12)
    for j,(u,v,t) in enumerate([(-19.155,88.682,-.331),(1.115,83.984,.051),
                              (20.901,91.352,.331),(49.902,88.389,.0)]):
        park.local(p,'bench',u,v,-.031,t)
        if j in (1,2):
            park.local(p,'seated',u,v,-.033,t-pi*.5,conf=j)
    for i in range(3):
        park.local(p,'human',13.871+i*1.57,84.16+i*.671,-.031,1.25*i,conf=i)


def build(s,park):
    import club_top
    plan=structure(s)
    glass(s)
    stair(s)
    drum(s,park)
    public_arcade(s,park)
    deck(s,park,plan)
    club_top.red(part(s,'rose','红色曲面屋缘'),part(s,'ribs','屋缘分缝',1))
    club_top.high(part(s,'tower','高厅折面和围护'),part(s,'fold','屋顶平板与板缝',1))
    s.meta['club_terrace']=dict(white=BOX,red=LOBE,guide_origin=ORIGIN,treads=96,
                                roof_m=DECK,levels_m=FLOORS,terrace_m=RIM)
