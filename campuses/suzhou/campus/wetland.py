"""Kuixing Lake. Low ground, narrow channels, reeds and deck approach.

All planting densities, access details and heights are design estimates.
The multi-date spectral check is in survey/kuifit.py. No imagery is loaded.
"""
from math import sin,cos,pi,atan2
import random
import numpy as np
import shapely as sh

from geometry import GRID,SCALE,uv,mapxy,rotate,ccw
from terrain import GRADE,LAKE,polygons
from wetland_frame import openings


def bands(part,basin,width,z,Z,mat):
    """A sloping band triangulated against its inside and outside edges."""
    edge=basin.boundary
    inner=basin.buffer(-width,quad_segs=2)
    for ring in polygons(basin.difference(inner)):
        for f in sh.constrained_delaunay_triangles(ring).geoms:
            if f.area<.000015:continue
            a=ccw(list(f.exterior.coords)[:3])
            part.poly(mat,[(x,y,z if edge.distance(sh.Point(x,y))<.0001 else Z) for x,y in a])
    return inner


def clumps(basin):
    return basin.buffer(-2.45,quad_segs=3).difference(openings(basin)).buffer(-.21).buffer(.21,quad_segs=2)


def waterline(s,basin,level):
    from terrain import fill
    bank=s.part('08_land','kui_bank','魁星湖 | 草坡和芦滩',tags=(53,))
    c=bands(bank,basin,.863,GRADE+.005,-.251,'moss')
    c=bands(bank,c,.957,-.251,-.618,'fern')
    bands(bank,c,.421,-.618,level-.118,'earth')
    beds=clumps(basin)
    top=bands(bank,beds,.826,level-.119,level+.109,'grass_dark')
    fill(bank,'woods',top,level+.109)
    # Surface areas, not estimates of a legal shoreline or surveyed water level.
    s.meta['kuixing']=dict(footprint=basin.area,open_guide=openings(basin).area,
                    reeds=beds.area,edge=basin.length,grade=level)
    return bank


def spur(s,net):
    """Run a continuously supported access path to the OSM hillside walk."""
    from transport import station_points
    from terrain import chaikin
    stage=s.site('09_roads','wet_approach','魁星湖 | 亲水台接坡',1073.,922.,tags=(53,))
    origin=mapxy(1073.,922.)
    way=next(p for key,p,*_ in net.routes if key=='east_wood')
    d=way.project(sh.Point(mapxy(1105.,922.)))
    def local(X,Y):
        return rotate(X-origin[0],Y-origin[1],-GRID)
    loc=local(*way.interpolate(d).coords[0])
    a=[(13.847,0.),(17.24,.0),(24.11,-1.621),(30.6,-2.44),loc]
    path,dist,A,N=station_points(chaikin(a,3),1.251)
    grade=GRADE+.063+.059*np.clip(1.-dist/3.411,0.,1.)
    for j in range(len(A)-1):
        for mat,u,v,t in [('gravel',-1.414,1.414,0.),('stone',-1.611,-1.414,.01),
                           ('stone',1.414,1.611,.01)]:
            p=[A[i]+k*N[i] for k,i in [(u,j),(u,j+1),(v,j+1),(v,j)]]
            x,y=grade[j:j+2]+t
            stage.inclined(mat,p,[x,y,y,x],.202)
        if j>1 and j<len(A)-4:
            u=A[j]+1.44*N[j]
            v=A[j]-1.44*N[j]
            stage.beam('joint',(*u,grade[j]-.004),(*v,grade[j]-.004),.015,.011)
        if j in (3,10,15):
            for k in (-1,1):
                x,y=A[j]+k*N[j]*1.977
                stage.box('slate',x,y,.274,.139,.152,.824)
                stage.box('light',x,y,.631,.144,.158,.061)
                stage.box('iron',x,y,.696,.173,.178,.044)
    def global_xy(xy):return np.add(origin,rotate(*xy,GRID))
    trace=sh.LineString([global_xy(q) for q in A])
    def road(x):
        return (*local(*way.interpolate(d+x).coords[0]),GRADE+.066)
    s.meta['kuixing'].update(link=[[*q,float(h)] for q,h in zip(A,grade)],
                  approach=[[road(i*sign) for i in np.arange(1.,27.5,.75)] for sign in (-1.,1.)],
                  length=path.length)
    return trace


def plant(s,t,park,net,trace):
    """Plant the visible bands of the plan. Protect walking and vehicle lanes."""
    from wetland_plants import willow,rush
    from woodland import tuft,canopy
    rng=random.Random(63276)
    basin=t.water['kui']
    info=s.meta['kuixing']
    beds=clumps(basin)
    sh.prepare(beds)
    # No cut-outs below the deck. Do not place roots in open water.
    def local(x,y):
        return rotate(x-centre[0],y-centre[1],-GRID)
    centre=mapxy(1073.,922.)
    paths=sh.union_all([trace.buffer(1.62),*[p.buffer(w*.5+.331,quad_segs=3)
                           for k,p,w,*_ in net.routes]])
    objects=sh.union_all([sh.Polygon(p).buffer(.57,quad_segs=2) for p in s.exclusion])
    sh.prepare(objects)
    range0=sh.box(*basin.buffer(135.).bounds)
    for part in (range0,paths,basin):sh.prepare(part)
    def keep(x,y):
        u,v=local(x,y)
        return (-12.3<u<14.15 and abs(v)<3.21)
    # Explicitly account for stems left in the old water sampler.
    stems=[]
    ids=[]
    for k,m in park.kind.items():
        if not k.startswith('leaf_') or not m.transforms:continue
        xyz=np.array(m.transforms)
        for i in np.where(sh.contains_xy(range0,xyz[:,0],xyz[:,1]))[0]:
            x,y=xyz[i,:2]
            if sh.contains_xy(basin,x,y) or trace.distance(sh.Point(x,y))<2.872:
                ids.append((m,int(i)))
            else:stems.append([x,y])
    def clear(x,y,d):
        if sh.contains_xy(basin,x,y) or sh.contains_xy(objects,x,y):return False
        p=sh.Point(x,y)
        return (paths.distance(p)>d and basin.distance(p)>.89 and
                all((x-X)**2+(y-Y)**2>3.62**2 for X,Y in stems))
    for m,i in ids:
        x,y,z,a,k=m.transforms[i]
        for j in range(1,600):
            u=x+cos(j*2.4)*(2.42+.108*j)
            v=y+sin(j*2.4)*(2.42+.108*j)
            if clear(u,v,3.835):
                m.transforms[i]=(u,v,t.ground(u,v)-.106,a,k)
                stems.append([u,v])
                break
        else:raise ValueError(('kui bank',m.key,i,x,y))
    info['moved']=[(m.key,i) for m,i in ids]
    # Stagger two rows in the southern windbreak and break up the bank line.
    old=len(stems)
    willows=0
    def tree(x,y,special=False):
        nonlocal willows
        if not clear(x,y,4.67 if special else 2.62):return
        z=t.ground(x,y)
        if z>.47:return
        a=rng.random()*pi*2
        if special:
            c=rng.randrange(2)
            p=park.proto(f'leaf_53_willow_{c}','魁星湖 | 垂枝乔木',0,willow,c)
            p.add(x,y,z-.101,a,rng.uniform(.914,1.197))
            willows+=1
        else:
            c=rng.choice([0,1,2,4,5,0])
            here=sh.Point(x,y)
            fine=paths.distance(here)<10.6 or basin.distance(here)<9.72
            p=park.proto(f'leaf_53_{c}_{int(fine)}','魁星湖 | 滨岸林',1,
                         canopy,c,fine,False)
            p.add(x,y,z-.126,a,rng.uniform(1.061,1.37) if fine else rng.uniform(.873,1.482))
        stems.append([x,y])
    edge=basin.exterior
    def bankxy(q,d):
        p=edge.interpolate(q)
        X,Y=edge.interpolate((q+.431)%edge.length).coords[0]
        v=np.array([p.y-Y,X-p.x])
        return np.array([p.x,p.y])+d*v/np.linalg.norm(v)
    for q in np.arange(.13,edge.length-2.,23.471):
        tree(*bankxy(q,2.138+rng.random()*1.443),True)
    for j in range(2):
        for q in np.arange(1.54+j*3.98,edge.length-2.,7.89):
            if rng.random()<.134:continue
            tree(*bankxy(q,rng.uniform(2.74,7.42)+j*7.156))
    for j in range(3):
        for u in np.arange(948.+j*1.93,1135.,6.391):
            v=1024.4-.0369*(u-970.)-j*8.384
            tree(*mapxy(u+rng.uniform(-1.49,1.49),v+rng.uniform(-2.19,2.41)))
    # The road curls away from the lake near the inlet, leaving a stand
    # of trees on the narrow point visible in M1.
    roadside=next(p for k,p,*_ in net.routes if k=='east_wood')
    for u,v in [(1093.,903.),(1088.,924.),(1081.,943.),(1087.,966.),
                (1102.,990.),(1118.,999.),(1043.,1008.),(1013.,996.)]:
        for j in range(25):
            x,y=mapxy(u+rng.uniform(-10.7,9.1),v+rng.uniform(-11.1,10.3))
            p=sh.Point(x,y)
            if sh.contains_xy(basin,x,y) or t.ground(x,y)>-.01:continue
            if roadside.distance(p)<4.94 or trace.distance(p)<3.97:continue
            tree(x,y)
    info.update(trees=len(stems)-old,willows=willows)
    # Continuous low stems only inside the marsh. The central opening and
    # the sight line from the platform are left free of tall reed beds.
    x0,y0,x1,y1=beds.bounds
    counts=[0,0,0]
    def reeds(x,y,z,k):
        if keep(x,y):return
        c=0 if k<.876 else 1 if sin(.142*x-.063*y)>-.376 else 2
        p=park.proto('reed_53_'+str(c),'魁星湖 | 浅滩长叶与穗',1,rush,c)
        p.add(x,y,z,rng.random()*pi*2,k)
        counts[c]+=1
    for y in np.arange(y0,y1,1.352):
        for x in np.arange(x0,x1,1.357):
            u,v=x+rng.uniform(-.665,.67),y+rng.uniform(-.677,.679)
            if not sh.contains_xy(beds,u,v):continue
            reeds(u,v,LAKE+.08,rng.uniform(.79,1.354))
    for q in np.arange(.73,edge.length-.411,.979):
        if sin(q*.131)+.442*sin(q*.376)<-.43:continue
        reeds(*bankxy(q,rng.uniform(-2.763,-1.643)),LAKE+.063,rng.uniform(.641,1.072))
    info['rushes']=counts
    ground=0
    for q in np.arange(.32,edge.length-.411,.873):
        if rng.random()<.136:continue
        for j in range(3):
            x,y=bankxy(q+rng.uniform(-.25,.25),rng.uniform(.134,4.244))
            p=sh.Point(x,y)
            if keep(x,y) or paths.distance(p)<1.51 or sh.contains_xy(objects,x,y):continue
            a=rng.random()*2*pi
            if j==0 and rng.random()<.436:
                park.put('shrub',x,y,GRADE-.091,a,k=rng.uniform(.713,1.39),
                         conf=rng.choice([0,1,3,4]),mode='spec' if rng.random()<.25 else 1)
            else:
                c=rng.randrange(3)
                ob=park.proto('shrub_sedge_'+str(c),'林下 | 草丛',1,tuft,c)
                ob.add(x,y,GRADE-.042,a,rng.uniform(.93,1.718))
            ground+=1
    info['ground']=ground
    grouplets=0
    for x,y in stems[old:]:
        if rng.random()<.18:continue
        for j in range(10):
            a=rng.uniform(-pi,pi)
            d=rng.uniform(.713,3.16)
            u,v=x+d*cos(a),y+d*sin(a)
            if sh.contains_xy(basin,u,v) or sh.contains_xy(objects,u,v):continue
            if paths.distance(sh.Point(u,v))<1.517:continue
            h=t.ground(u,v)-.068
            if j<2:
                park.put('shrub',u,v,h,a,k=rng.uniform(.75,1.232),
                         conf=rng.choice([0,1,3,4]),mode='spec')
            else:
                c=rng.randrange(3)
                ob=park.proto('shrub_sedge_'+str(c),'林下 | 草丛',1,tuft,c)
                ob.add(u,v,h,a,rng.uniform(.77,1.661))
            grouplets+=1
    info['understorey']=grouplets
