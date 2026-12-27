"""Optional district outside the university. Rebuild from one unmodified OSM XML extract."""
from collections import Counter
from pathlib import Path
import json
import sys
from xml.etree import ElementTree as ET

import shapely as sh
from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vectors

BOX = "118.9401,32.1060,118.9660,32.1330"
SOURCE = "https://api.openstreetmap.org/api/0.6/map?bbox=" + BOX
BUFFER = 450
TAGS = ['name','building','building:levels','roof:shape','height','highway','bridge',
        'width','surface','layer','tunnel','water','waterway','natural','lanes','oneway','railway']


def category(tags):
    if tags.get('railway') in ('subway','light_rail','rail'):
        return 'rail'
    if tags.get('building') and tags['building'] != 'no':
        return 'building'
    if tags.get('natural') == 'water':
        return 'water'
    if tags.get('waterway') in ('canal','river','stream','ditch'):
        return 'culvert' if 'tunnel' in tags else 'stream'
    if tags.get('highway') in ('footway','steps','path','pedestrian') and 'tunnel' not in tags:
        return
    if 'highway' in tags and tags.get('area') != 'yes':
        if tags.get('highway') in ('platform','cycleway','track','construction'):
            return
        return 'tunnel' if 'tunnel' in tags else 'bridge' if 'bridge' in tags else 'road'


def cut_part(line, prior):
    """Remove portions of long ways already present in the campus centreline set."""
    parts = []
    for s in sh.get_parts(line):
        if s.geom_type != 'LineString':
            continue
        # Projection happens on either side of the first crop endpoint.
        # Project old endpoints back to the new line, using their exact XY at the seam.
        trimmed = s.difference(prior.buffer(.08))
        for part in sh.get_parts(trimmed):
            if part.geom_type != 'LineString' or part.length < .2:
                continue
            pts = list(part.coords)
            for k in (0, -1):
                near = sh.Point(pts[k])
                if near.distance(prior) < .2:
                    p = min((end for h in sh.get_parts(prior) for end in (h.coords[0],h.coords[-1])),
                            key=lambda a: sh.Point(a).distance(near))
                    if sh.Point(p).distance(near) < .2:
                        pts[k] = p
            parts.append(sh.LineString(pts))
    return parts


def extract(path):
    main = vectors.project(json.loads((HERE.parent/'xianlin.geojson').read_text()))
    old = {}
    for item in main['items']:
        old.setdefault(item['id'].split('.')[0], []).append(shape(item['geometry']))
    campus = old['w89910837'][0]
    extent = campus.buffer(BUFFER)
    source = ET.parse(path).getroot()
    bounds = source.find('bounds')
    if [float(bounds.get(k)) for k in ('minlon','minlat','maxlon','maxlat')] != list(map(float, BOX.split(','))):
        raise ValueError('Check district source extent')
    nodes = {n.get('id'): (float(n.get('lon')),float(n.get('lat'))) for n in source.findall('node')}
    ways = {w.get('id'): w for w in source.findall('way')}
    x0, y0 = main['origin']

    def coords(way):
        def point(key):
            x,y = vectors.PROJECTION.transform(*nodes[key])
            return x-x0, y-y0
        return [point(q.get('ref')) for q in way.findall('nd')]

    items, links = [], []
    river = sh.Polygon(coords(ways['118862362']))
    # A tagged outer way is already represented by its courtyard relation.
    relation = source.find("relation[@id='19161478']")
    if relation is None or relation.find("member[@ref='1388745339'][@role='outer']") is None:
        raise ValueError("Review district courtyard geometry")
    for obj in source:
        if obj.tag not in ('way','relation'):
            continue
        key = obj.tag[0] + obj.get('id')
        tags = {t.get('k'):t.get('v') for t in obj.findall('tag')}
        if key == 'w1388745339':
            continue
        kind = category(tags)
        if not kind:
            continue
        polygon = kind in ('building','water')
        if key in old and (polygon or old[key][0].geom_type != 'LineString'):
            continue
        if obj.tag == 'relation':
            if not polygon or tags.get('type') != 'multipolygon':
                continue
            members = [m for m in obj.findall('member') if m.get('type')=='way']
            if any(m.get('ref') not in ways for m in members):
                continue
            def rings(role):
                return sh.union_all([sh.Polygon(coords(ways[m.get('ref')]))
                                     for m in members if m.get('role')==role])
            geometry = rings('outer').difference(rings('inner'))
        elif polygon:
            xy = coords(obj)
            if xy[0] != xy[-1]:
                continue
            geometry = sh.Polygon(xy)
        else:
            geometry = sh.LineString(coords(obj))
        if not geometry.is_valid:
            geometry = sh.make_valid(geometry)
        if key == 'w1525414405':
            geometry = geometry.difference(river)
        if not geometry.intersects(extent):
            continue
        if kind == 'building':
            # Preserve whole footprints at the outer limit. Omit all names and address metadata.
            if campus.intersects(geometry) or not extent.covers(geometry.representative_point()):
                continue
            tags.pop('name',None)
        else:
            geometry = geometry.intersection(extent)
        if geometry.is_empty:
            continue
        if key in old:
            # Do not duplicate any campus identifier. Extensions are optional separate lines.
            pieces = cut_part(geometry, sh.union_all(old[key]))
        else:
            pieces = list(sh.get_parts(geometry))
        kept = 0
        for piece in pieces:
            if polygon:
                if piece.geom_type != 'Polygon' or piece.area < 4:
                    continue
                piece = sh.orient_polygons(piece)
            elif piece.geom_type != 'LineString' or piece.length < .5:
                continue
            kept += 1
            name = key if kept == 1 else f'{key}.{kept}'
            item = dict(id=name, kind=kind, tags={k:tags[k] for k in TAGS if k in tags},
                        date=obj.get('timestamp')[:10], geometry=mapping(piece))
            if kind == 'bridge':
                item['role'] = 'deck'
            if key in old:
                item.update(id=f'ext-{key}-{kept}', extension_of=key)
                links.append(item)
            else:
                items.append(item)
    ids = [q['id'] for q in items+links]
    if len(ids) != len(set(ids)) or set(ids) & set(q['id'] for q in main['items']):
        raise ValueError('Duplicate ID')
    for group in ('building', 'water'):
        geoms = [shape(q['geometry']) for q in items if q['kind'] == group]
        if abs(sum(q.area for q in geoms)-sh.union_all(geoms).area) > .01:
            raise ValueError(('Overlapping district surfaces', group))
    return dict(crs=main['crs'], origin=main['origin'], origin_id=main['origin_id'],
                source=SOURCE, attribution=vectors.CREDIT, license=vectors.LICENSE,
                bounds=sh.total_bounds([shape(i['geometry']) for i in items+links]).tolist(),
                radius_m=BUFFER, counts=dict(Counter(i['kind'] for i in items)),
                items=items, extensions=links)


if __name__ == '__main__':
    src, target = map(Path,sys.argv[1:])
    result = extract(src)
    vectors.write(target, result)
    print(result['bounds'], result['counts'], len(result['extensions']))
