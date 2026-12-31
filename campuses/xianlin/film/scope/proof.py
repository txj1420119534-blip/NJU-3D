"""Reopen a Scope package, check the whole camera negative and render selected frames.

The shot scenes use Journey frame numbers. The output folder uses the running
frame number of the film. Blender 4.5 LTS, with Python scripts disabled.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import local

sys.path.insert(0, str(HERE))
import practicals


def inspect(package, path):
    inventory = local.read(package / 'libraries.json')
    wanted = {package / 'Xianlin.blend'}
    local.check_file(package / 'Xianlin.blend', inventory['main'], package)
    for name, item in inventory['links'].items():
        local.check_file(package / 'Libraries' / name, item, package / 'Libraries')
        wanted.add(package / 'Libraries' / name)
    if len(wanted) != 7 or not path.is_file() or path.is_symlink():
        raise ValueError('Expected the linked cut, the master and its six libraries')
    if bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise RuntimeError('Failed to open Scope')
    actual = set()
    for lib in bpy.data.libraries:
        if lib.is_missing or not lib.filepath.startswith('//'):
            raise ValueError('Missing or absolute link ' + lib.filepath)
        actual.add(Path(bpy.path.abspath(lib.filepath, library=lib.parent)).resolve(strict=True))
    if actual != wanted or len(actual) != len(bpy.data.libraries):
        raise ValueError('Links to a different package')
    for image in bpy.data.images:
        if image.source not in ('GENERATED', 'VIEWER') and not (image.packed_file or image.packed_files):
            raise ValueError('Missing packed resource ' + image.name)
    edit = bpy.context.scene
    if (
        edit.name != 'NJU · Xianlin / Scope'
        or not edit.sequence_editor
        or edit['xl_master_sha256'] != inventory['main']['sha256']
    ):
        raise ValueError('Select the original cut made for this package')
    source = bpy.data.texts['Scope.json'].as_string().encode('utf8')
    if hashlib.sha256(source).hexdigest() != edit['xl_cut_sha256']:
        raise ValueError('Embedded cut changed')
    return edit, json.loads(source)


def curves(data, key, count, indices):
    action = data.animation_data.action
    tracks = sorted([c for c in action.fcurves if c.data_path == key], key=lambda c: c.array_index)
    if [t.array_index for t in tracks] != list(range(count)):
        raise ValueError('Missing animation channels for ' + key)
    result = []
    for t in tracks:
        points = np.array([p.co[:] for p in t.keyframe_points], np.float64)
        if not np.array_equal(points[:, 0], indices) or not np.isfinite(points).all():
            raise ValueError('Invalid time or values for ' + key)
        result.append(points[:, 1])
    return np.stack(result, 1)


def direction(q, sign):
    q = q / np.linalg.norm(q, axis=1)[:, None]
    w, x, y, z = q.T
    return sign * np.column_stack((2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)))


def check_tracks(shot, rows):
    cam = shot.camera
    optics = cam.data
    source = [f['source'] for f in rows]
    if (
        not optics.dof.use_dof
        or optics.sensor_width != 36.0
        or optics.sensor_fit != 'HORIZONTAL'
        or not np.all(np.diff(source) == 1)
        or shot.frame_start != source[0]
        or shot.frame_end != source[-1]
        or shot.render.fps != 24
        or shot.render.fps_base != 1.0
        or shot.render.engine != 'CYCLES'
    ):
        raise ValueError('Optics or time mismatch at ' + shot.name)
    errors = {}

    def compare(key, read, want, tol):
        delta = float(np.max(np.abs(np.asarray(read) - np.asarray(want))))
        if not np.isfinite(delta) or delta > tol:
            raise ValueError(f'{shot.name} {key} differs by {delta}')
        errors[key] = delta

    eye = np.array([f['eye'] for f in rows])
    target = np.array([f['aim'] for f in rows]) - eye
    compare('eye_m', curves(cam, 'location', 3, source), eye, 0.00013)
    rot = curves(cam, 'rotation_quaternion', 4, source)
    view = direction(rot, -1)
    compare('forward', view, target / np.linalg.norm(target, axis=1)[:, None], 0.00011)
    w, x, y, z = (rot / np.linalg.norm(rot, axis=1)[:, None]).T
    right = np.column_stack((1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y + w * z), 2.0 * (x * z - w * y)))
    ray = target / np.linalg.norm(target, axis=1)[:, None]
    level = np.cross(ray, [0.0, 0.0, 1.0])
    level /= np.linalg.norm(level, axis=1)[:, None]
    roll = np.array([r.get('roll_rad', 0.0) for r in rows])[:, None]
    compare('right', right, level * np.cos(roll) - np.cross(level, ray) * np.sin(roll), 0.00001)
    for prop, key, tol in [('lens', 'lens', 0.00002), ('dof.focus_distance', 'focus', 0.00011)]:
        compare(key, curves(optics, prop, 1, source)[:, 0], [f[key] for f in rows], tol)
    compare(
        'stop',
        curves(optics, 'dof.aperture_fstop', 1, source)[:, 0],
        [f['lens'] * 0.0005 / f['aperture'] for f in rows],
        0.00001,
    )
    for j, prop in enumerate(('shift_x', 'shift_y')):
        compare(
            prop,
            curves(optics, prop, 1, source)[:, 0],
            [r.get('shift', [0.0, 0.0])[j] for r in rows],
            1.0e-6,
        )
    sun = next(v for v in shot.objects if v.type == 'LIGHT' and v.data.type == 'SUN')
    angle = np.deg2rad([f['bearing'] for f in rows])
    h = np.deg2rad([f['elevation'] for f in rows])
    d = np.column_stack((np.cos(h) * np.sin(angle), np.cos(h) * np.cos(angle), np.sin(h)))
    compare('towards_sun', direction(curves(sun, 'rotation_quaternion', 4, source), 1), d, 0.00001)
    tree = shot.node_tree
    key = tree.nodes['Print exposure'].inputs[1].path_from_id('default_value')
    compare('ev', curves(tree, key, 1, source)[:, 0], [f['ev'] for f in rows], 0.00001)
    return errors


def verify(edit, doc):
    parts = list(edit.sequence_editor.strips)
    sound = [p for p in parts if p.type == 'SOUND']
    scenes = sorted((p for p in parts if p.type == 'SCENE'), key=lambda p: p.frame_final_start)
    cuts = doc['cuts']
    n = len(doc['frames'])
    if len(scenes) != len(cuts) or len(parts) != len(scenes) + len(sound):
        raise ValueError('Unexpected strips')
    if (
        edit.frame_start != 1
        or edit.frame_end != n
        or edit.render.fps != doc['fps']
        or edit.render.fps_base != 1.0
        or not edit.render.use_sequencer
        or [edit.render.resolution_x, edit.render.resolution_y] != doc['aspect']
    ):
        raise ValueError('Check frame rate and range')
    score = edit.get('xl_sound_sha256')
    if len(sound) != int(bool(score)):
        raise ValueError('Missing score or unexpected audio')
    if sound:
        p = sound[0]
        if (
            p.mute
            or p.frame_final_start != 1
            or p.frame_final_end != n + 1
            or hashlib.sha256(p.sound.packed_file.data).hexdigest() != score
        ):
            raise ValueError('Soundtrack has changed')
    root = bpy.data.collections['XL · Linked sets']
    cast = bpy.data.collections.get('XL · Synchronous actors')
    if len(root.all_objects) != edit['xl_sets'] or (cast and len(cast.objects) != edit['xl_actors']):
        raise ValueError('Set or actor count changed')
    daylight = None
    if 'xl_practicals' in edit:
        daylight = bpy.data.collections[edit['xl_practicals']]
        practicals.verify(root, daylight)
    plants = edit.get('xl_garden_arrays')
    if plants:
        garden = bpy.data.collections['XL · Macro garden']
        clouds = bpy.data.collections['XL · Lake plants']
        if (
            len(garden.objects) != plants
            or {v.data for v in garden.objects} != {v.data for v in clouds.objects}
            or sum(len(o.data.vertices) for o in garden.objects) != edit['xl_lotus_instances']
        ):
            raise ValueError('Missing placements or modified point arrays')
        for cloud in garden.objects:
            tree = cloud.modifiers['Point instances'].node_group
            (info,) = [node for node in tree.nodes if node.type == 'OBJECT_INFO']
            proto = info.inputs['Object'].default_value
            if (
                not proto
                or proto.library
                or not proto.data.shape_keys
                or 'Ribs' not in proto.data.uv_layers
                or 'Pigment' not in proto.data.color_attributes
            ):
                raise ValueError('Incomplete macro flower')
    details = {}
    inserts = None
    glint = bool(edit.get('xl_glint'))
    if edit.get('xl_closeups'):
        if not plants:
            raise ValueError('The close-up package requires the lotus set')
        import closeups

        groups = closeups.sets(not glint)
        if not {'Canal', *groups} <= {c['name'] for c in cuts}:
            raise ValueError('Missing an insert shot')
        inserts = {k: bpy.data.collections[v] for k, v in groups.items()}
        details = closeups.verify(root, garden, pines=not glint)
    if 'xl_camphor' in edit:
        import lakeside

        if edit['xl_camphor'] != lakeside.GROUP or 'Magic' not in {c['name'] for c in cuts}:
            raise ValueError('Missing the lakeside shot')
        inserts = inserts or {}
        inserts['Magic'] = bpy.data.collections[lakeside.GROUP]
        details['canopy'] = lakeside.verify(root, inserts['Magic'])
    close_flowers = {'Canal'}
    weather = glint or bool(edit.get('xl_rainbreak'))
    if weather:
        import drizzle
        import finial

        drizzle.require(doc, glint=glint)
        if not (score and edit.get('xl_closeups') and 'xl_camphor' in edit):
            raise ValueError('Feature is missing sound, foliage or close-ups')
        wet = bpy.data.collections[drizzle.NAME]
        crest = bpy.data.collections[finial.NAME]
        inserts.update(drizzle.assign(inserts.get('Song'), wet, crest))
        details['crane'] = finial.verify(root, crest)
        details['wet_slots'] = drizzle.verify(root, wet)
        details['rain'] = {}
        close_flowers |= drizzle.LEAVES
    markers = sorted((m.frame, m.name) for m in edit.timeline_markers)
    errors = {}
    poses = {}
    start = 1
    for i, (c, p) in enumerate(zip(cuts, scenes, strict=True)):
        scene = p.scene
        a, b = c['start'], c['end']
        name = f'{i + 1:02d} {c["name"]}'
        if (
            a != start
            or b < a
            or p.frame_final_start != a
            or p.frame_final_end != b + 1
            or p.mute
            or p.channel != 1
            or not p.use_float
            or p.frame_start != a
            or p.name != name
            or scene.name != name
            or markers[i] != (a, name)
        ):
            raise ValueError('Cut alignment mismatch at ' + name)
        if plants:
            active = (garden.name in scene.collection.children, clouds.name in scene.collection.children)
            if active != (c['name'] in close_flowers, c['name'] not in close_flowers):
                raise ValueError('Check close-range selection')
        rows = doc['frames'][a - 1 : b]
        with_cast = bool(cast and cast.name in scene.collection.children)
        choices = [root]
        chosen = root
        if daylight:
            choices.append(daylight)
            if rows[0].get('skylight'):
                chosen = daylight
        if inserts:
            choices.extend(set(inserts.values()))
            chosen = inserts.get(c['name'], chosen)
        if [group for group in choices if group.name in scene.collection.children] != [chosen]:
            raise ValueError('Expected a single set and practical lighting setup in ' + name)
        if chosen.name not in scene.collection.children or any(
            r['frame'] != a + j or r['cut'] != i or bool(r.get('actors')) != with_cast
            for j, r in enumerate(rows)
        ):
            raise ValueError('Cast or edit index mismatch at ' + name)
        if weather:
            drops = [o for o in scene.objects if 'xl_rain' in o]
            key = c['name']
            if key in drizzle.SHOTS:
                if len(drops) != 1 or drops[0]['xl_rain'] != key:
                    raise ValueError('Rain shot mismatch')
                details['rain'][key] = drizzle.inspect(drops, rows)
            elif drops:
                raise ValueError('Unexpected rain in ' + name)
        for key, v in check_tracks(scene, rows).items():
            errors[key] = max(errors.get(key, 0.0), v)
        for j, r in enumerate(rows):
            poses[a + j] = (scene, r)
        start = b + 1
    if start != n + 1 or len(markers) != len(cuts):
        raise ValueError('Missing frames or markers')
    return poses, dict(
        frames=n,
        shots=len(cuts),
        score=bool(score),
        rate=doc['fps'],
        lotus_instances=edit.get('xl_lotus_instances', 0),
        sets=len(root.all_objects),
        actors=edit['xl_actors'],
        max_error=errors,
        **({'closeups': details} if inserts else {}),
    )


def render(frame, scene, row, folder, settings, options, edit):
    dest = folder / f'{frame:06}'
    if dest.exists():
        local.validate_receipt(frame, dest, settings)
        return
    work = Path(tempfile.mkdtemp(prefix=f'.{frame:06}-', dir=folder))
    image = work / settings['name']
    bpy.context.window.scene = scene
    local.choose_backend(scene, options.device)
    scene.frame_set(row['source'])
    r = scene.render
    r.use_sequencer = False
    r.resolution_x, r.resolution_y = settings['dimensions']
    r.resolution_percentage = 100
    r.threads_mode = 'FIXED' if options.threads else 'AUTO'
    if options.threads:
        r.threads = options.threads
    r.use_motion_blur = settings['shutter']
    scene.cycles.samples = options.samples
    scene.cycles.use_adaptive_sampling = settings['adaptive']
    cam = scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
    if np.max(np.abs(np.asarray(cam.matrix_world.translation) - row['eye'])) > 0.00014:
        raise ValueError('Active scene did not follow its own source frame')
    negative = scene
    if options.sequence:
        # Use the editor's one-based frame counter. Its scene strips use
        # the Journey time base. They must not be driven by the film index.
        bpy.context.window.scene = edit
        edit.frame_set(frame)
        negative = edit
        r = edit.render
        r.use_sequencer = True
        r.resolution_x, r.resolution_y = settings['dimensions']
        r.resolution_percentage = 100
        r.threads_mode = 'FIXED' if options.threads else 'AUTO'
        if options.threads:
            r.threads = options.threads
        r.use_motion_blur = settings['shutter']
    r.filepath = str(image)
    if options.exr:
        r.image_settings.file_format = 'OPEN_EXR'
        r.image_settings.color_depth = '16'
        r.image_settings.exr_codec = 'ZIP'
    t = time.perf_counter()
    if bpy.ops.render.render(write_still=True, scene=negative.name) != {'FINISHED'}:
        raise RuntimeError('Incomplete Cycles render')
    seconds = round(time.perf_counter() - t, 3)
    proof = bpy.data.images.load(str(image), check_existing=False)
    try:
        if list(proof.size) != settings['dimensions'] or not proof.has_data:
            raise ValueError('Unreadable Cycles frame')
    finally:
        bpy.data.images.remove(proof)
    report = dict(
        number=frame,
        shot=scene.name,
        source=row['source'],
        camera=row,
        render=settings,
        render_seconds=seconds,
        bytes=image.stat().st_size,
        sha256=local.digest(image),
    )
    local.write(work / 'camera.json', report)
    if dest.exists():
        raise FileExistsError(dest)
    work.rename(dest)
    print('Completed', frame, scene.name, seconds, flush=True)


def run(a):
    if not bpy.app.background or bpy.app.version[:2] != (4, 5):
        raise ValueError('Use a fresh Blender 4.5 LTS background process')
    folder = a.portable.resolve(strict=True)
    path = folder / a.name
    if path.parent != folder or path.suffix != '.blend':
        raise ValueError('Use a .blend file beside Xianlin.blend')
    edit, doc = inspect(folder, path)
    if a.expected and local.digest(a.expected) != edit['xl_cut_sha256']:
        raise ValueError('Supplied edit and linked Scope file differ')
    poses, evidence = verify(edit, doc)
    evidence.update(blend=local.digest(path), cut=edit['xl_cut_sha256'], version=bpy.app.version_string)
    print(json.dumps(evidence, ensure_ascii=False), flush=True)
    if a.report:
        local.write(a.report, evidence)
    if not (a.frames or a.span):
        return
    if (
        not a.output
        or a.width < 128
        or a.width > 8192
        or not 1 <= a.samples <= 4096
        or not 0 <= a.threads <= 128
    ):
        raise ValueError('Provide --output, width 128–8192, 1–4096 samples and 0–128 threads')
    keys = sorted(set(a.frames)) if a.frames else list(range(a.span[0], a.span[1] + 1))
    if not keys or min(keys) < 1 or max(keys) > len(poses):
        raise ValueError('Frame indices are one-based and inclusive')
    out = a.output.resolve()
    if out.is_relative_to(folder):
        raise ValueError('Render to a separate directory')
    settings = dict(
        project=evidence['blend'],
        recipe=local.digest(Path(__file__)),
        blender=evidence['version'],
        backend=a.device,
        samples=a.samples,
        dimensions=[a.width, round(a.width * 858 / 2048)],
        name='beauty.exr' if a.exr else 'beauty.png',
        shutter=not a.freeze,
        sequence=a.sequence,
        adaptive=a.samples >= 24,
        depth=16,
    )
    if a.resume:
        if local.read(out / 'render.json') != settings:
            raise ValueError('Changed settings, use a new destination')
    else:
        out.mkdir(parents=True)
        local.write(out / 'render.json', settings)
    for key in keys:
        render(key, *poses[key], out, settings, a, edit)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('portable', type=Path)
    p.add_argument('--name', default='Scope.blend', help='Name of an alternate cut in the same directory')
    p.add_argument('--report', type=Path)
    p.add_argument('--expected', type=Path, help='Compare the embedded edit with this cut.json')
    batch = p.add_mutually_exclusive_group()
    batch.add_argument('--frames', type=int, nargs='+')
    batch.add_argument('--span', type=int, nargs=2)
    p.add_argument('--output', type=Path)
    p.add_argument('--width', type=int, default=2048)
    p.add_argument('--samples', type=int, default=32)
    p.add_argument('--threads', type=int, default=0)
    p.add_argument('--device', choices=local.DEVICES, default='CPU')
    p.add_argument('--freeze', action='store_true', help='Use the instant at shutter centre for a still')
    p.add_argument('--exr', action='store_true')
    p.add_argument(
        '--sequence', action='store_true', help='Render through the assembled Video Sequence Editor'
    )
    p.add_argument('--resume', action='store_true')
    raw = sys.argv
    args = p.parse_args(raw[raw.index('--') + 1 :] if '--' in raw else raw[1:])
    try:
        run(args)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
