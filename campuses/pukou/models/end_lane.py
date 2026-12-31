"""Yun Lake south bank, No.25 western stoop and the paved turn behind 24."""
from math import pi
import shapely as sh
import dining as d
import end_path as a
from ribbons import lane,cover


def transition(s,legacy=False):
    # Splay the corners at the change from the broad parking court to
    # the narrower northern section. Keep the plate over the road datum.
    route=a.side(legacy)
    if not legacy:
        # Use the actual curved edge of the first 12 m. An approximate
        # chord can expose ground between this splay and the buffered road.
        tip=route.interpolate(11.86)
        x,y=d.local(tip.x,tip.y)
        funnel=sh.Polygon([d.world(u,v) for u,v in
            [(a.jl.WEST,173.5),(a.jl.EAST,173.5),(x+5.41,y),(x-5.41,y)]])
        patch=funnel.difference(route.buffer(5.5,cap_style="flat"))
        cover(s,s.p,patch,"concrete",.089)
        return patch
    p0=route.coords[0]
    p1=route.interpolate(11.86)
    dx,dy=p1.x-p0[0],p1.y-p0[1]
    size=(dx*dx+dy*dy)**.5
    wedges=[]
    left,right=-44.15,-28.18
    for x,sign in ((left,-1),(right,1)):
        u=dy/size*5.5*sign
        v=-dx/size*5.5*sign
        wedges.append(sh.Polygon([d.world(x,173.5),(p1.x+u,p1.y+v),
                                  (p0[0]+u,p0[1]+v)]))
    patch=sh.union_all(wedges)
    return patch


def road(s):
    s.road("学生公寓西路",[(-751.,-117.),(-751.,a.CUT)],a.BAND,offset=a.PAVING)
    lane(s,"学生公寓通道",sh.LineString(a.TIE),a.WIDTH)
    lane(s,"云湖南岸",sh.LineString(a.WEST),a.BAND)
    slip=transition(s)
    top=a.footprint().difference(slip)
    s.reserve.append(a.footprint(True).difference(transition(s,True)).buffer(.62))
    cover(s,s.p,top,"service",a.PAVING)
    strip=sh.LineString(a.WEST).buffer(a.BAND*.5,cap_style="flat")
    lip=strip.difference(strip.buffer(-.173)).intersection(
        top.difference(top.buffer(-.183)))
    gap=sh.union_all([sh.LineString(a.TIE).buffer(2.522),
                       sh.LineString([a.world(0.,v) for v in (-7.887,.0)]).buffer(2.261),
                       sh.Point(a.WEST[0]).buffer(2.276),a.gate()])
    cover(s,s.grades,lip.difference(gap),"edge",a.PAVING+.029)
    # Expansion gaps follow the top triangles, including at the arc.
    joints=[]
    for route in (sh.LineString(a.TIE),sh.LineString(a.WEST)):
        j=2.483
        while j<route.length-.163:
            h,g=route.interpolate(j-.27),route.interpolate(j+.27)
            x,y=(g.y-h.y)*4.389,(h.x-g.x)*4.389
            p=route.interpolate(j)
            joints.append(sh.LineString([(p.x-x,p.y-y),(p.x+x,p.y+y)]).buffer(
                .017,cap_style="flat"))
            j+=5.146
    cover(s,s.grades,sh.union_all(joints).intersection(top),"cool",a.PAVING+.002,skirt=False)
    s.c.end_path=a.guide(top)


def cameras(c):
    c.camera("EndWest","25 幢 · 西侧出入口推定",(-756.79,50.37,4.412),
             (-746.64,50.617,5.14),27.)
    c.camera("EndSlip","云湖南岸 · 北侧横路",(-673.02,61.637,6.72),
             (-652.711,68.123,3.17),31.4)
    c.camera("EndRim","云湖南岸 · 回弯",(-751.293,57.29,4.44),
             (-748.02,66.319,3.863),25.8)
    c.camera("EndAlong","25 幢 · 南面向东",(-719.51,24.191,4.341),
             (-685.91,35.221,6.973),26.)



def stoop(c,key):
    """Provisional west access. The back of the closed doors stays solid."""
    angle=d.ANGLE-pi/2
    p=c.part(key,"west_step")
    q=c.part(key,"west_entry")
    m=c.part(key,"west_metal",1)
    with p.at(*a.ORIGIN,a.TOP,angle),q.at(*a.ORIGIN,a.TOP,angle),m.at(*a.ORIGIN,a.TOP,angle):
        bed=a.BASE-a.TOP-.251
        for j in range(a.COUNT):
            lo=a.TOE+j*a.GO
            hi=lo+a.GO if j<a.COUNT-1 else .139
            z=(j+1-a.COUNT)*a.RISE
            p.block(-a.HALF,a.HALF,lo+.027,hi,bed,z,"yun_step")
            p.block(-a.HALF,a.HALF,lo,lo+.027,bed,z-.051,"yun_step")
            p.box(.0,lo+.0135,z-.0255,2*a.HALF+.005,.027,.051,"granite_wet")
            for s in (.071,.105):
                m.box(.0,lo+s,z+.0005,a.HALF*2-.189,.012,.002,"seam")
        for s in (-1.,1.):
            x=s*(a.HALF-.114)
            # Rail slope follows the nosing pitch. Posts terminate at
            # the top tube, including the transition onto the landing.
            def post(t,z,lift):
                q.box(x,t,z+.011,.116,.123,.026,"yun_rail")
                q.tube((x,t,z+.012),(x,t,z+.906+lift),.026,"yun_silver",8)
            for j in (0,2,4):
                post(a.TOE+a.GO*j+.057,(1+j-a.COUNT)*a.RISE,.057*a.RISE/a.GO)
            for t in (a.HEAD+.113,-.279):post(t,.0,.0)
            for h in (.481,.906):
                q.tube((x,a.TOE,h+a.BASE-a.TOP+a.RISE),(x,a.HEAD,h),.033,"chrome",8)
                q.tube((x,a.HEAD,h),(x,-.249,h),.033,"chrome",8)
            c.obstacle(key,*a.world(x,(a.TOE-.232)*.5),.136,-.232-a.TOE,
                       a.BASE-.079,2.104,angle)
            q.box(s*1.104,.117,1.218,.136,.678,2.436,"cool_tile")
            q.box(s*1.067,-.219,1.167,.068,.094,2.334,"yun_sash")
            q.box(s*.513,-.166,1.159,.967,.061,2.166,"yun_glass")
            q.box(s*.032,-.195,1.159,.065,.113,2.314,"gunmetal")
            for h,w in ((.103,.206),(.876,.072),(2.249,.111)):
                q.box(s*.523,-.187,h,1.045,.108,w,"yun_sash")
            for z in (.819,1.361):
                q.tube((s*.166,-.207,z),(s*.166,-.343,z),.016,"chrome",7)
            q.tube((s*.166,-.343,.769),(s*.166,-.343,1.417),.022,"chrome",8)
            q.box(s*1.674,-.058,2.183,.113,.161,.593,"yun_sash")
            q.tube((s*1.674,-.099,2.014),(s*1.674,-2.168,2.571),.041,"yun_rail",8)
            q.box(s*1.883,-1.308,2.641,.084,2.653,.223,"yun_cap")
            q.box(s*.742,-1.113,2.497,.476,.194,.038,"porcelain")
            q.box(s*.742,-1.113,2.469,.423,.137,.027,"beam")
        q.box(.0,.116,2.413,2.397,.717,.226,"yun_edge")
        q.box(.0,-1.229,2.609,3.797,2.741,.176,"yun_edge")
        q.box(.0,-2.623,2.627,3.849,.079,.224,"yun_pale")
        q.box(.0,-2.656,2.731,3.896,.071,.051,"yun_rail")
        q.box(1.531,-.123,1.467,.361,.093,.562,"guide_blue")
        for j in range(4):
            m.box(1.531,-.172,1.611-j*.079,.262,.014,.023,"yun_pale")
