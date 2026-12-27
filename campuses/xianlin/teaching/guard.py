"""Compare landmark builds differing by --classroom and optionally --conference."""

from hashlib import sha256
import json
from pathlib import Path
import bpy
import numpy as np


def mesh_digest(mesh):
    state = sha256()
    for label, values, width, dtype in (
        ('co', mesh.vertices, 3, np.float32),
        ('vertices', mesh.loop_triangles, 3, np.int32),
        ('uv', mesh.uv_layers['UV0'].data, 2, np.float32),
        ('material_index', mesh.polygons, 1, np.int32),
    ):
        value = np.empty(width * len(values), dtype=dtype)
        values.foreach_get(label, value)
        state.update(value)
    state.update(json.dumps([m.name for m in mesh.materials]).encode())
    return state.hexdigest()


def record(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    groups = {}
    meshes = {}
    for group in scene.collection.children:
        items = []
        for ob in group.objects:
            if ob.type != 'MESH':
                raise ValueError(ob.name)
            mesh = ob.data
            if mesh not in meshes:
                meshes[mesh] = mesh_digest(mesh)
            transform = np.asarray(ob.matrix_world, np.float32).tobytes().hex()
            items.append((ob.get('osm_id', ''), ob.get('label', ''), transform, meshes[mesh]))
        digest = sha256(json.dumps(sorted(items)).encode()).hexdigest()
        groups[group.name] = dict(objects=len(items), sha256=digest)
    return groups


def check(a, b, dest, *, conference=False):
    prior, current = map(record, (a, b))
    if prior.keys() != current.keys():
        raise ValueError('Collection names changed')
    changed = [k for k in current if prior[k] != current[k]]
    expected = {'xl_hero_teach1', 'xl_hero_teach2'}
    if conference:
        expected.add('xl_hero_conference')
    with dest.open('x') as out:
        json.dump(dict(expected=sorted(expected), changed=changed, before=prior, after=current), out, indent=2)
    print('Changed', changed)
    if set(changed) != expected:
        raise ValueError(f'Expected exactly {sorted(expected)}')


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('prior', 'current', 'dest'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--conference', action='store_true')
    args = parser.parse_args()
    check(args.prior, args.current, args.dest, conference=args.conference)
