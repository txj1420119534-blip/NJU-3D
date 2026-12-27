"""Lanes, public lighting, bike racks and parking, seated on the tessellated surface."""
from collections import Counter
from math import atan2, ceil, cos, degrees, floor, hypot, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cartography import LAKE_FOOT, CENTRAL, frame_of, width, load
from crossings import sample, spaced
from drape import Skin
from ground import Site, parser, PAVED, SOUTH, WEST, EAST, GRID, rect, read, write
from mesh import Mesh, xy, pose, vector, lines


def lamp(name):
    """Twin and one-sided luminaires. Pole at base, cantilever along local X."""
    m = Mesh()
    h = {'avenue_lamp':8.82,'mall_lamp':5.11,'canal_lamp':4.26}[name]
    short = h<6
    colour = 'steel' if name!='avenue_lamp' else 'alum'
    m.tube('granite',(0,0,-.36),(0,0,.135),.187,.168,12)
    m.tube(colour,(0,0,.134),(0,0,h),.082 if short else .118,.038 if short else .066,12)
    m.tube('lip',(0,0,.15),(0,0,.65),.121,.111,12)
    if short:
        m.tube('dark',(0,0,h-.18),(0,0,h+.138),.088,.131,12)
        m.tube('bulb',(0,0,h+.129),(0,0,h+.68),.128,.245,16)
        for angle in range(4):
            a = pi/4+angle*pi/2
            l = np.array([cos(a),sin(a)])
            m.bar('steel',(*(.119*l),h+.068),(*(.264*l),h+.68),.021)
        m.tube('steel',(0,0,h+.646),(0,0,h+.813),.301,.071,16)
        m.tube('satin',(0,0,h+.799),(0,0,h+.883),.053,n=12)
        if name=='mall_lamp':
            for sign in (-1.,1.):
                for z in (2.42,3.64):
                    m.tube('alum',(0.,0.,z),(0.,sign*.472,z),.014,n=6)
                m.box('cloth_972529',.026,sign*.28,2.462,.016,.36,1.143)
                for j in range(3):
                    m.box('satin',.045,sign*.282,3.48-.052*j,.006,.223,.014)
    else:
        for sign in (1,-1):
            r = 1. if sign==1 else .79
            p = np.array([.0,0,h-.932])
            for a in np.linspace(.24,1.,6):
                q = np.array([1.391*a*sign*r,.0,h+.609*a**.43-.316*(1-a)])
                m.tube('post',p,q,.047,n=7)
                p = q
            m.bar('alum',(.031,0.,h-.23),(sign*.754,0.,h+.356),.028)
            m.sphere('post',(1.41*r*sign,0.,h+.629),(.48,.204,.145),10,5)
            m.box('bulb',1.47*r*sign,.0,h+.493,.632,.241,.053)
        m.tube('satin',(0,0,h),(0,0,h+.347),.062,.041,8)
    return m


def furniture(dst):
    for k in ('avenue_lamp','mall_lamp','canal_lamp'):
        lamp(k).save(dst,k,'PublicRealm',prototype=True)
    m = Mesh()
    for x in (-.657,.657):
        m.box('dark',x,0.,-.085,.094,.471,.526)
        m.bar('steel',(x,.134,.187),(x,.381,.934),.061,.084)
    for y in np.arange(-.21,.243,.106):
        m.box('teak',0.,y,.419,1.86,.10,.054)
    for j in range(4):
        m.box('teak',0.,.211+.032*j,.541+.103*j,1.862,.055,.09)
    m.save(dst,'bench','PublicRealm',prototype=True)
    m = Mesh()
    m.box('reveal',0.,0.,.087,1.06,.424,.716)
    m.box('frame',0.,0.,-.045,1.14,.48,.19)
    for x,mat in [(-.263,'mint'),(.263,'pine')]:
        m.box(mat,x,.0,.22,.48,.452,.537)
        for sign in (-1.,1.):
            m.box('dark',x,.209*sign,.79,.481,.041,.177)
            m.box('paper',x,.238*sign,.504,.137,.014,.071)
    m.box('alum',0.,0.,.93,1.23,.486,.087)
    for x in (-.532,.532):
        m.box('frame',x,.0,.17,.042,.41,.76)
    m.save(dst,'bin','PublicRealm',prototype=True)


def paint_network(site, lanes):
    white,amber,zebra = [],[],[]
    junctions = []
    routes = []
    crossing = []
    bbox = sh.box(*GRID).buffer(-.4)
    for k in site.keys('road',where='all'):
        g = site.geo[k]
        t = site.tags[k]
        if t.get('highway') not in ('trunk','primary','secondary','tertiary','living_street',
                                     'unclassified','residential') or g.geom_type!='LineString':
            continue
        if not bbox.intersects(g):
            continue
        w = width(site,k)
        routes.append((k,w,g))
    geos = [row[2] for row in routes]
    ii,jj = sh.STRtree(geos).query(geos,predicate='intersects')
    for i,j in zip(ii,jj):
        if i<=j:
            continue
        ki,wi,gi = routes[i]
        kj,wj,gj = routes[j]
        if site.tags[ki].get('name','.')==site.tags[kj].get('name','!'):
            continue
        for p in sh.get_parts(gi.intersection(gj)):
            if p.geom_type=='Point':
                junctions.append(p.buffer(max(wi,wj)*.70+1.81))
    exclusion = sh.union_all([*junctions,rect(SOUTH,0.,-2.,65.,62.),rect(WEST,0.,0.,36.,28.),
                              rect(EAST,0.,0.,25.,22.),rect(LAKE_FOOT,-4.6,-86.,57.,25.)])
    sh.prepare(exclusion)
    for k,w,g in routes:
        t = site.tags[k]
        arterial = t['highway'] in ('primary','secondary','trunk')
        divided = t.get('oneway')=='yes'
        if w<5.9 or g.length<15.:
            continue
        # No invented lane centre on a narrow, shared residential street.
        if not arterial and not t.get('name'):
            continue
        if arterial or w>=7.1:
            for side in (-1.,1.):
                edge = g.offset_curve((w/2-.288)*side).difference(exclusion)
                for poly in lines(edge):
                    if poly.length>.82:
                        white.extend(segments(poly,.109))
        if t.get('highway')=='living_street':
            continue
        gaps = ([0.] if w<9. or not divided else [-w/6,w/6])
        repeat = 9.16 if arterial else 7.49
        ds = np.arange(4.11,g.length-2.16,repeat)
        if not ds.size:
            continue
        points,tan = sample(g,ds)
        along = np.column_stack([tan[:,1],-tan[:,0]])
        length = 3.6 if arterial else 2.314
        for off in gaps:
            center = points+tan*off
            ok = ~sh.contains_xy(exclusion,*center.T)
            a,b = along*(length*.5),tan*(.073 if arterial else .061)
            polys = sh.polygons(np.stack([center-a-b,center+a-b,center+a+b,center-a+b],axis=1)[ok])
            (white if divided else amber).extend(polys)
    # Pedestrian routes with explicit photographic evidence. Project the
    # individual stripes, including their gaps and the near-side stop marks.
    for x in (-23.09,22.98):
        for y in (71.45,128.03,149.68,202.51,264.77,286.11,336.83):
            crossing.append((SOUTH,x-.005*(y-161),y,0.,7.92,3.74))
    # 4K aerial 003. The broad stripes are staggered across each diagonal
    # crossing. In plan each stripe remains parallel to Sanjiang Road.
    for u0,u1,y0,y1,w in [(-34.84,-38.56,20.69,25.73,6.953),
                          (35.15,39.35,21.28,26.75,6.817)]:
        for t in np.linspace(0,1,7):
            zebra.append(rect(SOUTH,u0+t*(u1-u0),y0+t*(y1-y0),w,.43))
    crossing += [(LAKE_FOOT,x,y,90.,w,h) for x,y,w,h in
                 [(-22.31,-97.79,6.98,4.46),(13.42,-97.32,7.51,4.28),
                  (-118.,-80.03,6.78,3.82),(-36.83,-80.,6.75,4.16),(27.31,-79.86,6.61,4.1)]]
    for k in ('w164252642','w164252644','w164252647'):
        v = sh.get_coordinates(site.geo[k])
        a = v[0]
        s = vector(v[1]-a)
        theta = degrees(atan2(s[1],s[0]))
        # Three bridges connect to the north carriageway. The middle of
        # each crossing belongs to the traffic lane, not the bridge surface.
        road = site.geo['w448870054']
        p = road.interpolate(road.project(sh.Point(a)))
        crossing.append(((*p.coords[0],theta),0.,0.,0.,6.25,4.71))
    for frame,x,y,a,w,d in crossing:
        f = pose(frame,x,y,a)
        n = round(w/.816)
        for u in (np.arange(n)-(n-1)/2.)*.809:
            zebra.append(rect(f,u,0.,.425,d))
        zebra.append(rect(f,0.,-d*.5-.98,w-.47,.278))
    m = Mesh()
    report = {}
    for name,polys,delta in [('crossing',white,.006),('yellow',amber,.0068),('chalk',zebra,.008)]:
        if polys:
            report[name] = lanes.transfer(m,name,polys,delta)
    return m, report


def segments(g,w):
    p = np.asarray(g.coords)
    d = np.diff(p,axis=0)
    lengths = np.maximum(np.linalg.norm(d,axis=1),.001)
    n = d[:,::-1]*[-1.,1.]/lengths[:,None]*w*.5
    return sh.polygons(np.stack([p[:-1]-n,p[1:]-n,p[1:]+n,p[:-1]+n],axis=1)[lengths>.004])


def parking(site,data,skin,transit,paint):
    rng = random.Random(867530)
    cars,cycles = [],[]
    strip = []
    racks = []
    batch = []
    key_log = Counter()
    bike_names = ('bike_1','bike_2','bike_3','bike_3','bike_2','ebike_1','ebike_2')
    pool = site.geo['w89910837']
    # Form regular rows in the minimum-area rectangle, then return only
    # actual stalls that fit inside a mapped lot.
    for key in sorted(site.keys('parking')):
        g = site.geo[key].intersection(data['parking_lot'])
        if g.is_empty:
            continue
        frame,w,d = frame_of(g)
        bike = site.tags[key].get('amenity')=='bicycle_parking'
        nrows = max(1,int((d+(1.683 if bike else 3.45))/(3.591 if bike else 9.23)))
        if bike:
            nrows = min(5,nrows)
        gap = .923 if bike else 2.823
        n = int(w/gap)
        sh.prepare(g)
        for j in range(nrows):
            y = (j-(nrows-1)/2)*d/nrows
            for i in range(n):
                x = (i-(n-1)/2)*gap
                patch = rect(frame,x,y,.72 if bike else 2.33,1.91 if bike else 5.19)
                if not g.contains(patch):
                    continue
                if not bike:
                    for s in (-1.,1.):
                        strip.append(rect(frame,x+s*(gap/2-.027),y,.046,5.14))
                    strip.append(rect(frame,x,y-2.587,gap,.072))
                if rng.random()<(.51 if bike else .30):
                    continue
                h = frame[2]+(90. if j%2 else -90.) + rng.uniform(-4.,4.)*(1. if bike else .36)
                f = pose(frame,x+rng.uniform(-.037,.037),y+rng.uniform(-.106,.106))
                if bike:
                    model = rng.choice(bike_names)
                    cycles.append(f[:2])
                else:
                    model = 'car_'+str(rng.randint(1,3))
                    cars.append(f[:2])
                batch.append([model,*f[:2],radians(h),.044 if bike else .007])
                key_log[key] += 1
    def row(key,frame,count,gap,bicycle=True,occupancy=.92):
        for i in range(count):
            u = (i-(count-1)/2)*gap
            if not bicycle:
                strip.append(rect(frame,u+gap/2-.016,0.,.075,5.27))
            if rng.random()>occupancy:
                continue
            x,y = xy(frame,u+rng.uniform(-.045,.045),rng.uniform(-.124,.124))
            yaw = frame[2]+(90 if i%7 else -90)
            if bicycle:
                model = rng.choice(bike_names)
                cycles.append((x,y))
                yaw += rng.uniform(-4.61,4.61)
            else:
                model = 'car_'+str(rng.randint(1,3))
                cars.append((x,y))
                yaw += rng.uniform(-1.,1.)
            batch.append([model,x,y,radians(yaw),.03 if bicycle else .005])
            key_log[key] += 1
    # The aerial shows three ranks of bicycles along the west steps,
    # paired rows on the canal side and an incomplete line of nose-in cars.
    for y in [-19.11,-22.18,-25.29,-28.66]:
        row('DuXia',pose(LAKE_FOOT,-36.88,y),30,.915,True,.857)
    for y in [-20.46,-23.46,-26.41]:
        row('DuXia',pose(LAKE_FOOT,36.26,y),21,.885,True,.89)
    # The 2021 view includes parked cycles along the west half of this row.
    # 486971 @ 30s / 190s shows vehicles extending across both halves.
    row('DuXia',pose(LAKE_FOOT,-4.73,-46.00),20,2.657,False,.951)
    for y in [-29.96,-32.28]:
        for side in (-1,1):
            row('South',pose(SOUTH,side*52.02,y),36,.91,True,.876)
    row('Jingwen',(-189.,-60.5,-19.14),8,2.91,False,.81)
    row('Jingwen',(-251.78,-49.48,-28.7),20,.898,True,.893)
    xyz = np.array([r[1:] for r in batch])
    xs,ys,rot,lean = xyz.T
    co,si = np.cos(rot),np.sin(rot)
    offset = np.array([.491 if model.startswith(('bike','ebike')) else 1.376 for model,*_ in batch])
    lat = np.array([.18 if model.startswith(('bike','ebike')) else .677 for model,*_ in batch])
    z = []
    for u,v in [(offset,0.),(-offset,0.),(0.,lat),(0.,-lat)]:
        x,y = xs+u*co-v*si,ys+u*si+v*co
        z.append(skin.height(x,y,site.height(x,y)+.011))
    h = (z[0]+z[1])/2.
    tilt = np.arctan2(z[2]-z[3],2.*lat)
    pitch = np.arctan2(z[1]-z[0],2.*offset)
    for j,(model,x,y,angle,spread) in enumerate(batch):
        transit.instance(model,x,y,h[j]+.002,angle,
                         tilt=tilt[j]+rng.uniform(-spread,spread),pitch=pitch[j])
    stats = skin.transfer(paint,'chalk',strip,.0056)
    return dict(cars=len(cars),bicycles=len(cycles),locations=dict(key_log),paint=stats),cars+cycles


def city(site,data,props):
    block = sh.union_all([data['buildings'].buffer(1.04),data['all_water'].buffer(1.54),
                          data['road'].buffer(.18),data['parking_lot'],data['sport'].buffer(.89),
                          data['cuts'].buffer(.8),data['isles'].buffer(1.5),rect(SOUTH,0,0,153.,60.),rect(WEST,0,0,46.,31.),
                          rect(EAST,0,0,49.,31.),rect(LAKE_FOOT,-4.,-4.,162.,118.)])
    sh.prepare(block)
    existing = []
    for k in site.keys('road',where='all'):
        t = site.tags[k]
        hw = t.get('highway','unknown')
        if hw not in ('trunk','primary','secondary','tertiary','residential','living_street'):
            continue
        g = site.geo[k]
        if g.length<27. or g.geom_type!='LineString':
            continue
        major = hw in ('trunk','primary','secondary')
        d = width(site,k)*.5+(.839 if major else .83)
        ds = np.arange(14.,g.length-5.4,32.8 if major else 27.91)
        pts,n = sample(g,ds)
        for j,(p,q) in enumerate(zip(pts,n)):
            sign = -1. if t.get('oneway')=='yes' or j%2 else 1.
            x,y = p+d*sign*q
            if not (GRID[0]+3<x<GRID[2]-3 and GRID[1]+3<y<GRID[3]-3):
                continue
            if block.contains(sh.Point(x,y)) or any((x-a)**2+(y-b)**2<97. for a,b in existing):
                continue
            yaw = atan2(-sign*q[1],-sign*q[0])
            z = site.point(x,y)+.044
            props.instance('avenue_lamp',x,y,z,yaw)
            existing.append((x,y))
    for side in [-1,1]:
        for i,y in enumerate(np.arange(54.,323.,18.99)):
            x = side*29.94-.0042*y
            u,v = xy(SOUTH,x,y)
            if not block.contains(sh.Point(u,v)):
                props.instance('mall_lamp',u,v,site.point(u,v)+.024,radians(SOUTH[2]))
                existing.append((u,v))
    for kind in ('bench','bin'):
        for s in (-1,1):
            for i,y in enumerate((4.21,12.41,19.4)):
                if kind=='bin' and i!=0:
                    continue
                x0 = 16.33*s
                a,b = xy(CENTRAL,x0,y+(1.85 if kind=='bin' else 0))
                props.instance(kind,a,b,site.level['w458031317']+.483,radians(CENTRAL[2]-s*90.))
        for x in (-47.23,45.57):
            u,v = xy(LAKE_FOOT,x+(2.53 if kind=='bin' else 0.),-69.47)
            props.instance(kind,u,v,site.point(u,v)+.015,radians(LAKE_FOOT[2])+pi)
    # Photograph of the north bank: white paired poles, sparser on the west.
    for (x,y,a) in [(-52.,-50.25,0.),(-32.94,-50.23,0.),(23.66,-50.14,0.),(48.54,-49.32,0.)]:
        u,v = xy(LAKE_FOOT,x,y)
        props.instance('avenue_lamp',u,v,site.point(u,v)+.032,radians(9.88+a))
        existing.append((u,v))
    for k in (site.geo['w99814416.2'],):
        for line in lines(k.exterior):
            for d in np.arange(12.,line.length-3.,16.84):
                pt = line.interpolate(d)
                v = np.array(line.interpolate(min(line.length,d+.15)).coords[0])-pt.coords[0]
                if np.linalg.norm(v)<.001:
                    continue
                normal = vector(v[::-1]*[1.,-1.])*(1. if line.is_ccw else -1.)
                u,w = np.array(pt.coords[0])+normal*1.96
                if block.contains(sh.Point(u,w)) or any((u-a)**2+(w-b)**2<52. for a,b in existing):
                    continue
                props.instance('canal_lamp',u,w,site.point(u,w)+.012)
                existing.append((u,w))
    return existing


def build(site,base,src,dst):
    furniture(dst)
    data = load(base)
    skin = Skin(src,{'avenue','asphalt'})
    marking,records = paint_network(site,skin)
    print('registered paint',records,flush=True)
    mark = Mesh()
    vehicle = Mesh()
    ground = Skin(src,{'avenue','asphalt','paving','path','paving_dark','granite'})
    lots,centres = parking(site,data,ground,vehicle,mark)
    city_props = Mesh()
    poles = city(site,data,city_props)
    print('lamps',len(poles),lots,flush=True)
    marking.save(dst,'Lanes','Markings')
    mark.save(dst,'Stalls','Markings')
    city_props.save(dst,'Furniture','PublicRealm')
    vehicle.save(dst,'Kerbside','Parked')
    write(base/'street.json',dict(markings=records,parking=lots,
                                  poles=np.asarray(poles).round(3).tolist(),
                                  vehicles=np.asarray(centres).round(3).tolist()))


if __name__=='__main__':
    p=parser(__doc__)
    p.add_argument('surface',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    build(Site(args.vectors,args.library,args.landmarks,args.base),args.base,args.surface,args.output)
