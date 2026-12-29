"""Check both local signage and the campus assembly after a Blender glTF import."""

from pathlib import Path
import argparse
import sys
import json
import struct
from hashlib import sha256

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relief import B2G, ENTRIES, grab


def campus_geometry(path, rows):
    """Read the building instances from the actual campus without evaluating the entire tree canopy."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    refs = {}
    for row in rows:
        key = row['id']
        _, group, lib, _ = ENTRIES[key]
        prefix = 'xl_hum_' if lib == 'humanities' else 'xl_hero_'
        refs[key] = 'use_' + prefix + group
    with bpy.data.libraries.load(str(path.resolve()), link=False) as (source, target):
        if set(refs.values()) - set(source.objects):
            raise ValueError('Missing campus anchor')
        target.objects = sorted(set(refs.values()))
    index = {}
    for anchor in target.objects:
        bpy.context.scene.collection.objects.link(anchor)
        index[anchor.name] = anchor
    bpy.context.view_layer.update()
    source = {}
    for row in rows:
        anchor = index[refs[row['id']]]
        collection = anchor.instance_collection
        if not collection or anchor.parent:
            raise ValueError(('Expected building instance', anchor.name))
        for name in row['names']:
            ob = collection.objects[name]
            if ob.parent or ob.modifiers or ob.is_missing:
                raise ValueError(('Check linked mesh', name))
            mesh = ob.data
            mat = np.array(ob.matrix_world)
            points = grab(mesh.vertices, 'co', 3).astype(float) @ mat[:3, :3].T + mat[:3, 3]
            mount = np.array(anchor.matrix_world)
            world = (points - np.asarray(collection.instance_offset)) @ mount[:3, :3].T + mount[:3, 3]
            indices = grab(mesh.loop_triangles, 'vertices', 3, np.int32)
            source[name] = world[indices.ravel()]
    return source


def check(src, signature, items, campus, original=None):
    raw = src.read_bytes()
    if sha256(raw).hexdigest() != signature:
        raise ValueError('GLB does not match the measured sample')
    end = 20 + struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:end])

    def channel(i, n):
        view = doc['bufferViews'][doc['accessors'][i]['bufferView']]
        return np.frombuffer(raw, '<f4', view['byteLength'] // 4, end + 8 + view['byteOffset']).reshape(
            -1, n
        )

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.ops.import_scene.gltf(filepath=str(src.resolve()), merge_vertices=False) != {'FINISHED'}:
        raise ValueError('glTF import stopped')
    bpy.context.view_layer.update()
    objects = bpy.context.scene.objects
    wanted = {name: row for row in items for name in row['names']}
    if {o.name for o in objects if o.type == 'MESH'} != set(wanted) or len(objects) != len(wanted) + len(
        items
    ):
        raise ValueError('Check tower or eaves hierarchy')
    mapped = 0.0
    tri = 0
    xyz = uv = dot = pbr = 0.0
    for mesh in doc['meshes']:
        name = mesh['name']
        row = wanted[name]
        ob = objects[name]
        if not ob.parent or ob.parent.name != 'relief_' + row['id']:
            raise ValueError('Lettering lacks registration parent')
        m = ob.data
        (prim,) = mesh['primitives']
        a = prim['attributes']
        pos = channel(a['POSITION'], 3)
        ref = channel(a['NORMAL'], 3)
        st = channel(a['TEXCOORD_0'], 2).astype(float)
        st[:, 1] = 1 - st[:, 1]
        if len(m.loop_triangles) * 3 != len(pos) or len(m.uv_layers) != 1:
            raise ValueError((name, 'geometry'))
        # Independently reconstruct the right-handed frame from the campus normal.
        n = np.array(row['out'])
        up = np.array([0, 0, 1.0])
        basis = np.array([np.cross(up, n), up, n]) if campus else B2G
        world = pos @ basis + (np.asarray(row['mounting_m']) if campus else 0.0)
        mat = np.array(ob.matrix_world)
        verts = grab(m.vertices, 'co', 3).astype(float)
        indices = grab(m.loops, 'vertex_index', 1, np.int32).ravel()
        imported = verts[indices] @ mat[:3, :3].T + mat[:3, 3]
        normals = grab(m.corner_normals, 'vector', 3) @ mat[:3, :3].T
        if original is not None:
            mapped = max(mapped, float(np.max(np.linalg.norm(imported - original[name], axis=1))))
        tex = grab(m.uv_layers[0].data, 'uv', 2)
        xyz = max(xyz, float(np.linalg.norm(imported - world, axis=1).max()))
        uv = max(uv, float(np.abs(tex - st).max()))
        dot = max(dot, float(np.linalg.norm(normals - ref @ basis, axis=1).max()))
        target = doc['materials'][prim['material']]['pbrMetallicRoughness']
        (shader,) = (n for n in m.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        color = shader.inputs['Base Color'].default_value
        pbr = max(
            pbr,
            float(np.max(np.abs(np.array(color) - target['baseColorFactor']))),
            abs(float(shader.inputs['Metallic'].default_value) - target['metallicFactor']),
            abs(float(shader.inputs['Roughness'].default_value) - target['roughnessFactor']),
        )
        tri += len(m.loop_triangles)
    result = dict(triangles=tri, max_mm=xyz * 1000, uv=uv, normal=dot, material=pbr)
    if original is not None:
        result['campus_mm'] = 1000 * mapped
        if mapped > 1.0e-4:
            raise ValueError(('Recovered lettering differs from the campus', mapped))
    print(src.name, result, flush=True)
    if (
        tri != sum(i['triangles'] for i in items)
        or xyz > 0.0001
        or uv > 2.0e-6
        or dot > 0.002
        or pbr > 1.0e-5
    ):
        raise ValueError((src.name, 'check recovered channels and pose'))
    return result


def main(folder, model):
    catalog = json.loads((folder / 'reliefs.json').read_text())
    original = campus_geometry(model, catalog['plates']) if model else None
    results = {}
    for name, sig in catalog['sha256'].items():
        campus = name == 'Reliefs'
        select = [r for r in catalog['plates'] if campus or r['id'] == name]
        results[name] = check(folder / (name + '.glb'), sig, select, campus, original if campus else None)
    with (folder / 'reimport.json').open('x') as f:
        json.dump(results, f, indent=2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument(
        '--campus', type=Path, help='Compare all corners with actual linked placements in Xianlin.blend'
    )
    args = parser.parse_args()
    try:
        main(args.folder, args.campus)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
