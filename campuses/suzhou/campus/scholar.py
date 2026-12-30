"""Sloping lawn, return walks and reed pond seen from Zhuangli.

#51. Provisional planting, masonry and lights. Sizes in metres. The
pond elevation is local. It is not connected to either lower lake.
"""
import random
from math import pi,sin,cos,atan2
import numpy as np
import shapely as sh
from geometry import AXIS,GRID,SCALE,mapxy,rotate,uv,wing,ccw
from terrain import pts,chaikin,polygons,fill
from transport import station_points
from scholar_frame import UP,OVER,DOWN,LIP,CENTRE,APRON,SEAT,WILLOW,PLACE,grade,floor,lawn

WATER=7.846
MARK=(776.81,844.46)
VISIT=(240,225)


def marker(m,z):
    """Small timber frame beside the bend. Leave the inscription blank."""
    a=-.329
    X,Y=(np.subtract(MARK,PLACE)*[SCALE,-SCALE])
    h=grade(*MARK)-z-.136
    def piece(mat,u,v,w,x,y,d):
        p,q=rotate(u,v,a)
        m.box(mat,X+p,Y+q,h+w,x,y,d,a)
    for i in (-1,1):
        piece('base',i*.896,0,.011,.22,.235,.281)
        piece('redwood',i*.896,0,.815,.128,.134,1.506)
    piece('walnut',0,0,1.461,2.16,.232,.103)
    piece('redwood',0,0,1.384,1.864,.145,.084)
    piece('teak',0,0,.961,1.72,.093,.832)
    piece('walnut',0,0,.51,1.956,.146,.093)
    for i in (-1,1):
        piece('darkwood',0,.051*i,.957,1.556,.018,.703)


def surface(m,p,mat,offset):
    for area in polygons(p):
        for face in sh.constrained_delaunay_triangles(area).geoms:
            if face.area<.000008:continue
            m.poly(mat,[(x,y,floor(x,y)+offset) for x,y in ccw(list(face.exterior.coords)[:3])])


def shore(s,t):
    m=s.part('08_land','scholar_pond','院士林 | 芦苇塘与缓坡',tags=(51,))
    basin=t.scholar_pond
    edge=basin.exterior
    inner=basin.buffer(-1.61,quad_segs=3)
    for area in polygons(basin.difference(inner)):
        for face in sh.constrained_delaunay_triangles(area).geoms:
            if face.area<1.e-6:continue
            q=ccw(list(face.exterior.coords)[:3])
            m.poly('earth',[(x,y,floor(x,y)-.136 if edge.distance(sh.Point(x,y))<.0001
                             else WATER-.192) for x,y in q])
    fill(m,'lake',basin,WATER)
    s.meta['shores'].append(dict(key='scholar_pond',z=WATER,pts=list(edge.coords)[:-1]))
    return m


def turns(spine):
    west,east=VISIT
    for key,points,width in [('centre',CENTRE,3.47),('up',UP,3.16),('over',OVER,3.09),
                             ('down',DOWN,3.626),('lip',LIP,4.161),('apron',APRON,5.282)]:
        xy=pts(points)
        if key=='up':xy[-1]=wing(*spine[west][:2])
        if key=='over':xy[0]=wing(*spine[east][:2])
        yield key,(width/2,*station_points(chaikin(xy,3),1.073))


def paving(s):
    root=s.meta['south_hill']
    routes=dict(turns(root['spine']))
    m=s.part('09_roads','scholar_paths','院士林 | 草坪与塘岸步道',tags=(51,))
    fixtures=s.part('10_places','scholar_lights','院士林 | 步道矮灯',tags=(51,))
    area=sh.union_all([path.buffer(w,quad_segs=6) for w,path,*_ in routes.values()])
    area=area.union(sh.Point(mapxy(*APRON[-1])).buffer(3.91,quad_segs=10))
    area=area.buffer(2.193,quad_segs=5).buffer(-2.193,quad_segs=5).simplify(.013)
    core=area.buffer(-.124,quad_segs=3)
    surface(m,core,'step',.003)
    surface(m,area.difference(core),'stone',.009)
    for part in polygons(area.difference(core)):
        for line in [part.exterior,*part.interiors]:
            q=list(line.coords)
            for a,b in zip(q,q[1:]):
                if np.linalg.norm(np.subtract(a,b))<.0002:continue
                u,v=floor(*a),floor(*b)
                m.poly('base',[(*a,u-.178),(*b,v-.178),(*b,v+.009),(*a,u+.009)])
    data=dict(junction=VISIT,paving=area.area)
    lamps=[]
    for key,(w,path,d,A,N) in routes.items():
        data[key]=[[*rotate(*q,-AXIS),floor(*q)+.003] for q in A]
        for j in range(2,len(A)-2,2):
            if d[j]<3.56 or d[-1]-d[j]<3.56:continue
            a,b=[A[j]+N[j]*(w-.155)*k for k in (-1,1)]
            m.beam('dust',(*a,floor(*a)+.001),(*b,floor(*b)+.001),.011,.007)
        for j in range(6,len(A)-4,11):
            x,y=A[j]+N[j]*(w+.346)*(1 if (j//11)%2 or key=='centre' else -1)
            if area.distance(sh.Point(x,y))<.305:continue
            if any(np.linalg.norm(np.subtract((x,y),q))<5.21 for q in lamps):continue
            if np.linalg.norm(np.subtract((x,y),mapxy(*MARK)))<1.874:continue
            lamps.append((x,y))
            h=floor(x,y)-.136
            for mat,a,b,r in [('slate',-.151,.08,.126),('iron',.073,1.073,.061),
                              ('opal',1.073,1.527,.06),('iron',1.527,1.596,.081)]:
                fixtures.cylinder(mat,x,y,h+a,h+b,r,9)
            for k in (-1,1):
                fixtures.box('iron',x+k*.061,y,h+1.285,.017,.028,.501)
    data['lights']=len(lamps)
    root['scholar']=data
    return area,routes,lamps


def seats(s):
    part=s.part('10_places','scholar_bench','院士林 | 弧形坐凳',tags=(51,))
    path,d,A,N=station_points(chaikin(pts(SEAT),3),.584)
    def strip(mat,u,v,base,thick,a=.003,b=.003):
        xy=[A[k]+w*N[k]+e*N[k,::-1]*[1.,-1.] for k,w,e in
            [(j,u,a),(j+1,u,-b),(j+1,v,-b),(j,v,a)]]
        part.inclined(mat,xy,[floor(x,y)-.136+base for x,y in xy],thick)
    for j in range(len(A)-1):
        strip('base',-.286,.317,.152,.351,.0,.0)
        strip('ivory',-.304,.327,.344,.242)
        if 6<=j<18 or 36<=j<41:
            for i in range(6):
                x=-.312+.108*i
                strip('teak' if i%2 else 'cedar',x,x+.101,.445,.063)
            for k in ((j,j+1) if j in (17,40) else (j,)):
                p,q=[A[k]+w*N[k] for w in (-.279,.298)]
                part.beam('charcoal',(*p,floor(*p)+.223),(*q,floor(*q)+.223),.037,.044)
        else:
            strip('cloud',-.36,.349,.437,.102)
    s.meta['south_hill']['scholar']['seat']=path.length
    return path

def grove(s,t,park,net,area,routes,lamps,bench,bank):
    """No forest canopy over the foreground lawn. Preserve a low scrub band
    around the upper shoulder visible in both views, and mature woods below."""
    from wetland_plants import willow,rush
    from glen import rock
    from woodland import tuft
    from plants import sapling
    info=s.meta['south_hill']['scholar']
    rng=random.Random(51037)
    clear=sh.union_all([lawn(),area]).buffer(2.86)
    sh.prepare(clear)
    paths=sh.union_all([p.buffer(w*.5+.41,quad_segs=3) for k,p,w,*_ in net.routes])
    thin=[]
    kept=[]
    young=[]
    shoulders=[]
    for key,m in list(park.kind.items()):
        if not key.startswith(('leaf_','shrub_')):continue
        stem=key.startswith('leaf_')
        keep=[]
        for x,y,z,a,k in m.transforms:
            u,v=uv(x,y)
            if 655.<u<936. and 760.<v<929.:
                if sh.contains_xy(clear,x,y):continue
                if stem:
                    kept.append((x,y))
                    if ((u-895.)/25.2)**2+((v-850.)/19.6)**2<1. or \
                       ((u-862.)/24.3)**2+((v-883.)/22.2)**2<1.:
                        thin.append((x,y,z,a,k))
                        continue
                    # G07: narrow open treetops on the bank, dark low
                    # canopy on the spur, further mature woods beyond.
                    if 660.<u<703. and 804.<v<899. and z<.5 and not key.endswith('shore'):
                        young.append((x,y,z,a,k))
                        continue
                    if 704.<u<806. and 817.<v<914. and z>-.46:
                        d=np.hypot((u-748.-.412*(v-865.))/42.1,(v-864.)/48.4)
                        lock=paths.distance(sh.Point(x,y))<2.907
                        if d<1.24 and not lock:
                            shoulders.append((x,y,z,a,k,d))
                            continue
                    if u<847. and v<883. and v>781. and 762.<u and floor(x,y)<z+4.3:
                        k=min(k,.584+.173*rng.random())
            keep.append((x,y,z,a,k))
        if not keep and m.transforms:raise ValueError(('empty plant prototype',key))
        m.transforms[:]=keep
    for j,(x,y,z,a,k) in enumerate(young):
        park.put('tree',x,y,z,a,min(.707,k),conf=j%4,mode='shore')
    from woodland import canopy
    for j,(x,y,z,a,k,d) in enumerate(shoulders):
        c=(0,1,1,3,4,1,0)[j%7]
        shade=park.proto(f'leaf_margin_{c}_middle','庄里山 | 林缘树冠',1,canopy,c,False,False)
        scale=.517+.179*(.5+.5*sin(x*.673+y*.927))+.134*d
        shade.add(x,y,z,a,min(k,scale))
    info.update(shoulder=len(shoulders),bank=len(young))
    flags=s.part('10_places','scholar_ties','院士林 | 树撑和标识',tags=(51,))
    # Use smaller, distinct branches along the ridge. No clear-felled channel.
    for j,(x,y,z,a,k) in enumerate(thin):
        if paths.distance(sh.Point(x,y))<2.76:sc=.188
        else:sc=rng.uniform(.162,.286)
        c=j%3
        plant=park.proto('leaf_51_scrub_'+str(c),'庄里山 | 岭上灌丛',1,sapling,c,True)
        plant.add(x,y,z,a,sc)
        for _ in range(2):
            u,v=x+rng.uniform(-1.75,1.75),y+rng.uniform(-1.75,1.75)
            if paths.distance(sh.Point(u,v))<1.527:continue
            park.put('shrub',u,v,t.ground(u,v)-.089,rng.random()*6.28,rng.uniform(.85,1.44),
                     conf=rng.randrange(4),mode='spec')
    info['scrub']=len(thin)
    def free(x,y):
        p=sh.Point(x,y)
        return (area.distance(p)>1.725 and paths.distance(p)>1.947 and bench.distance(p)>1.77
                and min((x-X)**2+(y-Y)**2 for X,Y in kept)>3.371**2
                and min((x-X)**2+(y-Y)**2 for X,Y in lamps)>1.57**2)
    info['trees']=[]
    def prop(x,y,a):
        h=t.ground(x,y)
        for j in range(3):
            b=a+2*pi*j/3.
            p,q=x+cos(b)*.764,y+sin(b)*.764
            flags.cylinder('stone',p,q,t.ground(p,q)-.16,t.ground(p,q)+.039,.139,7)
            flags.beam('teak',(p,q,t.ground(p,q)),(x,y,h+1.24),.061,.061)
        flags.cylinder('cloud',x,y,h+.364,h+.717,.086,9)
        X,Y=x+sin(a)*.183,y-cos(a)*.183
        flags.box('white',X,Y,h+1.02,.272,.037,.178,a)
        flags.beam('walnut',(X,Y,h+1.033),(x,y,h+1.172),.026,.031)
    def plant(x,y):
        if not free(x,y):return
        k=rng.uniform(.364,.592)
        a=rng.uniform(.0,2*pi)
        park.put('tree',x,y,t.ground(x,y)-.073,a,k,conf=rng.randrange(4),mode='sapling')
        prop(x,y,a)
        kept.append((x,y))
        info['trees'].append([x,y])
    for key,sign in [('up',-1),('over',-1),('centre',1)]:
        w,path,d,A,N=routes[key]
        for j in range(2,len(A)-2,4):
            plant(*(A[j]+N[j]*(w+rng.uniform(1.916,2.826))*sign))
    # Two offset bands behind the curved retaining seat.
    _,d,A,N=station_points(chaikin(pts(SEAT),3),1.153)
    for k in (3.472,8.071,12.533):
        for i in range(0,len(A),4):
            plant(*(A[i]+(k+rng.uniform(-.515,.412))*N[i]))
    for i,(u,v) in enumerate(WILLOW):
        x,y=mapxy(u,v)
        p=park.proto('leaf_53_willow_'+str(i%2),'魁星湖 | 垂枝乔木',0,willow,i%2)
        p.add(x,y,t.ground(x,y)-.05,rng.uniform(.0,2*pi),[.691,.632,.956,.668][i])
    # Taller greens at the west lip. Keep low cover on the eastern return.
    pond=t.scholar_pond
    land=lawn()
    for i in range(87):
        x,y=mapxy(rng.uniform(765.7,813.8),rng.uniform(830.5,855.))
        p=sh.Point(x,y)
        if area.distance(p)<1.464 or pond.distance(p)<.24 or not land.contains(p):continue
        if i%3==0 and x<mapxy(783.,837.)[0]:
            rock(bank,rng,x,y,t.ground(x,y)-.013,.487,.324,.41,rng.random()*6.28,'limestone')
        elif pond.distance(p)<3.643:
            park.put('shrub',x,y,t.ground(x,y)-.097,rng.random()*6.28,
                     rng.uniform(.62,1.367),conf=rng.choice([0,1,4]),mode='spec')
    shore=pond.exterior
    for j,d in enumerate(np.arange(0.,shore.length,.522)):
        x,y=shore.interpolate(d).coords[0]
        p=sh.Point(x,y)
        u,v=np.subtract(shore.interpolate(d+.116).coords[0],shore.interpolate(max(0,d-.116)).coords[0])
        n=np.array([-v,u])/np.hypot(u,v)
        if not pond.contains(sh.Point([x,y]+n*.27)):n*=-1
        if sin(d*.324)-.36*sin(d*.76)<-.49:continue
        for k in range(2):
            h=rng.uniform(.35,1.53)
            X,Y=[x,y]+n*h
            Z=max(WATER-.048,(floor(x,y)-.136)*(1-h/1.61)+(WATER-.192)*h/1.61)
            c=rng.choice([0,1,2])
            g=park.proto('reed_53_'+str(c),'魁星湖 | 浅滩长叶与穗',1,rush,c)
            g.add(X,Y,Z,rng.random()*6.28,rng.uniform(.542,.871))
        for _ in range(2):
            X,Y=[x,y]-n*rng.uniform(.163,1.332)
            c=j%3
            g=park.proto('shrub_sedge_'+str(c),'林下 | 草丛',1,tuft,c)
            g.add(X,Y,t.ground(X,Y)-.052,rng.random()*6.28,rng.uniform(.88,1.616))
    # Scattered low scrub around the outward-facing path. The
    # foreground plants are visible on the ridge, too, in G07.
    cover=0
    for u,v in [(829.,828.),(823.,846.),(819.,856.),(837.,864.),(822.,811.),
                (823.,827.),(829.,848.),(811.,874.),(836.,826.),(842.,808.),
                (853.,875.),(860.,887.),(832.,836.),(839.,846.),(849.,879.)]:
        for j in range(26):
            x,y=mapxy(u+rng.gauss(0.,4.37),v+rng.gauss(0.,5.17))
            p=sh.Point(x,y)
            if paths.distance(p)<1.653 or area.distance(p)<1.78 or land.contains(p):continue
            if j%3:
                park.put('shrub',x,y,t.ground(x,y)-.097,rng.random()*6.28,
                         rng.uniform(.724,1.683),conf=rng.choice([0,1,2,4]),mode='spec')
            else:
                c=j%4
                park.put('tree',x,y,t.ground(x,y)-.055,rng.random()*6.28,
                         rng.uniform(.186,.373),conf=c,mode='shore')
            cover+=1
    info['low']=cover


def build(s,t,net,park,plant):
    bank=shore(s,t)
    area,routes,lamps=paving(s)
    seat=seats(s)
    surface(bank,lawn().difference(t.scholar_pond).difference(area),'moss',-.129)
    info=s.meta['south_hill']['scholar']
    info.update(pond=t.scholar_pond.area,water=WATER)
    if plant:grove(s,t,park,net,area,routes,lamps,seat,bank)
