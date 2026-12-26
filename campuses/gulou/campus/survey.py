"""Prepare metric ground, roads, courtyards, plantings and building frames.

Run in the GIS environment. The small WGS84 source extract is a separate
ODbL database © OpenStreetMap contributors. No Blender dependencies here.
"""
import argparse
import json
import math
from pathlib import Path
import random
from xml.etree import ElementTree

from pyproj import Transformer
import shapely as shp
from shapely import affinity
from shapely.geometry import Point, Polygon, LineString, box, shape, mapping


BOUNDARY, NORTH, HALL, WEST = 88779953, 88778620, 88778619, 88778613
CONTROL = {NORTH:'north', HALL:'hall', WEST:'west'}
SNAPSHOT = Path(__file__).with_name('gulou.geojson')
COPYRIGHT = '© OpenStreetMap contributors • https://www.openstreetmap.org/copyright • ODbL 1.0'
KEYS = ('building','building:levels','roof:shape','height','layer','highway','leisure','sport',
        'natural','landuse','amenity','name','barrier')


def extract(src, dest):
    """Optional refresh from the OSM map XML. Strip unused and personal metadata."""
    doc = ElementTree.parse(src)
    nodes = {n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in doc.findall('node')}
    def geom(way, linear=False):
        v = [nodes[ref.get('ref')] for ref in way.findall('nd')]
        return Polygon(v) if not linear and len(v)>=4 and v[0]==v[-1] else LineString(v)
    bound = geom(doc.find("way[@id='%s']"%BOUNDARY))
    features = []
    for ob in doc.findall('way')+doc.findall('node'):
        t = {i.get('k'):i.get('v') for i in ob.findall('tag') if i.get('k') in KEYS}
        idx = int(ob.get('id'))
        if ob.tag=='node':
            p = Point(nodes[str(idx)])
            if t.get('barrier')!='gate' or p.distance(bound)>.00013:
                continue
        else:
            # A closed highway can be a roundabout. A pedestrian plaza is
            # an area only when explicitly tagged that way.
            linear='highway' in t and not any(tag.get('k')=='area' and tag.get('v')=='yes'
                                               for tag in ob.findall('tag'))
            p = geom(ob,linear)
            if not p.intersects(bound):
                continue
            if 'building' in t:
                if not bound.covers(p.representative_point()):
                    continue
            elif 'highway' in t:
                p = p.intersection(bound)
                if p.length<.000003:
                    continue
            elif not (idx==BOUNDARY or t.get('landuse') in ('grass','village_green') or
                      t.get('natural') in ('wood','water') or t.get('amenity')=='parking'
                      or 'leisure' in t):
                continue
        features.append(dict(type='Feature',id=idx,properties=t,geometry=mapping(p)))
    with dest.open('x') as f:
        f.write('{"type":"FeatureCollection","attribution":"'+COPYRIGHT+'",\n"features":[\n')
        f.write(',\n'.join(json.dumps(item,ensure_ascii=False,separators=(',',':'))
                          for item in sorted(features,key=lambda it:it['id'])))
        f.write('\n]}\n')


def local_map(path):
    project = Transformer.from_crs(4326,32650,always_xy=True).transform
    features = json.loads(path.read_text())['features']
    data = {obj['id']:(obj['properties'],shp.transform(shape(obj["geometry"]),project,interleaved=False)) for obj in features}
    x0,y0 = data[NORTH][1].centroid.coords[0]
    return [x0,y0],{i:(t,affinity.translate(p,-x0,-y0)) for i,(t,p) in data.items()}


def xy(p):
    return [[round(x,4),round(y,4)] for x,y in p.coords]


def frame(p):
    """Fit local X to the rectangle edge nearest projected east."""
    r = p.minimum_rotated_rectangle
    a,b,c = list(r.exterior.coords)[:3]
    angle = math.atan2(b[1]-a[1],b[0]-a[0])
    w,d = math.dist(a,b),math.dist(b,c)
    if abs(math.cos(angle))<.70710678:
        w,d = d,w
        angle += math.pi/2
    angle = (angle+math.pi/2)%math.pi-math.pi/2
    return [round(v,5) for v in [r.centroid.x,r.centroid.y,angle,w,d]]


def rect(f,w,d):
    x,y,a = f[:3]
    return affinity.translate(affinity.rotate(box(-w/2,-d/2,w/2,d/2),a,use_radians=True),x,y)


def triangles(p):
    result = []
    for poly in shp.get_parts(p):
        if poly.geom_type=='Polygon' and poly.area>.01:
            for tri in shp.get_parts(shp.constrained_delaunay_triangles(poly)):
                if tri.area>.0001:
                    result.append(xy(shp.orient_polygons(tri).exterior)[:3])
    return result


def generate(src):
    rng = random.Random(19020520)
    origin,data = local_map(src)
    boundary = data[BOUNDARY][1]
    buildings,ground,roads,sports = [],{},[],[]
    shells,wood,greens,play,water,parking = [],[],[],[],[],[]
    markers,boulevard = [],[]
    for idx,(t,p) in data.items():
        if 'building' in t:
            if idx==99978645:  # co-located canteen and upper teaching block
                continue
            f = frame(p)
            if idx in CONTROL:
                if idx==NORTH:
                    f[:2] = (0.,0.)
                w,d = {NORTH:(64.57,21.53),WEST:(22.95,57.),HALL:(33.9,24.6)}[idx]
                body = rect(f,w,d)
            else:
                body = p
            record = dict(id=idx, label=t.get('name',''),kind=t['building'],frame=f,
                          levels=t.get('building:levels'),height=t.get('height'),
                          ring=xy(shp.orient_polygons(p).exterior)[:-1],asset=CONTROL.get(idx))
            if idx==1191601260:
                upper = data[99978645][1]
                assert upper.intersection(p).area/upper.union(p).area>.98
                record.update(also=99978645,label='南园教学楼 / 食堂')
            centre = p.representative_point()
            record["plant"]=[*xy(centre)[0],round(p.boundary.distance(centre),3)]
            buildings.append(record)
            shells.append(body)
        elif 'highway' in t:
            kind=t['highway']
            w={'footway':2.15,'service':4.65,'steps':2.6,'tertiary':14,
               'residential':5.7,'pedestrian':4.2}.get(kind,3.2)
            if kind=='tertiary':
                boulevard.extend(xy(p) if p.geom_type=='LineString' else [])
            roads.append((kind,p,0. if p.geom_type in ('Polygon','MultiPolygon') else w))
        elif t.get('leisure') in ('pitch','track','stadium','playground'):
            sports.append((idx,t.get('sport','playground'),frame(p),xy(shp.orient_polygons(p).exterior)[:-1]))
            play.append(p)
        elif t.get('natural')=='wood':
            wood.append(p)
        elif t.get('landuse') in ('grass','village_green'):
            greens.append(p)
        elif t.get('natural')=='water':
            water.append(p)
        elif t.get('amenity')=='parking':
            parking.append(p)
        elif t.get('barrier')=='gate':
            markers.append([t.get('name',''),*xy(p)[0]])

    footprints = shp.union_all(shells)
    # At a road junction union the surface before meshing. A footway crossing
    # a carriageway yields to asphalt. Actual building volume takes precedence.
    def pavement(p,w):
        return p.buffer(w/2,quad_segs=3) if w else p
    vehicle = shp.union_all([pavement(p,w) for k,p,w in roads
                            if k in ('service','residential','tertiary')])
    path = shp.union_all([pavement(p,w) for k,p,w in roads
                         if k not in ('service','residential','tertiary')])
    apron=[]
    for item in buildings:
        if item['asset']:
            x,y,r,w,d = item['frame']
            if item['asset']=='hall':
                apron.append(affinity.translate(affinity.rotate(box(12.1,-11,23.4,11),r,origin=(0,0),
                                                               use_radians=True),x,y))
            elif item['asset']=='west':
                apron.append(affinity.translate(affinity.rotate(box(9.9,-12,15.4,12),r,origin=(0,0),
                                                               use_radians=True),x,y))
            else:
                apron.append(affinity.rotate(box(-8,-22,8,-10),r,origin=(0,0),use_radians=True))
    pond=shp.union_all(water)
    no_paving=footprints.union(pond)
    asphalt = vehicle.intersection(boundary).difference(no_paving)
    court = shp.union_all([path,*apron]).intersection(boundary).difference(no_paving.union(asphalt))
    paved = asphalt.union(court)
    rim = paved.buffer(.19,quad_segs=2).difference(paved.union(no_paving)).intersection(boundary)
    # Isolate local grade breaks instead of sending a slope across the
    # campus on one large triangle. West ground falls by 1.59 m to the rear.
    wx,wy,angle,*_ = frame(data[WEST][1])
    # The origin of West's main body sits 1.33 m east of the full footprint.
    wx+=1.33*math.cos(angle)
    wy+=1.33*math.sin(angle)
    cuts=[]
    for x1,x2 in ((-22,-15),(-15,-10),(-10,8)):
        for y1,y2 in ((-35,-30),(-30,30),(30,35)):
            parts=[box(x1,y1,x2,y2)]
            # At each corner two ramps meet. Split along the crease, from
            # the low vertex to its opposite. Each resulting face is planar.
            if x1!=-15 and y1!=-30:
                a,b=(x2,x1) if x1==-22 else (x1,x2)
                c,d=(y2,y1) if y1==-35 else (y1,y2)
                parts=[Polygon([(a,c),(a,d),(b,d)]),Polygon([(a,c),(b,c),(b,d)])]
            for part in parts:
                tile=affinity.rotate(part,angle,origin=(0,0),use_radians=True)
                cuts.append(affinity.translate(tile,wx,wy))
    mask=shp.union_all(cuts)
    courts=shp.union_all(play)
    parking_surface=shp.union_all(parking).difference(paved.union(no_paving).union(courts))
    for k,p in [('green',boundary),('asphalt',asphalt),('walk',court),('rim',rim),
                ('parking',parking_surface),
                ('lawn',shp.union_all(greens).difference(footprints.union(paved))),
                ('pond',pond)]:
        ground[k] = triangles(p.difference(mask))
        for tile in cuts:
            ground[k].extend(triangles(p.intersection(tile)))
    blockers=shp.union_all([footprints.buffer(2.65),paved.buffer(.75),
                             *[p.buffer(.95) for p in play+parking+water+apron]])
    field=boundary.buffer(-1.15).difference(blockers)
    forest=shp.union_all(wood)
    grass=shp.union_all(greens)
    for geo in (field,forest,grass):
        shp.prepare(geo)
    trees,lamps = [],[]
    def plant(x,y,dense=False):
        if not shp.contains_xy(field,x,y):
            return
        if shp.contains_xy(grass,x,y) and not dense:
            return
        if (x+4)**2+(y+44)**2<27**2:
            return
        if any(abs(a-x)<4 and (a-x)**2+(b-y)**2 < (3.45 if dense else 4.35)**2
               for a,b,*_ in trees):
            return
        trees.append([round(x,2),round(y,2),rng.randrange(6),round(rng.uniform(.68,1.12),3)])
    for k,p,w in roads:
        for line in shp.get_parts(p):
            if line.geom_type!='LineString' or line.length<11:
                continue
            for s in range(5,int(line.length)-1,9):
                o = line.interpolate(s)
                a = line.interpolate(s+1)
                nx,ny = a.y-o.y,o.x-a.x
                for sign in (-1,1):
                    offset = (w/2+1.85)*sign
                    if rng.random()<.83:
                        plant(o.x+offset*nx,o.y+offset*ny,True)
                if s%36==5:
                    pt = Point(o.x-nx*(w/2+.88),o.y-ny*(w/2+.88))
                    if field.contains(pt):
                        lamps.append(xy(pt)[0])
    left,bottom,right,top = field.bounds
    for _ in range(8800):
        x,y = rng.uniform(left,right),rng.uniform(bottom,top)
        dense=bool(shp.contains_xy(forest,x,y))
        if dense or rng.random()<.21:
            plant(x,y,dense)
    overlaps=[]
    for j,p in enumerate(shells):
        for i,q in enumerate(shells[:j]):
            v = p.intersection(q).area
            if v>.1:
                overlaps.append([buildings[j]['id'],buildings[i]['id'],round(v,2)])
    report=dict(attribution=COPYRIGHT,epsg=32650,origin=origin,area_m2=round(boundary.area,1),
                features=len(data),source_buildings=len(buildings)+1,bodies=len(buildings),
                alignments={o['asset']:o['frame'] for o in buildings if o['asset']},
                overlap_m2=overlaps,trees=len(trees),roads=len(roads),road_m=round(sum(p.length for k,p,w in roads if w),2),
                plazas=sum(w==0 for k,p,w in roads),
                plaza_m2=round(sum(p.area for k,p,w in roads if not w),2),
                paved_building_overlap_m2=round(paved.intersection(footprints).area,5),
                water_paving_overlap_m2=round(pond.intersection(paved).area,5),
                sports_parking_overlap_m2=round(courts.intersection(parking_surface).area,5),
                sports=len(sports),lamps=len(lamps),gates=markers)
    return dict(report=report,ground=ground,buildings=buildings,sports=sports,trees=trees,
                lamps=lamps,west_grade=[wx,wy,angle],border=xy(shp.orient_polygons(boundary).exterior),boulevard=boulevard,pond=frame(water[0]))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--xml',type=Path,help='Optional offline refresh into a NEW GeoJSON')
    args=ap.parse_args()
    if args.xml:
        extract(args.xml,args.out)
    else:
        result=generate(SNAPSHOT)
        print(json.dumps(result['report'],ensure_ascii=False))
        args.out.mkdir(exist_ok=True,parents=True)
        with (args.out/'metric.json').open('x') as f:
            json.dump(result,f,ensure_ascii=False,separators=(',',':'))
