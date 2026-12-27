"""Read actual 03 tile skins in survey axes. Optional NPZ is for local inspection."""
from pathlib import Path
import argparse
import json

import bpy
import numpy as np


def examine(folder, output, arrays):
    groups = {'quads': ('jia', 'bing', 'wu', 'xin', 'sw', 'se'),
              'west': ('west',), 'east': ('east',), 'north': ('north',)}
    plans, results = {}, {}
    for file, keys in groups.items():
        with bpy.data.libraries.load(str(folder/(file+'.blend')), link=True) as (_, lib):
            lib.collections = [('Roofs' if k == 'north' else 'Asset '+k) for k in keys]
        for key, collection in zip(keys, lib.collections, strict=True):
            bpy.context.scene.collection.children.link(collection)
            bpy.context.view_layer.update()
            objects = [o for o in collection.all_objects if o.type == 'MESH' and
                       (key == 'north' or o.name.endswith(('_roof_01', '_roof_pan', 'wings_pan', 'raised_pan')))]
            coordinates = []
            for ob in objects:
                pts = np.empty((len(ob.data.vertices), 3), 'f')
                ob.data.vertices.foreach_get('co', pts.ravel())
                matrix = np.array(ob.matrix_world)
                coordinates.append(pts @ matrix[:3, :3].T + matrix[:3, 3])
            points = np.concatenate(coordinates, axis=0)
            plans[key] = points
            dims = np.ptp(points[:, :2], axis=0)
            results[key] = dict(members=len(objects), vertices=len(points), xy_m=dims.round(3).tolist())
            print(key, results[key], flush=True)
    if set(results) != {k for g in groups.values() for k in g}:
        raise ValueError('Incomplete coverage')
    with output.open('x') as f:
        json.dump(results, f, indent=2)
        f.write('\n')
    if arrays:
        with arrays.open('xb') as f:
            np.savez(f, **plans)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--arrays', type=Path)
    args = p.parse_args()
    examine(args.folder.resolve(), args.output, args.arrays)
