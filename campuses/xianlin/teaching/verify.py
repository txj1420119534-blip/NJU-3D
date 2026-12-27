"""Check a walk on reopened geometry, including footings, clearance and clip planes.

Run with Blender Python, pass the joint or two-court blend, route JSON and
new audit JSON. Never alter the scene or save any embedded checks in the file.
"""

import json
import sys
from pathlib import Path
from math import degrees
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


def bounds_intersect(xyz, lo, hi):
    return bool(np.all(xyz.max(0) > lo) and np.all(xyz.min(0) < hi))


def bvh(scene, centers):
    lo = centers.min(0) - [1.3, 1.3, 2.42]
    hi = centers.max(0) + [1.3, 1.3, 1.4]
    verts = []
    tris = []
    names = []
    selected = 0
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        m = obj.matrix_world
        corners = np.array([m @ Vector(p) for p in obj.bound_box])
        if not bounds_intersect(corners, lo, hi):
            continue
        mesh = obj.data
        xyz = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get('co', xyz)
        xyz = xyz.reshape(-1, 3) @ np.array(m.to_3x3()).T + np.array(m.translation)
        tri = np.empty(len(mesh.loop_triangles) * 3, np.int32)
        mesh.loop_triangles.foreach_get('vertices', tri)
        tri = tri.reshape(-1, 3)
        pts = xyz[tri]
        tri = tri[(pts.max(1) > lo).all(1) & (pts.min(1) < hi).all(1)]
        if len(tri) == 0:
            continue
        ids, inv = np.unique(tri.ravel(), return_inverse=True)
        tris.extend((inv.reshape(-1, 3) + len(verts)).tolist())
        names.extend([obj.name] * len(tri))
        verts.extend(xyz[ids].tolist())
        selected += 1
    if not tris:
        raise ValueError('No surfaces near walk')
    return BVHTree.FromPolygons(verts, tris, all_triangles=True), names, selected


def optical(scene, source):
    """Check the actual Blender camera convention independently of the GIS matrix."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix

    camera = bpy.data.objects.new('Review only', bpy.data.cameras.new('Review'))
    scene.collection.objects.link(camera)
    camera.data.sensor_fit = 'HORIZONTAL'
    result = {}
    for key, test in source['checks'].items():
        view = source['cameras'][key]
        w, h = view['size']
        scene.render.resolution_percentage = 100
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        camera.location = view['eye']
        matrix = (Vector(view['aim']) - camera.location).to_track_quat('-Z', 'Y').to_matrix()
        camera.rotation_euler = (matrix @ Matrix.Rotation(-view['roll_rad'], 3, 'Z')).to_euler()
        camera.data.lens = view['lens']
        camera.data.sensor_width = view['sensor']
        camera.data.shift_x, camera.data.shift_y = view['shift']
        bpy.context.view_layer.update()
        errors = []
        for block, positions in (('ties', 'fitted_world'), ('held', 'control_world')):
            xy = []
            for xyz in test[positions]:
                point = world_to_camera_view(scene, camera, Vector(xyz[:3]))
                if point.z < 0.0:
                    raise ValueError('Point behind lens')
                xy.append((w * point.x - xyz[3], h * (1.0 - point.y) - xyz[4]))
            errors.extend(np.linalg.norm(np.asarray(xy) - np.asarray(test[block]['residual']), axis=1))
        result[key] = {'points': len(errors), 'max_model_difference_px': max(errors)}
        if max(errors) > 0.025:
            raise ValueError((key, 'GIS/Blender lens models diverge', result[key]))
    return result


def run(blend, route, target):
    if target.exists():
        raise FileExistsError(target)
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()), load_ui=False, use_scripts=False)
    data = json.loads(route.read_text())
    packaged = data
    data = packaged.get('walk', packaged)
    sc = bpy.context.scene
    rows = data['frames']
    if data['collection'] not in sc.collection.children:
        raise ValueError('Missing teaching block')
    if len(rows) != data['fps'] * data['seconds']:
        raise ValueError('Truncated')
    pts = np.array([k['eye'] for k in rows])
    tree, names, selected = bvh(sc, pts)
    ray_count = 0
    hits = []
    support = []
    turns = []
    up = Vector((0.0, 0.0, 1.0))
    previous = None
    for i, row in enumerate(rows, 1):
        eye = Vector(row['eye'])
        fwd = (Vector(row['aim']) - eye).normalized()
        right = fwd.cross(up).normalized()
        vertical = right.cross(fwd).normalized()
        flat = up.cross(right)
        if previous:
            turns.append(degrees(previous[1].angle(fwd)) * data['fps'])

        def check(p, d, label):
            nonlocal ray_count
            ray_count += 1
            _, _, idx, h = tree.ray_cast(p, d.normalized(), d.length)
            if idx is not None:
                hits.append((i, label, names[idx], round(h, 4)))

        if previous:
            check(previous[0], eye - previous[0], 'travel')
        for z in (0.0, 0.50, 1.04):
            p = eye - up * z
            for axis in (right, flat):
                for sign in (-1, 1):
                    check(p, axis * (sign * 0.32), 'body')
        w = 0.142 * 18.0 / row['lens']
        for dx, dy in ((0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            check(eye, 0.142 * fwd + w * (dx * right + dy * 0.5625 * vertical), 'capture')
        for sign in (-1, 0, 1):
            p = eye + right * (0.192 * sign)
            _, _, idx, h = tree.ray_cast(p, -up, 1.85)
            ray_count += 1
            if idx is None or not 1.36 <= h <= 1.77:
                hits.append((i, 'footing', names[idx] if idx is not None else None, h))
            elif h:
                support.append((h, i, names[idx]))
        previous = eye.copy(), fwd
    speed = np.linalg.norm(np.diff(pts, axis=0), axis=1) * data['fps']
    result = dict(
        frames=len(rows),
        selected_mesh_objects=selected,
        near_triangles=len(names),
        rays=ray_count,
        conflict_count=len(hits),
        examples=hits[:16],
        support=[min(support), max(support)] if support else [],
        peak_speed_m_s=float(speed.max()),
        peak_turn_degrees_s=max(turns),
    )
    if 'checks' in packaged:
        result['lens_model'] = optical(sc, packaged)
    with target.open('x') as f:
        json.dump(result, f, indent=2)
    print(result, flush=True)
    if hits or speed.max() > 1.6 or max(turns) > 28:
        raise ValueError('Continuous passage check')


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:4]))
