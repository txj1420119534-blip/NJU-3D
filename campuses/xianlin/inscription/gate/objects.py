"""Author local gate models in metres. Build them from the pre-bevel source."""

import argparse
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transfer

sys.path[:0] = [str(transfer.INTERCHANGE), str(transfer.SITE / 'campus')]
import studio
import letter_normals
from handoff import get, material
from tangents import complete


def blank(title):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    root = bpy.data.objects.new('XL_Gate_' + title, None)
    scene.collection.objects.link(root)
    return scene, root


def closed(f, n):
    """All components must stay independently watertight and consistently oriented."""
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], axis=0).astype('int64')
    keys = edges[:, 0] * n + edges[:, 1]
    reverse = edges[:, 1] * n + edges[:, 0]
    keys.sort()
    if not np.array_equal(keys, np.sort(reverse)) or np.any(keys[1:] == keys[:-1]):
        raise ValueError('Check source orientation and open edges')
    return n - len(edges) // 2 + len(f)


def measure_chart(uv):
    tri = uv.astype('d')
    sides = tri[:, 1:] - tri[:, :1]
    area = sides[:, 0, 0] * sides[:, 1, 1] - sides[:, 0, 1] * sides[:, 1, 0]
    if not np.all(area > 0):
        raise ValueError('Reversed or collapsed stone UV')
    return float(np.min(area) / 2)


def geometry(folder, name, part, desc, make, charts, frame):
    data = transfer.source(folder, name, part)
    f = data['f']
    euler = closed(f, len(data['v']))
    rot = transfer.basis(desc)
    p = (data['v'].astype('d') - desc['anchor_m']) @ rot.T
    body = studio.new_mesh('xl_' + name, data, make, dict(materials=part['slots']))
    mesh = body.data
    # Freeze the authored smooth fans in a nearby orthogonal frame. A
    # local metre-grid offset is exact. Leave yaw on the GLB node.
    audit = letter_normals.adjust(mesh, name)
    pivot = letter_normals.PIVOTS[name]
    body.rotation_euler.z = -np.radians(desc['yaw_deg'])
    body.location = (pivot - desc['anchor_m']) @ rot.T
    mesh.uv_layers.remove(mesh.uv_layers[0])
    studio.uv_projection(mesh, p, f, part['slots'], data['mids'])
    mesh.uv_layers[0].name = 'UV0'
    layer = mesh.uv_layers[0].data
    uv = get(layer, 'uv', 2).reshape((-1, 3, 2)).astype('d')
    if name == 'FourTablets':
        # Splitting every steep dimple onto a new plane introduces UV
        # seams, tangent flips and a change to the smoothing fan on import.
        # The front is a four-component disk, right into the incisions.
        rows = data['mids'] == part['slots'].index('bush_hammer')
        with np.load(frame.with_suffix('.npz'), allow_pickle=False) as pattern:
            if str(pattern['sha256']) != transfer.sha(frame):
                raise ValueError('Wrong edition of the unwrap')
            uv[rows] = pattern['uv'][f[rows]]
    for j, tag in enumerate(part['slots']):
        info = charts[tag]
        # V follows +Z on both vertical projections. The cap can tile.
        uv[data['mids'] == j] = (uv[data['mids'] == j] - [0, info['middle']]) / info['period'] + 0.5
    if name == 'FourTablets':
        measure_chart(uv[rows].astype('f'))
    layer.foreach_set('uv', np.ascontiguousarray(uv, dtype='f').ravel())
    mesh.update()
    if mesh.validate(clean_customdata=False):
        raise ValueError(('Invalid mesh', name))
    turn = np.array(body.rotation_euler.to_matrix()).T
    local = get(mesh.vertices, 'co', 3) @ turn + np.array(body.location)
    error = float(np.linalg.norm(local @ rot + desc['anchor_m'] - data['v'], axis=1).max() * 1000)
    if error > 0.01:
        raise ValueError((name, error))
    return body, dict(
        vertices=len(p),
        faces=len(f),
        euler=euler,
        normal_max=audit['normal_error'],
        audit=audit,
        xyz_mm=error,
        box_m=[local.min(0).tolist(), local.max(0).tolist()],
    )


def prepare(folder, frame, charts, label):
    table = transfer.read(charts / 'materials.json')
    desc = transfer.read(frame)[label]
    if table['anchors'] != transfer.sha(frame):
        raise ValueError('Mismatch between textures and assembly')
    materials = table['materials']
    if set(transfer.GROUPS[label]) != set(desc['parts']):
        raise ValueError('Missing gate elements')
    scene, root = blank(label)
    cache = {}

    def make(tag):
        if tag not in cache:
            if materials[tag]['frame'] != label:
                raise ValueError('Texture locality mismatch')
            m = bpy.data.materials.new(tag)
            material(m, materials[tag], charts)
            cache[tag] = m
        return cache[tag]

    report = {}
    for name, part in desc['parts'].items():
        body, results = geometry(folder, name, part, desc, make, materials, frame)
        body.parent = root
        scene.collection.objects.link(body)
        report[name] = results
        print('Placed', name, results['faces'], results['euler'], results['normal_max'], flush=True)
    bpy.context.view_layer.update()
    return root, report


def release(folder, frame, charts, dest, label):
    start = time.monotonic()
    root, report = prepare(folder, frame, charts, label)
    dest.mkdir(parents=True, exist_ok=True)
    final = dest / (label + '.glb')
    work = dest / (label + '.partial.glb')
    note = dest / (label + '.json')
    if any(x.exists() for x in (work, final, note)):
        raise FileExistsError('Use new paths')
    status = bpy.ops.export_scene.gltf(
        filepath=str(work.resolve()),
        export_format='GLB',
        use_selection=False,
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_animations=False,
        export_attributes=False,
        export_lights=False,
        export_cameras=False,
        export_vertex_color='NONE',
        export_apply=False,
        export_image_format='AUTO',
        export_copyright='NJU-3D · local study. Keep NOTICE.txt. University lettering retained for review only.',
    )
    if status != {'FINISHED'}:
        raise ValueError(status)
    repaired = complete(work)
    work.rename(final)
    entry = transfer.read(frame)[label]
    textures = transfer.read(charts / 'materials.json')
    receipt = dict(
        blender=bpy.app.version_string,
        root=root.name,
        coordinates='Local Blender XY metres, Z up, external face towards -Y. GLB (x,z,-y).',
        placement='Apply yaw around Z, then translation (after GLB import in Blender).',
        anchor_m=entry['anchor_m'],
        yaw_deg=entry['yaw_deg'],
        source=entry['parts'],
        meshes=report,
        materials={k: v for k, v in textures['materials'].items() if v['frame'] == label},
        tangents=repaired,
        samples=textures['samples'],
        bytes=final.stat().st_size,
        total=sum(block['faces'] for block in report.values()),
        sha256=transfer.sha(final),
        seconds=time.monotonic() - start,
    )
    with note.open('x', encoding='utf8') as f:
        json.dump(receipt, f, indent=2, allow_nan=False, ensure_ascii=False)
    print('Export', label, receipt['total'], receipt['bytes'], repaired, flush=True)


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('folder', 'frame', 'charts', 'dest'):
        p.add_argument(key, type=Path)
    p.add_argument('label', choices=transfer.GROUPS)
    return p.parse_args()


if __name__ == '__main__':
    release(**vars(arguments()))
