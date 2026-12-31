"""Cut a linked, editable wide-screen Cycles project beside Xianlin.blend.

Scene strips map each shot onto its original frame interval. A studio can
move the cuts, tune the cameras or render separate shots without changing
the portable asset, its Journey scene or any existing animation keys.
"""

import argparse
import hashlib
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / 'campus'), str(ROOT / 'film')]
import actions
import botanical
import practicals
import macro
import light
import local
import timeline
import reel

TITLE = 'NJU · Xianlin / Scope'
RIG = 'XL · Journey rig'


def settings(scene, width=2048, height=858, samples=32):
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    render = scene.render
    render.engine = 'CYCLES'
    render.fps = 24
    render.fps_base = 1.0
    render.resolution_x, render.resolution_y = width, height
    render.resolution_percentage = 100
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '16'
    render.image_settings.compression = 26
    render.film_transparent = False
    render.use_motion_blur = True
    render.motion_blur_shutter = 0.5
    render.use_persistent_data = False
    render.use_overwrite = False
    render.use_placeholder = False
    render.use_compositing = True
    render.use_sequencer = True
    c = scene.cycles
    c.samples = samples
    c.device = 'CPU'
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.019
    c.max_bounces = 8
    c.diffuse_bounces = 4
    c.glossy_bounces = 5
    c.transmission_bounces = 8
    c.sample_clamp_indirect = 7.0
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.sequencer_colorspace_settings.name = 'Linear Rec.709'


def import_set(folder, source, close, inserts):
    # Xianlin.blend owns the assemblies and sublibraries. The new blend
    # stores only links to them, plus local scene, lens and lighting controls.
    data = source_meta(folder)
    local.check_file(source, data['main'], folder)
    with bpy.data.libraries.load(str(source), link=True) as (available, selected):
        if timeline.TITLE not in available.scenes:
            raise ValueError('A portable Journey is required')
        selected.scenes = list(available.scenes)
        selected.worlds = [name for name in available.worlds if name.startswith('xl_sky_')]
    top = [v for v in bpy.data.libraries if v.parent is None]
    if len(top) != 1 or Path(top[0].filepath).resolve() != source:
        raise ValueError('Unexpected library root')
    sub = {folder / 'Libraries' / name for name in data['links']}
    linked = {
        Path(bpy.path.abspath(lib.filepath, library=lib.parent)).resolve()
        for lib in bpy.data.libraries
        if lib.parent and not lib.is_missing
    }
    if sub != linked or len(bpy.data.libraries) != len(sub) + 1:
        raise ValueError('Missing libraries or unexpected links ' + str(sub.symmetric_difference(linked)))
    journey = bpy.data.scenes[timeline.TITLE]
    context = bpy.data.collections.new('XL · Linked sets')
    crowd = bpy.data.collections.new('XL · Synchronous actors')
    if RIG not in journey.collection.children:
        raise ValueError('Missing original lighting and spray rig')
    plants = {obj for obj in journey.objects if obj.get('species') in macro.FLOWER} if close else set()
    for col in journey.collection.children:
        if col.name == RIG:
            for ob in col.objects:
                if ob.type == 'CAMERA' or (ob.type == 'LIGHT' and ob.data.type == 'SUN'):
                    continue
                (crowd if 'xl_rig' in ob else context).objects.link(ob)
        elif any('xl_rig' in ob or ob in plants for ob in col.all_objects):
            for ob in col.all_objects:
                if ob in plants:
                    continue
                layer = crowd if 'xl_rig' in ob else context
                if ob.name not in layer.objects:
                    layer.objects.link(ob)
        else:
            context.children.link(col)
    expected = {ob for ob in journey.objects if 'xl_rig' in ob}
    environment = {
        ob
        for ob in journey.objects
        if ob.type != 'CAMERA' and not (ob.type == 'LIGHT' and ob.data.type == 'SUN')
    } - expected
    actual = set(context.all_objects) | plants
    if not expected or expected != set(crowd.objects) or not environment or environment != actual:
        raise ValueError(
            f'Check linked set and cast: {len(actual)}/{len(environment)}, '
            f'{len(crowd.objects)}/{len(expected)}'
        )
    gardens = botanical.grow(sorted(plants, key=lambda ob: ob.name), dew=inserts) if close else None
    return top[0], journey, context, crowd, gardens


def source_meta(folder):
    info = local.read(folder / 'libraries.json')
    if info.get('timeline', {}).get('scene') != timeline.TITLE:
        raise ValueError('Expected the checked portable package')
    for name, entry in info['links'].items():
        if Path(name).name != name or not name.endswith('.blend'):
            raise ValueError('Invalid sublibrary')
        local.check_file(folder / 'Libraries' / name, entry, folder / 'Libraries')
    return info


def camera(scene, group, rows, times, name):
    data = bpy.data.cameras.new(name + ' · 36 mm')
    ob = bpy.data.objects.new(name + ' · Camera', data)
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = 36.0
    data.clip_start = 0.025
    data.clip_end = 18100.0
    data.passepartout_alpha = 1.0
    data.dof.use_dof = True
    data.dof.aperture_blades = 9
    ob.rotation_mode = 'QUATERNION'
    group.objects.link(ob)
    scene.camera = ob

    def rotation(row):
        # Match the signed image-plane roll, including travelling shots.
        forward, right, up = reel.axes(row)
        return Matrix((right, up, -forward)).transposed().to_quaternion()

    q = timeline.quaternions([list(rotation(f)) for f in rows])
    actions.animate(
        ob,
        name + ' · Dolly',
        times,
        [('location', np.asarray([f['eye'] for f in rows])), ('rotation_quaternion', q)],
    )
    focal = np.asarray([f['lens'] for f in rows])
    stop = focal * 0.0005 / np.asarray([f['aperture'] for f in rows])
    opt = [
        ('lens', focal),
        ('dof.aperture_fstop', stop),
        ('dof.focus_distance', np.asarray([f['focus'] for f in rows])),
    ]
    for k, attr in enumerate(('shift_x', 'shift_y')):
        opt.append((attr, np.asarray([f.get('shift', (0.0, 0.0))[k] for f in rows])))
    actions.animate(data, name + ' · Focus', times, opt)


def relight(scene, group, rows, times, name):
    if name.endswith(' Canal'):
        # A small soft bounce across the backlit blossom. Keep its rectangular
        # highlight out of the water. Anchor it to the world for this take.
        frame = rows[len(rows) // 2]
        direction = (Vector(frame['aim']) - Vector(frame['eye'])).normalized()
        bloom = Vector(frame['eye']) + direction * frame['focus']
        panel = bpy.data.lights.new('XL · Petal bounce', 'AREA')
        panel.shape = 'DISK'
        panel.size = 0.784
        panel.energy = 2.18
        panel.color = (1.0, 0.921, 0.862)
        panel.spread = radians(103.0)
        card = bpy.data.objects.new(panel.name, panel)
        group.objects.link(card)
        card.location = bloom + Vector((0.48, 0.7, 0.45))
        card.rotation_euler = (bloom - card.location).to_track_quat('-Z', 'Y').to_euler()
        card.visible_glossy = False
    day = np.array([f['day'] for f in rows])
    bearing = timeline.sun_track(scene, group, rows, times)
    sun = next(o for o in group.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sun.name = name + ' · Key'
    window = bool(rows[0].get('skylight'))
    sun.data.angle = radians(0.54 if window else 0.91)
    # The Travel cut stores exposure in view settings. A scene strip sends
    # linear values across to the editor. Put exposure into each shot's
    # linear compositor instead, leaving a single AgX display transform.
    scene.animation_data_clear()
    scene.view_settings.exposure = 0.0
    for curve in sun.data.animation_data.action.fcurves:
        if curve.data_path == 'energy':
            for key in curve.keyframe_points:
                key.co[1] *= 1.527 if window else 1.124
            curve.update()
    timeline.world(scene, bearing, day, times)
    scene.world.name = name + ' · Sky'
    for node in scene.world.node_tree.nodes:
        if node.type == 'BACKGROUND':
            node.inputs[1].default_value *= 0.946 if window else 0.712
    light.compositor(scene)
    tree = scene.node_tree
    tree.nodes['AirDepth'].inputs[1].default_value = 2990.0 / max(
        0.1, float(np.mean([f['haze'] for f in rows]))
    )
    atmosphere = next(node for node in tree.nodes if node.type == 'MIX_RGB')
    colour = np.array(
        [np.interp(day, np.arange(4), [v[7][i] for v in light.MOODS.values()]) for i in range(3)]
        + [np.ones_like(day)]
    ).T
    glow = next(node for node in tree.nodes if node.type == 'GLARE')
    glow.inputs['Threshold'].default_value = 1.62
    glow.inputs['Strength'].default_value = 0.104
    glow.inputs['Size'].default_value = 0.39
    dest = next(node for node in tree.nodes if node.type == 'COMPOSITE')
    exp = tree.nodes.new('CompositorNodeExposure')
    exp.location = 610, -77
    exp.label = 'Shot exposure'
    exp.name = 'Print exposure'
    dest.location = 840, -77
    tree.links.new(glow.outputs[0], exp.inputs[0])
    tree.links.new(exp.outputs[0], dest.inputs[0])
    values = np.asarray([f['ev'] for f in rows])
    actions.animate(
        tree,
        name + ' · Print',
        times,
        [
            (exp.inputs[1].path_from_id('default_value'), values),
            (atmosphere.inputs[2].path_from_id('default_value'), colour),
        ],
    )


def create(doc, journey, common, actors, gardens, local_sets, weather=False):
    close_flowers = {'Canal'}
    if weather:
        import drizzle

        close_flowers |= drizzle.LEAVES
    edit = bpy.context.scene
    edit.name = TITLE
    settings(edit, *doc['aspect'])
    edit.render.ffmpeg.audio_codec = 'AAC'
    edit.render.ffmpeg.audio_mixrate = 48000
    edit.render.ffmpeg.audio_bitrate = 256
    edit.render.filepath = '//renders/scope_'
    edit.frame_start = 1
    edit.frame_end = len(doc['frames'])
    editor = edit.sequence_editor_create()
    daylight = None
    first = 1
    for n, cut in enumerate(doc['cuts']):
        label = f'{n + 1:02d} {cut["name"]}'
        a, b = cut['start'], cut['end']
        rows = doc['frames'][a - 1 : b]
        times = np.array([f['source'] for f in rows])
        mask = {bool(f.get('actors')) for f in rows}
        if (
            a != first
            or not rows
            or times[0] < 1
            or times[-1] > journey.frame_end
            or (np.diff(times) != 1).any()
            or len(mask) != 1
            or any(
                f['cut'] != n or f['frame'] != a + j or abs((f['source'] - 1) / 24.0 - f['t']) > 0.00001
                for j, f in enumerate(rows)
            )
        ):
            raise ValueError('Unusable source interval for ' + label)
        scene = bpy.data.scenes.new(label)
        settings(scene, *doc['aspect'])
        scene.frame_start = int(times[0])
        scene.frame_end = int(times[-1])
        scene.frame_current = scene.frame_start
        scene.render.filepath = f'//renders/{n + 1:02d}_'
        if rows[0].get('skylight'):
            if daylight is None:
                daylight = practicals.prepare(common)
                edit['xl_practicals'] = daylight.name
            scene.collection.children.link(daylight)
        else:
            scene.collection.children.link(local_sets.get(cut['name'], common))
        if gardens:
            scene.collection.children.link(gardens[int(cut['name'] in close_flowers)])
        if True in mask:
            scene.collection.children.link(actors)
        group = bpy.data.collections.new(label + ' · Negative')
        scene.collection.children.link(group)
        camera(scene, group, rows, times, label)
        relight(scene, group, rows, times, label)
        if weather and cut['name'] in drizzle.SHOTS:
            drizzle.shower(cut['name'], rows, group)
        part = editor.strips.new_scene(label, scene, 1, a)
        part.use_float = True
        if part.frame_final_start != a or part.frame_final_end != b + 1:
            raise ValueError('Blender strip placement failed')
        edit.timeline_markers.new(label, frame=a)
        first = b + 1
    if first != edit.frame_end + 1:
        raise ValueError('Final frames missing')
    edit.frame_set(1)
    return edit


def soundtrack(edit, path, title):
    if path.suffix.lower() != '.flac' or not path.is_file():
        raise ValueError('Provide the lossless 48 kHz stereo mix')
    strip = edit.sequence_editor.strips.new_sound(title + ' · Score', str(path.resolve()), 2, 1)
    audio = strip.sound
    audio.pack()
    audio.filepath = '//Score.flac'
    digest = local.digest(path)
    if (
        strip.frame_duration != edit.frame_end
        or hashlib.sha256(audio.packed_file.data).hexdigest() != digest
    ):
        raise ValueError('Score duration or packed data changed')
    edit['xl_sound_sha256'] = digest
    edit.use_audio = True


def build(folder, reel, dest, music, close, inserts=False, canopy=False, weather=None):
    if not bpy.app.background or bpy.app.version[:2] != (4, 5):
        raise ValueError('Run in a fresh Blender 4.5 LTS background process')
    if dest.exists() or dest.parent != folder or dest.suffix != '.blend':
        raise ValueError('Pick a new .blend name beside Xianlin.blend')
    glint = weather == 'glint'
    doc = local.read(reel)
    if doc.get('format') != 'RGB48LE' or doc.get('aspect') != [2048, 858] or doc['fps'] != 24:
        raise ValueError('Expected Scope cut.json at 24 fps')
    if weather:
        import drizzle
        import finial

        drizzle.require(doc, glint=glint)
        if music is None:
            raise ValueError('Include the matching audio track')
        inserts = canopy = True
    title = doc.get('series', '仙林一日')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib, journey, context, crowd, gardens = import_set(
        folder, folder / 'Xianlin.blend', close or inserts, inserts
    )
    local_sets = {}
    if inserts:
        import closeups

        names = {c['name'] for c in doc['cuts']}
        if not {'Canal', *closeups.sets(not glint)} <= names:
            raise ValueError('Use --closeups with the full Scope sequence')
        local_sets = closeups.prepare(context, pines=not glint)
    if canopy:
        import lakeside

        if 'Magic' not in {c['name'] for c in doc['cuts']}:
            raise ValueError('Use --canopy with a Magic shot')
        context.use_fake_user = True
        local_sets['Magic'] = lakeside.prepare(context)
    if weather:
        rain = drizzle.prepare(context)
        local_sets.update(drizzle.assign(local_sets.get('Song'), rain, finial.prepare(context)))
    edit = create(doc, journey, context, crowd, gardens, local_sets, weather)
    if weather:
        edit['xl_' + weather] = True
        print(
            'Shower', drizzle.verify(context, rain), finial.verify(context, local_sets['Crane']), flush=True
        )
    if canopy:
        edit['xl_camphor'] = lakeside.GROUP
        print('Lakeside', lakeside.verify(context, local_sets['Magic']), flush=True)
    if inserts:
        edit['xl_closeups'] = True
        print('Studio nets', closeups.verify(context, gardens[1], pines=not glint), flush=True)
    if gardens:
        edit['xl_garden_arrays'] = len(gardens[0].objects)
        edit['xl_lotus_instances'] = sum(len(o.data.vertices) for o in gardens[0].objects)
    edit['xl_actors'] = len(crowd.objects)
    edit['xl_sets'] = len(context.all_objects)
    if music is not None:
        soundtrack(edit, music, title)
    script = bpy.data.texts.new('Scope.json')
    script.write(reel.read_text(encoding='utf-8'))
    script.use_fake_user = True
    guide = bpy.data.texts.new(title + ' · 使用说明')
    guide.write(
        f'{title}  /  XIANLIN  2.39∶1\n\n'
        '在 NJU · Xianlin / Scope 可查看剪辑和时间标记。打开各编号场景可编辑镜头、光源和合成。\n'
        '单镜头帧号沿用 Journey 时间轴，以保持人物、列车及喷泉同步。整片从第 1 帧开始，每秒 24 帧。\n'
        '请保持本文件、Xianlin.blend 和 Libraries 文件夹同级。工作副本请另存到同一目录。\n'
        '此工程用 Cycles 重新计算画面。短片的自定义光线追踪、荷花细分和调色在 film/scope 下复现。\n'
    )
    if inserts:
        if not glint:
            guide.write('近摄版 / 在 Song 中可编辑松针和漆面。\n')
        guide.write(
            '近摄版 / 在 Shelves、Canal 中可编辑书脊、荷花和水珠。\n'
            '在材质编辑器中可编辑 XL · Silk and foil、XL · Dew 1.333。水珠使用透明阴影近似。\n'
        )
    if canopy:
        guide.write('近摄版 / Magic 的临湖香樟可在 XL · South bank 中单独修改。\n')
    if weather:
        if glint:
            guide.write('《光落仙林》 / 01 Sign 的雨丝、03 Crane 的铜鹤可独立编辑。\n')
        else:
            guide.write('《雨过仙林》 / 15 Crane 的铜鹤、19 至 23 镜的雨丝均可独立编辑。\n')
        guide.write(
            '湖面与铺地用 XL · Sun shower 集合。保留镜头原时刻以保持雨丝轨迹和涟漪的运动。\n'
            '涟漪为材质动画，未计算树荫和屋顶对雨滴的遮挡，和影片渲染器的效果不同。\n'
        )
    guide.use_fake_user = True
    edit['xl_master_sha256'] = local.digest(folder / 'Xianlin.blend')
    edit['xl_cut_sha256'] = local.digest(reel)
    layout = bpy.context.window
    if bpy.data.workspaces.get('Video Editing'):
        layout.workspace = bpy.data.workspaces['Video Editing']
    # Blender also writes paths of indirect libraries into this new
    # file. Rebase every one after changing the parent reference.
    children = [(child, Path(child.filepath).name) for child in bpy.data.libraries if child != lib]
    lib.filepath = '//Xianlin.blend'
    for child, key in children:
        child.filepath = '//Libraries/' + key
    bpy.context.preferences.filepaths.save_version = 0
    if bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, relative_remap=False) != {'FINISHED'}:
        raise RuntimeError('Failed to write the Scope cut')
    print(json.dumps(dict(project=dest.name, bytes=dest.stat().st_size, sha256=local.digest(dest))))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('portable', type=Path)
    p.add_argument('reel', type=Path)
    p.add_argument('--name', default='Scope.blend')
    p.add_argument('--music', type=Path)
    p.add_argument('--canopy', action='store_true', help='Local near-field camphor for Magic')
    p.add_argument('--macro', action='store_true', help='Build local iris-distance geometry for Canal')
    p.add_argument(
        '--closeups',
        action='store_true',
        help='Local Cycles bindings, pines, lacquer and dew. Includes --macro.',
    )
    weather = p.add_mutually_exclusive_group()
    weather.add_argument(
        '--rainbreak',
        action='store_const',
        dest='weather',
        const='rainbreak',
        help='31 shots with five rain scenes',
    )
    weather.add_argument(
        '--glint',
        action='store_const',
        dest='weather',
        const='glint',
        help='Five shots with rain at the south gate',
    )
    raw = sys.argv
    args = p.parse_args(raw[raw.index('--') + 1 :] if '--' in raw else raw[1:])
    folder = args.portable.resolve(strict=True)
    build(
        folder,
        args.reel.resolve(strict=True),
        (folder / args.name).resolve(),
        args.music,
        args.macro,
        args.closeups,
        args.canopy,
        args.weather,
    )
