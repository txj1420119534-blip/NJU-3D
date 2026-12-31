"""The dashed bend, west intersection, stone retaining wall and street fittings."""
from math import atan2,cos,sin,pi,hypot,ceil
from random import Random
import numpy as np
from shapely.geometry import Polygon,LineString
from shapely import union_all
import verge as v
import kongzi as k
from ribbons import cover,lane


def stone_ends():
    """Reserve the inserted stone thresholds in the draped northern walk.

    Keep a narrow overlap at the irregular stone perimeter. Without this
    cut, coarse triangular terrain may put asphalt *above* the flush pad.
    """
    from hill import ribbon,TRACKS
    inserts=[]
    for name in ("west_toe","east_toe"):
        pts,right=ribbon(name)
        wings=right*(TRACKS[name][0]*.5-.016)
        xy=pts[:,:2]
        inserts.append(Polygon(np.vstack([xy-wings,(xy+wings)[::-1]])))
    return union_all(inserts)


def roads(s):
    # Avoid changing non-local points on the west cross street.
    a=v.axis()
    west=LineString(v.OLD_ROAD)
    east=v.spline(v.HILL)
    lane(s,"百年亭西弯道",a,6.11)
    s.reserve[-1]=v.axis(legacy=True).buffer(6.11*.5+1.15)
    lane(s,"十五食堂前",west,6.067)
    if getattr(s.c,"minghu",False):
        # On 2-11 the stone trail and pebble fork start in the trees.
        # The old 6 m link through them was only a map placeholder.
        # Retain its full sampling line only for deterministic planting.
        from shapely.ops import substring
        from shapely.geometry import Point
        first=substring(west,0.,west.project(Point(-553.869,-194.)))
        last=substring(west,west.project(Point(-491.822,-195.)),west.length)
        s.c.lanes[-1].update(points=list(first.coords),rear_seed=(6.067,v.OLD_ROAD))
        s.routes[-1]=first
        s.c.lanes.append(dict(name="西山路东侧",width=6.067,
                              points=list(last.coords),rear_seed=(0.,[])))
        s.routes.append(last)
    lane(s,"百年亭北径",east,3.124)
    bend=a.buffer(3.069,cap_style="flat")
    # Flare the eastern junction out to the traced road shoulders.
    rim=v.spline(v.RIM[:-2],.219)
    toe=v.spline(v.TOE[2:],.206)
    mouth=Polygon([v.road(14.),*rim.coords,*toe.coords,v.road(31.05)])
    paved=union_all([bend,east.buffer(1.562,cap_style="flat"),mouth])
    paved=paved.buffer(2.462).buffer(-2.462).simplify(.009)
    # Lighter footway has a straight expansion joint across the mouth.
    join=LineString([(-325.777,-200.167),(-324.807,-204.009)])
    sidecut=Polygon([*join.coords,(-318.337,-205.213),(-307.14,-208.454),
                     (-262.,-188.055),(-263.188,-158.869),(-328.,-191.072)])
    path=paved.intersection(sidecut)
    main=paved.difference(path)
    cross=union_all([west.buffer(3.034,cap_style="flat"),Polygon(v.JUNCTION),
                     main]).buffer(2.861).buffer(-2.861)
    side=cross.difference(main).difference(path).buffer(-.016).buffer(.019)
    side=side.intersection(west.buffer(6.88)).simplify(.021)
    if getattr(s.c,"minghu",False):
        # Clip within the running lanes at either end, away from the
        # flared entrances. A small overlap is buried under Xishan Road.
        from shapely.geometry import box as bounds
        side=side.difference(bounds(-553.869,-203.,-491.822,-187.))
    # One surface at the southern T, no overlapping faces on the junction.
    trunk=k.axis().buffer(k.WIDTH*.5,cap_style="flat")
    import laneway as l
    import twin
    import ridge
    from shapely.geometry import box
    curve=l.roadway()
    lane(s,"育英路",LineString([*curve.coords,*[p for p in twin.course() if p[0]>l.END]]),l.WIDE)
    s.c.lanes[-1]["west_edges"]=l.BOTH
    market=l.bed(curve)
    slab=union_all([main,trunk,market]).buffer(1.772).buffer(-1.772).simplify(.004)
    import green
    widening=green.widening()
    from shuang_steps import apron
    slab=slab.union(widening).union(apron())
    lane(s,"育英路 · 宿舍林端支路（暂定）",v.spline(green.LIMB),3.98)
    s.reserve.extend([slab,side,path])
    cover(s,s.p,slab,"asphalt",v.HEIGHT)
    cover(s,s.p,side,"concrete",.083)
    cover(s,s.paths,path.difference(stone_ends()),"service",.072)
    # Slim white edge strip, interrupted at the two flush junctions.
    border=a.buffer(3.101,cap_style="flat").difference(
        a.buffer(2.97,cap_style="square"))
    border=border.difference(union_all([side,path,mouth.difference(bend)]).buffer(.194))
    border=border.difference(trunk.buffer(1.816))
    border=border.difference(market.buffer(2.12))
    if getattr(s.c,"gables",False):
        from bath import TRACE,WIDTH
        import seven_rise
        border=border.difference(LineString(TRACE).buffer(WIDTH*.5+.31))
        import seven_east
        border=border.difference(seven_rise.lip()).difference(seven_east.lip())
    shoulder=market.difference(market.buffer(-.129)).difference(widening.buffer(1.418))
    shoulder=shoulder.difference(main.buffer(1.934)).difference(ridge.apron())
    shoulder=shoulder.difference(box(-358.41,-149.,-276.51,-124.5))
    shoulder=shoulder.difference(box(-389.41,-136.,-319.933,-111.))
    shoulder=shoulder.difference(box(l.END-.224,-210.,l.END+1.,-111.))
    cover(s,s.grades,shoulder,"edge",v.HEIGHT+.013)
    import bend_site
    neck=LineString(bend_site.EXIT)
    lane(s,"百年亭林径 · 育英路下口（推定）",neck,ridge.WIDE)
    approach=neck.buffer(ridge.WIDE/2,cap_style="square")
    cover(s,s.paths,approach.difference(slab.buffer(-.012)),"walk",v.HEIGHT-.003)
    cover(s,s.grades,border,"edge",v.HEIGHT+.015)
    for i in range(-10,27):
        t=i*v.SPACING
        s.strip(s.grades,v.road(t),v.road(t+v.DASH),.134,"yellow")
    from kongzi_road import paint
    paint(s,trunk,main,slab)

# Dressed core, coarse joints and tapering, projecting stone buttresses.
# Positions use distance along the flowing street, not global X.
SHELL=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]


def masonry(p,a,b,low,high,left,right,mat,taper=0.,batter=0.,slope=.264):
    pts=[]
    for front in (True,False):
        for u,y in ((a,low),(b,low),(b-taper,high),(a+taper,high)):
            across=(left+batter*(y-low) if front else right)+slope*y
            z0=v.level(u)
            pts.append((*v.road(u,across),z0+(v.crest(u)-z0)*y))
    p.add(pts,SHELL,mat)


def faced(p,start,end,lower,upper,base,slope,random,shrink=0.,short=False,profile=None):
    """Individual irregular dressed stones with a slight outward crown."""
    from shapely import voronoi_polygons,MultiPoint,box,orient_polygons
    height=(upper-lower)*2.548
    span=end-start
    cols=max(2,round(span/.387))
    rows=max(2,round(height/.354))
    seeds=[((i+.5+random.uniform(-.293,.293))*span/cols,
            (j+.5+random.uniform(-.302,.302))*height/rows)
           for j in range(rows) for i in range(cols)]
    clip=box(.008,.007,span-.008,height-.007)
    cells=voronoi_polygons(MultiPoint(seeds),extend_to=clip,ordered=True)
    for cell in cells.geoms:
        patch=cell.intersection(clip).buffer(-.008,join_style="mitre")
        if patch.is_empty or patch.area<.003:continue
        mid=patch.centroid
        raw=np.array(orient_polygons(patch).exterior.coords)[:-1]
        # Bevel the corners in the plane of the wall.
        xy=np.ravel(np.stack([.842*raw+.158*np.roll(raw,1,axis=0),
                              .873*raw+.127*np.roll(raw,-1,axis=0)],axis=1)).reshape(-1,2)
        def place(x,h,d):
            f=lower+h/2.548
            s=start+x+shrink*(1-2*x/span)*f
            if profile is not None:
                return profile(s,base+slope*f+d,f)
            z=v.level(s)
            amp=(7.311-z if short else v.crest(s)-z)
            return (*v.road(s,base+slope*f+d),z+amp*f)
        n=len(xy)
        vertices=[place(x,y,random.uniform(-.011,-.003)) for x,y in xy]
        vertices.extend(place(x,y,.056) for x,y in xy)
        vertices.append(place(mid.x,mid.y,random.uniform(-.029,-.018)))
        faces=[(n,n+i+1,n+i) for i in range(1,n-1)]
        for i in range(n):
            j=(i+1)%n
            faces.extend([(i,j,n*2),(i,n+i,n+j,j)])
        p.add(vertices,faces,random.choice(("schist","gneiss","flag_dusk","schist",
                                          "rock","foundation","flag_grey","rock","slate")))


def retaining(c,s,key):
    p=c.part(key,"elevation")
    d=c.part(key,"rockwork",1)
    g=Random(2209)
    first,end=v.START,v.END
    knots=np.linspace(first,end,44)
    for a,b in zip(knots,knots[1:]):
        masonry(p,a,b,-.289,.974,3.721,5.273,"rail")
        masonry(p,a,b,.966,1.,3.622,4.819,"schist")
    for a in knots[::2]:
        d.box(*v.road(a,4.451),v.crest(a)+.0009,.014,.979,.011,"shadowline",
              atan2(*v.frame(a)[1][::-1]))
    faced(d,first,end,-.047,.966,3.689,.264,g)
    for u in v.RIBS:
        masonry(p,u-.404,u+.404,-.159,.989,3.164,3.914,"rock",.106,.374)
        faced(d,u-.401,u+.401,-.028,.976,3.19,.632,g,.091)
        masonry(p,u-.359,u+.359,.977,1.009,3.441,3.893,"flag_grey")
    # The lower wall extends north of the first high course. Its top is
    # close to level while the kerb climbs towards the intersection.
    runs=np.linspace(v.LOW,first+.028,26)
    for a,b in zip(runs,runs[1:]):
        pts=[(*v.road(u,w),h) for w in (3.721,4.712)
             for u,h in ((a,5.742),(b,5.742),(b,7.318),(a,7.318))]
        p.add(pts,SHELL,"rock")
    faced(d,v.LOW,first,-.061,.954,3.695,0.,g,short=True)
    for u in np.linspace(first+.589,end-.589,18):
        q,f,_=v.frame(u)
        c.obstacle(key,*v.road(u,4.249),1.451,1.239,float(v.level(u))-.72,4.21,atan2(f[1],f[0]))
    # Exposed angled wings take the masonry back into the hill.
    for u,k in ((first,-1),(end,1)):
        base=v.level(u)
        cap=v.crest(u)
        a,b=np.array(v.road(u,3.716)),np.array(v.road(u+k*2.394,5.585))
        f=(b-a)/np.linalg.norm(b-a)
        n=np.array([-f[1],f[0]])*k
        for j in range(5):
            start,stop=j/5,(j+1)/5
            pts=[]
            for jump in (0.,.894):
                for t,h in ((start,0.),(stop,0.),(stop,1.),(start,1.)):
                    pos=a+(b-a)*t+n*(jump+.244*h)
                    high=cap-(cap-base-.076)*t
                    pts.append((*pos,base-.419+(high-base+.419)*h))
            p.add(pts,SHELL if k>0 else [t[::-1] for t in SHELL],g.choice(("rock","gneiss","schist")))


def build(c,s):
    c.camera("BendHigh","育英路 · 双亭园与东弯",(-203.823,-190.633,59.171),
             (-235.599,-145.571,.908),23.)
    c.camera("BendEast","育英路 · 从沿街台地向西",(-196.364,-155.77,-.728),
             (-225.319,-154.179,1.49),31.)
    c.camera("BendFace","育英路 · 屏幕正面",(-212.729,-155.304,-.217),
             (-225.819,-155.601,1.792),35.)
    c.camera("BendWest","育英路 · 双亭园东侧向下",(-262.14,-139.455,5.024),
             (-225.455,-146.901,1.037),29.)
    c.camera("BendArm","育英路 · 林径下口",(-247.871,-150.062,4.235),
             (-263.577,-137.091,4.61),25.)
    key=c.group("verge","百年亭西侧 · 弯道与石砌挡土墙","prop",
                "NJU VR 2 / 2-04 / 2-09 · 2018 全景",(-315.3,-218.8))
    retaining(c,s,key)
    fittings(c,s,key)
    from woodway import build as forest
    forest(c,s,key)
    import bend_screen
    bend_screen.build(c,s)


def cameras(c):
    c.camera("HillsideTraffic","亭下弯道 · 路口",
             (-337.089,-195.885,8.8),(-322.278,-212.528,8.799),23.14)
    c.camera("HillsideCrest","挡土墙 · 从草坪回看",
             (-343.36,-233.88,6.43),(-307.313,-228.188,9.445),36.41)
    c.camera("HillsideMasonry","石墙 · 近看扶壁",
             (*v.road(63.434,-.861),7.751),(*v.road(57.31,3.726),7.384),24.836)
    c.camera("HillsideBend","路南侧 · 北望双亭",
             (*v.road(84.673,-1.85),6.904),(*v.road(69.684,3.259),9.175),24.137)

def fittings(c,s,key):
    # 2-09 front seen from the centre line. The white post with its
    # curved bracket is independent of the second shorter roadside post.
    p=c.part(key,"posts")
    d=c.part(key,"signs",1)
    i=v.street(*v.LAMP)[0]
    _,f,n=v.frame(i)
    x,y=v.LAMP
    angle=atan2(n[1],n[0])
    with p.at(x,y,s.z(x,y),angle),d.at(x,y,s.z(x,y),angle):
        p.frustum(0,0,-.16,.105,.073,6.363,"white",10)
        p.cyl(0,0,-.111,.129,.686,"metal",10)
        p.cyl(0,0,.543,.104,.043,"white",10)
        for t in (0,1):
            ring=[]
            for u in np.linspace(.0,1.,13):
                h=5.069+.847*(1-(1-u)**2.404) if t else 5.661+.278*(1-(1-u)**2.284)
                ring.append((u*(1.653 if t else 1.956),0,h))
            for a,b in zip(ring,ring[1:]):p.tube(a,b,.027 if t else .039,"white",6)
        p.cyl(.392,0,5.446,.019,.352,"white",7)
        p.cyl(1.864,0,5.805,.027,.123,"white",7)
        p.frustum(1.864,0,5.658,.124,.073,.151,"porcelain",12)
        d.oval(1.864,0,5.637,.108,.108,.094,"teal",12,5)
        d.cyl(1.864,0,5.638,.124,.027,"brushed",12)
    x,y=v.road(20.138,-3.938)
    z=s.z(x,y)
    with p.at(x,y,z,angle+.025):
        p.frustum(0,0,-.17,.093,.067,5.241,"porcelain",10)
        p.box(0,.172,2.537,.35,.219,.337,"metal")
        p.box(0,.184,2.727,.369,.286,.056,"chrome_edge")
        p.tube((0,0,4.61),(1.396,0,4.976),.047,"metal",7)
        p.box(1.279,0,4.989,.354,.207,.147,"porcelain")
        p.box(1.271,0,4.911,.282,.174,.061,"ink")
    # Tapered yellow wheeled container and recessed circular manhole.
    x,y=v.LITTER[0]-.323,v.LITTER[1]-.222
    with p.at(x,y,s.z(x,y)+v.HEIGHT,.371):
        p.frustum(0,0,.038,.267,.379,.849,"yellow",4,pi/4)
        p.box(.0,0,.907,.557,.579,.068,"yellow")
        p.box(.0,-.302,.916,.341,.063,.053,"wheat")
        for side in (-1,1):
            p.tube((side*.174,.153,.081),(side*.236,.153,.081),.087,"rubber",10)
        p.box(0,.697,.634,.482,.348,1.263,"gunmetal")
        p.frustum(0,.697,1.261,.353,.196,.106,"chrome_edge",4,pi/4)
    c.obstacle(key,x,y,.597,.633,s.z(x,y),1.)
    x,y=v.COVER
    p.cyl(x,y,s.z(x,y)-.103,.41,.221,"iron",32)
    d.cyl(x,y,s.z(x,y)+.113,.363,.019,"rail",32)
    for k in range(-3,4):
        length=.324*(1-(k/4.15)**2)**.5
        d.box(x,y+.077*k,s.z(x,y)+.132,length*2,.021,.017,"iron",.22)
    # Small black-and-yellow bollards at the wooded path. No identification
    # markings are retained. All pedestrian gaps remain physical.
    yaw=atan2(.192,1.)
    i,j=v.BARRIER
    for t in (-1.5,-.5,.5,1.5):
        x,y=i-t*.785*sin(yaw),j+t*.785*cos(yaw)
        z=s.z(x,y)+.072
        p.cyl(x,y,z-.12,.119,.187,"gunmetal",10)
        for k in range(5):
            p.cyl(x,y,z+.063+.157*k,.065,.157,"yellow" if k%2==0 else "black",9)
        p.cyl(x,y,z+.849,.067,.024,"iron",9)
        c.obstacle(key,x,y,.158,.158,z-.152,1.113)
    x,y=v.NO_CARS
    with p.at(x,y,s.z(x,y),yaw-pi*.5):
        p.cyl(0,0,-.199,.039,2.524,"chrome",8)
        p.tube((0,-.069,2.215),(0,-.03,2.215),.324,"red",24)
        p.box(0,-.073,2.215,.491,.016,.116,"white")
    x,y=v.SPEED
    for j in range(-6,7):
        p.box(x,y+.448*j,s.z(x,y+.448*j)+.102,.327,.447,.062,
              "paint" if j%2 else "iron",.02)
    # Small black garden lamps are visible against the curve.
    for t,distance in ((36.12,-3.613),(63.469,3.247),(92.753,-3.77)):
        x,y=v.road(t,distance)
        with p.at(x,y,s.z(x,y)):
            p.frustum(0,0,-.126,.123,.089,.967,"iron",9)
            p.frustum(0,0,.836,.198,.049,.163,"iron",9)
            p.cyl(0,0,.991,.039,2.913,"iron",8)
            p.frustum(0,0,3.784,.056,.231,.214,"iron",10)
            p.oval(0,0,4.073,.184,.184,.237,"beam",10,5)
            p.frustum(0,0,4.19,.235,.064,.116,"iron",10)

def hedge(c,s,key,points,high,wide,g,edge=False):
    """Clipped live fence. Its crown follows the bank rather than a box."""
    from arbor import spray
    from hillside import bed
    line=v.spline(points,.35)
    part=c.part(key,"hedges")
    detail=c.part(key,"shoots",1)
    last=None
    span=wide*.5
    n=ceil(line.length/.342)
    shape=[(-.697,-.146),(-1.,.271),(-.921,.848),(-.633,.986),
           (.043,1.),(.726,.983),(.934,.843),(1.,.385),(.712,-.132)]
    for t in np.linspace(0,line.length,n+1):
        x,y=line.interpolate(t).coords[0]
        a,b=line.interpolate(max(t-.452,0.)).coords[0]
        u,w=line.interpolate(t+.452).coords[0]
        length=hypot(u-a,w-b)
        dx,dy=(u-a)/length,(w-b)/length
        floor=bed(s,x,y) if edge else s.z(x,y)
        if edge=="wood":
            from woodway import soil
            floor=soil(s,x,y)
        top=floor+high
        cross=[]
        for j,(ab,zz) in enumerate(shape):
            d=span*ab+g.uniform(-.047,.047)
            q,r=x-dy*d,y+dx*d
            h=floor+zz*high+g.uniform(-.039,.035)
            cross.append((q,r,h))
            if j in (1,2,3,4,5,6,7):
                az=atan2(dy,dx)+(pi*.46 if ab>=0 else -pi*.46)
                shoot=(q,r,h if j>1 else h+.237)
                for k in range(2):
                    spray(detail,g,shoot,az+k*1.62,g.randint(1,3),4,.122)
        if last:
            for j,(h,k) in enumerate(zip(cross,cross[1:])):
                col=g.choice(("leaf0_1","hedge","leaf0_2","leaf4_1") if j in (2,3,4,5) else
                             ("hedge","leaf4_1","leaf0_1","hedge"))
                part.panel((last[j],h,k,last[j+1]),col)
        if t==0:part.panel(cross,"hedge")
        last=cross
    part.panel(cross[::-1],"hedge")
    for t in np.arange(.617,line.length-.201,1.127):
        x,y=line.interpolate(t).coords[0]
        a,b=line.interpolate(max(t-.287,0.)).coords[0]
        c.obstacle(key,x,y,1.193,wide*.911,s.z(x,y)-.139,high+.235,atan2(y-b,x-a))


def plants(c,s,key):
    from landscape import broadleaf
    from hillside import bed
    import ridge
    g=Random("Pukou/2018/trees")
    # The canopies and trunks alternate in shape and height. The actual
    # trunk and branch profile was not measured. Use three editable meshes.
    trees=[]
    for k in (0,1,4):
        p=c.part(key,"camphor"+str(k))
        broadleaf(p,Random(711+k),k,False,True)
        trees.append(p)
    for j,t in enumerate(v.TREES):
        x,y=v.road(t,-4.191+g.uniform(-.148,.162))
        scale=g.uniform(.863,1.132)
        c.instance(trees[(j+j//4)%3],x,y,s.z(x,y)-.026,g.uniform(-pi,pi),scale)
        c.obstacle(key,x,y,.412,.412,s.z(x,y)-.116,3.861)
    # A continuous roadside hedge, with openings opposite both flights.
    for coords,h,w,edge in [
        ([(-351.51,-173.6),v.road(-9.448,3.963),v.road(-6.206,3.697)],1.318,1.218,False),
        ([v.road(-2.929,3.708),(-342.4,-184.34),(-335.831,-191.183),
          (-331.11,-195.92),(-328.9,-197.91),(-325.44,-199.314),
          (-320.01,-198.687),(-310.42,-196.545)],1.318,1.218,False),
        ([(-282.031,-193.276+2.321),(-289.63,-192.24),(-302.26,-194.697),
          (-310.396,-196.526)],1.13,1.08,False),
        ([(-311.917,-201.941),(-308.474,-201.166),(-303.73,-200.006),
          (-298.22,-199.136),(-293.874,-198.097),(-291.471,-197.526)],1.056,1.148,False),
        ([(-288.816,-196.994),(-285.862,-196.64),(-279.19,-195.455),
          (-276.137,-195.147),ridge.point(.532,2.91),ridge.point(3.34,2.891),
          ridge.point(5.752,2.827),ridge.point(8.282,2.741)],.997,1.294,"wood"),
        ([(-315.744,-202.024),(-319.762,-203.176),(-322.06,-204.44),
          (-322.766,-206.27),(-322.891,-208.887),
          v.road(36.907,3.772),v.road(40.761,3.991),v.road(42.544,4.35)],1.104,1.217,False),
        ([v.road(t,3.97) for t in (67.131,71.7,79.4,88.6,101.6,109.82)],1.476,1.113,False),
        ([v.road(t,5.141) for t in (49.544,53.8,58.8,62.4,65.47)],.358,.751,True)]:
        hedge(c,s,key,coords,h,w,g,edge)
    # Soil first sampled with the P30 centre line. Updated geometry
    # and clearances are applied separately by siting.place.
    s.reserve.append(v.axis(legacy=True).buffer(6.947))
    return trees
