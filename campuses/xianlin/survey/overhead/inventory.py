"""Compare suspended camera readings with the linked Xianlin GIS drawings.

This only detects agreement within the model. A road under canopy or a clear
courtyard within the outline can quite reasonably return another first hit.
"""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess as sp
import sys

import numpy as np
import rasterio as rio
from rasterio.windows import Window
import shapely as sh
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nadir import digest, read, VOID


def layer(file, name):
    command = ['ogr2ogr', '-f', 'GeoJSON', '/vsistdout/', str(file), name, '-lco', 'COORDINATE_PRECISION=8']
    table = json.loads(sp.check_output(command))
    if not table['crs']['properties']['name'].endswith('::32650'):
        raise ValueError('Expected the original UTM 50N layer')
    rows = {}
    for row in table['features']:
        data = row['properties']
        ref = data['ref']
        if ref in rows:
            raise ValueError('Duplicate ' + name + ' key ' + ref)
        rows[ref] = (data, shape(row['geometry']))
    return rows


def grid(ds, g):
    """Return all pixel centres inside a polygon, including disjoint parts."""
    left, bottom, right, top = g.bounds
    r0, c0 = ds.index(left, top)
    r1, c1 = ds.index(right, bottom)
    if min(r0, c0) < 0 or r1 >= ds.height or c1 >= ds.width:
        raise ValueError('Provide a full campus mosaic')
    block = Window(c0, r0, c1 - c0 + 1, r1 - r0 + 1)
    tr = ds.window_transform(block)
    x = tr.c + tr.a * (np.arange(block.width) + 0.5)
    y = tr.f + tr.e * (np.arange(block.height) + 0.5)
    sh.prepare(g)
    mask = sh.contains_xy(g, x[None, :], y[:, None])
    return ds.read(window=block)[:, mask]


def quant(a, q):
    return round(float(np.quantile(a, q)), 3) if len(a) else None


def roofs(ds, props, area, names):
    top, roof, hit, part = grid(ds, area)
    datum = props['platform_z']
    relative = roof.astype(float) / 100.0 - datum
    mask = (part > 0) & (relative >= 1.80)
    low = (part > 0) & (relative >= 0) & (relative < 1.80)
    n = int(mask.sum())
    ids = Counter(part[mask].tolist())
    key, count = ids.most_common(1)[0] if n else (0, 0)
    return dict(
        area_m2=round(area.area, 2),
        samples=len(top),
        void=int((hit == 0).sum()),
        structure_above_180cm=n,
        structure_0_to_180cm=int(low.sum()),
        low_median_m=quant(relative[low], 0.5),
        fraction=round(n / len(top), 6) if len(top) else None,
        screened=int((mask & (top.astype('i4') - roof > 10)).sum()),
        median_above_m=quant(relative[mask], 0.5),
        p95_above_m=quant(relative[mask], 0.95),
        leading=names[key],
        leading_samples=count,
    )


def structures(ds, gis, names):
    raw = {k: g for k, (p, g) in layer(gis, 'map_area').items() if p['kind'] == 'building'}
    results = []
    seen = []
    for ref, (p, g) in layer(gis, 'working_footprints').items():
        keys = p['map_refs'].split()
        seen.extend(keys)
        original = sh.union_all([raw[i] for i in keys])
        change = p['basis'] != 'map outline'
        if not change and not original.equals(g):
            raise ValueError('Unmarked adjustment ' + ref)
        rec = dict(p)
        rec.pop('area_m2')
        rec['working'] = roofs(ds, p, g, names)
        if change:
            rec['original'] = roofs(ds, p, original, names)
            rec['shared_m2'] = round(g.intersection(original).area, 2)
        results.append(rec)
    if sorted(raw) != sorted(seen):
        raise ValueError('Check allocation of original footprints')
    return results


def lakes(ds, gis, names):
    results = []
    for ref, (p, g) in layer(gis, 'water').items():
        target = 'xl_Water_' + ref.replace('.', '_')
        top, _, hit, _ = grid(ds, g)
        mask = hit == names.index(target)
        if np.logical_and(mask, top == VOID).any():
            raise ValueError('Invalid water level')
        level = top[mask].astype(float) / 100.0
        results.append(
            dict(
                ref=ref,
                mesh=target,
                samples=len(hit),
                visible=int(mask.sum()),
                sample_z=p['sample_z'],
                lo_m=quant(level, 0),
                mid_m=quant(level, 0.5),
                hi_m=quant(level, 1),
                void=int((hit == 0).sum()),
            )
        )
    return results


def lines(ds, gis, key, names):
    # Midpoints of equal chainage intervals, no longer than 2 m. Topmost
    # surface only. Ordinary road markings and asphalt can share a prototype.
    result = []
    for ref, (p, g) in layer(gis, key).items():
        if g.geom_type != 'LineString' or not g.length:
            raise ValueError('Expected unsplit centreline ' + ref)
        n = math.ceil(g.length / 2.0)
        sample = sh.line_interpolate_point(g, (np.arange(n) + 0.5) / n, normalized=True)
        idx = sh.get_coordinates(sample)
        r, c = rio.transform.rowcol(ds.transform, idx[:, 0], idx[:, 1])
        r0, c0 = int(min(r)), int(min(c))
        if min(r0, c0) < 0 or max(r) >= ds.height or max(c) >= ds.width:
            raise ValueError('Incomplete network coverage ' + ref)
        box = Window(c0, r0, int(max(c)) - c0 + 1, int(max(r)) - r0 + 1)
        top, hit = ds.read([1, 3], window=box)[:, np.asarray(r) - r0, np.asarray(c) - c0]
        ids = Counter(names[i] for i in hit.tolist())
        level = top[hit > 0].astype(float) / 100.0
        result.append(
            dict(
                ref=ref,
                kind=p.get('kind', p.get('highway')),
                samples=n,
                length_m=round(g.length, 3),
                void=int((hit == 0).sum()),
                ground=sum(x for s, x in ids.items() if s.startswith('xl_Ground_')),
                span=ids['xl_Span_' + ref],
                lo_m=quant(level, 0),
                hi_m=quant(level, 1),
                leading=ids.most_common(1)[0][0],
            )
        )
    return result


def inspect(base, gis):
    info = read(base / 'Nadir.json')
    source = base / 'Heights.tif'
    region = read(gis / 'check.json')
    ref = gis / 'Xianlin.gpkg'
    if info['crs'] != 'EPSG:32650' or info['origin'] != region['origin'] or region['crs'] != info['crs']:
        raise ValueError('Pair with the corresponding campus GIS')
    if digest(source) != info['sha256'][source.name]:
        raise ValueError('Changed ray profiles')
    names = [''] + info['names']
    checks = region['features']
    record = dict(
        sha256={source.name: info['sha256'][source.name], ref.name: digest(ref)},
        source=info['source'],
        vertical=info['vertical'],
        bounds=info['bounds'],
        ppm=info['ppm'],
    )
    with rio.Env(GDAL_CACHEMAX=48 << 20), rio.open(source) as ds:
        x, y = info['origin']
        west, south, east, north = info['bounds']
        res = 1 / info['ppm']
        if (
            ds.crs.to_epsg() != 32650
            or ds.transform != rio.Affine(res, 0, x + west, 0, -res, y + north)
            or ds.count != 4
            or ds.nodata != VOID
            or ds.shape != ((north - south) * info['ppm'], (east - west) * info['ppm'])
        ):
            raise ValueError('Georeferencing mismatch')
        record['working_footprints'] = structures(ds, ref, names)
        record['water'] = lakes(ds, ref, names)
        for layer_name in ('bridge_axes', 'road_axes'):
            record[layer_name] = lines(ds, ref, layer_name, names)
    for key in ('working_footprints', 'water', 'bridge_axes', 'road_axes'):
        group = record[key]
        if len(group) != checks[key]:
            raise ValueError('Inventory count changed')
        samples = [r.get('working', r) for r in group]
        print(
            key,
            len(group),
            'samples',
            sum(r['samples'] for r in samples),
            'void',
            sum(r['void'] for r in samples),
        )
    return record


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('base', type=Path)
    cli.add_argument('gis', type=Path)
    a = cli.parse_args()
    data = inspect(a.base, a.gis)
    with (a.base / 'Inventory.json').open('x', encoding='utf8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False, allow_nan=False)
        f.write('\n')
