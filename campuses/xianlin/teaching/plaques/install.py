"""Re-letter four existing metal pieces. Reopen and verify a new linked edition."""

from pathlib import Path
import argparse
import json
import shutil
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

here = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(here / 'inscription'))
sys.path.insert(0, str(here / 'campus'))
import edition
from mount import face, object_at
from stamp import bounds, check, extrude, sha, snapshot

SIGNS = {
    'east1': ('xl_teach2_sign', '思'),
    'east2': ('xl_teach2_sign.001', '源'),
    'east3': ('xl_teach2_sign.002', '楼'),
    'north': ('xl_teach2_sign.003', '教学楼'),
}


def remount(src, dest, plates, proof):
    before = sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    selected = {object_at(name, label).data.name for name, label in SIGNS.values()}
    if len(selected) != 4:
        raise ValueError('Four original lettering meshes expected')
    original = snapshot(selected)
    report = {}
    for key, (name, text) in SIGNS.items():
        ob = object_at(name, text)
        pattern = plates[key]
        geom = pattern['geometry']
        north = key == 'north'
        if pattern['text'] != text or ob.scale[:] != (1.0, 1.0, 1.0):
            raise ValueError('Expected unscaled sign ' + name)
        centre, size = bounds(ob.data)
        if abs(size[2] - 0.036) > 1.0e-5 or abs(centre[2]) > 1.0e-5:
            raise ValueError('Unexpected projection from the wall')
        target = Vector(geom['centre'])
        dx, top = target
        width, height = pattern['width'], pattern['height']
        moves = Vector((dx, top - ob.location.z, 0.0))
        if (
            not (7.0 < width < 8.1 if north else 0.70 < width < 1.23)
            or not 0.72 < height < 1.4
            or abs(width / height - geom['width']) > 1.0e-5
            or abs(moves.y) > 0.45
            or abs(dx) > (0.25 if north else 1.22)
        ):
            raise ValueError(('Outside wall limits', key, moves[:], width, height))
        # Keep the back 9 to 12 mm off the veneer. Move the origin to the
        # new centre, in the original tangent plane, for editing in place.
        old = np.array(ob.matrix_world)
        if abs(old[2, 1] - 1.0) > 1.0e-6:
            raise ValueError('Unexpected wall rotation')
        proof[key] = dict(original=face(ob), old_centre=centre.tolist(), origin_m=ob.location.z)
        report[key] = dict(
            name=name,
            label=text,
            before=size.tolist(),
            centre=list(target),
            old_triangles=len(ob.data.loop_triangles),
        )
        extrude(ob.data, geom, width / size[0], height / size[1])
        ob.data.transform(Matrix.Translation(-Vector(centre)))
        ob.data.update()
        ob.location += ob.matrix_world.to_3x3() @ moves
        ob['plate_text'] = text
        check(ob.data)
        bpy.context.view_layer.update()
        mat = np.array(ob.matrix_world)
        expected = old.copy()
        expected[:3, 3] += old[:3, :3] @ np.array(moves)
        if np.max(abs(mat - expected)) > 1.5e-5:
            raise ValueError('Moved off the sign plane')
        proof[key]['matrix'] = mat.tolist()
        report[key]['shift'] = list(moves)
        # Allow precisely these four matrix edits in the snapshot.
        item = original[1][name]
        original[1][name] = (*item[:-1], mat.round(6).tolist())
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, check_existing=True, copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    if sha(src) != before or snapshot(selected) != original:
        raise ValueError('Source, other meshes, assignments, transforms or UVs changed')
    for key, (name, text) in SIGNS.items():
        ob = bpy.context.scene.objects[name]
        centre, extent = bounds(ob.data)
        plate = plates[key]
        if (
            ob.get('plate_text') != text
            or np.max(abs(centre)) > 1.0e-5
            or np.max(abs(extent - [plate['width'], plate['height'], 0.036])) > 1.0e-5
        ):
            raise ValueError('Metal front shifted on reopening')
        proof[key]['reopened'] = face(ob)
        report[key].update(
            size=extent.tolist(), triangles=len(ob.data.loop_triangles), min_area=check(ob.data)
        )
    return dict(
        source_sha256=before,
        sha256=sha(dest),
        signs=report,
        unchanged_meshes=len(original[0]),
        unchanged_objects=len(original[1]) - 4,
    )


def fit(source, pattern, target, review, copy=shutil.copy2):
    plates = json.loads(pattern.read_bytes())['plates']
    if set(plates) != set(SIGNS):
        raise ValueError('Expected one horizontal and three vertical meshes')
    proof = {}
    items = edition.fork(
        source,
        target,
        review,
        flag='teach2',
        replace={'landmarks.blend'},
        update=lambda src, dest: remount(src, dest, plates, proof),
        copy=copy,
        info=dict(outlines=sha(pattern), objects=len(plates)),
    )
    edition.write(review / 'faces.json', proof)
    print('Four signs verified in', items['landmarks.blend']['sha256'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'pattern', 'target', 'review'):
        ap.add_argument(name, type=Path)
    try:
        fit(**vars(ap.parse_args(sys.argv[sys.argv.index('--') + 1 :])))
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
