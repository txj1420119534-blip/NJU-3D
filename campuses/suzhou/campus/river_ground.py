"""A28/A29 and the lawn in G08, G15, A14. Local x,y in metres.

The small grade break is below the precision of the regional terrain model.
The adjusted road connects into OSM way 1596831414. Derived alignments under
ODbL 1.0, © OpenStreetMap contributors. See survey/NOTICE.txt.
"""
from math import hypot,cos,sin,pi
from random import Random
import numpy as np
import shapely as sh

from geometry import wing,AXIS,rotate
from terrain import chaikin,fill,GRADE

# Planting is generated from a stable set of station lines, then the trees
# and street lamps at the new curve are placed from the photographic marks.
BEND=[(69.262,-33.84),(68.911,-24.46),(67.018,-18.83),(63.992,-14.286),
      (55.118,-6.343),(44.093,1.549),(36.98,8.072),(33.492,14.296),
      (32.373,20.885),(32.163,34.08),(31.964,49.86),(31.968,64.193),
      (32.132,76.236),(33.428,94.372),(35.059,105.83),(37.917,118.72)]
LAMPS=[(60.78,-6.81,4.294),(49.43,-6.02,4.396),(31.48,10.621,4.493)]


def realign(path,d,A,N):
    """Preserve existing stations and tangents outside the study interval."""
    from shapely.ops import substring
    from transport import station_points
    east=A[:,0]*cos(AXIS)+A[:,1]*sin(AXIS)
    north=A[:,1]*cos(AXIS)-A[:,0]*sin(AXIS)
    def closest(x,y):
        return int(np.argmin(np.hypot(east-x,north-y)))
    a,b=closest(69.37,-44.81),closest(38.26,130.43)
    assert 0<a<b<len(A)-1 and np.max(abs(north[[a,b]]-[-44.81,130.43]))<2
    guide=chaikin([tuple(A[a]),*[wing(x,y) for x,y in BEND],tuple(A[b])],3)
    line,depth,points,normals=station_points(guide,1.171)
    pre=substring(path,0.,d[a])
    post=substring(path,d[b],path.length)
    path=sh.LineString([*pre.coords,*guide[1:-1],*post.coords])
    d=np.r_[d[:a],d[a]+depth,d[b+1:]-d[b]+d[a]+line.length]
    A=np.vstack([A[:a],points,A[b+1:]])
    N=np.vstack([N[:a],normals,N[b+1:]])
    assert len(d)==len(A)==len(N) and np.min(np.diff(d))>1.
    assert abs(d[-1]-path.length)<.001
    return path,d,A,N,(a,a+len(points)-1)


def road_profile(A,span,grade,curb):
    """Near the gate the asphalt gives way to flush, pedestrian paving."""
    start,end=span
    north=A[:,1]*cos(AXIS)-A[:,0]*sin(AXIS)
    keep=np.arange(len(north))
    active=(keep>=start)&(keep<=end)
    paving=active&(north>=12.35)&(north<101.73)
    up=np.clip(np.minimum(north+5.,122.-north)/10.,0.,1.)*active
    # Both edges meet the gate apron (+.008) and forecourt (-.011).
    # Allow for the forward rise limit of the wheelchair model too.
    road=np.full(len(north),grade)+up*(.010-GRADE-grade)
    transition=np.clip(np.minimum(north-4.9,110.-north)/5.33,0.,1.)*active
    # Keep the two cuts for the transverse footpaths flush on both sides.
    a,b=(np.argmin(np.linalg.norm(A-wing(x,y),axis=1)) for x,y in ((55.118,-6.343),(44.093,1.549)))
    cuts=np.minimum(np.linalg.norm(A-A[a],axis=1),np.linalg.norm(A-A[b],axis=1))
    edge=(curb-(curb-.003)*transition)*np.where(active,np.clip((cuts-2.13)/1.21,.084,1.),1.)
    return road,edge,paving,active


# Profiles for the top, intermediate and lowest coping. The first leg runs
# back across BOTH viewing directions. The far side turns back to the river.
RIM=[
 [(69.803,-8.329),(66.046,-3.102),(61.151,2.26),(52.986,9.293),
  (48.354,12.581),(46.463,15.816),(47.055,18.435),(49.394,21.746),
  (52.979,24.449),(54.792,28.71),(56.154,33.776),(62.142,34.647),
  (65.926,31.434),(70.021,19.199),(74.499,4.22),(74.424,-6.388),
  (72.373,-9.821)],
 [(69.324,-4.079),(65.38,0.173),(60.048,5.675),(54.677,9.802),
  (52.636,12.648),(51.133,15.692),(52.43,18.424),(57.147,21.796),
  (58.525,24.862),(58.812,29.062),(62.526,30.558),(65.061,26.162),
  (67.712,18.499),(72.417,4.672),(72.369,-2.619),(70.723,-4.433)],
 [(68.399,0.672),(66.871,2.111),(64.551,4.423),(62.083,6.835),
  (55.072,11.908),(54.315,14.089),(53.967,16.317),(55.027,18.493),
  (58.659,20.743),(59.646,22.229),(60.564,26.51),(63.461,26.566),
  (65.415,20.983),(68.468,12.438),(71.213,3.741),(70.221,0.319)],
]
TOP=(-0.044, -0.289, -0.502)
SOD=(GRADE,-.306,-.528,-.729)


def borders():
    curves=[sh.Polygon(chaikin(loop,4,closed=True)) for loop in RIM]
    assert all(s.is_valid for s in curves)
    for outer,inner in zip(curves,curves[1:]):
        assert outer.contains(inner) and outer.exterior.distance(inner)>.666
    return curves


def footprint():
    return sh.Polygon([wing(*q) for q in borders()[0].exterior.coords])


def transverse(a,t):
    return (50.+.6465*a-.7629*t,6.+.7629*a+.6465*t)


# The short luminous slots beside the stepping stones. Their axes differ
# across the return. The three lower marks are separate from the street poles.
SLOTS=[
    (64.492,-2.625,-.681),(61.904,1.829,-.681),(63.412,3.038,-.681),
    (54.755,8.294,-.635),(54.678,10.517,-.653),
    (46.788,19.295,-.619),(52.132,20.117,-.881),(54.136,18.973,-.882)]


def edging(rim):
    """Parallel edges meeting on the planar bisector at each shared vertex."""
    v=np.diff(rim,axis=0)
    normals=v[:,::-1]*[-1.,1.]/np.linalg.norm(v,axis=1)[:,None]
    halves=normals+np.roll(normals,1,axis=0)
    corner=halves/(halves*normals).sum(1)[:,None]
    return np.vstack([corner,corner[0]])


def waterline(s):
    m=s.part('08_land','lawn_terraces','东北草坪 | 三层草阶与压顶',theta=AXIS)
    k=s.part('10_places','lawn_coping','东北草坪 | 嵌灯、铺石与砖缝',level=1,theta=AXIS)
    plans=borders()
    surfaces=[]
    for i,shape in enumerate(plans):
        top=TOP[i]
        grass=shape.difference(plans[i+1]) if i<2 else shape
        z=SOD[i+1]
        surfaces.append(grass)
        fill(m,'lawn' if i%2==0 else 'moss',grass,z)
        rim=list(shape.exterior.coords)
        corner=edging(rim)
        for j,(a,b) in enumerate(zip(rim,rim[1:])):
            length=hypot(b[0]-a[0],b[1]-a[1])
            for finish,half,lo,hi in (('base' if j%5 else 'stone',.147,z-.096,top-.05),
                                      ('step' if j%7 else 'limestone',.173,top-.057,top)):
                u,v=corner[j:j+2]*half
                m.inclined(finish,[a-u,b-v,b+v,a+u],[hi]*4,hi-lo)
            if j%3==1:
                u=(.5*(a[0]+b[0]),.5*(a[1]+b[1]))
                k.wall('stone',u,b,top-.004,top+.001,.336,-length*.5+.008)
            if j%27==6 and length>.06:
                # Embedded guide lights on the inward face of each riser.
                u,v=np.subtract(b,a)/length
                side=1 if shape.exterior.is_ccw else -1
                p=(a[0]-v*.149*side,a[1]+u*.149*side,z+.094)
                k.tube('iron',p,(p[0]-v*.012*side,p[1]+u*.012*side,p[2]),.041,n=10)
                k.tube('light',p,(p[0]-v*.02*side,p[1]+u*.02*side,p[2]),.017,n=10)
    # Three bands of flat stepping stones. The last turns at the crescent.
    # The paths are deliberately interrupted by each actual stone riser.
    slabs=[]
    for x0,y0,dx,dy in [(*transverse(3.019,t),.6465,.7629) for t in (-13.553,-3.562)]+[
                        (51.268,25.486,.6,-.8)]:
        for i,surface in enumerate(surfaces[:2]):
            for j in range(23):
                x,y=x0+j*.361*dx,y0+j*.361*dy
                corners=[(x+dx*r-dy*d,y+dy*r+dx*d) for r,d in
                         ((-.144,-.685),(.144,-.685),(.144,.685),(-.144,.685))]
                if not surface.buffer(-.186).contains(sh.Polygon(corners)):continue
                m.inclined('walk' if j%3 else 'step',corners,[SOD[i+1]+.031]*4,.094)
                slabs.append([x,y,SOD[i+1]+.031])
    lamps=[]
    for x,y,ang in SLOTS:
        pt=sh.Point(x,y)
        z=SOD[sum(p.contains(pt) for p in plans)]
        assert min(p.exterior.distance(pt) for p in plans)>.292
        m.box('stone',x,y,z-.04,.182,.158,.137,ang)
        for h in (.047,.413):
            k.box('steel',x,y,z+h,.16,.108,.045,ang)
        for side in (-1,1):
            u=x+side*.062*cos(ang)
            v=y+side*.062*sin(ang)
            k.box('steel',u,v,z+.232,.036,.108,.352,ang)
            k.box('light',u-side*.02*cos(ang),v-side*.02*sin(ang),z+.227,.006,.109,.321,ang)
        k.box('light',x,y,z+.39,.102,.107,.015,ang)
        lamps.append([x,y,z])
    # A curled border seen in plan on the north side of the lawn.
    curl=chaikin([(53.46,24.518),(53.272,31.574),(48.765,33.134),(43.234,32.184),
                  (40.401,28.721),(42.463,24.126),(46.241,22.122),
                  (49.886,24.038),(49.631,27.964),(46.454,28.842),
                  (44.608,27.129),(45.873,25.559)],3)
    m.path('step',curl,.487,.227,.087)
    m.path('base',curl,.532,.116,.004)
    s.meta['lawn_terraces']=dict(top_m=TOP,grass_m=SOD,lamp_xyz=lamps,
                                slab_xyz=slabs,areas=[round(g.area,3) for g in surfaces])


def reset_grove(s,park):
    """Keep stochastic placements in the other districts bit-for-bit stable."""
    removals={}
    for key,p in park.kind.items():
        if key.startswith('leaf_') and key.endswith(('_l0','_l1')):kind='tree'
        elif key.startswith('shrub_'):kind='shrub'
        elif key.startswith('person_'):kind='human'
        elif key=='light':kind=key
        else:continue
        def remove(t):
            x,y=rotate(*t[:2],-AXIS)
            if 28.11<x<75.1 and -21.73<y<34.11:return True
            if 59.53<x<63.25 and -76.<y<-21.73 and kind in ('tree','shrub'):return True
            return False
        before=len(p.transforms)
        p.transforms[:]=[t for t in p.transforms if not remove(t)]
        count=before-len(p.transforms)
        if count:
            assert p.transforms,key
            park.count[kind]-=count
            removals[kind]=removals.get(kind,0)+count
    s.meta['river_grove_replaced']=removals


def garden(s,m,park):
    """Open, staked crowns, backed by planted strips along the curtain wall."""
    rng=Random(3837)
    curves=borders()
    def plant(i,x,y,scale):
        t=sh.Point(x,y)
        level=sum(p.contains(t) for p in curves)
        z=SOD[level] if level else GRADE
        angle=rng.uniform(0,2*pi)
        park.local(m,'tree',x,y,z,angle,k=scale,mode='shore',conf=(1,0,2,3,4)[i%5])
        m.cylinder('earth',x,y,z-.093,z+.017,.416*scale,14)
        m.cylinder('teak',x+.087*scale,y+.041*scale,z+1.523*scale,z+1.731*scale,
                   .123*scale,9)
        for j in range(3):
            a=angle+j*2*pi/3
            u=x+.813*cos(a)*scale
            v=y+.813*sin(a)*scale
            height=SOD[sum(p.contains(sh.Point(u,v)) for p in curves)]
            m.tube('oak',(u,v,height-.138),(x+.086*scale,y+.046*scale,z+1.712*scale),.038,.033,6)
        if i%2:
            m.cylinder('iron',x+.482,y+.182,z-.057,z+.209,.096,8)
            m.cylinder('light',x+.482,y+.182,z+.209,z+.22,.086,8)
    for i,(x,y,size) in enumerate([
            (53.77,12.775,1.015),(68.746,-.174,1.106),(51.56,11.36,.847),
            (45.443,19.265,.816),(65.764,28.598,.746),(37.818,23.364,.861),
            (41.165,17.971,.778),(74.693,-8.89,.811),(57.587,-18.556,.633),
            (55.126,-18.21,.725),(51.363,-18.831,.694),(46.813,-17.916,.548),
            (42.242,-18.352,.745),(38.961,-18.611,.643),(35.329,-18.118,.817),
            (32.194,-4.237,.776),(33.757,-10.575,.945),(38.138,-11.343,.719),
            (42.386,-10.097,.777),(28.843,1.06,.834),(28.446,8.743,.933),
            (23.28,10.206,.838),(16.47,10.118,.962),(10.11,10.055,.886),
            (-10.23,9.78,.949),(60.646,-16.399,.656)]):
        plant(i,x,y,size)
    for base in (38.682,52.291):
        for j in range(5):
            park.local(m,'shrub',base+j*1.436,-19.744,-.069,j+.11,k=.847,conf=j%3,mode='spec')
    # A fine-grained, tied bamboo screen alongside the clear eastern wall.
    m.slab('fern',28.047,-13.444,29.734,-1.333,-.146,.032)
    for n in range(95):
        x=rng.uniform(28.198,29.537)
        y=rng.uniform(-13.367,-1.539)
        height=rng.uniform(4.082,6.397)
        X,Y=x+rng.uniform(-.489,.57),y+rng.uniform(-.568,.557)
        m.tube('flax' if n%2 else 'box',(x,y,.02),(X,Y,height),.029,.014,5)
        for _ in range(6):
            t=rng.uniform(.439,1.016)
            u,v,h=x+t*(X-x),y+t*(Y-y),height*t
            a=rng.uniform(0,2*pi)
            c,d=.491*cos(a),.491*sin(a)
            m.poly('gan' if n%3 else 'linden',[(u,v,h),(u+.44*c-.163*d,v+.44*d+.163*c,h+.106),
                   (u+c,v+d,h-.086),(u+.46*c+.163*d,v+.46*d-.163*c,h+.094)])
    for x in (28.07,29.663):
        m.box('teak',x,-7.39,1.572,.063,12.186,.058)
        for j in range(5):
            m.box('bark',x,-1.619-j*2.902,.837,.093,.088,1.67)


def doorstep(s,m,k):
    """Path from the porch around the small grove to the service entry."""
    def raised(polygon,finish,top):
        fill(m,finish,polygon,top)
        for shape in sh.get_parts(sh.orient_polygons(polygon)):
            for ring in (shape.exterior,*shape.interiors):
                a=list(ring.coords)
                for p,q in zip(a,a[1:]):
                    if hypot(q[0]-p[0],q[1]-p[1])>.0001:
                        m.poly('base',[(*p,-.139),(*q,-.139),(*q,top),(*p,top)])
    path=chaikin([(28.018,2.17),(30.065,2.17),(30.878,1.48),
                  (30.886,-11.97),(31.886,-14.519),(34.351,-15.348),
                  (48.98,-15.342),(50.008,-14.083),(54.414,-7.622)],3)
    shape=sh.LineString(path).buffer(1.123,quad_segs=5)
    strip=sh.LineString([(49.103,-15.434),(49.103,-13.012),(53.793,-7.89)]).buffer(1.43,quad_segs=5)
    west=sh.LineString([(27.143,-15.231),(34.674,-15.239)]).buffer(.971,quad_segs=5)
    guide=sh.LineString([r[:2] for r in s.meta['lawn_road']['nodes']])
    drive=guide.buffer(4.563)
    paths=[shape,strip,west]
    for a,b in (((49.114,-15.36),(54.998,-6.482)),((29.418,2.168),(36.563,-.425)),
                ((36.563,-.425),(41.023,-2.68)),((41.023,-2.68),(44.199,1.69))):
        paths.append(sh.LineString([a,b]).buffer(1.367,quad_segs=4))
    pad=sh.union_all(paths).difference(drive)
    raised(pad,'walk',.017)
    m.slab('stone',28.154,1.157,31.081,3.311,-.148,.011)
    m.slab('step',26.497,5.988,30.107,12.463,-.129,.012)
    m.slab('lawn',5.231,6.11,20.042,12.461,-.135,.019)
    m.slab('lawn',23.681,6.11,26.311,12.461,-.135,.019)
    m.slab('step',20.042,5.968,23.681,12.465,-.146,.016)
    m.slab('step',19.614,12.462,30.922,15.149,-.146,.014)
    m.slab('lawn',-16.253,6.069,-5.255,12.461,-.132,.018)
    for x,X in ((-15.902,-5.423),(5.437,19.612),(24.033,26.227)):
        m.slab('fern',x,5.165,X,6.193,-.086,.134)
        m.slab('box',x+.022,5.371,X-.027,5.973,.094,.306)
    for j in range(7):
        for x in (28.601,30.68):
            k.box('base',x,6.236+j*1.211,.012,.027,1.204,.018)
    # The roadside grass ends before the viewing lawn. Two approaches to
    # the stepping stones meet the same curved sidewalk.
    for a,b in (((54.998,-6.482),(61.872,1.733)),((44.199,1.69),(50.163,8.934))):
        apron=sh.LineString([a,b]).buffer(1.369,cap_style='flat').difference(drive)
        raised(apron.difference(borders()[0].buffer(.162)),'step',-.019)
    for x,y,w,d in ((32.186,-2.271,1.644,1.583),(39.51,-12.296,1.708,.997)):
        m.box('stone',x,y,.324,w,d,.833)
        k.box('slate',x,y,.747,w+.025,d+.027,.044)
        for j in range(3):k.box('ivory',x,y,.164+j*.173,w+.065,d+.052,.035)


def build(s,t,park,net,plant):
    waterline(s)
    m=s.part('08_land','lawn_walk','北侧草坪 | 东北转角与入园步道',theta=AXIS)
    k=s.part('10_places','lawn_light','北侧草坪 | 灯与分缝',theta=AXIS,level=1)
    doorstep(s,m,k)
    # The second mark falls on the widened carriageway. Shift its curb
    # position slightly, recording observed and installed points separately.
    lamp_pos=[]
    path=next(row[1] for row in net.routes if row[0]=='east_loop')
    for i,(u,v,h) in enumerate(LAMPS):
        x,y=(u,v) if i!=1 else (u-.337,v-.466)
        a=(-2.303,.892,-.424)[i]
        z=(0.011,.006,.025)[i]
        k.box('steel',x,y,(z+h)/2,.193,.134,h-z,a)
        k.box('slate',x,y,z+.052,.221,.196,.146,a)
        k.box('alum',x+.489*cos(a),y+.489*sin(a),h-.007,1.117,.147,.116,a)
        k.box('light',x+.712*cos(a),y+.712*sin(a),h-.084,.556,.116,.038,a)
        lamp_pos.append([x,y,z,h,path.distance(sh.Point(wing(x,y)))])
    s.meta['river_lamps']=lamp_pos
    if plant:
        reset_grove(s,park)
        garden(s,k,park)
    assert footprint().distance(t.all_water)>2.99
    from link_frame import point
    for key,label,p,q,lens in [
            ('Bowl','北山墙 · 由下沉草坪回望',(66.002,9.163,.901),(45.438,-10.782,4.862),19.439),
            ('BowlEast','东北草坪 · 东望水岸',(43.692,14.021,1.634),(66.481,9.316,-.364),22.459),
            ('BowlHill','东北草坪 · 层阶转折',(66.687,13.892,.904),(53.671,16.479,.378),23.2),
            ('BowlLight','东北草坪 · 嵌灯与踏石',(61.64,10.723,.632),(54.681,8.363,.016),18.742),
            ('BowlAir','东门 · 环路转弯',(83.94,9.768,64.295),(48.834,6.272,.173),27.117),
            ('BowlRoad','东门 · 沿河慢行',(65.103,-29.423,1.671),(51.841,-2.119,1.847),24.305)]:
        s.camera(key,label,point(*p),point(*q),lens)
