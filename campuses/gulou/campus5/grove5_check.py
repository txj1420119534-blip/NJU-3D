"""Reopen the 05 walk and check wind keys, vegetation geometry and clearance."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'campus4'))
from grove4_check import clearance, coords, geometry


def wind(scene, plants):
    objects = {o.data.name: o for o in plants if o.data.shape_keys}
    if len(objects) != 40 or not scene.get('season05'):
        raise ValueError('Expected 39 woody prototypes and the moving turf')
    mesh_points = {name: coords(o.data) for name, o in objects.items()}
    samples = {}
    for f in (1, 1380, 4561, scene.frame_end):
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        woody = []
        for name, ob in objects.items():
            base = mesh_points[name]
            animated = coords(ob.evaluated_get(deps).data)
            delta = np.linalg.norm(animated-base, axis=1)
            if name.endswith('_turf'):
                d = delta.reshape(-1, 5)
                if not (d[:, (0, 4)].max() == 0 and 0 < d[:, 2].max() < .044):
                    raise ValueError(('Unexpected grass motion', f))
                tip = float(d[:, 2].max())
                continue
            anchor = .04 if '_hedge_' in name else 1.2
            if delta[base[:, 2] <= anchor].max() > 0 or (f == 1 and delta.max() > 0):
                raise ValueError(('Root or rest motion', name, f))
            woody.append(float(delta.max()))
        if not np.isfinite(woody).all() or (f > 1 and min(woody) <= 0):
            raise ValueError(('Missing animation', f))
        samples[f] = dict(tree_shrub_max_m=max(woody), grass_tip_max_m=tip)
    scene.frame_set(1)
    return samples


def check(scene, poses):
    contents = poses.read_bytes()
    path = np.loadtxt(BytesIO(contents))[:, :3]
    if scene.frame_end != len(path) or not np.isfinite(path).all():
        raise ValueError('Incomplete walking path')
    plants = [o for o in scene.objects if o.type == 'MESH' and not o.library
              and o.data.name.startswith('gulou_veg_')]
    latest = [o for o in plants if o.data.name.startswith('gulou_veg_grove5_')]
    meshes = {o.data.name: o.data for o in latest}
    if len(meshes) != 41 or len(latest) != 980:
        raise ValueError(('Unexpected fifth edition planting', len(meshes), len(latest)))
    quality = {k: geometry(mesh) for k, mesh in sorted(meshes.items())}
    samples = wind(scene, plants)
    # The 04 conservative bound treats static short groundcover as swaying too.
    report = clearance(plants, path)
    return dict(path_sha256=hashlib.sha256(contents).hexdigest(),
                frames=len(path), tested_objects=len(plants), latest_objects=len(latest),
                meshes=quality, wind=samples, clearance=report)


if __name__ == '__main__':
    folder, output = map(Path, sys.argv[1:])
    bpy.ops.wm.open_mainfile(filepath=str((folder/'campus.blend').resolve()),
                             load_ui=False, use_scripts=False)
    report = check(bpy.context.scene, folder/'poses.txt')
    with output.open('x') as f:
        json.dump(report, f, allow_nan=False, indent=2)
        f.write('\n')
    print('Route', report['clearance'])
