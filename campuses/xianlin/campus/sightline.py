"""Verify the actual roof vertices and both sets of image rays before an optional retake."""

from collections import defaultdict
import json

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import numpy as np

import studio


def vertices(scene, roof):
    groups = defaultdict(dict)
    for name, (source, *point) in roof.items():
        groups[source][name] = point
    distances = {}
    for group, lookup in groups.items():
        item = scene.objects['use_' + group]
        bank = item.instance_collection
        if bank.name != group or item.instance_type != 'COLLECTION':
            raise ValueError(group)
        transform = item.matrix_world @ Matrix.Translation(-bank.instance_offset)
        pts = np.array(list(lookup.values()))
        near = np.full(len(pts), np.inf)
        for obj in bank.all_objects:
            if obj.type != 'MESH':
                continue
            matrix = np.array(transform @ obj.matrix_world)
            corners = np.asarray(obj.bound_box) @ matrix[:3, :3].T + matrix[:3, 3]
            hits = np.flatnonzero(
                np.all((pts >= corners.min(0) - 0.001) & (pts <= corners.max(0) + 0.001), axis=1)
            )
            if not hits.size:
                continue
            array = np.empty(3 * len(obj.data.vertices), 'f')
            obj.data.vertices.foreach_get('co', array)
            world = array.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
            for j in hits:
                near[j] = min(near[j], np.linalg.norm(world - pts[j], axis=1).min())
        for key, d in zip(lookup, near, strict=True):
            if not d < 0.0004:
                raise ValueError(f'Check the measured roof corner {key} on {group} ({d:.6f} m)')
            distances[key] = float(d)
    return distances


def verify(scene, camera, pairs):
    errors = []
    for point, image in pairs:
        u, v, z = world_to_camera_view(scene, camera, Vector(point))
        if z <= 0:
            raise ValueError('Control behind camera')
        errors.extend([3840 * u - image[0], 2160 * (1 - v) - image[1]])
    err = float(np.max(np.abs(errors)))
    if not err < 0.05:
        raise ValueError(f'Recheck {camera.name} and the gate survey, {err:.4f} px')
    return err


def resection(scene, path):
    data = json.loads(path.read_text(encoding='utf8'))
    views = {'Inscription': 12, 'GateDec': 19}
    if (
        data['schema'] != 'XL-gate-depth-1'
        or data['image'] != [3840, 2160]
        or set(data['views']) != set(views)
        or len(data['roof']) != 13
    ):
        raise ValueError('Expected the two complete 4K gate poses')
    bpy.context.view_layer.update()
    distances = vertices(scene, data['roof'])
    render = scene.render
    render.resolution_x, render.resolution_y = 3840, 2160
    result = {}
    for key, count in views.items():
        old = scene.objects['xl_view_' + key]
        before = data['views'][key]['before']
        after = data['views'][key]['after']
        a, b = before['projection'], after['projection']
        if len(a) != count or [p[0] for p in a] != [p[0] for p in b]:
            raise ValueError('Compare the same foreground and roof points')
        err = verify(scene, old, a)
        params = after['camera']
        new = studio.camera(scene.collection, key + '_Depth', **params)
        if old.data.dof.use_dof:
            for field in ('use_dof', 'aperture_fstop', 'aperture_blades', 'focus_distance'):
                setattr(new.data.dof, field, getattr(old.data.dof, field))
        bpy.context.view_layer.update()
        error = verify(scene, new, b)
        meta = dict(
            schema=data['schema'],
            control_count=count,
            old_reprojection_px=err,
            new_reprojection_px=error,
            roll_rad=params['roll_rad'],
            roof_vertex_max_m=max(distances.values()),
        )
        result[key] = new, meta
    return result
