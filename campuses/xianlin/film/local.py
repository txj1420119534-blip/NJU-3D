"""Render part of a verified Xianlin portable package on another computer.

Standalone Blender 4.5 LTS background script. Does not import project code,
save preferences or modify the model. Staging directories survive interruptions.
"""

import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

import bpy


DEVICES = ('CPU', 'OPTIX', 'METAL', 'HIP', 'ONEAPI', 'CUDA')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    with path.open('x', encoding='utf-8') as out:
        json.dump(data, out, ensure_ascii=False, allow_nan=False, indent=2)
        out.write('\n')


def check_file(path, entry, root):
    if (
        not path.is_file()
        or path.resolve() != path
        or path.parent != root
        or path.stat().st_size != entry['bytes']
        or digest(path) != entry['sha256']
    ):
        raise ValueError('Missing or altered file in the portable edition: ' + str(path))


def open_package(folder):
    doc = read(folder / 'libraries.json')
    main = folder / 'Xianlin.blend'
    if doc['main']['file'] != main.name or not doc['links'] or not doc.get('timeline'):
        raise ValueError('Please select a portable edition with a Journey timeline.')
    check_file(main, doc['main'], folder)
    for name, entry in doc['links'].items():
        if Path(name).name != name or Path(name).suffix != '.blend':
            raise ValueError('Unexpected library name')
        check_file(folder / 'Libraries' / name, entry, folder / 'Libraries')
    if bpy.ops.wm.open_mainfile(filepath=str(main), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise RuntimeError('Could not open the portable edition')
    loaded = {
        Path(bpy.path.abspath(lib.filepath, library=lib.parent)).resolve() for lib in bpy.data.libraries
    }
    if loaded != {folder / 'Libraries' / name for name in doc['links']}:
        raise ValueError('Links point outside this edition')
    for image in bpy.data.images:
        if image.source not in ('GENERATED', 'VIEWER') and not (image.packed_file or image.packed_files):
            raise ValueError('Unpacked image: ' + image.name)
    info = doc['timeline']
    scene = bpy.data.scenes[info['scene']]
    bpy.context.window.scene = scene
    markers = sorted((m.frame, m.name) for m in scene.timeline_markers)
    if (
        scene.frame_start != 1
        or scene.frame_end != info['frames']
        or scene.render.fps != 24
        or scene.render.fps_base != 1
        or not markers
        or len(markers) != info['cuts']
        or markers[0][0] != 1
        or markers[-1][0] > scene.frame_end
        or len(set(f for f, _ in markers)) != len(markers)
        or len(set(n for _, n in markers)) != len(markers)
        or not scene.camera
        or scene.camera.name != 'XL · Journey camera'
    ):
        raise ValueError('Unexpected shot markers, duration or camera')
    return scene, markers


def choose_backend(scene, backend):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    if backend == 'CPU':
        return ['CPU']
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        devices = prefs.get_devices_for_type(backend)
    except (TypeError, RuntimeError) as exc:
        raise RuntimeError('Unavailable Cycles backend: ' + backend) from exc
    selected = []
    for d in devices:
        d.use = d.type == backend
        if d.use:
            selected.append(d.name)
    if not selected:
        raise RuntimeError('No Cycles device for ' + backend + '. Use CPU explicitly to render without it.')
    scene.cycles.device = 'GPU'
    return sorted(selected)


def pick(args, markers, end):
    spans = {
        name: (frame, stop - 1)
        for (frame, name), (stop, _) in zip(markers, markers[1:] + [(end + 1, '')], strict=True)
    }
    if args.list:
        for key, (start, stop) in spans.items():
            print(f'{start:05} – {stop:05}  {(stop - start + 1) / 24:6.2f} s  {key}')
        return []
    if args.shot is not None:
        if args.shot not in spans:
            raise ValueError('Choose a shot name from --list')
        start, stop = spans[args.shot]
    elif args.span is not None:
        start, stop = args.span
    else:
        if not args.frames or min(args.frames) < 1 or max(args.frames) > end:
            raise ValueError('Frame numbers start at 1 and end at ' + str(end))
        return sorted(set(args.frames))
    if not 1 <= start <= stop <= end:
        raise ValueError('Invalid inclusive frame range')
    return range(start, stop + 1)


def configure(scene, options):
    r = scene.render
    c = scene.cycles
    r.resolution_x, r.resolution_y = options.width, options.width * 9 // 16
    r.resolution_percentage = 100
    r.use_border = False
    r.use_persistent_data = False
    r.threads_mode = 'FIXED' if options.threads else 'AUTO'
    if options.threads:
        r.threads = options.threads
    r.use_file_extension = True
    r.use_overwrite = False
    c.samples = options.samples
    c.use_adaptive_sampling = False
    c.use_denoising = not options.raw
    if c.use_denoising:
        c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = options.bounces
    r.image_settings.file_format = 'OPEN_EXR' if options.exr else 'PNG'
    r.image_settings.color_depth = '16'
    r.image_settings.color_mode = 'RGB'
    if options.exr:
        r.image_settings.exr_codec = 'ZIP'
    if (r.resolution_x, r.resolution_y, c.samples, c.max_bounces) != (
        options.width,
        options.width * 9 // 16,
        options.samples,
        options.bounces,
    ):
        raise ValueError('Renderer changed a requested parameter')
    return 'beauty.exr' if options.exr else 'beauty.png'


def validate_receipt(frame, target, settings):
    row = read(target / 'camera.json')
    image = target / settings['name']
    if (
        target.is_symlink()
        or image.is_symlink()
        or row['number'] != frame
        or row['render'] != settings
        or row['sha256'] != digest(image)
    ):
        raise ValueError(f'Unverified output {target}. Keep it and choose a fresh directory.')
    print('Verified existing frame', frame, flush=True)


def shoot(scene, number, markers, folder, settings):
    dest = folder / f'{number:06}'
    if dest.exists():
        validate_receipt(number, dest, settings)
        return
    tmp = Path(tempfile.mkdtemp(prefix=f'.{number:06}-', dir=folder))
    out = tmp / settings['name']
    scene.frame_set(number)
    deps = bpy.context.evaluated_depsgraph_get()
    eye = scene.camera.evaluated_get(deps)
    idx = bisect_right([m[0] for m in markers], number) - 1
    row = dict(
        number=number,
        seconds=(number - 1) / 24,
        shot=markers[idx][1],
        render=settings,
        camera_matrix=[list(r) for r in eye.matrix_world],
        lens_mm=eye.data.lens,
        shift=[eye.data.shift_x, eye.data.shift_y],
        focus_m=eye.data.dof.focus_distance,
        exposure=scene.view_settings.exposure,
        view=scene.view_settings.view_transform,
    )
    scene.render.filepath = str(out)
    start = time.perf_counter()
    if bpy.ops.render.render(write_still=True, scene=scene.name) != {'FINISHED'}:
        raise RuntimeError('Frame was not completed')
    row['render_seconds'] = round(time.perf_counter() - start, 3)
    image = bpy.data.images.load(str(out), check_existing=False)
    try:
        if list(image.size) != settings['dimensions'] or not image.has_data:
            raise RuntimeError('Cannot reload rendered frame')
    finally:
        bpy.data.images.remove(image)
    row.update(bytes=out.stat().st_size, sha256=digest(out))
    write(tmp / 'camera.json', row)
    if dest.exists():
        raise FileExistsError(dest)
    tmp.rename(dest)
    print('Completed', number, row['shot'], row['render_seconds'], row['sha256'], flush=True)


def run(a):
    if not bpy.app.background:
        raise ValueError('Use a new Blender process in background mode.')
    if bpy.app.version[:2] != (4, 5):
        raise ValueError('This playback script targets Blender 4.5 LTS.')
    scene, markers = open_package(a.package.resolve(strict=True))
    frames = pick(a, markers, scene.frame_end)
    if not frames:
        return
    devices = choose_backend(scene, a.device)
    name = configure(scene, a)
    folder = a.output.resolve()
    if folder == a.package.resolve() or folder.is_relative_to(a.package.resolve()):
        raise ValueError('Keep the render queue outside the portable package')
    settings = dict(
        libraries=digest(a.package / 'libraries.json'),
        recipe=digest(Path(__file__)),
        blender=bpy.app.version_string,
        backend=a.device,
        devices=devices,
        samples=a.samples,
        denoise=not a.raw,
        bounces=a.bounces,
        dimensions=[a.width, a.width * 9 // 16],
        name=name,
        depth=16,
    )
    if a.resume:
        if read(folder / 'render.json') != settings:
            raise ValueError('Different model, Blender build or render settings. Choose another folder.')
    else:
        folder.mkdir(parents=True)
        write(folder / 'render.json', settings)
    print('Start', len(frames), settings, flush=True)
    for frame in frames:
        shoot(scene, frame, markers, folder, settings)


def parse():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package', type=Path)
    p.add_argument('output', type=Path, nargs='?')
    s = p.add_mutually_exclusive_group(required=True)
    s.add_argument('--list', action='store_true')
    s.add_argument('--frames', type=int, nargs='+')
    s.add_argument('--span', type=int, nargs=2, metavar=('FIRST', 'LAST'))
    s.add_argument('--shot')
    p.add_argument('--device', choices=DEVICES, default='CPU')
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--bounces', type=int, default=6)
    p.add_argument('--threads', type=int, default=0)
    p.add_argument('--raw', action='store_true', help='Turn off denoising')
    p.add_argument('--exr', action='store_true', help='Linear half-float OpenEXR instead of display PNG')
    p.add_argument('--resume', action='store_true', help='Recheck a completed frame before skipping it')
    words = sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else sys.argv[1:]
    a = p.parse_args(words)
    if not a.list and a.output is None:
        p.error('Use a new output directory outside the package')
    if not 128 <= a.width <= 8192 or a.width % 16 or not 1 <= a.samples <= 65536:
        p.error('Use width 128–8192 divisible by 16 and a positive sample count up to 65536')
    if not 1 <= a.bounces <= 64 or not 0 <= a.threads <= 256:
        p.error('Use 1–64 bounces and 0–256 threads')
    return a


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Run with blender --background')
    try:
        run(parse())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
