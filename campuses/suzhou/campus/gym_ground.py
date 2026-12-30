"""Forecourt between the street and the gym entrances. See notes/yanxi-01.md."""
from math import cos,sin
import numpy as np
import shapely as sh
from geometry import rect,ring
from terrain import fill
from gym_frame import ORIGIN,END,point
from gym_lane import cross,site,PAVE
from gym_shell import curtain


def slab(p):
    """Ground floor follows the red perimeter instead of the bounding box."""
    outline=[curtain(j-END,.032)[:2] for j in range(178)]
    body=sh.Polygon(outline).union(sh.box(23.,-52.12,29.86,52.12)).buffer(.58,quad_segs=3)
    assert body.is_valid
    fill(p,'walk',body,.021)
    p.path('base',list(body.exterior.coords),.027,.174,.021)


def back(a,b,inset=5.114):
    return [cross(y,inset) for y in np.linspace(a,b,1+round(abs(a-b)*3))]


def approach():
    # A curved leading edge estimated by intersecting the G06 road rays.
    outer=[(-60.85,-84.37),(-60.31,-83.31),(-59.58,-81.37),(-58.79,-79.81),
           (-57.88,-78.81),(-56.38,-77.661),(-54.6,-76.929),(-51.41,-76.336),
           (-45.22,-75.669),(-35.94,-74.743),(-29.02,-74.584),(-17.66,-74.12)]
    rim=[(-17.66,-62.06),(-22.76,-60.46),(-34.09,-60.49),(-37.2,-60.612),
         (-41.16,-59.33),(-45.04,-57.49),(-51.92,-53.42),(-55.86,-51.41)]
    foot=sh.Polygon(outer+rim+back(-50.,-85.01))
    assert foot.is_valid
    return foot


def frontage():
    # The wide end of the paver fan joins the west sidewalk, with two
    # narrower lobes leading round the island to the glass.
    foot=sh.Polygon(back(-22.5,22.5)+[
        (-61.3,21.29),(-58.8,19.53),(-55.79,17.1),(-53.1,16.57),(-51.68,12.78),
        (-51.68,-12.78),(-53.1,-16.57),(-55.79,-17.1),(-60.39,-20.69)])
    assert foot.is_valid
    return foot


def paving(p,foot,angle):
    # Rows of large pale panels and narrower strips, clipped at the lawn.
    import shapely.affinity as af
    fill(p,'step',foot,PAVE-.012)
    plan=af.rotate(foot,-angle,origin=(0.,0.),use_radians=True)
    x,y,X,Y=plan.bounds
    def vec(a,b):return a*cos(angle)-b*sin(angle),a*sin(angle)+b*cos(angle)
    for j in range(int((Y-y)/.672)+1):
        v=y+j*.672
        X0=x-1.022*(j%2)
        for i in range(int((X-X0)/2.044)+1):
            u=X0+i*2.044
            tile=[vec(a,b) for a,b in rect(u+1.022,v+.336,2.036,.664)]
            box=sh.Polygon(tile)
            tone='stone' if j%13 in (6,7) else 'walk' if (i+j)%7 else 'step'
            if foot.contains(box):
                p.poly(tone,[(*v,PAVE) for v in tile])
            elif box.intersects(foot):fill(p,tone,foot.intersection(box),PAVE)
    for a,b in zip(list(foot.exterior.coords),list(foot.exterior.coords)[1:]):
        p.wall('base',a,b,-.128,PAVE,.023)


def island(p,park):
    x,y=-61.48,-.501
    p.prism('step',ring(x,y,2.611,9.864,64),.004,.144)
    p.prism('steel',ring(x,y,2.544,9.767,64),.141,.171)
    p.prism('fern',ring(x,y,2.477,9.682,64),.166,.19)
    for sign in (-1,1):
        for j in range(2):
            park.local(p,'tree',x+.57*(-1)**j,y+sign*(2.86+3.45*j),.188,
                       .543*j,k=.718 if j else .62,conf=2,mode='sapling')
        for j in range(14):
            a=x+1.262*cos(j*2.7)
            b=y+sign*(.63+j*.603)
            park.local(p,'shrub',a,b,.174,.357*j,k=.732,conf=j%3,mode='spec')
    park.local(p,'tree',x-.728,y+.48,.19,.219,k=1.067,conf=4,mode='sapling')


def beds(p,park):
    for sign in (-1,1):
        # West wall. Leave room to walk along the opening and turn the
        # corner before the curved glass vestibule.
        band=[]
        for n in np.arange(12.5,45.1,.5):
            near=curtain(sign*n,0.,-.374)[:2]
            outer=curtain(sign*n,0.,-3.48-.746*cos(.61*n))[:2]
            band.append((near,outer))
        for row,col in zip(band,band[1:]):
            p.inclined('grass_dark',[*row,*col[::-1]],[.063]*4,.174)
        for j in range(54):
            n=12.99+j*.585
            x,y,_=curtain(sign*n,.0,-1.482-.712*sin(j*2.7))
            park.local(p,'shrub',x,y,.061,.328*j,k=.41+.135*cos(j/2),
                       conf=(j+2)%5,mode='spec' if j%3==0 else 1)
        for i,n in enumerate((14.9,18.26,22.01,26.42,31.824,37.91,42.26)):
            x,y,_=curtain(sign*n,0.,-2.839)
            park.local(p,'tree',x,y,.062,.137*i,k=.721+.131*cos(i*2.25),
                       conf=2 if i%2 else 1,mode='sapling')
            for k in (-1,1):
                p.tube('cedar',(x+.54*k,y-.352,.051),(x+.069*k,y,1.833),.042,n=6)
            p.tube('cedar',(x-.23,y+.586,.051),(x-.041,y+.085,1.811),.042,n=6)
    for k in range(17):
        x=-52.54+1.422*k
        y=-78.947+.093*k
        if -33.2<x<-25.:continue
        park.local(p,'shrub',x,y,-.102,.657*k,k=.596,conf=k%5,mode='spec')


def dropoff(s,park):
    p=s.site('06_sport','gym_lawn','文体中心 | 西廊绿岛与弧形铺装',*ORIGIN,tags=(30,))
    s.avoid(p,rect(-62.,0.,28.72,38.06))
    paving(p,approach(),.092)
    paving(p,frontage(),0.)
    island(p,park)
    beds(p,park)
    for sign in (-1,1):
        for i in range(15):
            x=-94.6+1.113*i
            y=sign*(9.731+3.249*sin(i*.319)+.24*i)
            park.local(p,'shrub',x,y,-.108,.721*i,k=.884,conf=i%5,mode='spec')
        for j in range(3):
            park.local(p,'tree',(-91.3,-85.34,-78.79)[j],sign*(12.53+3.714*j),-.104,
                       -.328*j,k=.882 if j==2 else 1.096,conf=j%3,mode='sapling')


def parking_shape(sign):
    # Both pairs of spaces follow M1/M2. Stall count and finish inferred.
    connector=-77. if sign<0 else 76.
    start,end=(-80.841,-26.18) if sign<0 else (29.16,79.831)
    extension=back(connector-3.784,connector+3.784,-5.107)
    spur=sh.Polygon([(-82.,connector-3.784),*extension,(-82.,connector+3.784)])
    return sh.box(-90.69,start,-78.398,end).union(spur),start,end


def parking(s):
    from gym_frame import street_views
    street_views(s)
    p=s.site('09_roads','gym_parking','砚溪路 | 侧向停车支路',*ORIGIN)
    counts=[]
    for sign in (-1,1):
        shape,a,b=parking_shape(sign)
        fill(p,'asphalt',shape,.034)
        for u,v in zip(list(shape.exterior.coords),list(shape.exterior.coords)[1:]):
            if min(u[0],v[0])>-75.5:continue
            p.wall('stone',u,v,-.125,.144,.162)
        n=int((b-a-9.)/2.664)
        counts.append(n)
        first=a+4.502 if sign<0 else b-4.502-n*2.664
        for j in range(n+1):
            y=first+2.664*j
            p.slab('line',-90.251,y-.049,-84.831,y+.049,.037,.047)
            if j==n:continue
            p.box('walk',-87.54,y+1.331,.037,5.259,2.479,.006)
            for k in range(6):
                p.slab('joint',-90.+k*.92,y+.066,-89.966+k*.92,y+2.58,.04,.042)
            for k in (-1,1):
                v=y+1.332+.704*k
                p.box('charcoal',-89.52,v,.111,.193,.587,.137)
                p.box('ochre',-89.523,v,.181,.191,.276,.013)
        p.wall('line',(-85.04,first),(-85.04,first+n*2.664),.037,.047,.084)
    s.meta['gym_lane']['parking_estimate']=counts


def relocate(s,park):
    """Keep the global street sampler unchanged. Move only conflicting props."""
    from terrain import GRADE
    from gym_lane import mouth
    strips=[parking_shape(sign)[0] for sign in (-1,1)]
    line=sh.LineString([cross(y) for y in np.linspace(-106.,81.,393)])
    road=sh.union_all([*strips,line.buffer(5.68),sh.Polygon(mouth(-1)+mouth(1)[::-1]),
                        approach(),frontage(),sh.box(-57.,-88.,-18.,-67.)]).buffer(.96)
    sh.prepare(road)
    moved={}
    reserve={-1:[],1:[]}
    for key,obj in park.kind.items():
        is_tree=key.startswith('leaf_') and key.endswith(('_l0','_l1'))
        small=key.startswith('shrub_') and not key.endswith('_close')
        if not (is_tree or small or key=='light' or key.startswith('person_')):continue
        for j,(u,v,z,a,k) in enumerate(obj.transforms):
            x,y=site(u,v)
            if not (-101.<x<-11. and -107.<y<87.):continue
            if key=='light' and x<-37.:
                X,Y=min([(-76.572,-51.68),(-48.18,-48.78),(-80.954,-17.94),
                         (-77.46,21.643),(-74.12,42.003),(-53.28,76.08)],
                         key=lambda q:abs(q[1]-y))
                z=GRADE
                label='lamps'
            elif is_tree and sh.contains_xy(road,x,y):
                sign=1 if y>=0 else -1
                slots=reserve[sign]
                points=[v for v in np.arange(21.,103.1,6.38) if v not in slots]
                v=min(points,key=lambda y0:abs(y0-abs(y)))
                slots.append(v)
                X,Y=-94.872+.471*cos(.53*v),sign*v
                z=GRADE-.012
                label='trees'
            elif small and z<0. and sh.contains_xy(road,x,y):
                X,Y=-92.337,y
                z=GRADE-.016
                label='shrubs'
            elif key.startswith('person_') and x<-57. and line.distance(sh.Point(x,y))<4.:
                X,Y=cross(y,4.441)
                z=.02
                label='pedestrians'
            else:continue
            obj.transforms[j]=(*point(X,Y,z),a,k)
            moved[label]=moved.get(label,0)+1
    s.meta['gym_lane']['transplants']=moved
    # Shrub and young street tree line along the parking island.
    bed=s.site('08_ground','gym_verge','砚溪路 | 泊位树带',*ORIGIN)
    for sign in (-1,1):
        for j in range(7):
            y=sign*(28.68+6.52*j)
            x,r=cross(y,-6.799)
            if x<-76.683:continue
            bed.cylinder('fern',x,r,GRADE-.035,GRADE+.044,1.081,14)
            park.local(bed,'tree',x,r,GRADE+.021,.513*j,k=.84+.079*cos(.431*j),
                       conf=j%3,mode='sapling')
            for k in (-1,1):
                park.local(bed,'shrub',x+.42*k,r+1.193*k,GRADE,.29*k,k=.63,conf=(j+1)%4,mode='spec')
    for x,y in [(-48.712,-82.84),(-46.83,-84.631),(-39.607,-80.25)]:
        park.local(bed,'tree',x,y,GRADE,.813*y,k=.793,conf=int(abs(x))%4,mode='sapling')
