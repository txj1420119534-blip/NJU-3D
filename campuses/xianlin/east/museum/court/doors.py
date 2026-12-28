"""Update a legacy, local conference library only when the old seven
south display blocks still exist inside the art museum's right door.

Each solid must match the original generator, including ordered topology,
vertex coordinates, material names and independence of the rest of the mesh.
The input is never written. A fresh build already has both glass leaves.
"""

from pathlib import Path
import sys
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
XL = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent), str(XL / 'landmarks'), str(XL / 'inscription')]
from kit import Batch
from facade import light_room
from stamp import sha, snapshot
import mass
from footfall import C, S, xy

BODY = 'xl_conference_conference'


def glass(venue):
    """Look east into both leaves, including the former blind corner."""
    model = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(venue, model)
    names = []
    for v in (-22.703, -23.692, -24.761, -26.412, -27.515, -28.810):
        for z in (1.921, 2.618, 3.318):
            at = tree.ray_cast((*xy(-78.0, v), z), (C, S, 0.0), 14.0)
            if at[0] is None:
                raise ValueError(('Door not found', v, z))
            names.append(venue.material_slots[venue.data.polygons[at[2]].material_index].name)
    return names


def old_blocks():
    frame = Batch(None, origin=mass.ANCHOR, yaw=mass.YAW).turn(mass.WEST, mass.SOUTH)
    pitch = 21.62 / 9
    for j in range(2):
        light_room(
            frame,
            5.58 + pitch * (j + 0.5),
            0.27 + 0.52 + 0.09,
            0.034,
            pitch - 0.026,
            mass.RISE - 1.144 - 0.14,
            j,
        )
    return frame.geometry


def release(venue):
    mesh = venue.data
    if mesh.users != 1 or mesh.library or venue.library or venue.parent:
        raise ValueError('Check the conference object')
    coords = np.empty((len(mesh.vertices), 3), dtype='f')
    mesh.vertices.foreach_get('co', coords.ravel())
    pts, faces, labels = old_blocks()
    if (len(pts), len(faces)) != (56, 42):
        raise ValueError('Unexpected display geometry')
    pts = np.asarray(pts, dtype='f')
    spans = []
    for i in range(0, len(pts), 8):
        sel = np.nonzero(np.max(abs(coords - pts[i]), axis=1) < 0.00003)[0]
        viable = [
            a
            for a in sel
            if a + 8 <= len(coords) and np.allclose(coords[a : a + 8], pts[i : i + 8], atol=0.00003, rtol=0)
        ]
        if len(viable) > 1:
            raise ValueError('Ambiguous bay')
        if viable:
            spans.append((i, int(viable[0])))
    if not spans:
        if not all('glass_shop' in k for k in glass(venue)):
            raise ValueError('The reveal is unknown')
        return 0
    if len(spans) != 7:
        raise ValueError(('Unexpected subset of the legacy doorway', spans))
    idx = {i + k: a + k for i, a in spans for k in range(8)}
    target = {tuple(idx[n] for n in f): label for f, label in zip(faces, labels)}
    drop = set(idx.values())
    lost = 0
    for f in mesh.polygons:
        indices = tuple(f.vertices)
        if drop.intersection(indices):
            if indices not in target or not mesh.materials[f.material_index].name.startswith(
                'xl_mat_hero_' + target[indices] + '_01'
            ):
                raise ValueError(
                    ('Shared support or edited display', indices, mesh.materials[f.material_index].name)
                )
            lost += 1
    if lost != 42 or len(drop) != 56:
        raise ValueError('Incomplete display')
    # Solids are disconnected. Preserve every other vertex in source order.
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[k] for k in sorted(drop)], context='VERTS')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    bpy.context.view_layer.update()
    current = np.empty((len(mesh.vertices), 3), dtype='f')
    mesh.vertices.foreach_get('co', current.ravel())
    if (
        not np.array_equal(current, np.delete(coords, sorted(drop), axis=0))
        or mesh.validate()
        or not mesh.uv_layers.active
    ):
        raise ValueError('The rest of the hall must stay put')
    return 7


def verify(venue):
    names = glass(venue)
    if not all('glass_shop' in name for name in names):
        raise ValueError(('Unexpected mullion or backing', names))
    return len(names)


def bake(src, dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    before = sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    body = bpy.context.scene.objects[BODY]

    def other():
        return snapshot({bpy.context.scene.objects[BODY].data.name})

    identity = other()
    earlier = glass(body)
    old = len(body.data.loop_triangles)
    n = release(body)
    if other() != identity:
        raise ValueError('Other meshes or groups changed')
    count = verify(body)
    now = len(body.data.loop_triangles)
    if old - now != n * 12:
        raise ValueError('Unexpected number of faces')
    check = snapshot(set())
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(dest), compress=True, copy=True, check_existing=True, relative_remap=False
    )
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    hits = verify(bpy.context.scene.objects[BODY])
    if count != hits or sha(src) != before or check != snapshot(set()):
        raise ValueError('Library changed across save')
    return dict(
        source_sha256=before,
        sha256=sha(dest),
        rays=hits,
        original_opaque=sum('glass_shop' not in k for k in earlier),
        previous=old,
        triangles=now,
        removed_blocks=n,
    )


def revise(src, dest, other):
    if other is None:
        return bake(src, dest)
    # Keep the earlier teaching update's whole-file checks independent of
    # the doorway. The intermediate file can be rebuilt from the input.
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp = Path(td) / 'landmarks.blend'
        summary = other(src, tmp)
        changes = bake(tmp, dest)
        if summary['sha256'] != changes['source_sha256']:
            raise ValueError('Check teaching revision')
        summary['museum'] = changes
        summary['sha256'] = changes['sha256']
    return summary


if __name__ == '__main__':
    import json

    a, b = map(lambda v: Path(v).resolve(), sys.argv[1:])
    result = bake(a, b)
    print(json.dumps(result))
    b.with_suffix('.json').write_text(json.dumps(result, indent=2))
