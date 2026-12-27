"""Read-only clearance and geometry check for a saved Gulou 04 shot."""
from itertools import product
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


def coords(mesh):
    a = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', a.ravel())
    return a


def geometry(mesh):
    triangles = mesh.loop_triangles
    area = np.empty(len(triangles), np.float32)
    triangles.foreach_get('area', area)
    if not (len(area) and np.isfinite(area).all() and area.min() > 1e-12 and 'UV0' in mesh.uv_layers):
        raise ValueError(('Unexpected triangles or missing UV', mesh.name))
    return dict(users=mesh.users, triangles=len(area), min_m2=float(area.min()),
                uv=[layer.name for layer in mesh.uv_layers])


def clearance(planting, path):
    """Use world space including non-uniform scale, at each frame centre.

    The sum of the motion amplitudes bounds Blender grass shape keys and
    the optional additional two-state renderer motion in stage.hpp.
    """
    # Use rest positions, independent of the frame saved in Blender.
    boxes = {}
    for mesh in {ob.data for ob in planting}:
        v = coords(mesh)
        boxes[mesh] = np.array(list(product(*zip(v.min(0), v.max(0)))))

    def candidate(ob):
        m = np.asarray(ob.matrix_world)
        corners = boxes[ob.data] @ m[:3, :3].T + m[:3, 3]
        delta = np.linalg.norm(path-np.clip(path, corners.min(0), corners.max(0)), axis=1)
        # Norm of [1.3, .56, .13] < 1.43. Grass has two 21 mm keys (+27% y).
        tag = ob.data.name
        amp = (0 if tag.endswith('_fallen') else .018 if tag.endswith('_turf') else
               .031 if '_hedge_' in tag else .117)
        shift = 1.43*amp + (.044 if tag.endswith('_turf') else 0)
        return ob, delta, shift*np.linalg.norm(m[:3, :3], 2), m

    nearest = lower = float('inf')
    hit = None
    for ob, delta, shift, m in sorted(map(candidate, planting), key=lambda c: c[1].min()-c[2]):
        # Only discard boxes that cannot improve either minimum.
        indices = np.where(delta < max(nearest, lower+shift)+.001)[0]
        if not len(indices):
            continue
        mesh = ob.data
        v = coords(mesh) @ m[:3, :3].T + m[:3, 3]
        faces = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get('vertices', faces.ravel())
        tree = BVHTree.FromPolygons(v.tolist(), faces.tolist(), all_triangles=True)
        for i in indices:
            d = tree.find_nearest(path[i])[3]
            if d < nearest:
                hit = dict(name=ob.name, frame=int(i)+1)
                nearest = d
            lower = min(lower, d-shift)
    if not hit or lower <= 0:
        raise ValueError(('Planting clearance', hit, lower))
    return dict(static_nearest=hit, static_m=nearest, wind_lower_m=float(lower))


def verify(folder):
    bpy.ops.wm.open_mainfile(filepath=str((folder/'campus.blend').resolve()),
                             load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    poses = folder/'poses.txt'
    path = np.loadtxt(poses)[:, :3]
    if scene.get('edition') != 'campus-04' or scene.frame_start != 1 or scene.frame_end != len(path):
        raise ValueError('Expected a complete campus-04 shot')
    planting = [ob for ob in scene.objects if ob.type == 'MESH'
                and ob.data.name.startswith('gulou_veg_grove4_')]
    unique = {ob.data.name: ob.data for ob in planting}
    meshes = {k: geometry(v) for k, v in sorted(unique.items())}
    expected = json.loads((folder/'look.json').read_text())['landscape']
    trees = sum(row['instances'] for row in expected['crowns'].values())
    shrubs = sum(expected['hedges']['by_type'].values())
    if len(planting) != trees + shrubs + 2 or len(unique) != 11:
        raise ValueError('Planting objects or meshes missing')
    close = clearance(planting, path)
    turf = scene.objects['gulou_veg_grove4_turf']
    base = coords(turf.data)
    samples = {}
    for frame in (1, 24, 127, 382, 896, 912):
        scene.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        points = coords(turf.evaluated_get(dg).data)
        d = np.linalg.norm(points-base, axis=1).reshape(-1, 5)
        roots, tips = d[:, (0, 4)].max(), d[:, 2].max()
        if not (roots < 1e-6 and 0 < tips < .044):
            raise ValueError(('Unexpected blade movement', frame, roots, tips))
        samples[frame] = dict(root_m=float(roots), tip_m=float(tips))
    return dict(path_sha256=hashlib.sha256(poses.read_bytes()).hexdigest(), frames=len(path),
                meshes=meshes, objects=len(planting), clearance=close, grass=samples)


if __name__ == '__main__':
    directory, output = map(Path, sys.argv[1:])
    report = verify(directory)
    with output.open('x') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print('Vegetation clearance', report['clearance'])
