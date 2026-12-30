"""Court furniture and planting. See survey/atelier_fit.py for station."""
from math import pi,cos,sin
from random import Random

from atelier import GRADE,PAVING
from details import sign


def urn(p,x,y):
    # Flared porcelain rim, shaded neck, reflected cobalt bands and stems.
    profile=[(-.021,.249,"blue"),(.054,.246,"porcelain"),(.084,.204,"cyan_pottery"),
             (.115,.214,"porcelain"),(.268,.239,"pale"),(.713,.249,"porcelain"),
             (.92,.241,"porcelain"),(.948,.231,"cyan_pottery"),(.989,.186,"porcelain"),
             (1.067,.141,"porcelain"),(1.122,.146,"blue"),(1.187,.229,"porcelain"),
             (1.229,.236,"pale")]
    with p.at(x,y,GRADE):
        for (z,a,mat),(h,b,_) in zip(profile,profile[1:]):
            p.frustum(0,0,z,a,b,h-z,mat,18)
        p.cyl(0,0,1.227,.179,.003,"slate",18)
        for i in range(8):
            t=i*pi/4
            line=[(t+.121*sin(j*1.42),.244+.005*sin(.48*j),.302+j*.114) for j in range(6)]
            coords=[(r*cos(a),r*sin(a),z) for a,r,z in line]
            for a,b in zip(coords,coords[1:]):
                p.tube(a,b,.014,"cyan_pottery",5)
            for j,(a,r,z) in enumerate(line[1:5]):
                d=.274*(-1)**j
                p.panel([((r+.012)*cos(a+b*d),(r+.012)*sin(a+b*d),z+h)
                         for b,h in ((0,0),(.52,.062),(1.,.069),(.68,.028))],"blue")


def yard(c,key):
    t=c.part(key,"garden_stone",1)
    for x,y in ((-246.794,-343.931),(-234.912,-343.832),(-286.69,-363)):
        urn(t,x,y)
        c.obstacle(key,x,y,.413,.413,GRADE,1.24)
    # Stone post in front of the tea table, not on the west path.
    x,y=-236.648,-358.476
    with t.at(x,y,GRADE,.195):
        for z,w,h,mat in ((.307,.351,.658,"slate"),(.66,.388,.078,"stone"),
                          (.774,.365,.151,"blue_stone"),(.886,.418,.073,"slate"),
                          (.985,.393,.125,"blue_stone")):
            t.box(0,0,z,w,w,h,mat)
        t.frustum(0,0,1.034,.244,.164,.078,"granite",8)
        t.oval(.023,0,1.108,.164,.129,.063,"blue_stone",8,3)
    c.obstacle(key,x,y,.385,.385,GRADE,1.15)
    with t.at(-252.413,-346.241,GRADE,pi/2-.418):
        for q in (-1,1):t.cyl(q*.441,0,0,.012,.31,"metal",6)
        t.box(0,0,.27,1.086,.031,.358,"court_green")
        sign(t,"锦绣前程",0,-.021,.293,.142,"wheat",spacing=1.34,thick=.009)
        for j in range(9):
            a=j*2.39996
            t.oval(.917+.166*cos(a),.244+.131*sin(a),.118+j*.091,
                   .207,.153,.235,"stone",7,4,Random(741+j),.67)
    t.box(-252.32,-345.244,GRADE+.173,.672,.783,.36,"blue_stone")


def salon(c,key):
    # Gravel apron and short service strip, weak position constraints on the east.
    p=c.part(key,"court")
    t=c.part(key,"ground_trim",1)
    q=[(-233.185,-359.921),(-217.973,-360.27),(-217.432,-375.727),
       (-226.759,-375.692),(-227.805,-371.008)]
    p.prism(q,GRADE-.032,GRADE+.048,"pebble_path")
    r=Random(1607)
    for j in range(35):
        for i in range(36):
            x=-229.3+j*.306
            y=-360.405-i*.27
            if y< -367.527 and x< -227.1:continue
            if r.random()<.136:continue
            t.top(x,y,GRADE+r.uniform(.049,.05),.298,.263,r.choice(("flag_hint","flag_grey","flag_light","flag_dusk")))
    # HVAC along the north wall. These are proportional to the window width.
    for i in range(2):
        x=-214.103+i*2.321
        p.box(x,-363.266,GRADE+.912,1.134,.742,1.679,"shell")
        t.box(x,-362.873,GRADE+.919,.976,.067,1.49,"slate")
        for j in range(14):t.box(x,-362.817,GRADE+.235+j*.105,.933,.065,.022,"cap_cold")
        for k in (-1,1):t.box(x+k*.348,-363.266,GRADE+.023,.171,.893,.167,"stone")
    for i in range(11):
        u=-238.216+i*.496
        v=-361.087+.025*i
        for j in range(3):t.top(u,v+.332*j,PAVING-.048,.484,.311,"bluebrick"+str((i+j)%5))


def leafy(p,r):
    """Rounded branching evergreen screen. Reused with rotated instances."""
    p.tube((0,0,-.122),(.07,.043,2.738),.105,"bark",7,end=.056)
    for j in range(29):
        a=j*2.4
        z=.613+3.596*j/29
        width=.96-.048*(z-1.717)**2
        x,y=cos(a)*width,sin(a)*width
        p.tube((.044,.022,min(z*.47,2.47)),(x,y,z),.036,"bark",5,end=.018)
        p.oval(.731*x,.731*y,z,.649,.618,.901,"leaf0_"+str(j%3),8,4,r,.385)
        for i in range(45):
            angle=a+r.uniform(-.994,.994)
            b=z+r.uniform(-.341,.541)
            d=r.uniform(.837,1.41)*width
            u,v=d*cos(angle),d*sin(angle)
            dx,dy=.171*sin(a+2.4*i),.171*cos(a+2.4*i)
            mat="leaf0_"+str(r.choice((1,1,2,2,2,3,3,4)))
            p.panel([(u,v,b),(u+dx*.4+dy*.276,v+dy*.4-dx*.276,b+.117),
                     (u+dx,v+dy,b+.2),(u+dx*.38-dy*.305,v+dy*.38+dx*.305,b+.109)],mat)


def plant(n):
    from landscape import willow
    p=n.asset(n.grove,"courtleaf_0_0_0",leafy)
    for x,y,k in [(-251.88,-357.99,.927),(-250.912,-359.472,.614),(-252.243,-347.83,.523),
                  (-234.03,-342.821,.566),(-247.332,-342.928,.644),(-286.86,-335.62,1.11),
                  (-229.751,-374.57,.823),(-224.445,-355.01,.992)]:
        n.use(p,x,y,n.s.z(x,y)-.041,k)
    # The back of the classroom remains above the willow line in 2-04_b.
    # In winter 2-14_l also shows the eaves beyond the white boundary.
    for i,(x,y,k) in enumerate([(-293.385,-333.769,.736),(-299.65,-338.712,.803),
                                 (-306.749,-334.95,.919),(-282.288,-349.91,.923)]):
        p=n.asset(n.garden,"willow"+str(i%3),willow)
        n.use(p,x,y,n.s.z(x,y)-.032,k)
