"""Reuse both orthographic cameras, the two control pins and the sky of 9f0061e.

This diagnostic deliberately keeps the old paper ground and old water plane.
It swaps only the stacked mass and its three datum strips for the assembled
library. The output is a geometry comparison, not an elevation observation.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'campus'))
from alignment import OFFSET


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def capture(s):
    cameras = {}
    probes = [
        s.objects['xl_ref_' + k + '_xy_pin'].matrix_world.translation.copy() for k in ('south', 'lake')
    ]
    probes.extend([Vector(p) for p in ((10, 20, 0), (0, 0, 0), (10, 20, 23.35))])
    for k, span in [('site', 312.0), ('lake', 358.0)]:
        cam = s.objects[k]
        if cam.data.type != 'ORTHO' or cam.data.ortho_scale != span:
            raise ValueError('Use the site and lake study cameras')
        cameras[k] = dict(
            matrix=[list(r) for r in cam.matrix_world],
            width=span,
            control_ndc=[list(world_to_camera_view(s, cam, p)) for p in probes],
        )
    return cameras


def main(a):
    library = a.assembly / 'buildings/library/library.blend'
    card = json.loads(library.with_suffix('.json').read_text())
    baseline = a.base / 'duxia.blend'
    if not all((a.base / (k + '.png')).stat().st_size > 0 for k in ('lake', 'site')):
        raise ValueError('Render both station views from the original study first')
    bpy.ops.wm.open_mainfile(filepath=str(baseline.resolve()), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    if s['crs'] != card['crs'] or s['source_sha256'] != card['source_sha256']:
        raise ValueError('Map or projection mismatch')
    if (Vector(s['temporary_xy_origin']) - Vector(card['temporary_xy_origin'])).length > 1.0e-5:
        raise ValueError('Unexpected local datum')
    before = capture(s)
    old = [ob for ob in s.objects if ob.name.startswith(('xl_mass_duxia_', 'xl_ref_level_'))]
    if len(old) != 6:
        raise ValueError('Expected three plain masses and three ribbons')
    for ob in old:
        ob.hide_render = True
    with bpy.data.libraries.load(str(library.resolve()), link=True) as (src, dst):
        dst.collections = [card['root']]
    link = bpy.data.objects.new('DX on study board', None)
    link.instance_type = 'COLLECTION'
    link.instance_collection = dst.collections[0]
    link.location = OFFSET
    s.collection.objects.link(link)
    bpy.context.view_layer.update()
    if capture(s) != before:
        raise ValueError('Camera or coordinates changed')
    if not link.instance_collection or not link.instance_collection.all_objects:
        raise ValueError('Missing library')
    s.render.threads_mode = 'FIXED'
    s.render.threads = a.threads
    s.render.use_persistent_data = True
    receipt = dict(
        base=digest(baseline),
        library=digest(library),
        offset=OFFSET,
        shape=(s.render.resolution_x, s.render.resolution_y),
        samples=s.cycles.samples,
        cameras=before,
        background='study plane and water top at -0.38 m',
        captures={},
    )
    a.out.mkdir(exist_ok=False)
    for k in ('lake', 'site'):
        s.camera = s.objects[k]
        dest = a.out / (k + '.png')
        s.render.filepath = str(dest.resolve())
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        receipt['captures'][k] = dict(
            study=digest(a.base / (k + '.png')),
            result=digest(dest),
            seconds=round(time.monotonic() - start, 3),
        )
    with (a.out / 'datum.json').open('x') as f:
        json.dump(receipt, f, indent=1, allow_nan=False)
    print(
        'Verified',
        receipt['shape'],
        receipt['samples'],
        len(before),
        'identical projection frames',
        flush=True,
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ('base', 'assembly', 'out'):
        cli.add_argument(k, type=Path)
    cli.add_argument('--threads', type=int, default=2)
    try:
        main(cli.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
