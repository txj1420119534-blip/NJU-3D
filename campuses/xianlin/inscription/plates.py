"""Isolate each affected facade for old/new Cycles renders from the same eye."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'landmarks'))
from review import studio


def render(src, signs, out, distance_scale=1.):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    eye, sun = studio(scene)
    scene.render.threads = 1
    scene.cycles.samples = 6
    scene.render.resolution_x = 700
    scene.render.resolution_y = 224
    eye.data.lens = 58
    for key, info in signs.items():
        ob = scene.objects[f'xl_{key}_sign']
        for coll in scene.collection.children:
            coll.hide_render = coll not in ob.users_collection
        width = info['original_dims'][0]
        pose = ob.matrix_world.to_quaternion()
        target = ob.location
        eye.location = target + pose @ Vector((-.19, -.19, 1.91))*width*distance_scale
        eye.rotation_euler = (target-eye.location).to_track_quat('-Z', 'Y').to_euler()
        sun.rotation_euler = (pose @ Vector((.61, -.68, -1))).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str((out / f'{key}.png').resolve())
        bpy.ops.render.render(write_still=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('copies', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('originals', type=Path, nargs='*')
    args = cli.parse_args()
    args.out.mkdir(exist_ok=False)
    rows = json.loads((args.copies / 'audit.json').read_text())
    for variant, sources in (('new', [args.copies / f'{k}.blend' for k in rows]),
                             ('old', args.originals)):
        folder = args.out / variant
        folder.mkdir()
        for src in sources:
            render(src, rows[src.stem]['signs'], folder)


if __name__ == '__main__':
    main()
