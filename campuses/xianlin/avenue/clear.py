"""Produce a separate vegetation layer with the paths and cycle bays kept clear.

Input: shore, groves or avenue/models. Do not filter the tree canopy, whose
overhang is wanted. All inputs remain intact. Output is a replacement for
the corresponding complete input layer, not an additional scatter group.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import shutil

import numpy as np
from scipy.spatial.transform import Rotation
import shapely as sh


LOW = {'tufts_green','grass_shade','grass_sward','low_green','low_ruby',
       'shrub','shrub_gold','shrub_red','shrub_gloss','ruby_flower'}
CLEARANCE = .035


@lru_cache(maxsize=64)
def vertices(folder, name):
    with np.load(folder/(name+'.npz'),allow_pickle=False) as src:
        return src['v'].astype(float)


def intrusions(path, nursery, key, rows):
    """Conservative convex leaf outline in XY, including tilt and anisotropic scale."""
    v = vertices(nursery,key)
    radius = np.linalg.norm(v,axis=1).max()*np.max(np.abs(rows[:,6:]),axis=1)
    # Reject only points beyond the scaled enclosing sphere.
    candidates = sh.dwithin(path,sh.points(rows[:,:2]),radius+CLEARANCE+1.e-5)
    hits = np.zeros(len(rows),bool)
    for i in np.flatnonzero(candidates):
        row = rows[i]
        q = Rotation.from_euler('xyz',row[3:6]).apply(v*row[6:])[:,:2]+row[:2]
        outline = sh.convex_hull(sh.multipoints(q))
        hits[i] = sh.dwithin(path,outline,CLEARANCE)
    return hits


def read(path):
    with np.load(path,allow_pickle=False) as src:
        return {key:src[key] for key in src.files}


def sweep(src, avenue, nursery, dst):
    spec = json.loads((avenue/'pedestrians.json').read_text())
    path = sh.union_all([sh.Polygon(p) for p in spec['walk']+spec['avoid']])
    if path.is_empty or not path.is_valid:
        raise ValueError('Check pedestrian and parking polygons')
    sh.prepare(path)
    if not src.is_dir() or not list(src.glob('*.points.npz')):
        raise ValueError('Expected a vegetation layer')
    if src.resolve() in dst.resolve().parents:
        raise ValueError('Keep output out of the source layer')
    dst.mkdir(parents=True,exist_ok=False)
    stats = dict(samples=0,low=0,rejected=0,centres_inside=0,tree_centres_inside=0,
                 margin_m=CLEARANCE,by_set={},remaining_conflicts=0)
    changed = set()
    for item in sorted(src.glob('*.points.npz')):
        meta = src/(item.name[:-len('.points.npz')]+'.json')
        obj = json.loads(meta.read_text())
        before = read(item)
        if obj['points'] != {k:len(v) for k,v in before.items()}:
            raise ValueError('Point count mismatch '+item.name)
        after = {}
        for key,rows in before.items():
            stats['samples'] += len(rows)
            if key.startswith('tree_'):
                stats['tree_centres_inside'] += int(sh.intersects_xy(path,*rows[:,:2].T).sum())
            if key not in LOW:
                after[key] = rows
                continue
            stats['low'] += len(rows)
            stats['centres_inside'] += int(sh.intersects_xy(path,*rows[:,:2].T).sum())
            reject = intrusions(path,nursery,key,rows)
            if reject.any():
                count = int(reject.sum())
                stats['rejected'] += count
                stats['by_set'][obj['name']+'/'+key] = count
            if not reject.all():
                after[key] = rows[~reject]
        if {k:len(v) for k,v in after.items()} != obj['points']:
            obj['points'] = {k:len(v) for k,v in after.items()}
            with (dst/item.name).open('xb') as stream:
                np.savez_compressed(stream,**after)
            with (dst/meta.name).open('x') as stream:
                json.dump(obj,stream,ensure_ascii=False)
            changed.update([item.name,meta.name])
    for item in sorted(src.iterdir()):
        if item.name not in changed:
            shutil.copyfile(item,dst/item.name)
    # Re-open all arrays from the new layer, including the copied records.
    kept = 0
    for item in sorted(dst.glob('*.points.npz')):
        data = read(item)
        meta = json.loads((dst/(item.name[:-len('.points.npz')]+'.json')).read_text())
        if meta['points'] != {k:len(v) for k,v in data.items()}:
            raise ValueError('Saved point count mismatch '+item.name)
        for key,rows in data.items():
            kept += len(rows)
            if key in LOW:
                stats['remaining_conflicts'] += int(intrusions(path,nursery,key,rows).sum())
    if stats['remaining_conflicts'] or kept+stats['rejected'] != stats['samples']:
        raise ValueError('New layer failed clearance check')
    stats['kept'] = kept
    return stats


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('layer','avenue','nursery','dst'):
        cli.add_argument(key,type=Path)
    opt = cli.parse_args()
    result = sweep(opt.layer,opt.avenue,opt.nursery,opt.dst)
    print(json.dumps(result,ensure_ascii=False,indent=2))
