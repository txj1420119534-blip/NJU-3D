"""Standalone, editable two-scene gym study in the same frame as the main campus.

The aerial, film and full campus project keep the earlier general landscape.
These two studies share the surveyed hall and use the optional east and west
surface treatments. The surroundings are cropped for local inspection.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import light
import studio
import terrace
import venue

WEST = '01 · 体育馆西南角'
EAST = '02 · 体育馆东平台'
SHOTS = {WEST: 'GymSW2025', EAST: 'Gym2025'}
CONTEXT = 'XL_Gym_Court'
DETAIL = 'GymAccess4'


def camera(scene, tag, width, quality, workers):
    scene.camera = scene.objects['xl_view_' + tag]
    scene.render.engine = 'CYCLES'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width / scene.camera['aspect'])
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.threads_mode = 'FIXED' if workers else 'AUTO'
    if workers:
        scene.render.threads = workers
    scene.render.fps = 24
    scene.cycles.samples = quality
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'


def controls(scene, tag, width, quality=32, workers=None):
    data = studio.read(HERE / 'views.json')[tag]
    studio.camera(scene.collection, tag, **data)
    camera(scene, tag, width, quality, workers)
    scene.frame_end = 10752
    scene.frame_set(578)


def ground(group, root, materials, frame):
    """A rectangular sample of actual fitted terrain, with no far skyline."""
    for tile in ('Ground_-0470_-0400', 'Ground_-0470_-0100', 'Ground_-0770_-0400', 'Ground_-0770_-0100'):
        p = root / 'surface' / tile
        meta = studio.read(p.with_suffix('.json'))
        with np.load(p.with_suffix('.npz'), allow_pickle=False) as data:
            v = data['v']
            f = data['f']
            x, y = v[:, :2].T
            take = (x > frame[0] - 125) & (x < frame[0] + 135) & (y > frame[1] - 100) & (y < frame[1] + 135)
            use = take[f].any(axis=1)
            if not np.any(use):
                continue
            ids, rows = np.unique(f[use], return_inverse=True)
            key, mids = np.unique(data['mids'][use], return_inverse=True)
            meta['materials'] = [meta['materials'][i] for i in key]
            raw = dict(
                v=v[ids], f=rows.reshape(-1, 3).astype('i'), mids=mids.ravel(), smooth=data['smooth'][use]
            )
            group.objects.link(studio.new_mesh('xl_excerpt_' + tile, raw, materials, meta))


def plant_prototypes(folder, materials):
    for part, keys in [
        ('transit', 'bike_1 bike_2 bike_3 car_1 car_2 car_3'),
        ('nursery', 'hedge shrub_gloss shrub_gold'),
    ]:
        for stem in keys.split():
            path = folder / part / stem
            meta = studio.read(path.with_suffix('.json'))
            if not meta['prototype']:
                raise ValueError(stem)
            with np.load(path.with_suffix('.npz'), allow_pickle=False) as data:
                studio.new_mesh('xl_' + stem, data, materials, meta)


def assemble(a, target):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = WEST
    materials = studio.Surfaces(a.maps, False)
    light.build(materials, scene, scene.collection)
    controls(scene, SHOTS[WEST], 1792)
    light.select(scene, 'day')
    venue.sky(scene)
    sun = scene.objects['xl_sun']
    sun.name = 'xl_gym_day_sun'
    mount = bpy.data.objects.new('use_xl_hero_gym', None)
    with bpy.data.libraries.load(str(a.library.resolve()), link=False) as (src, dst):
        if 'xl_hero_gym' not in src.collections:
            raise ValueError('Expected the surveyed gym in landmarks.blend')
        dst.collections = ['xl_hero_gym']
    mount.instance_type = 'COLLECTION'
    mount.instance_collection = dst.collections[0]
    mount.empty_display_size = 0.85
    info = studio.read(a.court / 'court.json')
    mount.location.z = info['level']
    scene.collection.objects.link(mount)
    plant_prototypes(a.build / 'landscape', materials)
    report = venue.install(scene, a.court)
    common = bpy.data.collections[CONTEXT]
    ground(common, a.build / 'landscape', materials, info['frame'])
    # The detail camera is designed for reading the door number. It does not
    # introduce a new measured reference or alter the registration of shot 10.
    x, y, z = info['frame']
    theta = np.radians(z)

    def loc(u, v, h):
        return (
            x + np.cos(theta) * u - np.sin(theta) * v,
            y + np.sin(theta) * u + np.cos(theta) * v,
            h + info['level'],
        )

    studio.camera(
        scene.collection,
        DETAIL,
        loc(-47.64, -20.3, 1.66),
        loc(-32.85, -16.98, 3.25),
        35.4,
        aspect=16 / 9,
        mood='day',
    )
    other = bpy.data.scenes.new(EAST)
    other.collection.children.link(common)
    other.view_settings.view_transform = 'AgX'
    other.view_settings.look = 'AgX - Medium High Contrast'
    controls(other, SHOTS[EAST], 1792)
    light.compositor(other)
    lamp = sun.copy()
    lamp.data = sun.data.copy()
    lamp.name = 'xl_sun'
    other.collection.objects.link(lamp)
    light.select(other, 'dusk')
    block = mount.copy()
    block.name = 'use_xl_hero_gym'
    other.collection.objects.link(block)
    # Mount and lamp names must be unique in Blender, even across scenes.
    mount.name = 'use_xl_gym_day'
    block.name = 'use_xl_hero_gym'
    report['east'] = terrace.apply(other)
    for item in (scene, other):
        item.camera['mood'] = item['xl_mood']
        item.camera['ev'] = item.view_settings.exposure
        item.render.filepath = '//' + SHOTS[item.name] + '.png'
        item['basis'] = 'Gym 2025 · visual reconstruction, not a survey. See Gym.json and NOTICE.txt.'
    bpy.data.texts.new('NOTICE.txt').write(a.notice.read_text(encoding='utf8'))
    bpy.data.texts.new('关于这份研究').write(
        '切换场景查看日间的西南角和傍晚的东平台。相机 GymAccess4 可近看西侧门牌。\n'
        '建筑、场地和相机与仙林总装使用同一米制坐标。切换至相机视图后按 F12 渲染。\n'
        '场景中的场地和内门按照片推断。馆名、门号与其他数据的使用请核对 NOTICE.txt。\n'
    )
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.clip_end = 2500
                view.region_3d.view_location = (x, y, 3)
                view.region_3d.view_distance = 145
                view.region_3d.view_perspective = 'CAMERA'
    # Blender retains an in-memory Library ID even after appending. Inspect
    # live datablocks here and require zero libraries on a fresh open below.
    linked = [v.name for v in bpy.data.user_map() if v.library]
    external = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    print('Appended libraries', [(v.name, v.users) for v in bpy.data.libraries], flush=True)
    if linked or external:
        raise ValueError(('Pack all dependencies before writing', linked[:8], external))
    for image in bpy.data.images:
        if image.source != 'FILE':
            continue
        for pack in image.packed_files:
            if not pack.is_property_readonly('filepath'):
                pack.filepath = image.filepath
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
    return report


def inspect(target, report):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
    if bpy.data.libraries or {s.name for s in bpy.data.scenes} != set(SHOTS):
        raise ValueError('Check the two independent scenes')
    if any(not i.packed_file for i in bpy.data.images if i.source == 'FILE'):
        raise ValueError('Missing image after reopen')
    if any(o.type == 'MESH' and (not len(o.data.polygons) and not o.modifiers) for o in bpy.data.objects):
        raise ValueError('Empty geometry')
    report['sources'] = [
        'https://www.nju.edu.cn/info/4031/421711.htm',
        'https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg',
    ]
    report['cameras'] = {}
    controls = studio.read(HERE / 'views.json')
    for scene in bpy.data.scenes:
        key = SHOTS[scene.name]
        sources = [n for n in scene.node_tree.nodes if n.type == 'R_LAYERS']
        if len(sources) != 1 or sources[0].scene != scene or sources[0].layer != scene.view_layers[0].name:
            raise ValueError('Compositor points to another scene for ' + key)
        obj = scene.camera
        view = controls[key]
        if (
            obj.name != 'xl_view_' + key
            or abs(obj.data.lens - view['lens']) > 1.0e-5
            or np.max(np.abs(np.asarray(obj.location) - view['eye'])) > 0.00008
            or np.max(np.abs(np.asarray(obj['aim']) - view['aim'])) > 0.00008
        ):
            raise ValueError('Changed survey camera ' + key)
        if 'xl_GymApron' not in scene.objects or scene.unit_settings.scale_length != 1.0:
            raise ValueError('Unexpected platform or units')
        mount = next(o for o in scene.objects if o.instance_type == 'COLLECTION')
        if (
            not mount.instance_collection
            or len(mount.instance_collection.objects) != report['skin']['originals'] + 1
        ):
            raise ValueError('Review the gym variant')
        mood = {WEST: 'day', EAST: 'dusk'}[scene.name]
        if obj.get('mood') != mood or scene.get('xl_mood') != mood:
            raise ValueError('Review lighting for ' + key)
        report['cameras'][key] = dict(view, scene=scene.name, mood=mood, ev=scene.view_settings.exposure)
    report['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    report['bytes'] = target.stat().st_size
    report['meshes'] = len(bpy.data.meshes)
    report['images'] = sum(i.source == 'FILE' for i in bpy.data.images)
    report['faces'] = sum(len(m.polygons) for m in bpy.data.meshes)
    print('Readback', report['sha256'], report['images'], 'packed maps', report['meshes'], 'meshes')
    target.with_suffix('.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    )


def main(a):
    target = a.folder.resolve() / 'Gym.blend'
    target.parent.mkdir(exist_ok=False, parents=True)
    report = assemble(a, target)
    inspect(target, report)
    if a.test:
        for title, tag in (*SHOTS.items(), (WEST, DETAIL)):
            scene = bpy.data.scenes[title]
            bpy.context.window.scene = scene
            camera(scene, tag, a.test, a.samples, a.threads)
            scene.render.filepath = str(target.with_name(tag + '.png'))
            if bpy.ops.render.render(scene=title, write_still=True) != {'FINISHED'}:
                raise RuntimeError('Render failed for ' + tag)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('build', 'library', 'court', 'maps', 'notice', 'folder'):
        cli.add_argument(key, type=Path)
    cli.add_argument('--test', type=int, metavar='WIDTH')
    cli.add_argument('--samples', type=int, default=4)
    cli.add_argument('--threads', type=int, default=2)
    try:
        main(cli.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
