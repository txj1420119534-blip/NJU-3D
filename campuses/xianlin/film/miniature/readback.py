"""Open a display GLB in an empty Blender and compare against independent campus-space extents."""

from pathlib import Path
import json
import time
import argparse
import bpy
import numpy as np


def compare_payload(path, scene):
    """Check every GLB face corner, vertex colour and instance against Blender.

    The importer is free to reorder positions internally. Compare in face-corner
    order so a material or position lost inside the bounds cannot escape the test.
    """
    import struct

    buf = np.memmap(path, mode='r', dtype='u1')
    magic, ver, length, size, json_tag = struct.unpack_from('<5I', buf)
    if (magic, ver, length, json_tag) != (0x46546C67, 2, len(buf), 0x4E4F534A):
        raise ValueError('Not a GLB 2.0 file')
    doc = json.loads(buf[20 : 20 + size].tobytes())
    start = 28 + size
    if struct.unpack_from('<2I', buf, size + 20) != (len(buf) - start, 0x004E4942):
        raise ValueError('Not a single binary chunk')

    def read(idx):
        a = doc['accessors'][idx]
        v = doc['bufferViews'][a['bufferView']]
        cols = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dtype = {5123: '<u2', 5125: '<u4', 5121: 'u1', 5126: '<f4'}[a['componentType']]
        return np.frombuffer(buf, dtype, a['count'] * cols, start + v['byteOffset']).reshape(-1, cols)

    basis = np.array(
        [[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, -1.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
    )
    links = {j: k for k, a in enumerate(doc['nodes']) for j in a.get('children', [])}
    corners, error_m, error_c, error_t = 0, 0.0, 0.0, 0.0
    objects = {ob.name: ob for ob in scene.objects}
    surfaces = {mesh.name: mesh for mesh in bpy.data.meshes}
    if len(doc['nodes']) != len(objects):
        raise ValueError('Missing hierarchy nodes')
    for i, node in enumerate(doc['nodes']):
        ob = objects[node['name']]
        parent = doc['nodes'][links[i]]['name'] if i in links else None
        if (ob.parent.name if ob.parent else None) != parent:
            raise ValueError(('Parent', node['name'], parent))
        if 'mesh' in node and ob.data.name != doc['meshes'][node['mesh']]['name']:
            raise ValueError(('Instance', node['name']))
        tx = np.asarray(node.get('matrix', np.eye(4))).reshape(4, 4).T
        # This export uses an identity root and identity collection frames.
        err = float(np.max(np.abs(np.array(ob.matrix_world) - basis @ tx @ basis.T)))
        error_t = max(error_t, err)
        if err > 0.001:
            raise ValueError(('Transform', node['name'], err))
    for m in doc['meshes']:
        source = surfaces[m['name']]
        (prim,) = m['primitives']
        idx = read(prim['indices']).reshape(-1)
        supplied = read(prim['attributes']['POSITION'])
        colour = read(prim['attributes']['COLOR_0'])
        if len(idx) != len(source.loops):
            raise ValueError(('Loops', m['name']))
        pos = np.empty(len(source.vertices) * 3, dtype='f')
        source.vertices.foreach_get('co', pos)
        inds = np.empty(len(idx), dtype='i')
        source.loops.foreach_get('vertex_index', inds)
        xyz = pos.reshape(-1, 3)[inds]
        for j, k, sign in ((0, 0, 1.0), (1, 2, -1.0), (2, 1, 1.0)):
            err = float(np.max(np.abs(xyz[:, j] - supplied[idx, k] * sign)))
            if err > 0.00001 or not np.isfinite(err):
                raise ValueError(('Corner', m['name'], err, j))
            error_m = max(error_m, err)
        attr = source.color_attributes[0]
        col = np.empty(len(attr.data) * 4, dtype='f')
        attr.data.foreach_get('color', col)
        col = col.reshape(-1, 4)
        if attr.domain == 'POINT':
            col = col[inds]
        elif attr.domain != 'CORNER':
            raise ValueError(('Colour domain', attr.domain))
        err = float(np.max(np.abs(col - colour[idx].astype('f') / 255.0)))
        if err > 0.0046 or not np.isfinite(err):
            raise ValueError(('Colour', m['name'], err))
        error_c = max(error_c, err)
        corners += len(idx)
    return dict(
        nodes_compared=len(links) + 1,
        corners_compared=corners,
        position_m=error_m,
        linear_rgba=error_c,
        transform=error_t,
    )


def check(path, output):
    t = time.monotonic()
    report = json.loads(path.with_suffix('.json').read_text())
    if output.exists():
        raise FileExistsError(output)
    import hashlib

    with path.open('rb') as file:
        if hashlib.file_digest(file, 'sha256').hexdigest() != report['sha256']:
            raise ValueError('GLB checksum mismatch')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(
        filepath=str(path.resolve()), merge_vertices=False, import_shading='FLAT'
    )
    if result != {'FINISHED'}:
        raise RuntimeError('GLB not imported')
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    ob = [o for o in scene.objects if o.type == 'MESH']
    meshes = {o.data for o in ob}
    print('Imported', len(ob), 'placements,', len(meshes), 'meshes', flush=True)
    summary = report['total']
    count = dict(
        prototypes=len(meshes),
        placements=len(ob),
        vertices=sum(len(m.vertices) for m in meshes),
        faces=sum(len(m.polygons) for m in meshes),
        expanded=sum(len(o.data.polygons) for o in ob),
    )
    if count != summary:
        raise ValueError((count, summary))
    if not all(m.color_attributes and len(m.color_attributes[0].data) for m in meshes):
        raise ValueError('Missing colour layer')
    # Compare all eight local bounding-box corners after hierarchy and basis conversion.
    # Each mesh is shared via nodes, so aggregate by mesh, not by node.
    world = {}
    for o in ob:
        m = np.asarray(o.matrix_world, dtype='d')
        v = np.asarray(o.bound_box, dtype='d') @ m[:3, :3].T + m[:3, 3]
        a, b = v.min(0), v.max(0)
        key = o.data.name
        if key not in world:
            world[key] = [a, b, 1]
        else:
            lo, hi, n = world[key]
            world[key] = [np.minimum(lo, a), np.maximum(hi, b), n + 1]
    errors = {}
    if len(world) != len(report['placements']):
        raise ValueError('Lost prototype names')
    for row in report['placements']:
        lo, hi, n = world[row['name']]
        if n != row['n']:
            raise ValueError(('Lost placements', row['name']))
        # The manifest rounds each bound to 0.0001 m. At 8 km one
        # float32 coordinate increment may approach 0.001 m.
        err = float(np.max(np.abs(np.array((lo, hi)) - np.array(row['bounds']))))
        errors[row['name']] = err
        if not np.isfinite(err) or err > 0.0015:
            raise ValueError((row['name'], lo, hi, row['bounds'], err))
    stats = dict(
        glb=path.name,
        blender=bpy.app.version_string,
        sha256=report['sha256'],
        counts=count,
        areas=list(report['stats']),
        unit_m=scene.unit_settings.scale_length,
        nodes=len(scene.objects),
        max_group_error_mm=max(errors.values()) * 1000,
        max_group=max(errors, key=errors.get),
        colour_attributes=len(meshes),
        payload=compare_payload(path, scene),
        seconds=round(time.monotonic() - t, 4),
    )
    if abs(stats['unit_m'] - 1.0) > 1.0e-6:
        raise ValueError('Wrong scale')
    output.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + '\n')
    print(stats)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('glb', type=Path)
    cli.add_argument('out', type=Path)
    a = cli.parse_args()
    check(a.glb, a.out)
