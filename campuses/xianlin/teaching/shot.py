"""Measure and preview the isolated teaching blocks without editing the library.

Blender Python. Use one CPU and the campus sun/HDR rig. All temporary
features are created after opening and are discarded at process exit.
"""

import argparse
import json
from pathlib import Path
import sys
import time
import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'library'))
from match import Skies, light


def prepare(args):
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    for collection in scene.collection.children:
        collection.hide_render = collection.name not in ('xl_hero_teach1', 'xl_hero_teach2')
    light.build(Skies(args.maps), scene, scene.collection)
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.cycles.device = 'CPU'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.diffuse_bounces = 3
    scene.cycles.seed = 1220
    scene.cycles.sample_clamp_indirect = 7.0
    scene.render.use_persistent_data = True
    scene.render.resolution_percentage = 100
    bpy.ops.mesh.primitive_plane_add(location=(-90.0, -229.0, -0.017), size=410.0)
    ground = bpy.context.object
    ground.name = 'Review pad'
    pad = bpy.data.materials.new('Temporary paving')
    pad.diffuse_color = (0.258, 0.250, 0.226, 1.0)
    ground.data.materials.append(pad)
    camera = bpy.data.objects.new('Temporary survey', bpy.data.cameras.new('35 mm'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.clip_start = 0.04
    camera.data.clip_end = 2400.0
    camera.data.sensor_fit = 'HORIZONTAL'
    return scene, camera


def configure(camera, scene, view, width):
    camera.location = view['eye']
    direction = (Vector(view['aim']) - camera.location).to_track_quat('-Z', 'Y').to_matrix()
    camera.rotation_euler = (direction @ Matrix.Rotation(-view.get('roll_rad', 0.0), 3, 'Z')).to_euler()
    camera.data.lens = view['lens']
    camera.data.sensor_width = view.get('sensor', 36.0)
    camera.data.shift_x, camera.data.shift_y = view.get('shift', (0.0, 0.0))
    w, h = view['size']
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * h / w)
    bpy.context.view_layer.update()


def run(args):
    scene, camera = prepare(args)
    data = json.loads(args.controls.read_text())
    args.dest.mkdir(exist_ok=False, parents=True)
    disc = bpy.data.objects['xl_sun'].data.angle
    for item in args.shots:
        mood, key = item.split(':') if ':' in item else ('day', item)
        if key.startswith('@'):
            i = int(key[1:])
            if not 1 <= i <= len(data['walk']['frames']):
                raise ValueError('Walk frame numbers start at one')
            view = data['walk']['frames'][i - 1]
        else:
            view = data['cameras'][key]
        configure(camera, scene, view, args.width)
        # Restore the campus default sun disc if switching from the evening portrait.
        bpy.data.objects['xl_sun'].data.angle = disc
        if mood == 'lantern':
            light.lantern(scene, args.ev)
        else:
            light.select(scene, mood, args.ev)
        fn = args.dest / (item.replace(':', '-') + '.png')
        if '/' in item or '\\' in item or fn.exists():
            raise FileExistsError(fn)
        scene.render.filepath = str(fn.resolve())
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        shot = dict(
            width=args.width,
            samples=args.samples,
            camera=view,
            EV=scene.view_settings.exposure,
            mood=mood,
            seconds=round(time.monotonic() - started, 3),
        )
        fn.with_suffix('.json').write_text(json.dumps(shot, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('source', 'controls', 'maps', 'dest'):
        p.add_argument(k, type=Path)
    p.add_argument('width', type=int)
    p.add_argument('samples', type=int)
    p.add_argument('shots', nargs='+')
    p.add_argument('--ev', type=float)
    run(p.parse_args())
