"""Make a new portable model with three observed signs. Never edit a linked file in place."""

import argparse
import json
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus'))
import edition
from stamp import bounds, check, extrude, sha, snapshot
from kit import CUBE, uv0

# IDs are deliberately local to the model release. Keep the construction
# identity of the original object even where the observed lettering differs.
SIGNS = {
    'humanities.blend': {
        'archive': ('xl_archive_sign', '南京大学档案馆', '南京大學档案馆'),
        'eaves': ('xl_archive_sign.001', '淮安楼', '淮安楼'),
    },
    'landmarks.blend': {
        'thought': ('xl_teach1_sign', '思', '思'),
        'good': ('xl_teach1_sign.001', '善', '善'),
        'hall': ('xl_teach1_sign.002', '堂', '堂'),
    },
}


def face(ob):
    m = ob.data
    front = max(v.co.z for v in m.vertices)
    triangles = []
    for t in m.loop_triangles:
        pts = [m.vertices[i].co for i in t.vertices]
        if all(abs(p.z - front) < 1e-6 for p in pts):
            triangles.append([(p.x * ob.scale.x, p.y * ob.scale.y) for p in pts])
    if not triangles:
        raise ValueError('Missing face ' + ob.name)
    return triangles


def brackets(ob):
    """Three small supports behind 淮安楼 on the projecting canopy.

    Preserve all triangles on the front. Rear fittings use the same nickel
    as the letters and stop at the upper surface of the 380 mm canopy.
    """
    m = ob.data
    mid, _ = bounds(m)
    pts = [tuple(v.co) for v in m.vertices]
    polys = [tuple(f.vertices) for f in m.polygons]

    def box(x, y, z, w, h, d):
        off = len(pts)
        for k in [-1, 1]:
            for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                xyz = np.array([x + i * w * 0.5, y + j * h * 0.5, z + k * d * 0.5]) / np.array(ob.scale)
                pts.append(tuple(mid + xyz))
        polys.extend([tuple(off + i for i in f) for f in CUBE])

    # These mounts are study geometry. The original photograph resolves
    # a few braces behind the middle character, not the anchor pattern.
    for centre in (-2.05, 0.0, 2.05):
        box(centre, -0.443, -0.147, 0.458, 0.014, 0.181)
        for side in (-1, 1):
            box(centre + side * 0.174, -0.222, -0.113, 0.028, 0.428, 0.04)
        for v in [-0.30, -0.03]:
            box(centre, v, -0.056, 0.667, 0.029, 0.076)
    m.clear_geometry()
    m.from_pydata(pts, [], polys)
    m.update()
    if m.validate():
        raise ValueError('Invalid mount')
    uv0(m)


def object_at(name, label):
    ob = bpy.context.scene.objects.get(name)
    if (
        ob is None
        or ob.type != 'MESH'
        or ob.get('label') != label
        or ob.data.users != 1
        or ob.parent is not None
        or ob.library
        or len(ob.material_slots) != 1
        or len(ob.data.uv_layers) != 1
        or ob.get('plate_text') is not None
    ):
        raise ValueError('Check unmodified sign before replacing ' + name)
    return ob


def update(src, dest, plates, proof):
    with_sign = SIGNS[src.name]
    before = sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    selected = {object_at(name, old).data.name for name, old, _ in with_sign.values()}
    if len(selected) != len(with_sign):
        raise ValueError('Duplicate lettering geometry')
    original = snapshot(selected)
    stats = {}
    for key, (name, old, title) in with_sign.items():
        ob = object_at(name, old)
        if plates[key]['text'] != title:
            raise ValueError('Unexpected inscription for ' + key)
        shape = plates[key]['geometry']
        w, h, d = ob.dimensions
        if abs(d - 0.036) > 0.0001:
            raise ValueError('Check plaque thickness')
        ratio = shape['width'] / shape['height']
        # 56.9% of a 10.50 m wall and 44% of an 11.59 m canopy,
        # respectively. Retain the heights of the vertical hall letters.
        target = {'archive': 5.97, 'eaves': 5.10}.get(key, h * ratio)
        if not (0.78 < w / target < 1.42 and 0.55 < h * ratio / target < 1.32):
            raise ValueError(('Unexpected sign extent', name, target, w, h, ratio))
        proof[key] = dict(original=face(ob))
        stats[key] = dict(
            name=name,
            label=old,
            face=title,
            original_dims=list(ob.dimensions),
            original_triangles=len(ob.data.loop_triangles),
        )
        extrude(ob.data, shape, target / w, target / (ratio * h))
        bpy.context.view_layer.update()
        stats[key]['face_dims'] = list(ob.dimensions)
        if key == 'eaves':
            brackets(ob)
        ob['plate_text'] = title
        check(ob.data)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, check_existing=True, copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    if sha(src) != before or original != snapshot(selected):
        raise ValueError('Check source file, other meshes, transforms, UVs or materials')
    for key, (name, _, title) in with_sign.items():
        ob = bpy.context.scene.objects[name]
        if ob.get('plate_text') != title:
            raise ValueError('Reopen label mismatch')
        proof[key]['reopened'] = face(ob)
        stats[key].update(
            dims=list(ob.dimensions), triangles=len(ob.data.loop_triangles), min_area=check(ob.data)
        )
    return dict(
        source_sha256=before,
        sha256=sha(dest),
        signs=stats,
        unchanged_meshes=len(original[0]),
        unchanged_objects=len(original[1]) - len(selected),
    )


def apply(source, trace, target, review, copy=shutil.copy2):
    plates = json.loads(trace.read_text(encoding='utf8'))['plates']
    expected = set().union(*SIGNS.values())
    if set(plates) != expected:
        raise ValueError('Expected all five meshes')
    caps = {}
    report = edition.fork(
        source,
        target,
        review,
        flag='mounted',
        replace=SIGNS,
        update=lambda src, dest: update(src, dest, plates, caps),
        info=dict(outlines=sha(trace), objects=len(plates)),
        copy=copy,
    )
    edition.write(review / 'caps.json', caps)
    print('Updated', len(caps), 'sign meshes in', len(report), 'linked libraries')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ('source', 'trace', 'target', 'review'):
        cli.add_argument(k, type=Path)
    args = cli.parse_args()
    try:
        apply(args.source, args.trace, args.target, args.review)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
