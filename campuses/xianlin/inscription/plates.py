"""Isolate each affected facade for old/new Cycles renders from the same eye."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'landmarks'))
from review import studio


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def render(src, signs, out, width, samples):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    eye, sun = studio(scene)
    scene.render.threads = 1
    scene.cycles.samples = samples
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 0.32)
    eye.data.lens = 58
    result = {}
    for key, info in signs.items():
        ob = scene.objects[f'xl_{key}_sign']
        for coll in scene.collection.children:
            coll.hide_render = coll not in ob.users_collection
        span = info['original_dims'][0]
        pose = ob.matrix_world.to_quaternion()
        target = ob.location
        eye.location = target + pose @ Vector((-0.19, -0.19, 1.91)) * span
        eye.rotation_euler = (target - eye.location).to_track_quat('-Z', 'Y').to_euler()
        sun.rotation_euler = (pose @ Vector((0.61, -0.68, -1))).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        path = (out / f'{key}.png').resolve()
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        result[key] = dict(
            camera=[list(r) for r in eye.matrix_world],
            sun=[list(r) for r in sun.matrix_world],
            lens=eye.data.lens,
            size=list(bpy.data.images.load(str(path)).size),
            sha256=digest(path),
        )
        if result[key]['size'] != [width, round(width * 0.32)]:
            raise ValueError('Unexpected image dimensions')
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('copies', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('originals', type=Path, nargs='*')
    cli.add_argument('--width', type=int, default=700)
    cli.add_argument('--samples', type=int, default=6)
    args = cli.parse_args()
    if args.width < 128 or args.samples < 1:
        cli.error('Expected image width >= 128 and positive sample count')
    rows = json.loads((args.copies / 'audit.json').read_text())
    models = dict(new=[args.copies / f'{k}.blend' for k in rows], old=args.originals)
    for variant, sources in models.items():
        if len(set(src.stem for src in sources)) != len(sources):
            raise ValueError('Duplicate source')
        for src in sources:
            key = 'source_sha256' if variant == 'old' else 'sha256'
            if src.stem not in rows or digest(src) != rows[src.stem][key]:
                raise ValueError('Source differs from the inscription audit: ' + src.name)
    args.out.mkdir(exist_ok=False)
    pairs = {}
    for variant, sources in models.items():
        folder = args.out / variant
        folder.mkdir()
        pairs[variant] = {}
        for src in sources:
            views = render(src, rows[src.stem]['signs'], folder, args.width, args.samples)
            pairs[variant].update(views)
    for name, previous in pairs['old'].items():
        current = pairs['new'][name]
        for field in ('lens', 'size', 'camera', 'sun'):
            if previous[field] != current[field]:
                raise ValueError(f'{name}: {field} changed between views')
        if current['sha256'] == previous['sha256']:
            raise ValueError(f'{name}: identical image, check facade visibility')
    with (args.out / 'stations.json').open('x') as f:
        json.dump(dict(samples=args.samples, **pairs), f, indent=2)


if __name__ == '__main__':
    main()
