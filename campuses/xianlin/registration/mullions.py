"""Trace the actual mullions and reveals of the Du Xia entrance in Blender.

The mask is private build data. No photo, camera pixels, or colour textures
are required. Sample only the wall behind the reference desk.
"""

import sys
from pathlib import Path
from math import cos, sin, radians, atan
import json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shadow
from plan import xyz, AZ
from visitor_control import board

home, dest = map(Path, sys.argv[1:])
if dest.exists() or dest.suffix != '.npz':
    raise ValueError('Supply a new .npz name')
meta = json.loads((home / 'library.json').read_text())
slope = shadow.calibration(meta['cameras']['scroll'])['slope']
bpy.ops.wm.open_mainfile(filepath=str((home / 'library.blend').resolve()), load_ui=False, use_scripts=False)
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
transparent = {
    m.name
    for m in bpy.data.materials
    if m.use_nodes and any(n.type == 'BSDF_TRANSPARENT' for n in m.node_tree.nodes)
}
verts = []
faces = []
for ins in dg.object_instances:
    obj = ins.object
    if obj.type != 'MESH' or obj.hide_render:
        continue
    mat = np.array(ins.matrix_world)
    bb = np.array(obj.bound_box) @ mat[:3, :3].T + mat[:3, 3]
    if (bb.min(0) > [25.0, 1.0, 25.0]).any() or (bb.max(0) < [-23.0, -28.0, 5.8]).any():
        continue
    m = obj.data
    m.calc_loop_triangles()
    if not len(m.loop_triangles):
        continue
    opaque = np.array(
        [t.material.name not in transparent if t.material else True for t in obj.material_slots], bool
    )
    tri = np.empty((len(m.loop_triangles), 3), 'i')
    m.loop_triangles.foreach_get('vertices', tri.ravel())
    t = np.empty(len(tri), 'i')
    m.loop_triangles.foreach_get('material_index', t)
    co = np.empty((len(m.vertices), 3), 'f')
    m.vertices.foreach_get('co', co.ravel())
    co = co @ mat[:3, :3].T + mat[:3, 3]
    keep = opaque[t] if len(opaque) else np.ones(len(t), bool)
    keep &= np.all(co[tri].min(1) < [25.0, 1.0, 25.0], axis=1) & np.all(
        co[tri].max(1) > [-23.0, -28.0, 5.8], axis=1
    )
    if keep.any():
        ids, inv = np.unique(tri[keep].ravel(), return_inverse=True)
        faces.extend((inv.reshape(-1, 3) + len(verts)).tolist())
        verts.extend(co[ids].tolist())
print('screen geometry', len(verts), len(faces), flush=True)
bvh = BVHTree.FromPolygons(verts, faces, all_triangles=True)
# Sample in local wall coordinates only, 2.8 cm along wood and 3 cm up.
us = np.arange(0.118, 4.710, 0.028)
zs = np.arange(0.942, 4.813, 0.03)
uv = np.array([(u, z) for z in zs for u in us])
isart = (uv[:, 0] > 1.223) & (uv[:, 0] < 3.523) & (uv[:, 1] > 1.441)
points = np.array([xyz(*board(u, 0.0745 if face else 0.0005, z)) for (u, z), face in zip(uv, isart)])
rays = [Vector(x) for x in points]


def render(az, k=slope):
    a, h = radians(90 - az), atan(k * cos(radians(az - 180) + AZ))
    heading = Vector((cos(h) * cos(a), cos(h) * sin(a), sin(h)))
    return np.fromiter(
        (bvh.ray_cast(p + heading * 0.0015, heading, 60)[0] is None for p in rays), 'u1', len(rays)
    )


data = []
a = np.arange(111.0, 181.0, 0.5)
for i, az in enumerate(a):
    mask = render(az)
    if not i % 20:
        print(az, mask.mean(), flush=True)
    data.append(mask)
np.savez_compressed(
    dest,
    slope=slope,
    points=points,
    shade=np.array(data).reshape(len(a), len(zs), len(us)),
    az=a,
    us=us,
    zs=zs,
)
