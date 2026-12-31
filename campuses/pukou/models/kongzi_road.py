"""Ground-level fittings at the south edge of the great lawn, 2-14."""
from math import cos,sin,pi,atan2
from random import Random
import numpy as np
from shapely.geometry import LineString,Point,Polygon,box
from shapely import union_all
import kongzi as k
import verge as v
from ribbons import cover


def paint(s,trunk,main,slab):
    white=slab.difference(slab.buffer(-.118)).intersection(
        trunk.buffer(2.031,join_style="mitre"))
    white=white.intersection(box(-415.32,-329.,-183.753,-309.551))
    white=white.difference(union_all([Point(k.APRON).buffer(1.82),
        Point(-325.423,-320.611).buffer(1.318)]))
    cover(s,s.grades,white,"paint",k.THICK+.0036,skirt=False)
    for i in k.STROKES:
        t=k.FIRST+i*k.PITCH
        s.strip(s.grades,k.point(t-k.DASH),k.point(t),.164,"yellow")
    # Flush walkway set behind the hedge, before the arts court.
    foot=LineString([k.point(t,-6.969) for t in (-34.5,-25.,-14.,-5.,0.,6.8,11.)])
    cover(s,s.paths,foot.buffer(.921,cap_style="flat"),"walk",.082)
    s.reserve.append(foot.buffer(2.871))


def build(c,s):
    key=c.group("kongzi","孔子路 · 艺术楼和草坪之间","prop",
                "VR 2-14 / 2-04_b · 2-17_l",(-290.718,-318.201))
    s.reserve.append(Polygon([(-409.,-314.),(-386.,-209.),(-331.,-207.),
                              (-297.,-255.),(-277.,-315.)]))
    s.reserve.append(k.axis().buffer(7.102))
    fittings(c,s,key)
    plants(c,s,key)
    retaining(c,s,key)


def cameras(c):
    c.camera("OrchardStreetSouth","孔子路 · 南望艺术院",(-290.734,-318.634,.114),
        (-280.15,-335.31,2.24),22.31)
    c.camera("OrchardStreetWest","孔子路 · 黄线、路灯和草坪",(-290.734,-318.634,.114),
        (-328.1,-318.312,1.477),23.643)
    c.camera("OrchardStreetEast","孔子路 · 丁字口",(-290.734,-318.634,.114),
        (-259.164,-318.886,.916),24.33)
    c.camera("OrchardStreetRow","孔子路 · 北侧树列",(-320.475,-317.553,-.134),
        (-287.22,-304.818,3.172),21.182)
    c.camera("OrchardStreetCorner","孔子路 · 北向支路",(-271.646,-303.37,1.13),
        (-279.86,-322.19,.845),21.707)
    c.camera("OrchardStreetFork","孔子路 · 两院和街角",(-269.71,-273.816,47.339),
        (-290.2,-323.674,1.672),25.632)


def fittings(c,s,key):
    # Square footplate, tapered post, raking arm and twin support stays.
    p=c.part(key,"lantern")
    p.box(0,0,.02,.337,.321,.104,"rail")
    for i in (-1,1):
        for j in (-1,1):p.cyl(.119*i,.118*j,.071,.015,.045,"metal",6)
    p.frustum(0,0,.058,.105,.058,6.841,"white",12)
    p.frustum(0,0,6.883,.074,.045,.11,"porcelain",9)
    p.tube((0,0,5.218),(1.421,0,6.231),.033,"metal",7)
    p.tube((0,0,5.819),(1.591,0,6.285),.051,"white",8,end=.036)
    p.tube((.42,0,5.542),(.558,0,5.983),.021,"metal",6)
    p.oval(1.691,0,6.293,.367,.19,.101,"white",12,5)
    p.oval(1.709,0,6.239,.326,.17,.086,"beam",12,5)
    for t in (-61.3,-40.69,-21.92,-.65,19.421,39.667,59.744):
        x,y=k.point(t,-4.204)
        _,f,n=k.frame(t)
        c.instance(p,x,y,s.z(x,y),atan2(n[1],n[0]))
        c.obstacle(key,x,y,.265,.265,s.z(x,y),6.971)
    p=c.part(key,"fittings")
    d=c.part(key,"grating",1)
    # The painted post is visible from both sides. Use a plain restriction
    # pictogram. It does not prescribe current traffic rules.
    x,y=-278.311,-312.377
    z=s.z(x,y)
    with p.at(x,y,z,pi*.319):
        p.cyl(0,0,-.178,.041,2.39,"metal",9)
        for j in range(8):
            p.cyl(0,0,.068+.174*j,.043,.172,"red" if j%2 else "white",9)
        p.tube((0,-.069,2.013),(0,-.019,2.013),.314,"rust",32)
        p.tube((0,-.076,2.013),(0,-.061,2.013),.316,"red",32)
        p.tube((0,-.084,2.013),(0,-.074,2.013),.262,"white",32)
        p.box(0,-.093,2.017,.349,.014,.092,"ink")
        p.tube((-.203,-.109,2.217),(.203,-.109,1.809),.028,"red",8)
        for j in (-1,1):p.box(0,.002,2.013+.178*j,.388,.029,.032,"metal")
    c.obstacle(key,x,y,.231,.231,z,2.324)
    x,y=k.point(-6.091,-2.558)
    with p.at(x,y,s.z(x,y)+k.THICK,k.AZ),d.at(x,y,s.z(x,y)+k.THICK,k.AZ):
        p.cyl(0,0,-.121,.333,.131,"rail",36)
        d.cyl(0,0,.009,.301,.007,"iron",32)
        d.cyl(0,0,.015,.266,.007,"slate",32)
        for j in range(-4,5):
            d.box(0,j*.046,.022,2*(.243**2-(j*.046)**2)**.5,.018,.003,"rail")
    for t in (-23.719,-6.172,7.351,28.533):
        x,y=k.point(t,-3.289)
        with d.at(x,y,s.z(x,y)+k.THICK,k.AZ):
            d.box(.0,.0,-.039,.953,.323,.108,"slate")
            for j in range(2):
                for i in range(5):
                    d.box(.47*j-.42+.091*i,0,.016,.038,.223,.006,"iron")


def plants(c,s,key):
    from arbor import canopy
    from landscape import broadleaf,palm
    from artcourt import maple
    from century_road import hedge
    g=Random(2141402)
    tall=[]
    for i,shade in enumerate((1,4,0)):
        p=c.part(key,"shade"+str(i))
        if i==0:canopy(p,Random(10214),shade,street=True)
        else:broadleaf(p,Random(2459+i),shade,False,True,street=True)
        tall.append(p)
    branch=c.part(key,"branch")
    maple(branch,Random("Kongzi/pruned"),depth=3)
    # Plantation is displaced north of the line paint. Gap for the curved
    # pavement, then irregular spacing around the two flanks of the corner.
    def tree(p,x,y,scale,width=.457):
        c.instance(p,x,y,s.z(x,y)-.012,g.random()*6.281,scale)
        c.obstacle(key,x,y,width*scale,width*scale,s.z(x,y)-.137,3.919*scale)
    for j,(t,w) in enumerate([(-70.,5.71),(-64.,5.736),(-58.,5.51),(-52.,5.31),
            (-46.88,5.301),(-41.362,5.164),(-36.19,5.009),(-31.031,5.033),
            (-22.864,5.116),(-17.514,5.432),(-12.121,5.67),(-6.661,5.821),
            (-.786,6.051),(5.031,6.164),(10.645,6.089)]):
        scale=g.uniform(.884,1.079) if j!=12 else .989
        tree(tall[0 if j in (10,12,14) else 1+j%2],*k.point(t,w),scale)
    for j,t in enumerate((111.126,116.463,121.37,126.917,132.72,138.499,144.11)):
        tree(tall[1+j%2],*v.road(t,-4.265),g.uniform(.891,1.081))
    # Low rounded Photinia-like and yellow-green shrubs on the two
    # sides of the street lamp. Leaf colours are a planting assumption.
    from arbor import spray
    boxes=[]
    for n,shade in enumerate((7,4,0)):
        p=c.part(key,"clipped"+str(n))
        p.oval(0.,0.,.349,.593,.597,.385,f"leaf{shade}_1",9,6,g,.203)
        for j in range(98):
            a=j*2.399
            level=(j+.431)/98.
            d=.607*(1.-level**4)**.384
            shoot=(cos(a)*d,sin(a)*d,.122+level*.583)
            tone=g.choice((0,1,2) if j<40 else (1,2,2,3,4))
            spray(p,g,shoot,a,tone,shade,.108)
        boxes.append(p)
    for a,b,d,h,shade in [(-32.33,-28.,-4.64,.93,0),(-26.,-22.68,-4.67,.73,1),
                          (-20.7,-15.,-4.679,1.12,0),(-14.,-10.2,-4.674,.683,1),
                          (-9.1,-1.71,-4.727,1.171,0),(.517,1.499,-4.9,.61,1),
                          (2.33,4.07,-5.,.702,2),(8.77,12.38,-4.851,.842,0)]:
        for t in np.linspace(a,b,round((b-a)/(.581*h))+1):
            x,y=k.point(t,d+g.uniform(-.052,.049))
            c.instance(boxes[shade],x,y,s.z(x,y)-.044,g.uniform(-pi,pi),h*g.uniform(.922,1.099))
        x,y=k.point((a+b)/2,d)
        c.obstacle(key,x,y,b-a+.836*h,h,s.z(x,y)-.178,h,k.AZ)
    p=c.part(key,"palm")
    palm(p,g)
    for t in (-32.13,-27.118,-23.011,-16.243,-11.341,-6.978,-2.831,2.368):
        tree(p,*k.point(t,-8.936),g.uniform(.61,.94),.258)
    for t in (-29.1,-23.53,-17.301,-10.13,-5.02,.755,3.875,11.277):
        tree(branch,*k.point(t,-5.462),g.uniform(.37,.478),.303)
    # Slender trees along the office frontage and wall. Sparse crowns so
    # the office windows, return gable and retaining stones remain visible.
    for t in (14.92,18.489,22.651,26.334,30.576,34.172,38.406,42.371,46.219,50.57,54.,58.018,62.41):
        tree(branch,*k.point(t,-5.462),g.uniform(.74,1.011))
    for t in (29.19,33.58,37.79,42.42,46.68,50.37,54.86,59.14,63.29):
        tree(branch,*k.point(t,4.761),g.uniform(.877,1.208))
    hedge(c,s,key,[v.road(t,4.36) for t in (110.19,117.45,123.6,130.146,139.,145.837,149.622)],
          1.219,1.184,g)


def retaining(c,s,key):
    """Bent, courseless wall. Its return beyond the trees is conjectural."""
    from century_road import faced,SHELL
    g=Random("2-14/back")
    p=c.part(key,"stone")
    d=c.part(key,"rockwork",1)
    soil=c.part(key,"bank")
    axis=v.spline([k.point(t,w) for t,w in ((21.858,12.81),(22.932,9.346),
        (26.673,6.361),(31.286,6.191),(45.337,6.017),(55.623,6.044),(65.74,7.923))],.182)
    pts=np.array(axis.coords)
    along=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    normals=np.gradient(pts,axis=0)
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    normals=normals[:,::-1]*[-1.,1.]
    def profile(t,depth,f):
        x,y=(np.interp(t,along,pts[:,j])+np.interp(t,along,normals[:,j])*depth for j in (0,1))
        z0=-1.491-.0087*t
        return x,y,z0+f*np.interp(t,[0.,5.,12.,23.,39.,axis.length],[3.81,3.535,3.291,3.054,2.616,1.292])
    cuts=np.linspace(0,along[-1],95)
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        for lo,hi,edge,width,mat in [(-.295,.973,.018,1.124,"rail"),
                (.972,1.,-.037,.639,"schist")]:
            ids=[profile(u,r+.184*f,f) for r in (edge,width)
                 for u,f in ((a,lo),(b,lo),(b,hi),(a,hi))]
            p.add(ids,SHELL,mat)
        top=[]
        for t in (a,b):
            section=[profile(t,.754,.989)]
            for depth,frac in [(1.18,.947),(2.217,.774),(4.288,.396),(5.918,0.)]:
                x,y,z=profile(t,depth,1.)
                section.append((x,y,frac*z+(1-frac)*(s.z(x,y)-.131)))
            top.append(section)
        for j in range(4):
            soil.panel((top[0][j],top[1][j],top[1][j+1],top[0][j+1]),"turf2")
        if i%2==0:
            x,y,z=profile(a,.686,-.293)
            q,r,h=profile(b,0.,1.)
            u,w,_=profile(a,0.,1.)
            c.obstacle(key,x,y,1.243,1.278,z,h-z,atan2(r-w,q-u))
    faced(d,0.,along[-1],-.068,.979,0.,.184,g,profile=profile)
    s.reserve.append(axis.buffer(2.118))
