"""Two-legged display and the turning bays seen obliquely from 2-01."""
from math import atan,atan2,cos,pi,sin,tau
from random import Random
import shapely as sh
import bend_site as b


def frame(c,s,key):
    p=c.part(key,"base")
    f=c.part(key,"enclosure",1)
    w=b.WIDTH/2
    h=b.HEIGHT
    z=b.FOOT
    with p.at(b.X,b.Y,b.Z,b.ANGLE),f.at(b.X,b.Y,b.Z,b.ANGLE):
        p.block(-w-.458,w+.458,-.269,1.324,-1.248,-.046,"tile")
        p.block(-w-.492,w+.491,-.281,1.343,-.078,.001,"copper")
        p.block(-w-.324,w+.323,-.179,1.263,-.024,.013,"soil")
        for u in [-.6*w,.6*w]:
            p.cyl(u,b.OFFSET,-.026,.189,z+.122,"brushed",20)
            p.cyl(u,b.OFFSET,.006,.29,.127,"rail")
            f.cyl(u,b.OFFSET,z-.081,.231,.117,"metal")
            for side in (-1,1):
                f.tube((u,b.OFFSET,z-.057),(u+.69*side,b.OFFSET,z+.487),.052,"rail",8)
        # Matte black panel, no live words or imagery. A split outer rim
        # leaves the frame and the inferred rear cover separately editable.
        p.block(-w+.044,w-.044,.035,.527,z+.025,z+h-.025,"rail")
        p.block(-w+.121,w-.121,0.,.125,z+.124,z+h-.135,"ink")
        for side in (-1,1):
            f.box(side*(w-.086),.224,z+h/2,.172,.512,h,"brushed")
            f.box(0.,.229,z+h/2+side*(h/2-.084),b.WIDTH-.331,.513,.168,"brushed")
            f.box(0.,-.019,z+h/2+side*(h/2-.177),b.WIDTH-.356,.024,.016,"chrome_edge")
        for j in range(9):
            dx=(b.WIDTH-.411)/9
            a=(j-4)*dx
            if j<8:f.box(a+dx/2,-.03,z+.088,.008,.014,.156,"chrome_edge")
            f.box(a,.536,z+h/2,dx-.018,.045,h-.261,"chrome")
            f.box(a,.559,z+.456,dx-.135,.011,.312,"shadowline")
            for i in range(6):
                f.box(a,.573,z+.326+.052*i,dx-.156,.031,.017,"brushed")
            f.box(a,.576,z+1.415,.094,.045,.311,"chrome_edge")
            f.box(a,.577,z+2.715,dx-.149,.053,.083,"rail")
        f.block(-w+.136,w-.136,.031,.395,z+h-.003,z+h+.034,"clad")
    c.obstacle(key,*b.xy(0.,.568),2*w+.945,1.636,b.Z-1.184,z+h+1.243,b.ANGLE)
    s.reserve.append(sh.Polygon([b.xy(x,y) for x,y in
                     [(-w-.98,-.758),(w+.98,-.758),(w+.98,1.93),(-w-.98,1.93)]]))


def slope(c,s):
    from landscape import broadleaf,hedge
    from lion_garden import blades
    key=c.group("bendGrove","育英路 · 双亭园东弯林缘","veg","VR 2-01 / 2-07",
                (-232.52,-153.147),"canopies observed, bole positions inferred")
    rng=Random(6081)
    kits=[]
    for j in range(3):
        p=c.part(key,"canopy"+str(j))
        broadleaf(p,rng,(0,1,2)[j],j==2,True)
        kits.append(p)
    grove=c.part(key,"green")
    hedge(grove,rng,"hedge")
    f=c.part(key,"blade",1)
    blades(f,rng,2,False)
    # Keep all supports out of the lane buffers and the new path.
    road=sh.LineString([*b.WEST,*b.TURN])
    path=sh.LineString(b.EXIT)
    divider=sh.LineString(b.WHITE)
    trees=[(-218.219,-141.462),(-212.861,-144.008),(-208.043,-146.134),
           (-203.151,-146.518),(-223.341,-136.988)]
    for i in range(5):
        for j in range(7):
            x=-247.803+i*5.921+rng.uniform(-1.26,.923)
            y=-173.201+j*4.177+rng.uniform(-1.162,.993)
            if x>-223.31 and y>-156.917 or x<-241.41 and y<-163.088:continue
            if -232.51<x<-222.4 and y>-159.238:continue
            trees.append((x,y))
    edge=b.turnout().buffer(.467)
    for i,(x,y) in enumerate(trees):
        point=sh.Point(x,y)
        k=rng.uniform(1.12,1.657)
        t,d=b.local(x,y)
        if -.75<t<6.21 and abs(d)<3.4 or edge.contains(point):continue
        if road.distance(point)<5.743 or divider.distance(point)<3.032 or path.distance(point)<2.586:continue
        z=s.z(x,y)
        c.instance(kits[i%3],x,y,z-.022,rng.uniform(0.,tau),k)
        c.obstacle(key,x,y,.468*k,.468*k,z-.04,3.47*k)
    for i in range(33):
        x,y=rng.uniform(-237.86,-221.702),rng.uniform(-164.611,-150.495)
        if -232.13<x<-221.6 and y>-160.686 or x>-234.71 and y>-152.7:continue
        if road.distance(sh.Point(x,y))<7.142:continue
        t,d=b.local(x,y)
        if -2.<t<6.4 and abs(d)<3.88:continue
        k=rng.uniform(.824,1.539)
        c.instance(grove,x,y,s.z(x,y)-.073,rng.uniform(0,tau),k)
    for i in range(24):
        c.instance(f,*b.xy(-3.96+.339*i,.958+rng.uniform(-.118,.119)),b.Z+.021,
                   rng.uniform(0.,tau),rng.uniform(.572,.969))
    s.reserve.append(sh.box(-238.3,-160.9,-220.12,-149.362))
    for i in range(6):
        for j in (-1,1):
            x,y=b.stair(.292+i*.764,3.102*j)
            c.instance(grove,x,y,s.z(x,y)-.072,rng.uniform(0.,tau),rng.uniform(.675,.872))
    for i in range(5):
        x,y=b.stair(6.273,-2.896+1.336*i)
        c.instance(grove,x,y,s.z(x,y)-.057,rng.uniform(0.,tau),rng.uniform(.929,1.04))


def build(c,s):
    key=c.group(b.KEY,"育英路 · 东弯双柱屏","prop","VR 2-01 / 2-07",
                (b.X,b.Y),"estimated placement and frame, back inferred")
    frame(c,s,key)
    landing(c,s,key)
    slope(c,s)
    from motor import on_slope
    central=sh.LineString(b.WHITE)
    a=central.interpolate(central.length-13.711)
    d=central.interpolate(central.length-13.611)
    dx,dy=(d.x-a.x)*10.,(d.y-a.y)*10.
    x,y=a.x-dy*1.097,a.y+dx*1.097
    cars=c.group("bendParking","育英路 · 弯道泊位配景","life","VR 2-07",
                 (x,y),"illustrative vehicle")
    on_slope(c,cars,s,[(x,y,atan2(dy,dx)-pi/2,"car_blue")],.097)
    c.camera("BendBack","双柱屏 · 柜体后部推定",(-236.723,-155.237,2.367),
             (b.X,b.Y,1.49),31.)
    c.camera("BendStairs","双亭园 · 林径下口向西",(-253.094,-144.379,3.965),
             (-290.584,-131.199,5.324),32.)


def landing(c,s,key):
    """Level turnout, short flight and a deliberately blind upper return."""
    from bike_street import bicycle
    s.bend_steps=b.landing()
    p=c.part(key,"steps")
    f=c.part(key,"tread",1)
    br=b.STAIR_WIDTH/2
    with p.at(b.CX,b.CY,b.CZ,b.AZ),f.at(b.CX,b.CY,b.CZ,b.AZ):
        for i in range(b.N):
            h=(i+1)*b.DZ
            a=i*b.DT
            end=a+b.DT if i<b.N-1 else b.TOP
            p.block(a,end,-br,br,-.591,h,"granite_wet")
            f.block(a+.011,a+.074,-br+.034,br-.034,h-.007,h+.003,"stone")
            for j in range(3):
                f.box(a+.021+.018*j,0.,h+.004,.009,2*br-.112,.003,"cinder")
            for j in (-1,1):
                p.box((a+end)/2,j*(br+.083),h*.5-.173,end-a,.167,h+.63,"granite")
                f.box((a+end)/2,j*(br+.083),h+.142,end-a+.007,.186,.049,"stone")
            if i==b.N-1:
                for j in range(1,4):
                    f.top(a+j*b.LAND/4,0.,h+.002,.011,2*br,"cinder")
                for j in (-.25,0.,.25):
                    f.top((a+end)/2,j*2*br,h+.002,b.LAND,.01,"cinder")
        p.block(b.TOP,b.TOP+.235,-br-.153,br+.153,-.317,b.N*b.DZ+.284,"granite")
        f.block(b.TOP-.031,b.TOP+.292,-br-.194,br+.194,b.N*b.DZ+.282,b.N*b.DZ+.337,"stone")
    for j in (-1,1):
        c.obstacle(key,*b.stair(b.TOP/2,j*(br+.082)),b.TOP,.165,b.CZ-.26,b.N*b.DZ+.459,b.AZ)
    c.obstacle(key,*b.stair(b.TOP+.112,0.),.218,b.STAIR_WIDTH+.344,b.CZ-.268,1.572,b.AZ)
    s.reserve.append(sh.Polygon([b.stair(t,d) for t,d in
                     [(-.73,-2.793),(5.946,-2.793),(5.946,2.793),(-.73,2.793)]]))
    # Small bin and single bicycle visible south of the flight in 2-01.
    x,y=-222.069,-165.954
    z=s.z(x,y)+.097
    with f.at(x,y,z,1.872):
        f.box(0.,0.,.427,.478,.427,.836,"chrome")
        f.box(0.,0.,.057,.51,.451,.135,"rail")
        f.box(0.,-.213,.618,.354,.026,.174,"iron")
        f.box(0.,-.213,.338,.232,.019,.292,"guide_blue")
        f.box(0.,0.,.842,.528,.509,.046,"brushed")
    c.obstacle(key,x,y,.538,.502,z,.941,1.872)
    x,y,a=-219.813,-166.112,.869
    l,r=(s.z(x-sin(a)*j,y+cos(a)*j)+.097 for j in (-.539,.539))
    cycle=c.part(key,"bike",1)
    bicycle(cycle,"chrome",atan((r-l)/1.078))
    c.instance(cycle,x,y,(l+r)/2-.002,a)
    c.obstacle(key,x,y,.531,1.828,min(l,r)-.021,1.167,a)
    c.camera("BendLanding","育英路 · 屏南短梯（上口推定）",
             (*b.stair(-6.313,-.265),b.CZ+1.628),(*b.stair(.672,0.),b.CZ+.922),29.)
    c.camera("BendReturn","育英路 · 屏南短梯回看",
             (*b.stair(3.588,.012),b.CZ+2.667),(*b.stair(-4.228,-.892),b.CZ+.789),18.)
