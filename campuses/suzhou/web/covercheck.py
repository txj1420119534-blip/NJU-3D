"""Independently decode WebGL capture pairs and match them to the tested page.

The browser reads both framebuffers and records their RGB deltas before
encoding. This script refuses a single unequal pixel, including at an edge,
and verifies the PNGs separately. Optional historic captures document the
shader repair; they must not be counted as passing frames from the release.
"""
from pathlib import Path
import argparse
from hashlib import file_digest
import json

from PIL import Image
import numpy as np


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def read(folder):
    return json.loads((folder/'result.json').read_text())


def tag(frame):
    return frame['name'].replace('/', '-')+('-moving' if frame['low'] else '-still')


def photo(folder, row, side):
    meta = row[side]
    path = folder/(tag(row)+'-'+side+'.png')
    require(digest(path) == meta['png'], path)
    with Image.open(path) as p:
        require(p.size == (meta['w'], meta['h']) and p.format == 'PNG', path)
        return np.asarray(p.convert('RGBA'))


def compare(folder, page, mode, earlier=None):
    data = read(folder)
    require(data['ok'] and data['software'] and data['cover'] and data['mode'] == mode
            and not data['outside'] and not data['errors'] and data['html'] == page, folder)
    old = read(earlier) if earlier else None
    fixes, shared = [], []
    if old:
        require(old['model'] == data['model'] and old['mode'] == mode and
                old['browser'] == data['browser'] and old['html'] != page, earlier)
        before = {tag(f): f for f in old['frames']}
        require(len(before) == len(data['frames']), 'old capture batch')
    totals = {'before': 0, 'after': 0, 'pixels': 0, 'count': 0}
    frames = {}
    for row in data['frames']:
        key = tag(row)
        a, b = photo(folder, row, 'before'), photo(folder, row, 'after')
        require(np.array_equal(a, b), ('different captures', key))
        require(row['changes'] == row['absolute'] == row['peak'] == 0 and row['first'] is None,
                ('different readback', key))
        require(row['before']['total'] >= row['after']['total'] > 0, key)
        if earlier:
            r = before.pop(key)
            require(all(r[k] == row[k] for k in ['eye', 'target', 'lens', 'low']), ('camera', key))
            old_a = photo(earlier, r, 'before')
            old_b = photo(earlier, r, 'after')
            require(old_a.shape == old_b.shape == a.shape, ('historic dimensions', key))
            # A fragment guard affects *both* lists. Report shared changes
            # independently from cases where only the old lists differed.
            different = (old_a != old_b).any(axis=-1)
            coords = np.argwhere(different)
            require(len(coords) == r['changes'], key)
            for y, x in coords:
                require(np.array_equal(old_b[y,x], a[y,x]), ('changed surviving surface', key))
                fixes.append(dict(name=key, x=int(x), y=int(y), old=old_a[y,x].tolist(),
                                  new=a[y,x].tolist()))
            common = ~different & (old_a != a).any(axis=-1)
            if common.any():
                require(np.array_equal(common, (old_b != b).any(axis=-1)),
                        ('changes on the two paths differ', key))
                y,x = np.nonzero(common)
                delta = abs(a[common].astype(int)-old_a[common].astype(int))
                shared.append(dict(name=key, count=len(y), peak=int(delta.max()),
                                   x=[int(x.min()),int(x.max())], y=[int(y.min()),int(y.max())],
                                   black_before=int((old_a[common,:3].max(-1)==0).sum()),
                                   black_after=int((a[common,:3].max(-1)==0).sum())))
        require(key not in frames, key)
        frames[key] = dict(size=list(a.shape[1::-1]), before=row['before']['total'],
                           after=row['after']['total'], png=row['after']['png'])
        totals['pixels'] += a.shape[0]*a.shape[1]
        totals['before'] += row['before']['total']
        totals['after'] += row['after']['total']
        totals['count'] += 1
    require(totals['pixels'] == data['pixels'] and data['mismatch'] == 0, folder)
    summary = dict(**totals, raw=digest(folder/'result.json'), changed=0, frames=frames)
    if earlier:
        require(not before and len(fixes) == old['mismatch'], 'missing historic comparison')
        summary['previous'] = dict(html=old['html'], raw=digest(earlier/'result.json'),
                                   divergent=fixes, shared=shared)
    return summary


def main(args):
    page = digest(args.html)
    desktop = compare(args.desktop, page, 'both', args.earlier)
    touch = compare(args.touch, page, 'both-touch')
    base, mobile = read(args.desktop), read(args.touch)
    require(mobile['model'] == base['model'] and base['browser'] == mobile['browser'],
            'different WebGL versions')
    require(desktop['frames'].keys() == touch['frames'].keys() and desktop['count'] >= 10,
            'different camera sets')
    result = dict(model=base['model'], html=page, browser=base['browser'], desktop=desktop, touch=touch)
    for k in ['before', 'after', 'pixels', 'count', 'changed']:
        result[k] = desktop[k]+touch[k]
        print(k, result[k])
    with args.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=1, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['html', 'desktop', 'touch', 'out']:
        parser.add_argument(name, type=Path)
    parser.add_argument('--earlier', type=Path)
    main(parser.parse_args())
