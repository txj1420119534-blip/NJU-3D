"""Reopen a compressed library, check its geometry and join contract in Blender."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector


def check(src, manifest):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    ids = set()
    groups = []
    index = json.loads(manifest.read_text())
    if scene['source_sha256'] != index['source_sha256']:
        raise ValueError('The library does not match this survey')
    for group in index['groups']:
        c = scene.collection.children[group['collection']]
        if c['ids'].split(',') != (group['ids'] or ['']) or ids.intersection(group['ids']):
            raise ValueError((c.name, 'duplicated or incomplete map ids'))
        ids.update(group['ids'])
        corners = np.array([ob.matrix_world @ Vector(corner) for ob in c.objects for corner in ob.bound_box])
        sign = []
        for ob in c.objects:
            if ob.type != 'MESH' or ob.parent or any(x <= 0 for x in ob.scale):
                raise ValueError(ob.name)
            if 'label' in ob:
                sign.append(dict(text=ob['label'], location=list(ob.location), size=list(ob.dimensions)))
        heights = [corners[:, 2].min(), corners[:, 2].max()]
        if not heights[0] < 0 < heights[1] or heights[1] > 65:
            raise ValueError((c.name, heights))
        groups.append(dict(key=group['key'], objects=len(c.objects), signs=sign,
                           bounds=[corners.min(axis=0).tolist(), corners.max(axis=0).tolist()]))
    if set(g['collection'] for g in index['groups']) != set(scene.collection.children.keys()):
        raise ValueError('Unexpected library group')
    if bpy.data.libraries or [t for t in bpy.data.images if t.source == 'FILE']:
        raise ValueError('Unexpected external resources')
    meshes = {ob.data for ob in scene.objects}
    errors = []
    topology = []
    for m in meshes:
        uv = m.uv_layers.get('UV0')
        if not uv or not m.materials or not len(m.loop_triangles):
            raise ValueError(m.name)
        u = np.empty(2*len(m.loops), np.float32)
        uv.data.foreach_get('uv', u)
        v = np.empty(3*len(m.vertices), np.float32)
        m.vertices.foreach_get('co', v)
        a = np.empty(len(m.loop_triangles), np.float32)
        m.loop_triangles.foreach_get('area', a)
        if not (np.isfinite(u).all() and np.isfinite(v).all() and np.isfinite(a).all()):
            raise ValueError(m.name)
        if (a <= 0).any():
            errors.append((m.name, int((a <= 0).sum())))
        edge = np.empty(len(m.loops), np.int32)
        m.loops.foreach_get('edge_index', edge)
        incidence = np.bincount(edge, minlength=len(m.edges))
        if (incidence != 2).any():
            topology.append(dict(name=m.name, boundary=int((incidence == 1).sum()),
                                 non_manifold=int((incidence > 2).sum()), loose=int((incidence == 0).sum())))
    topology.sort(key=lambda row: row['name'])
    return dict(groups=groups, footprints=len(ids), bytes=src.stat().st_size,
                edge_exceptions=topology,
                unique_triangles=sum(len(m.loop_triangles) for m in meshes), objects=len(scene.objects),
                expanded_triangles=sum(len(ob.data.loop_triangles) for ob in scene.objects),
                materials=len(bpy.data.materials), meshes=len(meshes), zero_area=errors,
                unique_vertices=sum(len(m.vertices) for m in meshes))


if __name__ == '__main__':
    src, manifest, out = map(Path, sys.argv[1:])
    report = check(src, manifest)
    with out.open('x') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print({k: v for k, v in report.items() if k != 'groups'})
    for row in report['edge_exceptions']:
        if (row['loose'] or row['non_manifold'] or not row['name'].startswith('xl_hero_mesh_ivy_')):
            raise ValueError(row)
    if report['zero_area']:
        raise ValueError(report['zero_area'])
