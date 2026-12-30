"""North of the centenary pavilion, two stone runs and a shaded return."""
from math import atan2,hypot,pi
from random import Random
import numpy as np
from shapely import (orient_polygons,constrained_delaunay_triangles,STRtree,
                     get_parts)
from shapely.geometry import Polygon,LineString,Point
import ridge as r
from ribbons import lane


def bank(c,s,key):
    from scipy.spatial import cKDTree
    from scipy.ndimage import gaussian_filter
    from hillside import ground_grid
    p=c.part(key,"bank")
    # A small additive DEM. Fall smoothly away from the side of
    # each run, ending below the main terrain mesh.
    step=.248
    X=np.arange(-289.,-244.,step)
    Y=np.arange(-201.,-152.,step)
    x,y=np.meshgrid(X,Y)
    earth=ground_grid(s,x,y)
    samples=np.array(list(r.grade_samples()))
    d,j=cKDTree(samples[:,:2]).query(np.c_[x.ravel(),y.ravel()])
    d=d.reshape(x.shape)
    ref=samples[j,2].reshape(x.shape)
    def blend(t):
        v=np.clip(t,0.,1.)
        return v*v*(3.-2.*v)
    rise=gaussian_filter(ref,1.214)-.207-.021*d
    fade=blend((4.762-d)/4.136)*blend((x+285.15)/3.07)*blend((-158.19-y)/3.723)
    top=earth+np.maximum(0.,rise-earth)*fade-.046
    mask=top-earth>.001
    cells=mask[1:,1:]|mask[1:,:-1]|mask[:-1,1:]|mask[:-1,:-1]
    a,b=np.nonzero(cells)
    q=a*len(X)+b
    used,order=np.unique(q[:,None]+[0,1,len(X)+1,len(X)],return_inverse=True)
    p.add(np.c_[x.ravel()[used],y.ravel()[used],top.ravel()[used]].tolist(),
          order.reshape(-1,4).tolist(),"turf2")
    s.wood_grid=dict(x=float(X[0]),y=float(Y[0]),step=step,w=len(X),h=len(Y),
             dz=np.rint(np.maximum(top-earth,0.)*1000).astype(int).ravel().tolist())
    s.wood_surface=X,Y,top


def soil(s,x,y):
    X,Y,q=s.wood_surface
    z=s.z(x,y)
    if not (X[0]<=x<X[-1] and Y[0]<=y<Y[-1]):return z
    a,b=(x-X[0])/(X[1]-X[0]),(y-Y[0])/(Y[1]-Y[0])
    i,j=int(a),int(b)
    u,v=a-i,b-j
    return max(z,float(q[j,i]*(1-max(u,v))+q[j,i+1]*max(u-v,0)+
                       q[j+1,i]*max(v-u,0)+q[j+1,i+1]*min(u,v)))


def thicket(c,s,key):
    from arbor import spray,direction
    from hillside import bed
    from math import sin,cos
    rng=Random(2015)
    forms=[]
    for i in (0,1,4):
        p=c.part(key,"understory"+str(i))
        for k in range(13):
            az=k*2.399
            u,v,w=direction(az,(k+.5)/13.)
            pt=(u*.7,v*.74,.292+w*.537)
            col=rng.randint(0,2)
            p.oval(*pt,.471,.461,.337,f"leaf{i}_{col}",6,3,rng,.451)
            for j in range(7):
                a=az+(j-3)*.722
                start=(pt[0]+cos(a)*.31,pt[1]+sin(a)*.314,pt[2]+rng.uniform(-.047,.31))
                spray(p,rng,start,a,col+1,i,.175)
        forms.append(p)
    # Leave the white light unobstructed and give both footways clearance.
    line=LineString(r.walks()[0][-1])
    lamp=Point(r.point(1.837,2.326))
    for j in range(254):
        t=rng.uniform(2.7,line.length-6.54)
        pos=line.interpolate(t)
        f=line.interpolate(t+.41)
        ax=atan2(f.y-pos.y,f.x-pos.x)
        direction0=rng.choice([-1,1])
        off=rng.uniform(2.977,7.131)
        x,y=pos.x-direction0*off*sin(ax),pos.y+direction0*off*cos(ax)
        pt=Point(x,y)
        if line.distance(pt)<2.981 or pt.distance(lamp)<.893:continue
        if y<-195.62 and x<-284.:continue
        if -283.43<x<-266.4 and y<r.Y+.84*(x-r.X) and off<3.71:continue
        height=max(soil(s,x,y),bed(s,x,y))
        scale=min((off-1.713)*.626,rng.uniform(.679,1.673))
        c.instance(forms[rng.choices((0,1,2),weights=(4,1,3))[0]],x,y,height-.115,ax,scale)


def flights(c,key):
    p=c.part(key,"flight")
    q=c.part(key,"joints",1)
    w=r.WIDE/2
    rng=Random(2309)
    for x,y,z,a,rise,treads,_ in r.FLIGHTS:
        with p.at(x,y,z,-a),q.at(x,y,z,-a):
            profile=[(-.037,-.002),(0.,-.002)]
            u=0.
            for j,d in enumerate(treads):
                h=(j+1)*rise
                profile.extend(((u,h),(u+d,h)))
                # Panels over the continuous stone core, irregular dark
                # joints and a worn lighter edge on the exposed side.
                split=rng.uniform(-.372,.418)
                for lo,hi in ((-w,split-.006),(split+.006,w)):
                    q.top((lo+hi)*.5,u+d*.5,h+.002,hi-lo,d-.019,
                          rng.choice(("flag_grey","flag_light","flag0","granite","flag1")))
                q.box(0,u+d-.011,h-.014,w*2+.004,.031,.035,"flag_hint")
                for t in (.037,.066):
                    q.top(0,u+d-t,h+.003,2*w-.057,.007,"joint")
                u+=d
            profile.extend(((u,len(treads)*rise-.872),(-.037,-.893)))
            # Triangulate the side walls once, reversing the outward side.
            cap=orient_polygons(Polygon(profile),exterior_cw=True)
            edge=list(cap.exterior.coords)[:-1]
            n=len(edge)
            vertices=[(b,t,h) for b in (-w,w) for t,h in edge]
            faces=[]
            for poly in get_parts(constrained_delaunay_triangles(cap)):
                rim=orient_polygons(poly,exterior_cw=True).exterior.coords
                left=[edge.index(v) for v in list(rim)[:-1]]
                faces.extend((left,[j+n for j in left[::-1]]))
            for i in range(n):
                j=(i+1)%n
                faces.append((j,i,i+n,j+n))
            p.add(vertices,faces,"flag_grey")


def decks(c,s,key):
    p=c.part(key,"walk")
    d=c.part(key,"tooled",1)
    for name in r.DECKS:
        pts,w=r.strip(name)
        verts=[]
        faces=[]
        for j,((x,y,z),(a,b)) in enumerate(zip(pts,w)):
            verts.extend([(x+side*a,y+side*b,z-h) for h in (0.,.937) for side in (-1,1)])
            if j:
                k=(j-1)*4
                faces.extend([(k,k+1,k+5,k+4),(k+2,k+6,k+7,k+3),
                              (k,k+4,k+6,k+2),(k+1,k+3,k+7,k+5)])
            if name!="turn" and j and j%8==4:
                u,v=pts[j-1,:2]-[x,y]
                dx,dy=np.array((u,v))*.019/hypot(u,v)
                d.panel([(x-a+dx,y-b+dy,z+.002),(x+a+dx,y+b+dy,z+.002),
                         (x+a,y+b,z+.002),(x-a,y-b,z+.002)],"joint")
        k=(len(pts)-1)*4
        faces.extend([(0,2,3,1),(k,k+1,k+3,k+2)])
        p.add(verts,faces,"service" if name!="rest" else "flag1")
    lane(s,"林下石阶（东端推定）",
         LineString([p[:2] for k in r.DECKS for p in r.strip(k)[0]]),r.WIDE)


def lamp(c,s,key):
    p=c.part(key,"light")
    x,y=r.point(1.837,2.326)
    z=soil(s,x,y)
    with p.at(x,y,z,-r.AZ):
        p.frustum(0,0,-.432,.071,.045,3.96,"porcelain",9)
        p.cyl(0,0,-.184,.107,.394,"metal",8)
        p.tube((0,0,3.331),(-.42,0,3.591),.039,"porcelain",7)
        p.box(-.389,0,3.581,.512,.316,.102,"white")
        p.oval(-.438,0,3.546,.179,.127,.058,"beam",9,4)
    c.obstacle(key,x,y,.231,.231,z-.61,4.18)


def trees(c,s,key,canopy):
    import backcourt
    from hillside import bed
    from landscape import broadleaf
    rng=Random(20080402)
    region=Polygon([(-286.,-217.),(-266.,-249.),(-221.,-224.),(-218.,-169.),
                    (-240.,-166.),(-264.,-159.),(-270.,-171.),(-287.,-179.),
                    (-319.,-187.),(-319.,-196.),(-285.2,-190.6)])
    edge=STRtree(s.reserve)
    # Explicit trees cast shade across the bollards and stair landings.
    # Keep the pre-existing avenue, stone plinth and path clearings.
    fields=[(-280.916,-188.425),(-275.588,-184.496),(-277.467,-199.69),
            (-272.986,-195.869),(-267.012,-189.171),(-269.967,-182.069),
            (-266.212,-174.794),(-259.744,-175.73),(-261.893,-185.451),
            (-254.867,-169.41),(-256.333,-161.478),(-287.761,-188.893),
            (-296.575,-191.843),(-301.139,-191.869),(-309.753,-195.116)]
    courtyard=backcourt.footprint().buffer(1.149)
    line=LineString(r.walks()[0][-1])
    spare=[]
    for i in (0,1,4):
        p=c.part(key,"crown"+str(i))
        broadleaf(p,Random(2409+i),i,i==1,False)
        spare.append(p)
    for i in range(1003):
        x=rng.uniform(-319.,-218.)
        y=rng.uniform(-242.,-159.)
        point=Point(x,y)
        if not region.contains(point) or len(edge.query(point,predicate="intersects")):continue
        if min(hypot(x-a,y-b) for a,b in fields)>rng.uniform(4.17,5.559):fields.append((x,y))
    # The specific trunk positions here are simulated. Capped crown
    # scale near foot traffic limits low branches on a cut slope.
    for i,(x,y) in enumerate(fields):
        distance=line.distance(Point(x,y))
        if distance<2.36 or (distance<5.246 and -278.<x<-268.):continue
        z=max(soil(s,x,y),bed(s,x,y))
        close=distance<9.41 or i<15
        meshes=canopy if close else spare
        size=rng.uniform(.966,1.357) if close else rng.uniform(1.038,1.63)
        # 2_r has a narrow crown opening in front of the stair.
        # Keep the tree count and the clearance test independent.
        if -282.41<x<-279.9 and -197.47<y<-186.7:
            if y<-193.:
                y-=1.982
                size=.922
            else:
                y+=1.83
                size=.872
            z=max(soil(s,x,y),bed(s,x,y))
        variant=i%3
        if -277.<x<-274. and -185.51<y<-183.21:size=.856
        if -288.<x<-287. and -189.3<y<-188.41:
            size=.969
            variant=0
        turn=rng.random()*2*pi
        if courtyard.contains(Point(x,y)):continue
        c.instance(meshes[variant],x,y,z-.05,turn,size)
        c.obstacle(key,x,y,.396*size,.396*size,z-.167,3.51*size)
    s.reserve.append(region)


def build(c,s,verge):
    key=c.group("woodway","百年亭北径 · 林下双段石阶","prop",
                "VR 2_r / 2-08_b · 东端树下路径推定",r.point(6.5))
    from century_road import plants
    bank(c,s,key)
    canopy=plants(c,s,verge)
    flights(c,key)
    decks(c,s,key)
    lamp(c,s,key)
    trees(c,s,key,canopy)
    thicket(c,s,key)
    c.camera("HillsideWoodHead","隔离桩西侧 · 向林下",
             (-284.03,-193.614,9.192),(*r.point(4.417),7.169),24.46)
    c.camera("HillsideWoodTop","林阶 · 上口",
             (-276.714,-192.246,9.189),(*r.point(6.6),5.808),22.38)
    c.camera("HillsideWoodFoot","林阶 · 下口回望",
             (*r.point(14.74),5.189),(*r.point(.45),7.144),21.317)
    c.camera("HillsideWoodAir","林阶 · 斜向定位",
             (-303.267,-198.584,33.515),(*r.point(6.66),5.437),48.12)
    c.camera("HillsideWoodEast","林阶 · 估计转折点",
             (-260.228,-169.498,4.755),(-263.27,-177.259,4.343),23.111)
    import orchard
    x,y,z=orchard.GARDEN[:3]
    c.camera("HillsideWoodSurvey","2 号上空 · 林阶留隙复核",
             (x,-y,z),(*r.point(6.44),r.HALF),136.)
