"""Join the 01 footprints to assembly mounts. Run in GIS Python.

A Blender-side pass resolves actual libraries and checks the mount for each
record before releasing this table. No Blender library paths are guessed here.
"""

import argparse
import csv
from pathlib import Path
import sys
from math import hypot
import shapely as sh

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'survey' / 'overhead'))
from inventory import layer
from nadir import digest, read


def build(groups, gis, inventory):
    geo = read(groups)
    if geo['crs'] != 'EPSG:32650' or geo['origin_id'] != 'n1985941955':
        raise ValueError('Expected the Xianlin frame')
    x0, y0 = geo['origin']
    baseline = read(inventory)
    if digest(gis) != baseline['sha256']['Xianlin.gpkg']:
        raise ValueError('Use the exact same GIS as the nadir check')
    tiles = layer(gis, 'working_footprints')
    raw = {k for k, (p, _) in layer(gis, 'map_area').items() if p['kind'] == 'building'}
    placements = {}
    for group in geo['groups']:
        for ref in group['ids']:
            if ref in placements:
                raise ValueError('Duplicate group ' + ref)
            placements[ref] = group['collection']
    seen = []
    rows = []
    for item in baseline['working_footprints']:
        key = item['ref']
        attr, shape = tiles.pop(key)
        members = attr['map_refs'].split()
        seen.extend(members)
        if not shape.is_valid or shape.is_empty or key not in members:
            raise ValueError('Invalid footprint ' + key)
        if any(attr[k] != item[k] for k in ('platform_z', 'map_refs', 'group_id', 'basis', 'title')):
            raise ValueError('Footprint attributes differ ' + key)
        collections = {placements.get(i) for i in members}
        if len(collections) != 1:
            raise ValueError('Ambiguous ' + key)
        coll = collections.pop()
        if attr['group_id'] == 'library':
            if coll is not None:
                raise ValueError('Library registered twice')
            coll = 'XL_Library'
        witness = item['working']
        body = witness['leading']
        if not body or not witness['samples'] or not witness['leading_samples']:
            raise ValueError('No matching model ' + key)
        target = ('use_' + coll) if coll else body
        # Bounds drive the oblique viewport. Keep a separate point strictly
        # inside the footprint for GIS round-trips, including courtyards.
        p = shape.representative_point()
        if not sh.contains(shape, p):
            raise ValueError('No interior point ' + key)
        a, b, c, d = shape.bounds
        high = witness['p95_above_m']
        if high is None:
            high = witness['low_median_m'] or 0.0
        pad = attr['platform_z']
        rows.append(
            dict(
                ref=key,
                title=attr['title'],
                district=attr['category'],
                map_refs=attr['map_refs'],
                group=attr['group_id'],
                mount=target,
                collection=coll or '',
                nadir_mesh=body,
                x_m=round(p.x - x0, 3),
                y_m=round(p.y - y0, 3),
                pad_m=round(pad, 3),
                east_m=round(p.x, 3),
                north_m=round(p.y, 3),
                centre_x=round((a + c) / 2 - x0, 3),
                centre_y=round((b + d) / 2 - y0, 3),
                centre_z=round(pad + max(1.0, high * 0.46), 3),
                distance_m=round(max(12.0, 1.19 * hypot(c - a, d - b, high)), 3),
                footprint_m2=round(shape.area, 2),
                basis=attr['basis'],
                map_credit='© OpenStreetMap contributors · ODbL 1.0 · NOTICE.txt',
            )
        )
    if tiles or sorted(raw) != sorted(seen) or set(placements) - raw:
        raise ValueError('Missing, repeated or unmatched references')
    print(
        f'{len(raw)} map IDs, {len(seen) - len(placements)} outside the {len(geo["groups"])} groups, {len(rows)} footprints'
    )
    return sorted(rows, key=lambda r: (r['district'], r['title'], r['ref']))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('groups', 'gis', 'inventory', 'output'):
        p.add_argument(arg, type=Path)
    opt = p.parse_args()
    rows = build(opt.groups, opt.gis, opt.inventory)
    with opt.output.open('x', encoding='utf8', newline='') as f:
        table = csv.DictWriter(f, fieldnames=list(rows[0]))
        table.writeheader()
        table.writerows(rows)
