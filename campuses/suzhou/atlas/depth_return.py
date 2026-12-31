"""Check that the Blender-side pixel reader can recover thin layers and points.

Use the same bpy interpreter as relocate.py. Neither a .blend file nor a
browser is opened. relocate.py --audit performs the separate geometry test.
"""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from relocate import check, decode, digest, load


def audit(folder, old_folder):
    table = folder / 'index.json'
    old_table = old_folder / 'index.json'
    index, before = load(table), load(old_table)
    check(index['refined']['legacy'] == digest(old_table), 'version')
    for key in ('model', 'project', 'scene', 'parts'):
        check(index[key] == before[key], key)
    check(index['frames'].keys() == before['frames'].keys(), 'view list')
    stats = Counter()
    maxima = {}
    hits = {}
    for name, v in index['frames'].items():
        old = before['frames'][name]
        more = v['precision']
        check(more['prior_sha256'] == old['sha256'], name)
        w, h = v['width'], v['height']
        for key in ('width', 'height', 'basis', 'witnesses', 'covered', 'raw_secondary',
                    'base_m', 'far_m', 'step', 'matches', 'surface_gap_m'):
            check(old[key] == v[key], (name, key))
        first = decode(old_folder, name, old)
        final = decode(folder, name, v)
        raw = zlib.decompress((folder / (name + '.z')).read_bytes())
        check(len(raw) == 10*w*h + more['exact']*12, name)
        check(zlib.decompress((old_folder / (name + '.z')).read_bytes()) == raw[:8*w*h],
              'base planes')
        count = restored = 0
        for i, a, b in struct.iter_unpack('<Iff', memoryview(raw)[10*w*h:]):
            xy = [i % w, i // w]
            pair = [final(xy, k, True) for k in (False, True)]
            check(a != b and math.dist(pair[0][1], pair[1][1]) > 0., name)
            previous = [first(xy, k) for k in (False, True)]
            for current, prior, target in zip(pair, previous, (a, b)):
                check(current[0] == prior[0] and current[2:] == (target, True, 0.), name)
            check(previous[0][3] == previous[1][3], name)
            restored += int(not previous[0][3])
            count += 1
        check(count == more['exact'] and restored == more['restored'], name)
        check(v['secondary'] == old['secondary'] + restored == old['raw_secondary'], name)
        points = folder / (name + '.json')
        check(digest(points) == v['witnesses'], name)
        rows = load(points)
        check(len(rows) == v['matches'], name)
        for row in rows:
            xy = [row['x'], row['y']]
            layer = bool(row['pass_id'])
            position = row['position']
            for kind, lookup in (('base', first), ('refined', final)):
                placement, xyz, depth, _, bound = lookup(xy, layer, True)
                check(placement == row['placement'], name)
                actual = math.dist(xyz, position)
                check(actual <= bound + 1e-6 and depth > 0, name)
                for k, val in (('bound_m', bound), ('displacement_m', actual)):
                    key = kind + '_' + k
                    if val > maxima.get(key, -1.):
                        maxima[key] = val
                        hits[key] = [name, *xy, int(layer)]
            stats['through'] += int(layer)
            stats['points'] += 1
        stats.update(views=1, exact_pairs=count, restored=restored)
    return dict(index=digest(table), reader=digest(HERE / 'relocate.py'), stats=dict(stats),
                maximum=maxima, where=hits)


if __name__ == '__main__':
    root, previous, record = map(Path, sys.argv[1:])
    results = audit(root, previous)
    with record.open('x') as f:
        json.dump(results, f, indent=2, allow_nan=False)
        f.write('\n')
    print(results)
