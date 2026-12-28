"""Replace precisely the tower and steps of one teaching block. Verify all other mesh data."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
XL = HERE.parents[1]
for path in (XL / 'landmarks', XL / 'inscription', HERE.parent, HERE):
    sys.path.insert(0, str(path))

from kit import Batch, uv0
from stamp import snapshot, sha
import teaching_link
from court_axis import ANCHOR, ANGLE, ORIGINAL, NAME, GROUP, DECK, E, N, GRADE, STONE, PACE
from materials_hall import PALETTE, finish
from glass_hall import hall
from granite import forecourt, side


def section(scene):
    ob = scene.objects[NAME]
    if (
        scene.get('sishan_revision')
        or ob.data.users != 1
        or ob.library
        or ob.parent
        or ob.get('osm_id') != 'w189263726'
        or GROUP not in ob.users_collection[0].name
    ):
        raise ValueError('Require the source teaching block with a dedicated linking structure')
    m = ob.data
    old = Batch(None, origin=ANCHOR, yaw=ANGLE)
    teaching_link.lantern(old, signs=False)
    teaching_link.apron(old)
    v, f, _ = old.geometry
    nv = len(m.vertices) - len(v)
    nf = len(m.polygons) - len(f)
    if nv < 1 or nf < 1 or len(m.uv_layers) != 1:
        raise ValueError('Expected an intact classroom link')
    source = np.empty((len(m.vertices), 3), np.float32)
    m.vertices.foreach_get('co', source.ravel())
    if not np.allclose(source[nv:], v, atol=0.00003, rtol=0):
        raise ValueError(
            ('Unexpected teaching footprint, anchor or stair', np.abs(source[nv:] - np.array(v)).max())
        )
    polys = [tuple(q.vertices) for q in m.polygons]
    if any(tuple(i + nv for i in face) != actual for face, actual in zip(f, polys[nf:])) or any(
        max(face) >= nv for face in polys[:nf]
    ):
        raise ValueError('Shared geometry at boundary, refusing to edit')
    tags = [q.material_index for q in m.polygons][:nf]
    return ob, source[:nv], polys[:nf], tags


def attach(m, key):
    if key in PALETTE:
        material = finish(key)
    else:
        material = bpy.data.materials['xl_mat_hero_' + key + '_01']
    k = m.materials.find(material.name)
    if k < 0:
        k = len(m.materials)
        m.materials.append(material)
    return k


def recast(scene):
    ob, head, faces, tags = section(scene)
    b = Batch(None, origin=ANCHOR, yaw=ANGLE)
    hall(b)
    forecourt(b)
    side(b)
    v, tail, labels = b.geometry
    m = ob.data
    old = len(m.loop_triangles)
    nv = len(head)
    indices = {s: attach(m, s) for s in dict.fromkeys(labels)}
    m.clear_geometry()
    m.from_pydata(head.tolist() + v, [], faces + [tuple(i + nv for i in row) for row in tail])
    m.polygons.foreach_set('material_index', tags + [indices[k] for k in labels])
    m.update()
    if m.validate():
        raise ValueError('Invalid corner geometry')
    for layer in list(m.uv_layers):
        m.uv_layers.remove(layer)
    uv0(m)
    if not np.array_equal([p.co[:] for p in m.vertices[:nv]], head):
        raise ValueError('Classrooms have changed')
    for j, key in enumerate(ORIGINAL):
        text = scene.objects[key]
        if (
            text.get('label') != '思善堂'[j]
            or text.parent
            or text.library
            or (text.location - Vector((*b.at(26.44, 81.247), 18.317 - j * 1.366))).length > 0.002
        ):
            raise ValueError('Check lettering identity and source pose ' + key)
        text.location = (*b.at(27.06, 81.247), 18.208 - 1.427 * j)
    scene['sishan_revision'] = 1
    bpy.context.view_layer.update()
    return dict(
        previous=old,
        updated=len(m.loop_triangles),
        unchanged_vertices=nv,
        new_materials=len(set(labels) & PALETTE.keys()),
    )


def inspect(scene):
    if scene.get('sishan_revision') != 1:
        raise ValueError('Missing revision')
    m = scene.objects[NAME].data
    a = np.empty(len(m.loop_triangles), np.float32)
    m.loop_triangles.foreach_get('area', a)
    if len(m.uv_layers) != 1 or not np.isfinite(a).all() or a.min() <= 1e-9:
        raise ValueError('Invalid surface or UV layer')
    b = Batch(None, origin=ANCHOR, yaw=ANGLE)
    tree = BVHTree.FromPolygons([p.co[:] for p in m.vertices], [p.vertices[:] for p in m.polygons])

    def point(x, y, z):
        return Vector((*b.at(x, y), z))

    level = []
    for i in range(9):
        for x, y in ((E - (i + 0.5) * PACE, 98.0), (33.0, N - (i + 0.5) * PACE)):
            z = GRADE + (i + 1) * STONE
            hit = tree.ray_cast(point(x, y, z + 0.59), (0, 0, -1), 0.69)[0]
            if hit is None or abs(z - hit.z) > 0.0002:
                raise ValueError(('Discontinuity at tread', i, x, y, z, hit))
            level.append(hit.z)
    for off in (-0.56, 0, 0.56):
        for height in (DECK + 0.092, DECK + 1.62, DECK + 2.15):
            a1 = point(33.1 + off, 84.0, height)
            a2 = point(33.1 + off, 76.02 + off, height)
            a3 = point(41.84, 76.02 + off, height)
            for p, q in ((a1, a2), (a2, a3)):
                if tree.ray_cast(p, q - p, (q - p).length)[0] is not None:
                    raise ValueError(('Blocked passage', p, q))
    return dict(minimum_area=float(a.min()), tread_probes=level, passage_probes=18)


def other():
    shape, objects, groups, root = snapshot({bpy.context.scene.objects[NAME].data.name})
    for name in (NAME, *ORIGINAL):
        objects.pop(name)
    return shape, objects, groups, root


def reopen(src, dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    signature = sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    original = other()
    changes = recast(bpy.context.scene)
    proof = inspect(bpy.context.scene)
    expected = snapshot(set())
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), check_existing=True, compress=True, copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    if (
        signature != sha(src)
        or other() != original
        or inspect(bpy.context.scene) != proof
        or expected != snapshot(set())
    ):
        raise ValueError('Check source, lettering, reopened geometry and remaining objects')
    return dict(
        source_sha256=signature, sha256=sha(dest), unchanged=len(original[1]), details=changes, tests=proof
    )


if __name__ == '__main__':
    src, dest, rec = map(lambda arg: Path(arg).absolute(), sys.argv[1:])
    try:
        facts = reopen(src, dest)
        with rec.open('x') as f:
            json.dump(facts, f, indent=2)
        print(facts)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
