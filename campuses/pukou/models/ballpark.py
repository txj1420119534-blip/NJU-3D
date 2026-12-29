"""South-west clearing and baseball ground. See survey/ballpark_fit.py.

The last photographed perimeter can be inspected separately from the
surface change. Low cover is a provisional interpretation of Sentinel-2.
"""
from math import cos,sin,pi,hypot,atan2,ceil
from random import Random
from shapely.geometry import Polygon
import numpy as np
import dining as g
import xiping as x
from west_court import barrier,plant
from residence_wings import place

KEY="ballpark"
Z=x.DIRT
Q=pi/2


def field(c,old):
    poly=Polygon(x.DIAMOND)
    with place(c,KEY,"diamond",0.,0.) as p:
        p.prism(poly,Z-.591,Z,"turf3" if old else "sandbed")
        # A ground surface variation rather than the old idealized red
        # quadrant. Match only the order of cover, not a new land use.
        for i,u in enumerate(range(-133,-62,4)):
            for j,v in enumerate(range(-259,-182,4)):
                def corner(a,b):
                    return u+4*a+.637*cos(71*(i+a)+(j+b)),v+4*b+.598*sin(8*(i+a)+28*(j+b))
                a,b,d,e=corner(0,0),corner(1,0),corner(1,1),corner(0,1)
                tint=cos(v*.287+u*.143)+.6*sin(v*.167)+sin(u*.119)+.547*cos(u*2.111+v*1.756)
                materials=("turf1","turf2","turf4","turf3") if old else ("pitch","edge","sandbed","base")
                if not old and tint>.916 and (i+j)%2:mat="turf0"
                else:mat=materials[min(3,max(0,int(1.827+tint*.913)))]
                patch=Polygon([a,b,d,e]).intersection(poly)
                if patch.area>.063 and patch.geom_type=="Polygon" and mat!=("turf3" if old else "sandbed"):
                    p.prism(patch,Z-.041,Z+.008,mat)
        # Keep the paved strip outside the net. It only enters the flat
        # part of the western terrace, beyond the lane.
        p.prism([(-155.66,-186.392),(-139.707,-186.392),(-137.42,-221.052),
                 (-153.104,-220.646)],Z-.146,Z+.003,"walk")
    if old:
        with place(c,KEY,"chalk",0.,0.) as p:
            for i,(a,b) in enumerate(x.BASES):
                p.box(a,b,Z+.019,.399,.399,.031,"paint",-.061)
            for a,b in (((-63.62,-191.24),(-65.89,-210.05)),((-63.62,-191.24),(-84.02,-190.42))):
                p.girder(a,b,Z+.007,Z+.017,.059,"paint")
            p.cyl(-74.316,-200.467,Z+.006,.172,.023,"stone",12)


def net(c):
    """Open metalwork, tall backstop, and the low steps outside the net."""
    pts=list(x.DIAMOND)+[x.DIAMOND[0]]
    with place(c,KEY,"perimeter",0.,0.) as p,place(c,KEY,"mesh",0.,0.,detail=1) as q:
        for k,((u,v),(a,b)) in enumerate(zip(pts,pts[1:])):
            w=hypot(a-u,b-v)
            yaw=atan2(b-v,a-u)
            U,V=(a+u)/2,(b+v)/2
            tall=k in (0,17)
            h=4.778 if tall else 1.989
            with p.at(U,V,Z,yaw),q.at(U,V,Z,yaw):
                n=round(w/2.352)
                for i in range(n+1):
                    d=(i/n-.5)*w
                    if i==n and not tall:continue
                    p.box(d,.0,h*.5,.074,.065,h+.056,"court_green")
                for level in ((.12,1.31,2.47,3.61,4.77) if tall else (.11,1.036,1.98)):
                    p.box(0.,0.,level,w,.04,.048,"court_green")
                for i in range(1,int(h/.224)):
                    q.box(0.,0.,i*.224,w,.012,.011,"iron")
                for i in range(1,int(w/.226)):
                    q.box(-w*.5+i*.226,.003,h*.5,.012,.012,h,"iron")
                p.box(0.,.0,-.184,w,.21,.581,"stone")
            barrier(c,KEY,U,V,w,.19,Z-.42,h+.47,yaw)
        with p.at(-59.26,-198.638,Z,-.052):
            for i in range(3):p.box(.625*i,0.,-.023-i*.059,.632,3.578-i*.311,.64-.118*i,"stair")
        barrier(c,KEY,-58.648,-198.698,1.937,3.562,Z-.23,.625,-.052)


def line(p,d):
    """An empty A-frame drying rack."""
    for side in (-1,1):
        a=side*(d*.5-.111)
        for s in (-1,1):
            p.tube((a,-.301*s,.0),(a,.172*s,1.138),.025,"brushed",6)
        p.tube((a,-.171,1.143),(a,.171,1.143),.021,"chrome",6)
    for b in (-.172,0.,.172):p.tube((-d*.5,b,1.14),(d*.5,b,1.14),.026,"chrome",6)


def quilt(p,d,m):
    """Folded over the rail. The two drops have different lengths."""
    for sign in (-1,1):
        with p.at(yaw=pi if sign>0 else 0.):
            slope0=0.042 if sign==1 else .074
            for i in range(10):
                w=d/10
                u=-d/2+w*(i+.5)
                z=.771+i*.004-.069*sign+slope0*cos(i*1.257)
                p.box(u,-.199,z+(1.166-z)*.5,w+.004,.032,1.166-z,m)
                p.box(u,-.218,z+.112,w+.006,.009,.054,"cloth")
                p.box(u,-.217,z+.186,w+.006,.009,.02,"pearl")
    p.box(0.,0.,1.165,d,.429,.053,m)


def clearing(c,old):
    with place(c,KEY,"ground",0.,0.) as p:
        p.block(-131.775,-54.651,-175.209,-146.896,Z-.22,Z+.019,"turf0" if old else "pitch")
        rng=Random(20617)
        for i in range(62):
            a=rng.uniform(-128.,-57.)
            b=rng.uniform(-172.387,-149.438)
            p.oval(a,b,Z+.019,.674+rng.random()*2.29,.323+rng.random()*1.754,.016,
                   (("turf1","turf4","base") if old else ("edge","base","pitch"))[i%3],
                   11,3,rng,.094)
    with place(c,KEY,"athletics",0.,0.) as p:
        p.box(-101.836,-176.24,Z+.16,3.113,2.688,.442,"rust")
        p.cyl(-101.836,-176.24,Z+.28,.085,10.326,"metal",8)
        p.cyl(-101.836,-176.24,Z+10.58,.113,.155,"brass",8)
        p.tube((-101.741,-176.263,Z+.302),(-101.741,-176.263,Z+10.431),.017,"smoke",5)
        barrier(c,KEY,-101.836,-176.24,3.117,2.701,Z-.16,.549)
        barrier(c,KEY,-101.836,-176.24,.192,.192,Z,10.72)
        for j in range(11):
            v=-147.539-j*2.39
            p.box(-77.73,v,Z+.838,.083,.083,1.683,"rail")
            if j<10:
                p.box(-77.73,v-1.195,Z+1.682,.065,2.453,.063,"metal")
        barrier(c,KEY,-77.73,-159.516,.11,23.957,Z,1.739)
    if old:
        rng=Random(203)
        for i in range(33):
            m=("pale","rose","car_red","lilac","paper","yellow","pane4","sky_glass")[i%8]
            proto=c.part(KEY,"linen_"+m)
            if not proto.vertices:
                line(proto,2.15)
                quilt(proto,1.828,m)
            u=(-73.117,-67.279,-61.98)[i//11]+rng.uniform(-.432,.453)
            v=-148.785-i%11*2.422+rng.uniform(-.194,.181)
            a=rng.uniform(-.214,.184)
            c.instance(proto,*g.world(u,v,Z+.023),g.ANGLE+a,1.)
            barrier(c,KEY,u,v,2.132,.591,Z+.026,1.144,a)


def build(c,s):
    old=getattr(c,"west_era","review")=="vr"
    c.group(KEY,"棒球场与晾晒区 · "+("校图旧景" if old else "地表变化待核"),"prop",
            "VR 2-20_f,d · 2-17_f · Sentinel-2",g.world(-95.,-195.),"provisional")
    field(c,old)
    net(c)
    clearing(c,old)
    s.free(*g.world(-103.,-200.),109.,123.,g.ANGLE)
    for i in range(9):
        u,v=-129.417+i*8.117,-126.183+sin(i)
        plant(c,KEY,u,v,s.z(*g.world(u,v))-g.Z,"fir",i,.545+.13*cos(i))


def cameras(c):
    def cam(label,title,a,b,lens):
        c.camera(label,title,g.world(*a),g.world(*b),lens)
    cam("WestField","西平、晾晒区和棒球场",(-32.61,-289.61,83.748),(-105.,-154.,-1.),29)
    cam("Ballpark","棒球场 · 围网内旧址",(-78.569,-231.013,.948),(-115.879,-180.887,1.061),23)
    cam("WestDrying","西平院南 · 晾晒区",(-58.316,-158.747,.948),(-88.475,-151.263,.706),22)
    cam("BallparkGate","球场向南二门",(-59.241,-223.232,1.035),(-44.071,-256.315,.267),22)
