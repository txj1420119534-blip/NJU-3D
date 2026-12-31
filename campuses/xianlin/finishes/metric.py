"""An extra material coordinate set. A UV interval is one local metre.

There is no atlas packing here. All the original maps, the render UV and
the shape-key coordinates stay as found. This is not the lightmap set.
"""

from __future__ import annotations

from collections import defaultdict

import bpy
import numpy as np

METRES = 'XL · Metres'
AXES = ('XL · U axis', 'XL · V axis')


def read(items, name, size=1, dtype='i'):
    data = np.empty(len(items) * size, dtype=dtype)
    if len(data):
        items.foreach_get(name, data)
    return data.reshape(-1, size) if size > 1 else data


def coords(mesh, scale, grain):
    p = read(mesh.vertices, 'co', 3, 'f')
    p *= np.asarray(scale, dtype='f')
    q = mesh.polygons
    normal = read(q, 'normal', 3, 'f')
    count = read(q, 'loop_total')
    axis = np.abs(normal).argmax(axis=1)
    # Normal x: YZ, normal y: XZ, normal z: XY. Keep the handedness.
    first = (axis == 0).astype(np.int32)
    second = 2 - (axis == 2).astype(np.int32)
    sign = np.where(axis == 0, normal[:, 0], np.where(axis == 1, -normal[:, 1], normal[:, 2]))
    faces = np.repeat(np.arange(len(count), dtype='i'), count)
    corner = p[read(mesh.loops, 'vertex_index')]
    rows = np.arange(len(faces))
    u = corner[rows, first[faces]]
    v = corner[rows, second[faces]]
    u *= np.where(sign[faces] < 0, -1, 1)
    if grain.any():
        # Run grain along the long direction of the actual rectangular
        # member. This works for planks and uprights in a single bookcase.
        start = read(q, 'loop_start')

        def span(a):
            return np.maximum.reduceat(a, start) - np.minimum.reduceat(a, start)

        along = grain[read(q, 'material_index')] & (span(u) < span(v))
        swap = along[faces]
        u[swap], v[swap] = v[swap], -u[swap]
        first[along], second[along] = second[along], first[along]
    result = np.stack((u, v), 1)
    # The projected coordinates get discontinuous around very narrow,
    # rounded spines. Use the author's parameterisation on their fronts.
    if 'Spine' in mesh.uv_layers and mesh.name.startswith('XL · Cloth '):
        spine = read(mesh.uv_layers['Spine'].data, 'uv', 2, 'f')
        # The top of an unlabelled spine and the bottom of a labelled
        # one both encode v = 0.5. Resolve the half per face, never per
        # loop. The 0.001 sentinel identifies the non-cloth triangles.
        keep = np.repeat(read(q, 'use_smooth', dtype=bool), count)
        top = np.maximum.reduceat(spine[:, 1], read(q, 'loop_start'))
        half = np.repeat(top > 0.5, count)
        result[keep, 0] = spine[keep, 0] * 0.034
        result[keep, 1] = (spine[keep, 1] * 2 - half[keep]) * 0.286
    if not np.isfinite(result).all():
        raise ValueError('Non-finite metric coordinates in ' + mesh.name)
    return result, (first, second)


def assign(mesh, scale, grain, *, shared=False):
    if mesh.library or any(key in mesh.attributes for key in (METRES, *AXES)):
        raise ValueError('Expected an editable mesh with a free metric UV slot')
    uv = mesh.uv_layers
    previous = uv.active_index
    render = next((item.name for item in uv if item.active_render), None)
    data, axes = coords(mesh, scale, grain)
    target = uv.new(name=METRES, do_init=False)
    if not target or target.name != METRES:
        raise ValueError('No free UV layer in ' + mesh.name)
    target.data.foreach_set('uv', data.ravel())
    if render:
        uv[render].active_render = True
        uv.active_index = previous
        if not uv[render].active_render or uv.active_index != previous:
            raise ValueError('The render UV has changed')
    if shared:
        # Each component uses a different local axis on each face. Pass the
        # basis to Cycles, where the actual instance transform is available.
        # Directions have unit length. Mirroring was already encoded in UV.
        directions = np.identity(3, dtype='f')
        for name, axis in zip(AXES, axes, strict=True):
            field = mesh.attributes.new(name, 'FLOAT_VECTOR', 'FACE')
            if field.name != name:
                raise ValueError('Could not assign face axes to ' + mesh.name)
            field.data.foreach_set('vector', directions[axis].ravel())
    mesh.update()
    return len(data)


def map_meshes(roles, scanned):
    users = defaultdict(list)
    for obj in bpy.data.objects:
        if obj.type == 'MESH' and not obj.library and not obj.data.library:
            users[obj.data].append(obj)
    report = dict(meshes=0, corners=0, shared_scale=0, shared_users=0)
    for mesh, entries in users.items():
        if not mesh.polygons:
            continue
        tags = [roles.get(mat) for mat in mesh.materials]
        if not any(v in scanned for v in tags):
            continue
        scales = np.abs(np.array([ob.scale[:] for ob in entries]))
        scale = scales[0]
        shared = not np.allclose(scales, scale, rtol=1.0e-4, atol=1.0e-6)
        if shared:
            # One instance mesh can only carry one rest UV set. Do not
            # duplicate meshes and break sharing for scaling variations.
            scale = np.ones(3)
            report['shared_scale'] += 1
            report['shared_users'] += len(entries)
        if min(scale) < 1.0e-5:
            scale = np.ones(3)
        along = np.array([v in {'Wood', 'Lacquer', 'Louvres', 'Brushed'} for v in tags], bool)
        report['corners'] += assign(mesh, scale, along, shared=shared)
        report['meshes'] += 1
    return report
