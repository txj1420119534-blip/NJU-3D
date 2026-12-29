"""Extract the finished lettering from two rebuilt libraries in campus and plaque frames."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

import bpy
import numpy as np

TEACHING = {
    'teaching': ('教学楼', 'teach2', 'landmarks', [3]),
    'siyuan': ('思源楼', 'teach2', 'landmarks', [0, 1, 2]),
}
ENTRIES = {
    'archive': ('南京大学档案馆', 'archive', 'humanities', [0]),
    'eaves': ('淮安楼', 'archive', 'humanities', [1]),
    'hall': ('思善堂', 'teach1', 'landmarks', [0, 1, 2]),
    'society': ('社会学院', 'society', 'humanities', [0]),
    'south': ('左涤江楼', 'south', 'landmarks', [0]),
    'gym': ('方肇周体育馆', 'gym', 'landmarks', [0]),
    'pan': ('电子科学与工程学院', 'pan', 'landmarks', [0]),
    'zhu': ('地球科学与工程学院', 'zhu', 'landmarks', [0]),
    'kunshan': ('地理与海洋科学学院', 'kunshan', 'landmarks', [0]),
    **TEACHING,
}
CLASSROOM_CREDIT = (
    'Teaching Building, KrUDSO4, 2010, rectified, redrawn and extruded. '
    'https://commons.wikimedia.org/wiki/File:南大仙林教学楼.jpg '
    'Photo and its derivatives CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/ . '
)
CREDIT = (
    'Private architectural study. No clearance for reproducing lettering or branding. '
    'References https://vr.nju.edu.cn/ and https://dawww.nju.edu.cn/ . '
    'Gym photograph by KrUDSO4, 2010-06-03, cropped, rectified, traced and extruded. '
    'https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg '
    'Photo and its derivatives CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/ . '
    'Map data © OpenStreetMap contributors https://www.openstreetmap.org/copyright . '
    'See NOTICE.txt for full data and terrain credits.'
)
B2G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)


def names(key):
    _, group, _, parts = ENTRIES[key]
    return ['xl_' + group + '_sign' + (f'.{p:03d}' if p else '') for p in parts]


def read(src, keys=None):
    if keys is None:
        keys = ENTRIES.keys() - TEACHING.keys()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = {}
    for lib in ('humanities', 'landmarks'):
        todo = [
            n for k, (_, _, owner, _) in ENTRIES.items() if k in keys and owner == lib for n in names(k)
        ]
        with bpy.data.libraries.load(str(src / (lib + '.blend')), link=False) as (assets, loaded):
            if set(todo).difference(assets.objects):
                raise ValueError('Missing sign in ' + lib)
            loaded.objects = todo
        for ob in loaded.objects:
            bpy.context.scene.collection.objects.link(ob)
            if ob.parent or ob.modifiers or ob.type != 'MESH' or len(ob.data.materials) != 1:
                raise ValueError(('Expected mounted mesh', ob.name))
            obs[ob.name] = ob
    bpy.context.view_layer.update()
    return obs


def grab(data, key, size, dtype=np.float32):
    a = np.empty(len(data) * size, dtype)
    data.foreach_get(key, a)
    return a.reshape(-1, size)


def material(ob):
    mat = ob.data.materials[0]
    (bsdf,) = (n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pbr = dict(
        baseColorFactor=list(bsdf.inputs['Base Color'].default_value),
        metallicFactor=bsdf.inputs['Metallic'].default_value,
        roughnessFactor=bsdf.inputs['Roughness'].default_value,
    )
    return dict(name=mat.name, pbrMetallicRoughness=pbr)


def plate(key, obs, levels):
    label, group, _, _ = ENTRIES[key]
    letters = [obs[n] for n in names(key)]
    got = ''.join(''.join((o.get('plate_text') or o['label']).split()) for o in letters)
    if got != label or any(
        not o.get('plate_text') for o in letters if key in ('archive', 'hall', 'eaves', *TEACHING)
    ):
        raise ValueError(('Expected revised lettering', label, got))
    shift = np.array([0.0, 0.0, levels[group]])
    anchor = np.array(letters[0].matrix_world)[:3, :3]
    u, _, v = np.linalg.svd(anchor)
    axes = u @ v
    if np.linalg.det(axes) < 0.99999 or axes[2, 1] < 0.99999:
        raise ValueError('Mirrored or tilted lettering')
    parts, caps = [], []
    for ob in letters:
        mesh = ob.data
        mat = np.array(ob.matrix_world)
        verts = grab(mesh.vertices, 'co', 3).astype(float)
        world = verts @ mat[:3, :3].T + mat[:3, 3] + shift
        local = world @ axes
        front = verts[:, 2] >= np.max(verts[:, 2]) - 1.0e-6
        caps.append(local[front])
        loops = grab(mesh.loop_triangles, 'loops', 3, np.int32).ravel()
        row = grab(mesh.loops, 'vertex_index', 1, np.int32).ravel()[loops]
        uv = grab(mesh.uv_layers['UV0'].data, 'uv', 2)[loops]
        uv[:, 1] = 1.0 - uv[:, 1]
        parts.append((ob.name, local[row], uv, material(ob)))
    pts = np.vstack(caps)
    lo, hi = pts.min(0), pts.max(0)
    if hi[2] - lo[2] > 0.0001:
        raise ValueError(('Unaligned display surfaces', key, hi[2] - lo[2]))
    pin = (lo + hi) * 0.5
    pin[2] -= 0.018
    centre = axes @ pin
    matrix = np.eye(4)
    matrix[:3, :3] = B2G @ axes
    matrix[:3, 3] = B2G @ centre
    result = []
    for name, p, uv, pbr in parts:
        xyz = (p - pin).astype('<f4')
        triangles = xyz.astype(float).reshape(-1, 3, 3)
        a, b, c = triangles.transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        area = np.linalg.norm(n, axis=1)
        if area.min() < 1.0e-10:
            raise ValueError(('Degenerate triangle', name))
        n /= area[:, None]
        if (n[triangles[:, :, 2].min(axis=1) > 0.0179, 2] < 0.999).any():
            raise ValueError(('Reverse faces', name))
        result.append((name, xyz, np.repeat(n.astype('<f4'), 3, axis=0), uv, pbr))
    all_xyz = np.vstack([p[1] for p in result])
    info = dict(
        id=key,
        title=label,
        cap_m=(hi - lo)[:2].tolist(),
        extent_m=np.ptp(all_xyz, axis=0).tolist(),
        mounting_m=centre.tolist(),
        out=axes[:, 2].tolist(),
        triangles=len(all_xyz) // 3,
        names=names(key),
    )
    return info, matrix, result


def credits(rows):
    return CREDIT + (CLASSROOM_CREDIT if any(row[0]['id'] == 'teaching' for row in rows) else '')


def encode(rows, target, campus):
    doc = dict(
        asset=dict(version='2.0', generator='NJU-3D Xianlin / Relief', copyright=credits(rows)),
        scene=0,
        scenes=[dict(nodes=[])],
        nodes=[],
        meshes=[],
        materials=[],
        accessors=[],
        bufferViews=[],
    )
    blob = bytearray()

    def accessor(p, key):
        data = p.astype('<f4').tobytes()
        if not np.isfinite(p).all():
            raise ValueError(('Nonfinite values', key))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data), target=34962))
        blob.extend(data)
        a = dict(bufferView=view, componentType=5126, count=len(p), type=f'VEC{p.shape[1]}')
        if key == 'POSITION':
            a.update(min=p.min(axis=0).tolist(), max=p.max(axis=0).tolist())
        doc['accessors'].append(a)
        return len(doc['accessors']) - 1

    for info, matrix, parts in rows:
        parent = dict(name='relief_' + info['id'], children=[], extras=info)
        if campus:
            parent.update(matrix=matrix.T.ravel().tolist())
        doc['scenes'][0]['nodes'].append(len(doc['nodes']))
        doc['nodes'].append(parent)
        for name, p, n, uv, mat in parts:
            if mat not in doc['materials']:
                doc['materials'].append(mat)
            attr = {k: accessor(a, k) for k, a in [('POSITION', p), ('NORMAL', n), ('TEXCOORD_0', uv)]}
            prim = dict(attributes=attr, material=doc['materials'].index(mat))
            parent['children'].append(len(doc['nodes']))
            doc['nodes'].append(dict(name=name, mesh=len(doc['meshes'])))
            doc['meshes'].append(dict(name=name, primitives=[prim]))
    doc['buffers'] = [dict(byteLength=len(blob))]
    block = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    block += b' ' * (-len(block) % 4)
    data = struct.pack('<4sIII4s', b'glTF', 2, 28 + len(block) + len(blob), len(block), b'JSON') + block
    data += struct.pack('<I4s', len(blob), b'BIN\0') + blob
    with target.open('xb') as stream:
        stream.write(data)
    return sha256(data).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('libraries', type=Path)
    cli.add_argument('pads', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument(
        '--teaching', action='store_true', help='Include the two re-inscribed public teaching signs'
    )
    args = cli.parse_args()
    pads = json.loads(args.pads.read_text())
    keys = [k for k in ENTRIES if args.teaching or k not in TEACHING]
    obs = read(args.libraries.resolve(), keys)
    rows = [plate(k, obs, pads['levels']) for k in keys]
    args.dest.mkdir(exist_ok=False, parents=True)
    files = {'Reliefs': encode(rows, args.dest / 'Reliefs.glb', True)}
    for row in rows:
        key = row[0]['id']
        files[key] = encode([row], args.dest / (key + '.glb'), False)
    doc = dict(plates=[r[0] for r in rows], sha256=files, credit=credits(rows), terrain=pads['notice'])
    (args.dest / 'reliefs.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    print(len(rows), 'groups', len(obs), 'meshes', sum(r[0]['triangles'] for r in rows), 'triangles')


if __name__ == '__main__':
    main()
