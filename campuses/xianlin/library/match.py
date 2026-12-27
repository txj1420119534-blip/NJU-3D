"""Read-only single-building Cycles review using the assembly's pinned HDR and sun."""
import argparse
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'campus')]
from plan import interfaces
from model import Batch
from surface import finish
from cache import MANIFEST, verify
import light


class Skies:
    def __init__(self, cache):
        self.cache = cache

    def image(self, name):
        path = self.cache / name
        verify((path, MANIFEST[name.removesuffix('_2k.hdr')]['files'][name], False))
        return bpy.data.images.load(str(path.resolve()))


def prepare(lib, maps, context, width, samples):
    bpy.ops.wm.open_mainfile(filepath=str(lib.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.collection.children.unlink(bpy.data.collections['XL_Library_Sun'])
    light.build(Skies(maps), scene, scene.collection)
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.render.resolution_x = width
    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.sample_clamp_indirect = 6.
    scene.cycles.seed = 2009
    finish('review','b7b1a6',.56,0.,.18)
    finish('pool','577571',.086,.78,0.)
    ground = json.loads(context.read_text())
    for name,mat,z in [('land','review',-.035),('water','pool',-.66)]:
        batch = Batch()
        batch.patch(mat, ground[name], -1.2, z)
        batch.finish('temporary_'+name, 'Review context')
        bpy.data.objects['xianlin_bld_duxia_01_temporary_'+name].rotation_euler.z = 0.
    return scene


def run(args):
    args.out.mkdir(exist_ok=False)
    scene = prepare(args.library, args.maps, args.context, args.width, args.samples)
    setup = interfaces(json.loads(args.plan.read_text()))
    camera = bpy.data.objects.new('Temporary view', bpy.data.cameras.new('Review'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.clip_start = .04
    camera.data.clip_end = 2200
    evening = bpy.data.collections.get('XL_Library_Dusk')
    active_mood = None
    for item in args.shots:
        mood, key = item.split(':') if ':' in item else ('day', item)
        if evening:
            active = evening.name in scene.collection.children
            if mood == 'dusk' and not active:
                scene.collection.children.link(evening)
            if mood != 'dusk' and active:
                scene.collection.children.unlink(evening)
        if key.startswith(('@','+')):
            track = 'walk.json' if key.startswith('@') else 'service.json'
            v = json.loads((args.library.parent / track).read_text())['frames'][int(key[1:])-1]
            size = [16,9]
        else:
            v = setup['cameras'][key]
            size = v.get('size', [3,2])
        camera.location = v['eye']
        q = (Vector(v['aim'])-camera.location).to_track_quat('-Z','Y').to_matrix()
        camera.rotation_euler = (q @ Matrix.Rotation(-v.get('roll_rad',0.),3,'Z')).to_euler()
        camera.data.lens = v['lens']
        camera.data.shift_x = v.get('shift_x',0.)
        camera.data.shift_y = v.get('shift_y',0.)
        scene.render.resolution_y = round(args.width*size[1]/size[0])
        if mood!=active_mood:
            light.select(scene, mood, args.ev)
            active_mood=mood
        image = args.out / (item.replace(':','-')+'.png')
        if image.exists():
            raise FileExistsError(image)
        scene.render.filepath = str(image.resolve())
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        row = dict(seconds=round(time.perf_counter()-start,2),EV=scene.view_settings.exposure,
                   mood=mood, width=args.width, samples=args.samples, camera=v)
        image.with_suffix('.json').write_text(json.dumps(row, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ('library','plan','context','maps','out'):
        cli.add_argument(field, type=Path)
    cli.add_argument('width',type=int)
    cli.add_argument('samples',type=int)
    cli.add_argument('shots',nargs='+')
    cli.add_argument('--ev',type=float)
    run(cli.parse_args())
