"""Offline EPSG:32650 exchange for the Xianlin working model.

Source features and adjusted shapes remain separate. All heights are local
model values; no vertical datum transformation is implied by the UTM CRS.
Requires GDAL ogr2ogr, ogrinfo and gdal_contour alongside the pinned GIS environment.
"""

import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import numpy as np
import rasterio
from rasterio.transform import Affine
import shapely as sh
from shapely import affinity
from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan import get_site, names_by_id, width, category, TITLES
from ground import DX, GRID, read, water_z, PAVED, SOUTH, WEST, EAST
from section import layout

CRS = 'EPSG:32650'
COORD = 'WGS 84 / UTM zone 50N, metres'
HEIGHT = 'Model metres above the Du Xia reference floor. Not surveyed elevation.'
SOURCE = 'Map data © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt.'


def surface(site, origin, path):
    x0, y0, x1, y1 = GRID
    # field.npy goes south to north and lists samples at integer coordinates.
    # Rasterio uses the upper left pixel *corner* as the affine origin.
    east, north = origin
    t = Affine(1, 0, east + x0 - 0.5, 0, -1, north + y1 + 0.5)
    im = site.z[::-1]
    if im.shape != (y1 - y0 + 1, x1 - x0 + 1) or not np.isfinite(im).all():
        raise ValueError('Invalid ground extent or value')
    with rasterio.open(
        path,
        'w',
        driver='GTiff',
        width=im.shape[1],
        height=im.shape[0],
        count=1,
        dtype='float32',
        crs=CRS,
        transform=t,
        compress='deflate',
        predictor=3,
        tiled=True,
    ) as dst:
        dst.write(im, 1)
        dst.set_band_description(1, 'Xianlin relative surface, m')
        dst.set_band_unit(1, 'm')
        dst.update_tags(
            AREA_OR_POINT='Point',
            vertical=HEIGHT,
            source=SOURCE,
            horizontal=COORD,
            sampling='1 m working grid. DEM input approximately 30 m.',
        )
    with rasterio.open(path) as r:
        if r.crs.to_epsg() != 32650 or r.tags().get('AREA_OR_POINT') != 'Point':
            raise ValueError('GeoTIFF coordinate system')
        if not np.array_equal(r.read(1), im):
            raise ValueError('Terrain data changed during export')
        for x, y in ((x0, y0), (x1, y1), (0, 0), (-830, 405), (72, -430)):
            recovered = r.xy(y1 - y, x - x0)
            if not np.allclose(recovered, (east + x, north + y), atol=1.0e-7, rtol=0):
                raise ValueError('GeoTIFF sample site shifted')
    return dict(
        shape=list(im.shape),
        minimum_m=float(im.min()),
        maximum_m=float(im.max()),
        west_south_east_north=list(GRID),
        pixel_centre_step_m=1,
        origin_sample_m=site.height(0, 0),
        paving_m=PAVED,
    )


def contours(raster):
    """Model contours for plan reading, suppress isolated rings under 10 m."""
    stream = subprocess.check_output(
        ['gdal_contour', '-q', '-i', '5', '-a', 'level_m', '-f', 'GeoJSON', str(raster), '/vsistdout/']
    )
    for feat in json.loads(stream)['features']:
        g = sh.remove_repeated_points(shape(feat['geometry']))
        if g.length >= 10.0:
            yield g, float(feat['properties']['level_m'])


def layers(site, source, work, raster, cut, stops):
    from collections import defaultdict

    rows = defaultdict(list)

    def add(layer, key, g, *, projected=False, **fields):
        if not g.is_valid or g.is_empty:
            raise ValueError((layer, key, sh.is_valid_reason(g)))
        pos = g if projected else affinity.translate(g, *source['origin'])
        rows[layer].append(
            dict(type='Feature', properties=dict(ref=str(key), **fields), geometry=mapping(pos))
        )

    # The map is unedited here, including the two old dormitory records.
    types = {'Point': 'point', 'LineString': 'line', 'Polygon': 'area'}
    for row in source['items']:
        g = shape(row['geometry'])
        add(
            'map_' + types[g.geom_type],
            row['id'],
            g,
            kind=row['kind'],
            edited=row.get('date'),
            title=row['tags'].get('name', ''),
            tags=json.dumps(row['tags'], ensure_ascii=False),
        )
    if abs(site.height(0, 0) + PAVED) > 1e-5:
        raise ValueError('Unexpected level below the library')
    add(
        'grid_origin',
        source['origin_id'],
        sh.Point(0, 0),
        floor_z=0.0,
        ground_z=site.height(0, 0),
        title='杜厦底图控制点',
    )
    for i, (g, h) in enumerate(contours(raster), 1):
        add('contours', i, g, projected=True, level_m=h, major=int(h % 20 == 0))

    boundary = site.geo['w89910837']
    add('campus_boundary', 'w89910837', boundary, area_ha=boundary.area / 1.0e4, title='校界参考')
    places = names_by_id(site, {})
    # The library, observatory etc. are independent of the common building
    # groups. Keep navigational label points distinct from survey controls.
    centres = {
        'south_gate': ('南门', SOUTH),
        'east_gate': ('东门', EAST),
        'west_gate': ('西门', WEST),
        'station': ('南大仙林校区站', site.station['anchor']),
        'xxh': ('香雪海园', (-635, 562)),
        'hill': ('南雍山', (-117, 928)),
        'lizh': ('藜照湖', (92, 5)),
        'canal': ('菜根潭', (-342, 29)),
    }
    owned = {g['key'] for g in site.groups}
    for key, entry in places.items():
        k = entry.get('key')
        if not k or k in owned or k in {'gate', 'parcel'}:
            continue
        title = TITLES.get(k, entry['name'])
        if k not in centres:
            centres[k] = (title, site.footprint(key).centroid.coords[0])
    for k, (title, xy) in centres.items():
        add('placenames', k, sh.Point(xy[:2]), title=title, local_x=xy[0], local_y=xy[1])
    replaced = {g['ids'][0]: g['ids'] for g in site.groups if 'pad_rings' in g}
    for key in site.keys('building'):
        g = site.footprint(key)
        if g.is_empty:
            continue
        info = places[key]
        title = info.get('name') or site.tags[key].get('name') or key
        role = 'map outline'
        if key == DX:
            shell, *holes = site.library['2f_all_rings']
            g = sh.Polygon(shell, holes)
            role = 'Du Xia 2F'
        elif key in replaced:
            role = 'alternate pads'
            title = next(q['name'] for q in site.groups if q['ids'] and key == q['ids'][0])
        if g.geom_type == 'Polygon':
            g = sh.MultiPolygon([g])
        add(
            'working_footprints',
            key,
            g,
            title=title,
            group_id=info.get('key', ''),
            category=category(info.get('key') or ''),
            map_refs=' '.join(replaced.get(key, [key])),
            basis=role,
            platform_z=site.level[key],
            area_m2=g.area,
        )
    for g in site.groups:
        x, y = g['anchor']
        add(
            'group_anchors',
            g['key'],
            sh.Point(x, y),
            title=g['name'],
            label=TITLES.get(g['key'], g['name']),
            category=category(g['key']),
            map_refs=' '.join(g['ids']),
            platform_z=site.level[g['key']],
            local_x=x,
            local_y=y,
        )
    for k, group in site.library['entrance'].items():
        points = group if isinstance(group[0], list) else [group]
        for i, (x, y, z) in enumerate(points, 1):
            add('library_doors', k + '_' + str(i), sh.Point(x, y, z), local_x=x, local_y=y, level_z=z)
    for key in site.keys('road'):
        g = site.geo[key]
        add(
            'road_axes',
            key,
            g,
            title=site.tags[key].get('name', ''),
            highway=site.tags[key].get('highway', ''),
            width_m=width(site, key),
            length_m=g.length,
        )
    for key in site.keys('tunnel', 'stream'):
        g = site.geo[key]
        add(
            'tunnel_axes' if site.kind[key] == 'tunnel' else 'stream',
            key,
            g,
            title=site.tags[key].get('name', ''),
            length_m=g.length,
        )
    for key in site.keys('green', 'plaza', 'pitch', 'stadium', 'track', 'parking', 'construction'):
        g = site.geo[key]
        add('outdoor', key, g, title=site.tags[key].get('name', ''), kind=site.kind[key], area_m2=g.area)
    for key in site.keys('water'):
        g = site.geo[key]
        pt = g.representative_point()
        add(
            'water',
            key,
            g,
            title=site.tags[key].get('name', ''),
            area_m2=g.area,
            sample_z=float(water_z(site.grid, pt.x, pt.y)),
            sample_x=pt.x,
            sample_y=pt.y,
        )
    links = read(work / 'landscape/grid/crossings.json')['crossings']
    if {v['id'] for v in links} != set(site.keys('bridge')):
        raise ValueError('Missing bridge')
    for b in links:
        z = b.get('deck_z', b.get('deck_z_range', []))
        add(
            'bridge_axes',
            b['id'],
            site.geo[b['id']],
            kind=b['type'],
            width_m=b.get('width_m'),
            length_m=b['length_m'],
            deck_m=','.join(map(str, z)),
            rise_m=b.get('rise_m'),
        )
    for s in layout():
        add(
            'section_axes',
            s.key,
            sh.LineString([s.xy_at(s.from_), s.xy_at(s.to)]),
            title=s.title,
            h_scale=round(1000 / s.xscale),
            v_scale=round(1000 / s.yscale),
        )
    if cut:
        data = read(cut)
        for c in data['cuts']:
            frames = data['frames'][c['start'] - 1 : c['end']]
            positions = [f['eye'] for f in frames]
            line = sh.LineString(positions)
            add('shot_starts', c['name'], sh.Point(positions[0]), first=c['start'], last=c['end'])
            if line.length > 0:
                add('shot_paths', c['name'], line, first=c['start'], last=c['end'], plan_m=line.length)
    if stops:
        for p in read(stops):
            add(
                'panoramas',
                p['number'],
                sh.Point(p['eye']),
                title=p['name'],
                camera=p['camera'],
                district=p['district'],
                yaw_deg=p['yaw'],
                pitch_deg=p['pitch'],
                long_fov_deg=p['fov'],
            )
    return rows


def package(rows, path):
    # Use GDAL for the container, CRS and spatial indices. In-memory GeoJSON
    # carries UTM coordinates, so assign the CRS without projecting again.
    for layer, features in rows.items():
        cmd = [
            'ogr2ogr',
            '-f',
            'GPKG',
            '-nln',
            layer,
            '-a_srs',
            CRS,
            '-lco',
            'SPATIAL_INDEX=YES',
            '-lco',
            'DESCRIPTION=' + SOURCE + ' ' + HEIGHT,
        ]
        if path.exists():
            cmd.append('-update')
        data = dict(type='FeatureCollection', features=features)
        subprocess.run(
            [*cmd, str(path), '/vsistdin/'],
            input=json.dumps(data, ensure_ascii=False, allow_nan=False).encode(),
            check=True,
        )
    info = json.loads(subprocess.check_output(['ogrinfo', '-ro', '-al', '-so', '-json', str(path)]))
    counts = {r['name']: r['featureCount'] for r in info['layers']}
    if counts != {k: len(v) for k, v in rows.items()}:
        raise ValueError('GDAL layer count mismatch')
    return counts


def inspect(rows, path):
    """Verify identifiers and every coordinate against the local input, Z included."""
    max_error = 0.0
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        if db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise ValueError('Invalid database')
        for layer, features in rows.items():
            crs = db.execute('SELECT srs_id FROM gpkg_contents WHERE table_name=?', (layer,)).fetchone()
            if crs != (32650,):
                raise ValueError('Wrong CRS')
            # Names come from the fixed list of layers above.
            records = dict(db.execute(f'SELECT ref,geom FROM "{layer}"'))
            if len(records) != len(features):
                raise ValueError('Repeated key in ' + layer)
            for row in features:
                content = records[row['properties']['ref']]
                # OGC GeoPackage binary header plus the optional XY[M|Z] envelope.
                size = 8 + (0, 32, 48, 48, 64)[(content[3] >> 1) & 7]
                if content[:2] != b'GP':
                    raise ValueError('GeoPackage header')
                got = sh.from_wkb(content[size:])
                wanted = shape(row['geometry'])
                if got.geom_type != wanted.geom_type or got.has_z != wanted.has_z:
                    raise ValueError('Dimension changed at ' + layer)
                a, b = [sh.get_coordinates(g, include_z=got.has_z) for g in (wanted, got)]
                if a.shape != b.shape or not np.isfinite(b).all():
                    raise ValueError('Coordinate count')
                max_error = max(max_error, float(np.abs(a - b).max()))
    if max_error > 1.0e-6:
        raise ValueError('Coordinate mismatch')
    return max_error


def build(a):
    source = read(a.site / 'inputs/map/vectors.json')
    site = get_site(a.site)
    data = read(a.site / 'landscape/grid/pads.json')
    if (
        source['crs'] != CRS
        or tuple(data['bounds']) != GRID
        or site.library['display_shift_m'] != data['library_shift_m']
    ):
        raise ValueError('Incompatible horizontal frame')
    a.folder.mkdir(parents=True, exist_ok=False)
    report = dict(origin=source['origin'], crs=CRS, vertical=HEIGHT, map_data=SOURCE)
    raster = a.folder / 'Ground.tif'
    report['terrain'] = surface(site, source['origin'], raster)
    rows = layers(site, source, a.site, raster, a.cut, a.stations)
    dest = a.folder / 'Xianlin.gpkg'
    report['features'] = package(rows, dest)
    report['max_rewrite_m'] = inspect(rows, dest)
    (a.folder / 'NOTICE.txt').write_text(data['notice'], encoding='utf8')
    text = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
    (a.folder / 'check.json').write_text(text + '\n', encoding='utf8')
    print(text)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('site', type=Path)
    p.add_argument('folder', type=Path)
    p.add_argument('--cut', type=Path)
    p.add_argument('--stations', type=Path)
    build(p.parse_args())
