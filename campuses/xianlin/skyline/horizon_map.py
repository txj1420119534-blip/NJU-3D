"""Map the visible roads and open spaces beyond the Xianlin campus in high views.

Input and derived vectors © OpenStreetMap contributors, ODbL 1.0. Keep all
raw XML local. Coordinates in metres relative to the same grid origin as
far.json. This is a distant colour layer; it does not supply navigable roads.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, PngImagePlugin
from rasterio.features import rasterize
from rasterio.transform import from_origin
import shapely as sh
from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract

WEST, NORTH, EDGE = -2680, 3408, 5120
AREA = sh.box(WEST, NORTH - EDGE, WEST + EDGE, NORTH)
CREDIT = '© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0'
DIMS = {
    'motorway': 11.5,
    'trunk': 11,
    'primary': 10.6,
    'secondary': 8.1,
    'tertiary': 7.4,
    'residential': 5.7,
    'unclassified': 6,
    'living_street': 4.75,
    'service': 4.1,
    'cycleway': 2.4,
    'footway': 2,
    'pedestrian': 3.9,
    'path': 1.52,
    'track': 2.73,
}
TINTS = {
    'wood': '394c26',
    'grass': '657337',
    'park': '55713c',
    'playing': '4a754d',
    'field': '877f4e',
    'water': '314b46',
    'path': '938d80',
    'road': '504e4b',
    'mark': '938e86',
    'bridge': '686361',
    'verge': '4a562b',
    'earth': '897359',
    'yard': '757067',
    'line': '524d49',
}


def classify(tag):
    """Return target class and plan width. Zero width asks for a closed ring."""
    if tag.get('tunnel', 'no') != 'no' or tag.get('layer', '').startswith('-'):
        return
    if key := tag.get('highway'):
        raw = key.removesuffix('_link')
        if raw not in DIMS or tag.get('access') == 'private':
            return
        width = DIMS[raw] if raw == key else 5.3
        if tag.get('lanes', '').isdigit() and raw not in {'footway', 'cycleway', 'path', 'track'}:
            width = min(18.0, max(3.1, 3.1 * float(tag['lanes']) + 0.451))
        elif key in ('primary', 'secondary', 'trunk') and tag.get('oneway') not in ('yes', '-1'):
            width *= 1.54
        if tag.get('bridge', 'no') != 'no':
            return 'bridge', width
        return ('path' if raw in ('footway', 'cycleway', 'path', 'pedestrian') else 'road'), width
    if tag.get('natural') == 'water' or tag.get('landuse') in ('reservoir', 'basin'):
        return 'water', 0
    if tag.get('natural') == 'wood' or tag.get('landuse') == 'forest':
        return 'wood', 0
    if tag.get('landuse') in ('grass', 'meadow', 'recreation_ground') or tag.get('natural') == 'grassland':
        return 'grass', 0
    if tag.get('leisure') in ('garden', 'park'):
        return 'park', 0
    if tag.get('leisure') == 'pitch':
        return 'playing', 0
    if tag.get('landuse') in ('farmland', 'orchard', 'plant_nursery'):
        return 'field', 0
    if tag.get('landuse') in ('construction', 'brownfield'):
        return 'earth', 0
    if tag.get('amenity') == 'parking' and tag.get('parking', 'surface') == 'surface':
        return 'yard', 0
    if tag.get('railway') == 'rail':
        return 'line', 3.4


def vector_data(folder):
    nodes, ways, rels, sources = extract.read(folder)
    previous = json.loads((HERE / 'far.json').read_text())
    if sources != previous['source']:
        raise ValueError('Use the same four OSM source snapshots as far.json')
    core = extract.vectors.project(
        json.loads((HERE.parent / 'survey/xianlin.geojson').read_text(encoding='utf8'))
    )
    fence = next(shape(i['geometry']) for i in core['items'] if i['id'] == 'w89910837')
    keep = AREA - fence.buffer(1.0)
    sh.prepare(keep)
    holes = {
        m.get('ref')
        for rel in rels.values()
        for m in rel.findall('member')
        if m.get('role') == 'inner' and m.get('type') == 'way'
    }
    x0, y0 = core['origin']
    data = []
    for w in sorted(ways, key=int):
        row = ways[w]
        tag = {t.get('k'): t.get('v') for t in row.findall('tag')}
        kind = classify(tag)
        if not kind:
            continue
        style, width = kind
        if not width and w in holes:
            continue
        xy = np.array([nodes[n.get('ref')] for n in row.findall('nd')])
        x, y = extract.vectors.PROJECTION.transform(*xy.T)
        p = np.stack([x - x0, y - y0], axis=-1)
        if not width:
            if len(p) < 4 or not np.array_equal(p[0], p[-1]):
                continue
            geom = sh.make_valid(sh.Polygon(p))
        else:
            geom = sh.LineString(p)
        if not sh.intersects(keep, geom):
            continue
        for g in sh.get_parts(keep.intersection(geom)):
            if width:
                if g.geom_type != 'LineString' or g.length < 0.35:
                    continue
            elif g.geom_type != 'Polygon' or g.area < 18:
                continue
            g = sh.set_precision(g.simplify(0.16), 0.05)
            if g.is_empty or g.geom_type not in ('LineString', 'Polygon'):
                continue
            data.append(['w' + w, style, round(width, 2), mapping(g)['coordinates']])
    return dict(
        attribution=CREDIT,
        license=previous['license'],
        source=sources,
        origin=core['origin'],
        crs='EPSG:32650',
        bounds=list(AREA.bounds),
        fields=['osm', 'class', 'estimated_width_m', 'coordinates'],
        items=data,
    )


def pixels(records):
    areas = {k: [] for k in TINTS}
    for _, style, width, pts in records:
        if width:
            line = sh.LineString(pts)
            if style == 'road' and width >= 6:
                areas['verge'].append(line.buffer(width / 2 + 2.15, quad_segs=3))
            if style in ('road', 'bridge') and width >= 7.2:
                areas['mark'].append(line.buffer(0.40, quad_segs=2))
            shape_2d = line.buffer(width / 2, quad_segs=4)
        else:
            shape_2d = sh.Polygon(pts[0], pts[1:])
        if not shape_2d.is_valid:
            raise ValueError('Invalid aerial record')
        areas[style].append(shape_2d)
    order = 'earth field park grass wood playing yard verge path road line water bridge mark'.split()
    codes = {s: i for i, s in enumerate(order, 1)}
    src = [(g, codes[k]) for k in order for g in areas[k]]
    # Line buffers have finite width. Punch out the campus after rasterising
    # them so even their end caps cannot extend over the fence.
    site = extract.vectors.project(
        json.loads((HERE.parent / 'survey/xianlin.geojson').read_text(encoding='utf8'))
    )
    fence = next(shape(i['geometry']) for i in site['items'] if i['id'] == 'w89910837')
    src.append((fence.buffer(1.5), 0))
    grid = from_origin(WEST, NORTH, 1.0, 1.0)
    a = rasterize(src, out_shape=(EDGE, EDGE), transform=grid, dtype='uint8')
    touched = rasterize([fence], out_shape=a.shape, transform=grid, dtype='uint8', all_touched=True)
    if not touched.any() or (a[touched != 0] != 0).any():
        raise ValueError('Keep the campus and every cell touching its boundary clear')
    colour = np.zeros((256, 4), dtype='uint8')
    for k, idx in codes.items():
        opacity = (
            118
            if k in ('earth', 'field', 'verge', 'park', 'mark')
            else (173 if k in ('wood', 'grass', 'yard') else 242)
        )
        colour[idx] = [*bytes.fromhex(TINTS[k]), opacity]
    # Feather the outer edge. Cycles blends the unassociated colour with
    # the original WorldCover layer. The inner grid keeps its own ground.
    vals = np.arange(EDGE)
    fade = np.clip(np.minimum(vals, EDGE - vals - 1) / 83.0, 0, 1).astype('f')
    rgba = colour[a]
    rgba[:, :, 3] = (rgba[:, :, 3] * fade[:, None] * fade).round()
    return Image.fromarray(rgba), dict(
        zip(order, np.bincount(a.ravel(), minlength=len(codes) + 1)[1:].tolist())
    )


def main(a):
    raw = a.plan.read_bytes()
    data = json.loads(raw)
    if data['attribution'] != CREDIT or data['bounds'] != list(AREA.bounds):
        raise ValueError('Check source and extent')
    out = a.folder
    out.mkdir(parents=True, exist_ok=False)
    result, counts = pixels(data['items'])
    name = out / 'Streets.png'
    meta = PngImagePlugin.PngInfo()
    meta.add_text('Copyright', CREDIT)
    result.save(name, pnginfo=meta)
    packet = dict(
        origin=data['origin'],
        bounds=list(AREA.bounds),
        source_sha256=sha256(raw).hexdigest(),
        sha256=sha256(name.read_bytes()).hexdigest(),
        segments=dict(Counter(x[1] for x in data['items'])),
        pixels=counts,
        credit=CREDIT,
    )
    (out / 'Streets.json').write_text(json.dumps(packet, ensure_ascii=False, indent=2))
    print(name, packet['segments'], sum(counts.values()), packet['sha256'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    cli.add_argument('--plan', type=Path, default=HERE / 'streets.json')
    cli.add_argument('--restore', type=Path, help='Four original XML files in a local directory')
    args = cli.parse_args()
    if args.restore:
        plan = vector_data(args.restore)
        with args.plan.open('x', encoding='utf-8') as file:
            file.write(json.dumps(plan, ensure_ascii=False, separators=(',', ':')) + '\n')
    main(args)
