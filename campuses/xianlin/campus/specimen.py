"""Make a small, independent Blender file for the signed gate's winter detail study.

Run with Blender Python, after overhang.py. Camera markers 1..5 are still
photographs. This isolated set has no neighbouring city blocks or full sky rig.
"""

import argparse
import json
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import december
import studio
import winter

KEY = 'xl_NanjingUniversity'
OLD = 'xl_EntranceBorders'
LAYER = 'xl_winter_Board'
SHOTS = (
    ('Inscription', '南门四石'),
    ('Gold2', '學'),
    ('Housing', '投光灯'),
    ('Bedding', '花境'),
    ('Sign', '电子屏'),
)


def geometry():
    obj = bpy.data.objects[KEY]
    data = obj.data
    xyz = np.empty((len(data.vertices), 3), dtype='f')
    data.vertices.foreach_get('co', xyz.ravel())
    ids = np.empty(len(data.loops), dtype=np.int32)
    data.loops.foreach_get('vertex_index', ids)
    if len(ids) < 10000 or not np.isfinite(xyz).all():
        raise ValueError('Use the edition containing the four raised letters')
    return xyz, ids, np.asarray(obj.matrix_world)


def assemble(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = '仙林 · 冬日校门'
    scene.unit_settings.system = 'METRIC'
    names = [
        KEY,
        OLD,
        'xl_Median_LED',
        'xl_array_PublicRealm_mall_lamp',
        'xl_array_AxisGardens_mall_lamp',
        'xl_Ground_-0170_-0700',
        'xl_SouthGranite',
        'xl_FourTablets',
        'xl_SouthGatehouse',
        'xl_view_Inscription',
        'xl_view_Gold2',
        'xl_sun',
    ]
    with bpy.data.libraries.load(str(file), link=False) as (source, load):
        if set(names) - set(source.objects):
            raise ValueError('Use the full, signed, portable scene')
        names.extend(
            sorted(
                n for n in source.objects if n.startswith('xl_array_South_') or n == 'xl_SouthPedestrian'
            )
        )
        load.objects = names
    for ob in load.objects:
        scene.collection.objects.link(ob)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.view_settings.view_transform = 'AgX'
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_compositing = False
    scene.render.filepath = '//Proof/'
    scene.frame_set(578)
    bpy.context.view_layer.update()
    return scene


def cameras(scene):
    # The local origin and axes match the four surveyed tablets.
    def world(x, y, z):
        a = radians(9.88)
        return 71.03 + x * cos(a) - y * sin(a), -429.55 + x * sin(a) + y * cos(a), z - 4.43

    def study(tag, eye, aim, lens, fstop):
        camera = studio.camera(scene.collection, tag, world(*eye), world(*aim), lens, aspect=16 / 9)
        camera.data.dof.use_dof = True
        camera.data.dof.aperture_fstop = fstop

    study('Housing', (10.63, -6.17, 0.531), (9.8, -4.51, 0.231), 52, 9.0)
    study('Bedding', (7.293, -4.152, 0.634), (7.146, -3.561, 0.328), 63, 9.0)
    study('Sign', (-0.16, 39.85, 1.854), (-0.16, 63.8995, 1.8866), 51, 7.1)
    scene.frame_start, scene.frame_end = 1, len(SHOTS)
    for i, (key, title) in enumerate(SHOTS, 1):
        mark = scene.timeline_markers.new(title, frame=i)
        mark.camera = scene.objects['xl_view_' + key]
    scene.camera = scene.objects['xl_view_Inscription']
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = 'MATERIAL'
                space.region_3d.view_perspective = 'CAMERA'


def restore(file, pre, info):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False)
    scene = bpy.context.scene
    has_led = 'active_cells' in info['fittings']
    if has_led != (LAYER in scene.objects) or not scene.objects[OLD].hide_render:
        raise ValueError('Check visibility of the fitting layers')
    if bpy.data.libraries or any(
        not i.packed_file for i in bpy.data.images if i.source == 'FILE' and i.users
    ):
        raise ValueError('The set must be self-contained')
    for a, b in zip(pre, geometry(), strict=True):
        if not np.array_equal(a, b):
            raise ValueError('Letter geometry or placement changed')
    granite = scene.objects['xl_FourTablets'].data
    stain = granite.color_attributes['WinterWash']
    if len(stain.data) != len(granite.vertices) or len(stain.data) != info['winter_wash']['vertices']:
        raise ValueError('Lost the stone surface treatment')
    for j in range(4):
        part = bpy.data.objects['xl_winter_December' + str(j)]
        pigment = part.data.color_attributes['Pigment']
        if not part.users or len(pigment.data) != len(part.data.vertices):
            raise ValueError('Missing instance source or colour data')
    for i, (tag, _) in enumerate(SHOTS, 1):
        scene.frame_set(i)
        if scene.camera.name != 'xl_view_' + tag:
            raise ValueError('Missing still marker ' + tag)
    scene.frame_set(1)
    return dict(
        objects=len(scene.objects),
        points=len(pre[0]),
        corners=len(pre[1]),
        images=len(bpy.data.images),
        markers=list(SHOTS),
        caption=has_led,
        **info,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('scene', type=Path)
    cli.add_argument('study', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('--proof', type=int, nargs='+', choices=range(1, 6), metavar='SHOT')
    cli.add_argument('--width', type=int, default=960)
    cli.add_argument('--samples', type=int, default=8)
    cli.add_argument('--threads', type=int, default=4)
    args = cli.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if min(args.samples, args.threads) < 1 or args.width < 96:
        raise ValueError('Use positive sampling and at least 96 px')
    folder = args.out.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    out = folder / 'December.blend'
    scene = assemble(args.scene.resolve())
    before = geometry()
    winter.season(scene)
    winter.sky(scene)
    december.apply(scene)
    info = december.hardware(scene, args.study.resolve())
    # Never show the blockout and the fitted lamp simultaneously in the viewport.
    scene.objects[OLD].hide_viewport = True
    cameras(scene)
    scene['xl_source'] = 'https://www.nju.edu.cn/info/3401/490641.htm'
    scene['xl_method'] = '南门近景分件研究。机位 1 至 5 逐帧切换。屏幕字样仅限该次复核。'
    if LAYER in scene.objects:
        scene.objects[LAYER]['xl_period'] = (
            'Disable this object in both viewport and render to blank the display.'
        )
    if bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=False) != {'FINISHED'}:
        raise RuntimeError('Saving gate study failed')
    report = restore(out, before, info)
    print('Reopened', report, flush=True)
    with (folder / 'Reopen.json').open('x') as stream:
        json.dump(report, stream, ensure_ascii=False, allow_nan=False, indent=2)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = args.threads
    scene.cycles.samples = args.samples
    scene.render.resolution_x, scene.render.resolution_y = args.width, round(9 * args.width / 16)
    scene.render.use_persistent_data = True
    for i in dict.fromkeys(args.proof or []):
        scene.frame_set(i)
        scene.render.filepath = str(folder / (SHOTS[i - 1][0] + '.png'))
        if bpy.ops.render.render(write_still=True) != {'FINISHED'}:
            raise RuntimeError('Still render failed')


if __name__ == '__main__':
    try:
        main()
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
