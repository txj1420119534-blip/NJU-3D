"""Compare the standalone Du Xia GLB against the release it was derived from.

This reads both the binary container and a clean Blender import. Instances are
validated through their matrices, sharing and ancestry. Each prototype is
compared at all face corners, independent of vertex splits and polygon order.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff import get, prepare, NAME, digest


def must(condition, *data):
    if not condition:
        raise ValueError(data)


def maxdiff(a, b):
    value = float(np.max(np.abs(a - b)))
    must(np.isfinite(value), 'NaN or infinity in comparison')
    return value


def payload(path, chart, meta):
    buf = np.memmap(path, mode='r', dtype='u1')
    magic, version, size, js, tag = struct.unpack_from('<4s3I4s', buf)
    must((magic, version, size, tag) == (b'glTF', 2, len(buf), b'JSON'), 'Invalid GLB')
    doc = json.loads(buf[20 : 20 + js].tobytes())
    start = 28 + js
    must(
        struct.unpack_from('<I4s', buf, start - 8) == (len(buf) - start, b'BIN\x00'), 'Missing binary block'
    )
    must(len(doc['buffers']) == 1 and 'uri' not in doc['buffers'][0], 'External buffer')

    def view(i):
        v = doc['bufferViews'][i]
        must(v['buffer'] == 0, 'External buffer view')
        pos = start + v.get('byteOffset', 0)
        end = pos + v['byteLength']
        must(start <= pos < end <= len(buf), 'Buffer range')
        return buf[pos:end]

    def read(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        must(
            a['componentType'] == 5126 and 'sparse' not in a and not a.get('normalized'),
            'Expected float attribute',
        )
        columns = {'VEC3': 3, 'VEC4': 4, 'VEC2': 2}[a['type']]
        out = np.ndarray(
            (a['count'], columns),
            '<f4',
            view(a['bufferView']),
            a.get('byteOffset', 0),
            (v.get('byteStride', 4 * columns), 4),
        )
        must(np.isfinite(out).all(), 'Non-finite attribute', i)
        return out

    digests = []
    for im in doc['images']:
        must(im['mimeType'] == 'image/png' and 'uri' not in im, 'Expected embedded PNG')
        digests.append(sha256(view(im['bufferView'])).hexdigest())
    used = set()
    counts = Counter()
    material_names = [m['name'] for m in doc['materials']]
    must(len(set(material_names)) == len(material_names), 'Duplicate materials')
    must(set(material_names).issubset(set(meta['materials'])), 'Unexpected materials')

    def same(value, reference, key):
        err = maxdiff(np.asarray(value), np.asarray(reference))
        must(err < 0.00005, key, err, value, reference)

    for m in doc['materials']:
        key = m['name']
        p = m['pbrMetallicRoughness']
        row = chart.get(key)
        if row is None:
            must(meta['sign'] and key in (NAME + '_steel', NAME + '_inlay'), 'Unknown finish', key)
            counts['plaque'] += 1
            continue
        base = p.get('baseColorFactor', [1, 1, 1, 1])
        same(base[3], row['opacity'], key)
        alpha = m.get('alphaMode', 'OPAQUE')
        must(alpha == ('BLEND' if row['opacity'] < 0.999 else 'OPAQUE'), 'Alpha', key, alpha)
        if alpha != 'OPAQUE':
            counts['alpha'] += 1
        if row['intensity'] > 0:
            strength = (
                m.get('extensions', {})
                .get('KHR_materials_emissive_strength', {})
                .get('emissiveStrength', 1)
            )
            same(
                np.array(m.get('emissiveFactor', [0, 0, 0])) * strength,
                np.array(row['emission']) * row['intensity'],
                key,
            )
            counts['emissive'] += 1
        if row['maps']:
            links = {
                'base': p['baseColorTexture'],
                'normal': m['normalTexture'],
                'mr': p['metallicRoughnessTexture'],
            }
            same(base[:3], [1, 1, 1], key)
            same(links['normal'].get('scale', 1.0), row['normal_scale'], key)
            same([p.get('roughnessFactor', 1), p.get('metallicFactor', 1)], [1, 1], key)
            for kind, link in links.items():
                must(link.get('texCoord', 0) == 0 and not link.get('extensions'), 'UV mapping', key)
                texture = doc['textures'][link['index']]
                if 'sampler' in texture:
                    sampler = doc['samplers'][texture['sampler']]
                    must(
                        all(sampler.get(k, 10497) == 10497 for k in ('wrapS', 'wrapT')),
                        'Unexpected clamp',
                        key,
                    )
                idx = texture['source']
                must(digests[idx] == row['maps'][kind]['sha256'], 'Embedded texture', key, kind)
                used.add(idx)
            counts['textured'] += 1
        else:
            same(base[:3], row['base'], key)
            same(
                [p.get('roughnessFactor', 1.0), p.get('metallicFactor', 1.0)],
                [row['rough'], row['metal']],
                key,
            )
            counts['solid'] += 1
    must(len(digests) == len(used), 'Orphan texture', len(digests), len(used))
    worst = ortho = 0.0
    primitive_mats = set()
    seen = set()
    for m in doc['meshes']:
        for p in m['primitives']:
            must(p.get('mode', 4) == 4, 'Unexpected primitive', m['name'])
            primitive_mats.add(material_names[p['material']])
            attrs = p['attributes']
            must(
                set(attrs) == {'POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0'},
                'Attributes',
                attrs,
                m['name'],
            )
            counts['primitives'] += 1
            if tuple(sorted(attrs.items())) in seen:
                continue
            seen.add(tuple(sorted(attrs.items())))
            pos, uv, n, t = [read(attrs[x]) for x in ('POSITION', 'TEXCOORD_0', 'NORMAL', 'TANGENT')]
            must(len(pos) == len(uv) == len(n) == len(t), 'Mismatched attribute size')
            counts['tangent_vertices'] += len(t)
            for direction in (n, t[:, :3]):
                worst = max(worst, maxdiff(np.linalg.norm(direction, axis=1), 1.0))
            must(np.all(abs(t[:, 3]) == 1), 'Invalid tangent sign')
            ortho = max(ortho, maxdiff(np.einsum('ij,ij->i', n, t[:, :3]), 0.0))
    must(primitive_mats == set(material_names), 'Orphan material')
    must(worst < 0.0001 and ortho < 0.0005, 'Tangent frame', worst, ortho)
    counts.update(materials=len(material_names), images_sha256=len(used))
    return dict(
        counts=counts,
        unit_error=worst,
        orthogonality_error=ortho,
        extensions=doc.get('extensionsUsed', []),
        absent_slots=sorted(set(meta['materials']) - primitive_mats),
    )


def faces(mesh, material_index, reference=None):
    """Canonicalise each ordered triangle up to cyclic rotation, never reversal."""
    must(len(mesh.uv_layers) == 1, 'UV channel count', mesh.name)
    if reference is None:
        must(np.all(get(mesh.polygons, 'loop_total', 1, 'i') == 3), 'Expected triangles', mesh.name)
    idx = get(mesh.loop_triangles, 'vertices', 3, 'i')
    loops = get(mesh.loop_triangles, 'loops', 3, 'i')
    parents = get(mesh.loop_triangles, 'polygon_index', 1, 'i')
    pos = get(mesh.vertices, 'co', 3)[idx]
    n = (get(mesh.corner_normals, 'vector', 3) if reference is None else reference)[loops]
    uv = get(mesh.uv_layers[0].data, 'uv', 2)[loops]
    lut = np.array([material_index[k.name] for k in mesh.materials], dtype='i')
    mat = lut[get(mesh.polygons, 'material_index', 1, 'i')][parents]
    first = np.lexsort((pos[:, :, 2], pos[:, :, 1], pos[:, :, 0]))[:, 0]
    j = (first[:, None] + [0, 1, 2]) % 3
    seq = np.arange(len(j))[:, None]
    xyz = pos[seq, j]
    sort = np.lexsort((*xyz.reshape(-1, 9).T[::-1], mat))
    return mat[sort], xyz[sort], uv[seq, j][sort], n[seq, j][sort]


def group(objects):
    lookup = {}
    for ob in objects:
        g = ob.parent
        must(
            g and g.parent and g.parent.name == NAME and g.parent.parent is None, 'Lost hierarchy', ob.name
        )
        lookup[ob.name] = (g.name, ob.data.name, np.asarray(ob.matrix_world))
    return lookup


def verify(a):
    start = time.monotonic()
    path = a.export / 'DuXia.glb'
    meta = json.loads((a.export / 'source.json').read_text())
    must(digest(path) == meta['sha256'], 'Content hash')
    must(
        meta.get('source_corners')
        and meta.get('source_loops')
        and meta.get('source_normal_error', 1) < 0.001,
        'Re-export with the original polygon normals before validating the GLB',
    )
    chart = json.loads((a.maps / 'swatches.json').read_text())['materials']
    binary = payload(path, chart, meta)
    print('Container', binary, flush=True)
    normals = {}
    objects, summary = prepare(a.assembly, a.maps, meta['sign'], reference=normals)
    for key in (
        'source',
        'materials',
        'sections',
        'objects',
        'meshes',
        'unique',
        'expanded',
        'offset',
        'source_corners',
        'source_loops',
    ):
        must(meta[key] == summary[key], 'Source mismatch', key)
    index = {name: i for i, name in enumerate(summary['materials'])}
    reference = group(objects)
    # Compare imported corners with the original polygons, not just the
    # triangulated export. Only the optional sign already consists of triangles.
    must(sum(len(n) for n in normals.values()) == meta['source_loops'], 'Missing original normals')
    src = {}
    for m in {ob.data for ob in objects}:
        ref = normals.pop(m.name, None)
        if ref is None:
            must(meta['sign'] and m.name == NAME + '_Title', 'Missing reference normals', m.name)
            must(not get(m.polygons, 'use_smooth', 1, '?').any(), 'Smooth lettering')
        src[m.name] = faces(m, index, ref)
    must(not normals, 'Unused original normals')
    del objects
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(
        filepath=str(path.resolve()), merge_vertices=False, import_shading='NORMALS'
    )
    must(result == {'FINISHED'}, result)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    mesh_objects = [ob for ob in scene.objects if ob.type == 'MESH']
    must(
        scene.unit_settings.scale_length == 1
        and len(scene.objects) == meta['sections'] + len(mesh_objects) + 1,
        'Scene units or hierarchy',
    )
    loaded = group(mesh_objects)
    must(set(reference) == set(loaded), 'Object names', sorted(set(reference) ^ set(loaded))[:10])
    must(len(bpy.data.meshes) == len(src), 'Prototype sharing', len(bpy.data.meshes), len(src))
    tx_error = world_error = 0.0
    lo = np.full(3, np.inf)
    hi = -lo
    boxes = {}
    for name, (parent, mesh, expected) in reference.items():
        key, m, world = loaded[name]
        must((key, m) == (parent, mesh), 'Placement', name, key, m, parent, mesh)
        tx_error = max(tx_error, maxdiff(expected, world))
        if m not in boxes:
            pos = src[m][1].reshape(-1, 3)
            box = np.stack((pos.min(0), pos.max(0)))
            boxes[m] = np.array(np.meshgrid(*box.T)).reshape(3, -1).T
        pt = boxes[m]
        limit = pt @ world[:3, :3].T + world[:3, 3]
        lo = np.minimum(lo, limit.min(0))
        hi = np.maximum(hi, limit.max(0))
        world_error = max(world_error, maxdiff(limit, pt @ expected[:3, :3].T + expected[:3, 3]))
    must(world_error < 0.001, 'World transform exceeds 1 mm', world_error)
    corners = 0
    peak = np.zeros(3)
    for mesh in bpy.data.meshes:
        mats, *before = src.pop(mesh.name)
        slots, *after = faces(mesh, index)
        must(np.array_equal(mats, slots), 'Triangle material assignment', mesh.name)
        err = np.array([maxdiff(x, y) for x, y in zip(before, after)])
        must(np.all(err < [0.00001, 0.00002, 0.001]), 'Position, UV or normal error', mesh.name, err)
        peak = np.maximum(peak, err)
        corners += len(slots) * 3
    must(not src and corners == meta['unique'] * 3, 'Corner count')
    used_images = set()
    for m in bpy.data.materials:
        if m.name not in chart or not chart[m.name]['maps']:
            continue
        row = chart[m.name]
        colors = Counter()
        for t in m.node_tree.nodes:
            if t.type != 'TEX_IMAGE':
                continue
            im = t.image
            must(im and im.packed_file and tuple(im.size) == (row['edge'],) * 2, 'Missing texture', m.name)
            used_images.add(im)
            colors[im.colorspace_settings.name] += 1
        must(colors == {'sRGB': 1, 'Non-Color': 2}, 'Image color spaces', m.name, colors)
    must(len(used_images) == binary['counts']['images_sha256'], 'Loaded image count', len(used_images))
    report = dict(
        blender=bpy.app.version_string,
        sha256=meta['sha256'],
        binary=binary,
        placements=len(loaded),
        sections=meta['sections'],
        expanded=meta['expanded'],
        prototypes=meta['meshes'],
        corners=corners,
        local_error_m=peak[0],
        uv_error=peak[1],
        normal_error=peak[2],
        source_corners=meta['source_corners'],
        source_normal_error=summary['source_normal_error'],
        matrix_error=tx_error,
        box_transform_error_mm=world_error * 1000,
        transformed_local_box_envelope_m=np.stack((lo, hi)).tolist(),
        seconds=round(time.monotonic() - start, 3),
    )
    with a.out.open('x') as f:
        json.dump(report, f, indent=1, allow_nan=False)
    print(
        'Verified',
        corners,
        'corners',
        len(loaded),
        'nodes',
        peak,
        'world error',
        world_error * 1000,
        'mm',
        flush=True,
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('assembly', 'maps', 'export', 'out'):
        cli.add_argument(key, type=Path)
    try:
        verify(cli.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
