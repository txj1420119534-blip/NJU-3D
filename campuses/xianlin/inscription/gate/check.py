"""Compare the actual gate GLBs with their pre-bevel source and the Cycles bakes."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import objects
import transfer
from verify import faces, must, maxdiff


def container(path, record):
    # Check the texture used at each socket, including which normal map is
    # used by which stone. Some scalar channels are byte-identical.
    buf = path.read_bytes()
    magic, version, length, n, t = struct.unpack_from('<4sIII4s', buf)
    must((magic, version, length, t) == (b'glTF', 2, len(buf), b'JSON'), 'Header')
    doc = json.loads(buf[20 : 20 + n])
    must(len(doc['buffers']) == 1 and 'uri' not in doc['buffers'][0], 'External buffer')
    must(struct.unpack_from('<I4s', buf, 20 + n) == (len(buf) - 28 - n, b'BIN\x00'), 'Size')
    images = []
    for im in doc['images']:
        region = doc['bufferViews'][im['bufferView']]
        offset = 28 + n + region.get('byteOffset', 0)
        data = buf[offset : offset + region['byteLength']]
        must(im['mimeType'] == 'image/png' and 'uri' not in im and data.startswith(b'\x89PNG'), 'PNG')
        images.append(hashlib.sha256(data).hexdigest())
    names = {m['name'] for m in doc['materials']}
    must(names == record['materials'].keys(), 'Materials', names)
    used = []
    for mat in doc['materials']:
        key = mat['name']
        row = record['materials'][key]
        pbr = mat['pbrMetallicRoughness']
        if not row['maps']:
            actual = [
                *pbr.get('baseColorFactor', (1.0, 1.0, 1.0, 1.0)),
                pbr.get('metallicFactor', 1.0),
                pbr.get('roughnessFactor', 1.0),
            ]
            must(
                maxdiff(np.array(actual), np.array([*row['base'], 1.0, row['metal'], row['rough']]))
                < 0.00001,
                key,
            )
            continue
        must(
            abs(mat['normalTexture'].get('scale', 1.0) - row['normal_scale']) < 0.00001,
            'Normal strength',
            key,
        )
        for tag, link in [
            ('base', pbr['baseColorTexture']),
            ('mr', pbr['metallicRoughnessTexture']),
            ('normal', mat['normalTexture']),
        ]:
            index = doc['textures'][link['index']]['source']
            must(link.get('texCoord', 0) == 0 and images[index] == row['maps'][tag]['sha256'], key, tag)
            used.append(index)
    must(set(used) == set(range(len(images))), 'Unused embedded texture')
    primitives = [p for m in doc['meshes'] for p in m['primitives']]
    total = 0
    for p in primitives:
        attrs = p['attributes']
        must({'NORMAL', 'TANGENT', 'TEXCOORD_0', 'POSITION'} <= attrs.keys(), 'Missing attribute')
        count = doc['accessors'][p['indices']]['count']
        must(count % 3 == 0 and p.get('mode', 4) == 4, 'Triangle list')
        total += count // 3
    must(total == record['total'], 'Primitive count')
    return dict(
        triangles=total,
        images=len(images),
        texture_hashes=len(used),
        materials=len(names),
        primitives=len(primitives),
    )


def verify(folder, frame, charts, dest, label):
    file = dest / (label + '.glb')
    note = transfer.read(dest / (label + '.json'))
    receipt = transfer.read(dest / (label + '-validator.json'))
    output = dest / (label + '-readback.json')
    must(not output.exists(), 'Use new output')
    must(receipt['sha256'] == note['sha256'] == transfer.sha(file), 'Source or validator mismatch')
    must(receipt['issues']['numErrors'] == receipt['issues']['numWarnings'] == 0, 'Review validator report')
    must(transfer.read(frame)[label]['parts'] == note['source'], 'Mismatched assembly')
    binary = container(file, note)
    root, _ = objects.prepare(folder, frame, charts, label)
    index = {name: n for n, name in enumerate(sorted(note['materials']))}
    # Also compare against uncompressed analytical corner normals in
    # float64, independent of Blender's custom-normal storage.
    ref = {}
    for ob in root.children:
        ln = objects.letter_normals
        corners = ln.exact(*ln.geometry(ob.data))
        base = faces(ob.data, index)
        goal = faces(ob.data, index, reference=corners)[3]
        ref[ob.name] = np.array(ob.matrix_world), base, goal
        del corners, base, goal
    must(len(ref) == len(note['source']), 'Missing input')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    done = bpy.ops.import_scene.gltf(
        filepath=str(file.resolve()), merge_vertices=False, import_shading='NORMALS'
    )
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    root = scene.objects[note['root']]
    must(
        done == {'FINISHED'}
        and root.type == 'EMPTY'
        and maxdiff(np.array(root.matrix_world), np.eye(4)) < 1.0e-6,
        'Root',
    )
    must(len(scene.objects) == len(ref) + 1 and len(root.children) == len(ref), 'Hierarchy')
    checked = {}
    for obj in root.children:
        prev, src, goal = ref.pop(obj.name)
        actual = faces(obj.data, index)
        must(np.array_equal(src[0], actual[0]), obj.name, 'Triangle material')
        pose = np.array(obj.matrix_world)
        xyz, uv, normal = [maxdiff(a, b) for a, b in zip(src[1:], actual[1:])]
        # Reapply the actual GLB node transforms, then place the result at
        # the campus anchor. The common rigid transform preserves distances.
        a = src[1].reshape(-1, 3) @ prev[:3, :3].T + prev[:3, 3]
        b = actual[1].reshape(-1, 3) @ pose[:3, :3].T + pose[:3, 3]
        err = float(np.linalg.norm(b - a, axis=1).max()) * 1000
        entry = dict(
            corners=len(a),
            local_m=xyz,
            assembly_mm=err,
            uv=uv,
            normal=normal,
            analytic=maxdiff(actual[3], goal),
            transform=maxdiff(pose, prev),
        )
        if obj.name == 'xl_FourTablets':
            rows = actual[0] == index['bush_hammer']
            front = actual[1][rows].reshape(-1, 3)
            chart = actual[2][rows]
            entry['area_min'] = objects.measure_chart(chart)
            # Every coincident corner, including the borders between the
            # front, grooves and their floors, must have a single UV.
            order = np.lexsort(front.T[::-1])
            same = np.all(np.diff(front[order], axis=0) == 0, axis=1)
            gap = np.diff(chart.reshape(-1, 2)[order], axis=0)[same]
            must(not np.any(gap), 'Unexpected chart seam')
            entry['continuous_corners'] = len(front)
        print('Check', obj.name, entry, flush=True)
        must(
            xyz < 0.00001
            and uv < 0.00002
            and normal < 0.001
            and entry['analytic'] < 0.001
            and err < 0.01
            and entry['transform'] < 0.00001,
            obj.name,
            entry,
        )
        checked[obj.name] = entry
    must(
        not ref and sum(row['corners'] for row in checked.values()) == 3 * binary['triangles'],
        'Lost corners',
    )
    loaded = set()
    for m in bpy.data.materials:
        if m.name not in note['materials']:
            continue
        info = note['materials'][m.name]
        if not info['maps']:
            continue
        colors = Counter()
        for node in m.node_tree.nodes:
            if node.type != 'TEX_IMAGE':
                continue
            image = node.image
            must(
                image and image.packed_file and tuple(image.size) == (info['edge'],) * 2,
                m.name,
                'Packed file',
            )
            colors[image.colorspace_settings.name] += 1
            loaded.add(image)
        must(colors == {'sRGB': 1, 'Non-Color': 2}, 'Colour spaces', m.name)
    must(len(loaded) == binary['images'], 'Missing images')
    with output.open('x', encoding='utf8') as f:
        json.dump(
            dict(blender=bpy.app.version_string, sha256=note['sha256'], binary=binary, checked=checked),
            f,
            indent=2,
            allow_nan=False,
        )
    print('Valid', label, binary)


if __name__ == '__main__':
    verify(**vars(objects.arguments()))
