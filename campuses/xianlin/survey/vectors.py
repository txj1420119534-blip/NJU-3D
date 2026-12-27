"""Extract a limited OSM snapshot and project its labelled features into Xianlin XY."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from pyproj import Transformer
import shapely as sh
from shapely.geometry import mapping, shape


HERE = Path(__file__).resolve().parent
CREDIT = "© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
BOX = "118.9448,32.1106,118.9615,32.129"
SOURCE = "https://api.openstreetmap.org/api/0.6/map?bbox=" + BOX
ORIGIN = 1985941955
BOUNDARY = 89910837
PROJECTION = Transformer.from_crs(4326, 32650, always_xy=True)
INVERSE = Transformer.from_crs(32650, 4326, always_xy=True)
KEYS = set("""name amenity building building:levels building:part building:material
    height min_height min_level roof:shape roof:height natural water waterway
    layer landuse barrier highway service bridge leisure sport surface width
    lanes place entrance area tunnel covered footway cycleway man_made
    step_count incline oneway""".split())


def write(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        f.write('\n')


def tags(item):
    return {t.get('k'): t.get('v') for t in item.findall('tag') if t.get('k') in KEYS}


def classify(item, attrs):
    """Return a geometry class, never infer a building from a named point."""
    key = int(item.get('id'))
    if item.tag == 'node':
        if attrs.get('barrier') == 'gate':
            return 'gate'
        if attrs.get('entrance'):
            return 'entry'
        if attrs.get('natural') == 'peak':
            return 'peak'
        if key == 1986044613:
            return 'landmark'
        return
    if key == BOUNDARY:
        return 'boundary'
    if 'building' in attrs:
        return 'building'
    if attrs.get('natural') == 'water':
        return 'water'
    if attrs.get('waterway') == 'stream':
        return 'stream'
    if attrs.get('man_made') == 'embankment':
        return 'embankment'
    if attrs.get('natural') == 'cliff':
        return 'cliff'
    if 'highway' in attrs:
        if attrs.get('area') == 'yes':
            return 'plaza'
        if attrs.get('bridge') not in (None, 'no'):
            return 'bridge'
        if attrs.get('tunnel') not in (None, 'no'):
            return 'tunnel'
        return 'road'
    if attrs.get('amenity') in ('parking', 'bicycle_parking'):
        return 'parking'
    if attrs.get('leisure') == 'sports_centre':
        return 'stadium'
    if attrs.get('leisure') == 'pitch':
        return 'track' if key in (2553425, 350505109) else 'pitch'
    if attrs.get('place') == 'square' or attrs.get('leisure') == 'common' or '广场' in attrs.get('name',''):
        return 'plaza'
    if (attrs.get('landuse') in ('grass','recreation_ground','common') or
            attrs.get('natural') == 'wood' or attrs.get('leisure') in ('garden','park')):
        return 'green'
    if attrs.get('landuse') == 'construction':
        return 'construction'


LINES = {'road','bridge','tunnel','stream','embankment','cliff'}


def extract(src):
    """Keep original lon/lat for campus geometry. Trim long peripheral road lines."""
    root = ET.parse(src).getroot()
    bounds = root.find('bounds')
    values = [float(bounds.get(k)) for k in ('minlon','minlat','maxlon','maxlat')]
    if values != list(map(float, BOX.split(','))):
        raise ValueError('Use the documented OSM map extent')
    nodes = {n.get('id'): (float(n.get('lon')),float(n.get('lat'))) for n in root.findall('node')}
    ways = {w.get('id'): w for w in root.findall('way')}
    def points(way):
        return [nodes[p.get('ref')] for p in way.findall('nd')]
    campus = sh.Polygon(points(ways[str(BOUNDARY)]))
    region = sh.transform(campus, PROJECTION.transform, interleaved=False)
    local = sh.transform(region.buffer(10), INVERSE.transform, interleaved=False)
    fringe = sh.transform(region.buffer(100), INVERSE.transform, interleaved=False)
    features = []
    for item in root:
        if item.tag not in ('way','relation','node'):
            continue
        attrs = tags(item)
        kind = classify(item, attrs)
        if not kind:
            continue
        key = item.tag[0] + item.get('id')
        if item.tag == 'node':
            geo = sh.Point(nodes[item.get('id')])
        elif item.tag == 'relation':
            if item.find("tag[@k='type'][@v='multipolygon']") is None:
                continue
            members = [(q.get('role'), ways[q.get('ref')]) for q in item.findall('member')
                       if q.get('type') == 'way' and q.get('ref') in ways]
            if not members or not any(local.intersects(sh.LineString(points(w))) for role,w in members):
                continue
            if len(members) != len(item.findall('member')):
                raise ValueError(('Incomplete relation', key))
            if any(points(w)[0] != points(w)[-1] for role,w in members):
                raise ValueError(('Open member', key))
            shells = [sh.Polygon(points(w)) for role,w in members if role == 'outer']
            holes = [sh.Polygon(points(w)) for role,w in members if role == 'inner']
            geo = sh.union_all(shells).difference(sh.union_all(holes))
            if sum(len(p.interiors) for p in sh.get_parts(geo)) != len(holes):
                raise ValueError(('Unexpected hole count', key))
        else:
            pts = points(item)
            if kind in LINES:
                geo = sh.LineString(pts)
            elif len(pts) >= 4 and pts[0] == pts[-1]:
                geo = sh.Polygon(pts)
            else:
                continue
        if kind in ('road','tunnel','bridge'):
            if not geo.intersects(fringe):
                continue
            arterial = attrs.get('highway') in ('primary','secondary','tertiary','trunk')
            geo = geo.intersection(fringe if arterial or kind=='tunnel' else local)
            if geo.is_empty or not geo.length:
                continue
        elif kind == 'green':
            if not geo.intersects(campus):
                continue
            geo = geo.intersection(campus)
            if geo.area < 1e-10:
                continue
        elif not campus.covers(geo.representative_point()) and not (
                kind == 'gate' and local.intersects(geo)):
            continue
        if not geo.is_valid:
            if key != 'w448907846':
                raise ValueError(('Invalid input', key))
            # 25th dormitory has a ~0.03 square metre bow-tie spur.
            geo = max(sh.get_parts(sh.make_valid(geo)), key=lambda x:x.area)
        if geo.geom_type in ('Polygon','MultiPolygon'):
            geo = sh.orient_polygons(geo)
        features.append(dict(type='Feature',id=key,properties=dict(
            kind=kind,version=int(item.get('version')),date=item.get('timestamp')[:10],tags=attrs),
            geometry=mapping(geo)))
    return dict(type='FeatureCollection',attribution=CREDIT,license=LICENSE,
                source=SOURCE,features=features)


def project(data):
    """Split disconnected polygons without erasing their holes or double-counting lakes."""
    items = []
    by_id = {q['id']:q for q in data['features']}
    lonlat = by_id['n'+str(ORIGIN)]['geometry']['coordinates']
    x0,y0 = PROJECTION.transform(*lonlat)
    def xy(x,y):
        e,n = PROJECTION.transform(x,y)
        return e-x0,n-y0
    parts = {k:sh.transform(shape(q['geometry']), xy, interleaved=False) for k,q in by_id.items()}
    for k,p in parts.items():
        if not p.is_valid:
            raise ValueError(('Invalid geometry after projection',k,sh.is_valid_reason(p)))
    # The canal surface encompasses both named lakes on the map.
    lakes = sh.union_all([parts['w608727919'], parts['w608727939']])
    parts['w99814416'] = parts['w99814416'].difference(lakes)
    for k,geo in parts.items():
        attrs = by_id[k]['properties']
        kind,t = attrs['kind'],attrs['tags']
        targets = sorted(sh.get_parts(geo),key=lambda p:(-p.area,-p.length))
        j = 0
        for p in targets:
            if p.is_empty:
                continue
            if kind in LINES and (p.geom_type != 'LineString' or p.length < .02):
                continue
            if kind not in LINES and kind not in ('gate','entry','peak','landmark'):
                if p.geom_type != 'Polygon' or p.area < .03:
                    continue
                p = sh.orient_polygons(p)
            j += 1
            out = dict(id=k if j==1 else f'{k}.{j}', kind=kind, tags=t,
                       date=attrs['date'],geometry=mapping(p))
            if k == 'w609155592':
                # Earlier unlabelled chemistry wing duplicates a newer six-storey part.
                out.update(kind='reference', role='superseded', covered_by='w609088088')
            if kind == 'bridge':
                out['role'] = ('boardwalk' if t.get('bridge')=='boardwalk' else
                               'skywalk' if t.get('layer')=='2' else 'deck')
            items.append(out)
    return dict(crs='EPSG:32650',origin=[x0,y0],origin_id='n'+str(ORIGIN),
                bounds=parts['w'+str(BOUNDARY)].bounds,attribution=CREDIT,
                license=LICENSE,items=items,counts=dict(Counter(o['kind'] for o in items)))


def build(dest):
    path = HERE/'xianlin.geojson'
    result = project(json.loads(path.read_text(encoding='utf8')))
    result['source_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    write(dest/'vectors.json', result)
    return result


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest", type=Path)
    cli.add_argument("--xml", type=Path)
    args = cli.parse_args()
    if args.xml:
        write(args.dest, extract(args.xml))
    else:
        args.dest.mkdir(parents=True,exist_ok=False)
        print(build(args.dest)['counts'])
