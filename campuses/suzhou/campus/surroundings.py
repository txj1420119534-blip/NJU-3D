"""Taihu shore, southern ridge and city envelope. Coarse contextual LOD only.

Footprints, roads, waterways and parcels © OpenStreetMap contributors, ODbL.
Approximate tall-building spacing from the 2026-11-30 Sentinel scene, not from
a cadastral survey. Satellite image, upload metadata and photos are not needed.
"""
from math import sin,cos,pi,atan2,sqrt,hypot
from random import Random
import json
import numpy as np
import shapely as sh
from shapely.affinity import rotate as spin
from geometry import FIT,SURVEY,rotate,rect,ring,ccw,lerp

FEATURES=json.loads((SURVEY/'city.json').read_text())['ways']
# Origin of the 700 x 700 local review window in EPSG:32651. No image textures.
def pixel(u,v):
    return 247320+u*10-FIT['E0'],3475400-v*10-FIT['N0']


def geo(pts):return [pixel(*q) for q in pts]


def polygon(q):return sh.Polygon(q).buffer(0)


def records(kind):return [f for f in FEATURES if f['type']==kind]


def water_extension(main,canal,legacy=False):
    from terrain import chaikin
    far=polygon(chaikin(geo([(18,616),(74,562),(98,532),(153,552),(169,586),
                      (208,629),(207,666),(166,665),(132,627),(88,561),(54,597)]),2,True))
    v=[main,canal,far]
    if legacy:
        lake=polygon(chaikin(geo([
            (-78,-81),(520,-81),(499,-9),(473,47),(450,89),(429,116),
            (421,142),(392,167),(351,198),(321,228),(286,245),(255,263),(210,275),
            (140,300),(106,305),(35,301),(-78,274)]),2,True))
        v.insert(2,lake)
    # OSM omits parts of the shoreline. Follow the stream alignments,
    # leaving the more densely sampled campus edge intact.
    for w in records('waterway'):
        if w['id'] in (1266547370,928935492,928935493):continue
        shape=sh.LineString(w['p'])
        if w['id']==896837761:
            p=w['p']
            shape=sh.union_all([sh.LineString(p[:13]),sh.LineString(p[21:])])
        if w['id']==896837763 and not legacy:
            from jiu_frame import tributary
            shape=sh.LineString(tributary(w))
        width={'river':16.,'canal':13.,'stream':6.,'ditch':3.6}[w['kind']]
        if w['id'] in (896837761,896837762):width=22.
        if w['id']==243546802:width=45.
        v.append(shape.buffer(width*.5,quad_segs=3))
    v.extend(polygon(w['p']) for w in records('natural'))
    # Larger pools visible in the latest clear-weather imagery.
    for points in [[(449,405),(463,419),(480,429),(499,425),(513,438),
                    (527,446),(519,450),(503,441),(473,435),(450,426)],
                   *([[(321,190),(347,158),(358,106),(403,109),(402,152)]] if legacy else []),
                   [(155,354),(165,351),(182,353),(170,370)]]:
        v.append(polygon(geo(points)))
    return sh.union_all(v).simplify(.86)


def farm(s,t,reserves):
    from terrain import fill,polygons
    rng=Random(42487)
    parcel=s.part('12_context','fields','校外农田 | 近岸与西南地块',level=3)
    shapes=[]
    grids=[
        ([(149,319),(278,272),(337,236),(361,219),(401,247),(303,306),(170,345)],.14),
        ([(162,347),(254,335),(258,403),(155,401)],.11),
        ([(150,425),(288,436),(250,532),(194,551),(113,510)],-.14),
        ([(341,307),(443,259),(428,331),(371,349)],.38),
        ([(365,206),(492,139),(505,243),(452,246),(412,263)],.14),
        ([(439,103),(490,8),(609,13),(593,139),(512,144),(498,216),(407,204)],.23),
        ([(456,348),(531,315),(517,425),(475,418)],.12)]
    avoid=sh.union_all([t.all_water.buffer(2,quad_segs=2),reserves])
    sh.prepare(avoid)
    for points,a in grids:
        zone=polygon(geo(points)).difference(avoid)
        u,v=zone.centroid.coords[0]
        w=spin(zone,-a,origin=(u,v),use_radians=True)
        left,bottom,right,top=w.bounds
        y=bottom
        while y<top:
            x=left-rng.uniform(0,130)
            d=rng.uniform(49,99)
            while x<right:
                width=rng.uniform(66.,193.)
                candidate=sh.box(x,y,x+width-3.6,y+d-3.6).intersection(w)
                if candidate.area>440:
                    g=spin(candidate,a,origin=(u,v),use_radians=True)
                    fill(parcel,rng.choice(['crop','fallow','meadow','ochre_grass','meadow','crop']),
                         g,-.098)
                    shapes.append(g)
                x+=width
            y+=d
    s.meta['field_patches']=len(shapes)
    return sh.union_all(shapes)


def ridge(s):
    data=json.loads((SURVEY/'south.json').read_text())
    a,b=data['origin'];step=data['step'];z=np.array(data['z'])
    m=s.part('12_context','south_hills','校外南部山体 | DSM 遥测近似',level=3)
    bounds=polygon(geo([(291,434),(384,432),(448,444),(471,471),(433,486),
        (428,510),(461,541),(390,562),(352,576),(321,623),(284,621),
        (298,582),(302,538),(329,507),(297,487)]))
    xx,yy=np.meshgrid(a+np.arange(z.shape[1])*step,b+np.arange(z.shape[0])*step)
    dist=sh.distance(bounds.exterior,sh.points(xx,yy))
    Z=np.where(sh.contains_xy(bounds,xx,yy),np.maximum(z,1)*np.minimum(1,dist/76)-.109,-.39)
    v=m.verts([(x,y,h) for x,y,h in zip(xx.ravel(),yy.ravel(),Z.ravel())])
    n=len(Z[0])
    for j in range(len(Z)-1):
        for i in range(n-1):
            if Z[j:j+2,i:i+2].max()<-.11:continue
            k=i+j*n
            m.index(v,[(k,k+1,k+n+1),(k,k+n+1,k+n)],'woods')
    # Return an interpolant for roots set behind the southern road.
    def f(x,y):
        u=(x-a)/step;v=(y-b)/step
        if not (0<=u<Z.shape[1]-1 and 0<=v<Z.shape[0]-1):return -.109
        i,j=int(u),int(v);u-=i;v-=j
        h=Z[j,i]*(1-max(u,v))+Z[j+1,i+1]*min(u,v)
        h+=(u-v)*Z[j,i+1] if u>v else (v-u)*Z[j+1,i]
        return float(max(-.109,h))
    s.meta['external_crest_m']=round(float(Z.max()),2)
    return bounds,f


def roads(s):
    p=s.part('12_context','city_routes','校外干道与有轨电车走廊',level=3)
    reserve=[]
    for w in [*records('highway'),*records('railway')]:
        israil=w['type']=='railway'
        width={'primary':9.1,'secondary':7.84,'tertiary':6.04,
               'primary_link':5.7,'trunk':10.88,'tram':2.54}[w['kind']]
        line=sh.LineString(w['p'])
        reserve.append(line.buffer(width/2+1.42,quad_segs=2))
        if 'side_entries' in s.meta:
            from west_street import ROAD_IDS
            if w['id'] in ROAD_IDS:continue
        points=w['p']
        if 'tram' in s.meta:
            from tram_road import distant
            points=distant(w['id'],points)
        for a,b in zip(points,points[1:]):
            if a is None or b is None:continue
            if hypot(b[0]-a[0],b[1]-a[1])<.25:continue
            p.wall('base' if israil else 'asphalt',a,b,-.161,-.065+(w['id']%7)*.001,width,.38)
            if israil:
                p.wall('steel',a,b,-.062,-.02,.38,.11)
            elif width>7:p.wall('line',a,b,-.062,-.044,.109,.06)
    return sh.union_all(reserve)


def skyline(s,t,net,park):
    from terrain import fill,polygons
    from greenery import grove
    from lake_bay import woodland
    from plants import bulb
    rng=Random(48719)
    m=s.part('12_context','housing_skyline','校外居住街区 | 实测轮廓与分级体量',level=3)
    retail=s.part('12_context','commercial','校外产业园与商业用地',level=3)
    q=s.part('12_context','yards','街区场坪与植被带',level=3)
    roads_mask=roads(s)
    south,ground=ridge(s)
    occupied=sh.union_all([sh.Polygon(a).buffer(0) for a in s.exclusion])
    site=polygon(geo([(263,330),(326,310),(342,310),(371,358),(382,364),(390,373),
                      (401,380),(403,402),(408,417),(344,428),(263,419)]))
    protected=sh.union_all([site,occupied,roads_mask,sh.union_all(net.mask),t.all_water,south])
    sh.prepare(protected)
    def building(p,x,y,w,d,f,a,kind):
        industrial=kind=='industrial'
        hh=5.2 if industrial else 3.15
        h=hh*f
        mat='alloy' if industrial else rng.choice(['mist','dust','shell','mist'])
        p.box(mat,x,y,h/2-.047,w,d,h+.041,a)
        p.box('alloy' if industrial else 'dust',x,y,h+.471,w+.28,d+.29,1.08,a)
        if not industrial:
            p.box('mist',x,y,h+2.1,w*.32,d*.58,2.22,a)
            for j in range(0,f,2):
                z=j*hh+1.56
                for sgn in (-1,1):
                    dx,dy=rotate(0,sgn*d*.503,a)
                    p.box('distant_window',x+dx,y+dy,z,w*.909,.23,1.61,a)
            for frac in (-.28,.29):
                dx,dy=rotate(frac*w,0,a)
                p.box('shell',x+dx,y+dy,h/2,w*.094,d+.76,h+.31,a)
        else:
            for j in (-1,1):
                dx,dy=rotate(w*.21*j,0,a)
                p.box('dust',x+dx,y+dy,h+1.09,w*.079,d*.76,.42,a)

    known=[];residential=0;industrial=0
    for w in records('building'):
        a=polygon(w['p'])
        if a.intersects(site) or a.area>14000:continue
        if a.area<74:continue
        p=a.minimum_rotated_rectangle
        x,y=p.centroid.coords[0]
        v=np.array(p.exterior.coords);L=np.linalg.norm(v[1:]-v[:-1],axis=1)
        idx=L.argmax();u,v0=v[idx+1]-v[idx]
        f=w.get('levels',max(2,min(11,round(a.area/274))))
        building(m,x,y,float(L.max()),float(L.min()),f,atan2(v0,u),w['kind'])
        known.append(p)
    known_mask=sh.union_all(known)
    areas=[(f['kind'],polygon(f['p'])) for f in records('landuse')]
    # Rows of dark roofs on the near east bank and on the northern side of
    # the tram stop are visible in the Nov/Dec 2026 scenes. Heights provisional.
    areas+=[
        ('village',polygon(geo([(391,370),(402,362),(417,370),(420,386),(414,407),(406,403)]))),
        ('residential',polygon(geo([(432,257),(452,246),(477,303),(458,312)]))),
        ('residential',polygon(geo([(490,458),(504,455),(537,466),(525,503),(487,498)]))),
        ('residential',polygon(geo([(506,201),(535,199),(541,235),(513,237)])))]
    districts=[]
    for kind,G in areas:
        if kind=='farmland' or G.area<640:continue
        if any(poly.intersection(G).area>.39*G.area for poly in districts):continue
        districts.append(G)
        area=G.difference(protected).difference(known_mask)
        if area.is_empty:continue
        fill(q,'estate' if kind in ('industrial','commercial') else 'meadow',area,-.091)
        minrect=G.minimum_rotated_rectangle
        x,y=minrect.centroid.coords[0]
        A=np.array(minrect.exterior.coords)
        vecs=A[1:]-A[:-1]
        i=np.argmax(np.abs(vecs[:,0])/np.linalg.norm(vecs,axis=1))
        a=atan2(vecs[i,1],vecs[i,0])
        a=((a+pi*.5)%pi)-pi*.5
        g=spin(area,-a,origin=(x,y),use_radians=True)
        left,bottom,right,top=g.bounds
        if kind=='industrial':width,depth,stepx,stepy=76.,49.,96.,72.
        elif kind=='village':width,depth,stepx,stepy=24.,13.,31.,24.
        else:width,depth,stepx,stepy=42.,15.8,59.,56.
        ns=max(1,int((right-left)/stepx+.45));nt=max(1,int((top-bottom)/stepy+.45))
        for j in range(nt):
            for i in range(ns):
                u=left+(i+.5)*(right-left)/ns
                v=bottom+(j+.5)*(top-bottom)/nt
                if not sh.contains_xy(g,u,v):continue
                w=min(width,(right-left)/ns*.78);d=min(depth,(top-bottom)/nt*.74)
                r=sh.box(u-w*.5,v-d*.5,u+w*.5,v+d*.5)
                if r.intersection(g).area<.93*r.area:continue
                X,Y=rotate(u-x,v-y,a);X+=x;Y+=y
                if kind=='industrial':
                    f=rng.randint(2,4);industrial+=1
                elif kind=='village':
                    f=rng.randint(4,6);residential+=1
                elif kind=='residential':
                    f=rng.choice([8,11,14,17,17,19,21]);residential+=1
                else:
                    f=rng.randint(3,8);industrial+=1
                building(m if kind in ('village','residential') else retail,X,Y,w,d,f,a,kind)
    blocks=sh.union_all(districts)
    fields=farm(s,t,sh.union_all([blocks,roads_mask,site]))
    s.meta['city']=dict(mapped=len(known),inferred_residential=residential,
         inferred_other=industrial,reference='OSM and Sentinel-2 2026-11-30')
    # Southern woodland outside the gated site. Wider, lightweight masses on
    # the high horizon. Suppress crowns around the approach to Taihu Avenue.
    margin=sh.union_all([roads_mask,blocks,t.all_water,fields,site,known_mask.buffer(5.43)])
    sh.prepare(margin);sh.prepare(south)
    for j in range(4300):
        u=rng.uniform(275,475);v=rng.uniform(421,623)
        x,y=pixel(u,v)
        if not sh.contains_xy(south,x,y) or sh.contains_xy(margin,x,y):continue
        c=rng.choice([0,1,1,4])
        if -1490.<y and 341.<x<893.:
            variant=j%3
            p=park.proto(f'leaf_distant_{c}_fork_{variant}','南山东坡混交林',3,
                         woodland,c,variant)
        else:
            p=park.proto(f'leaf_distant_{c}','南山远景林木',3,grove,c,True)
        p.add(x,y,ground(x,y)-1.45,rng.random()*pi,rng.uniform(1.53,2.63))
    s.meta['city']['planted_south']=sum(len(a.transforms) for a in s.parts if a.key.startswith('leaf_distant_'))
    from lake_bay import districts,trees
    districts(s,t.bay)
    trees(s,t,sh.union_all([roads_mask,blocks,t.all_water.buffer(8.),site,known_mask.buffer(6.1)]))
    return margin
