"""Check the generated Xiangxuehai batches and the shared nursery before linking."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def check_mesh(path, info):
    with np.load(path, allow_pickle=False) as z:
        v, f = z['v'], z['f']
        mids, smooth = z['mids'], z['smooth']
    if v.shape!=(info['verts'],3) or not np.isfinite(v).all():
        raise ValueError(f'{path}: non-finite or missing vertices')
    if f.shape!=(info['triangles'],3) or f.min()<0 or f.max()>=len(v):
        raise ValueError(f'{path}: face index or count')
    if smooth.shape!=mids.shape or len(mids)!=len(f) or mids.max()>=len(info['materials']):
        raise ValueError(f'{path}: face attributes')
    a,b,c = np.moveaxis(v[f].astype(float),1,0)
    area = np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    if (area<1.e-7).any():
        raise ValueError(f'{path}: {int(np.sum(area<1.e-7))} faces below 1e-7 square metres')
    return {'triangles':len(f), 'vertices':len(v), 'area_min_m2':float(area.min())}


def run(folder, nursery):
    doc = read(folder.parent/'garden.json')
    recipe = {item['name']:item for item in doc['batches']}
    cameras = read(folder.parent/'cameras.json')
    fit = read(folder.parent/'resection.json')
    if not recipe or set(recipe)!={p.stem for p in folder.glob('*.json')}:
        raise ValueError('A batch is absent or unlisted')
    meshes = {}
    placements = 0
    extra = 0
    cache = {}
    for name, spec in recipe.items():
        row = read(folder/(name+'.json'))
        if row['group']!='Garden' or row['name']!=name:
            raise ValueError(f'{name}: not in the Garden group')
        if row.get('triangles')!=spec.get('triangles'):
            raise ValueError(f'{name}: stale manifest')
        if row.get('triangles'):
            meshes[name] = check_mesh(folder/(name+'.npz'),row)
        if not row.get('points'):
            continue
        with np.load(folder/(name+'.points.npz'),allow_pickle=False) as pts:
            if set(row['points'])!=set(pts):
                raise ValueError(f'{name}: inconsistent species list')
            for key,count in row['points'].items():
                a = pts[key]
                if a.shape!=(count,9) or not np.isfinite(a).all() or a[:,6:].min()<=0:
                    raise ValueError(f'{name}: invalid placement for {key}')
                if key not in cache:
                    meta = read(nursery/(key+'.json'))
                    if not meta['prototype'] or not (nursery/(key+'.npz')).is_file():
                        raise ValueError(f'{name}: no nursery mesh {key}')
                    cache[key] = meta.get('triangles',0)
                extra += cache[key]*count
                placements += count
    for key, view in cameras.items():
        eye, aim = np.array(view['eye']),np.array(view['aim'])
        if not np.isfinite(eye-aim).all() or np.linalg.norm(eye-aim)<1. or view['lens']<1.:
            raise ValueError(f'{key}: invalid optical axis')
    return {'meshes':meshes, 'camera_count':len(cameras),
            'direct_triangles':sum(v['triangles'] for v in meshes.values()),
            'nursery_placements':placements, 'distinct_nursery_prototypes':len(cache),
            'expanded_nursery_triangles_before_culling':extra,
            'residuals':fit['residuals'], 'private_contours':doc['contours']}


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('nursery',type=Path)
    a = p.parse_args()
    json.dump(run(a.folder,a.nursery),sys.stdout,ensure_ascii=False,indent=1)
    print()
