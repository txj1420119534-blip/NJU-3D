"""Check the actual air gap behind both signs and photograph the two wall returns."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'landmarks'))
from review import studio


def sha(src):
    with src.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def gap(ob, scene, graph):
    matrix = ob.matrix_world.copy()
    forward = matrix.to_3x3().col[2].normalized()
    gaps = []
    receivers = set()
    for tri in ob.data.loop_triangles:
        pts = [ob.data.vertices[i].co for i in tri.vertices]
        if not all(abs(p.z + 0.018) < 1e-5 for p in pts):
            continue
        # Start just outside the back cap. A decoration can lie at a panel
        # seam, where the joint is slightly proud of the stone surface.
        start = matrix @ (sum(pts, Vector()) / 3.0)
        ok, hit, norm, _, surface, _ = scene.ray_cast(
            graph, start - 0.0001 * forward, -forward, distance=0.06
        )
        if not ok or norm.dot(forward) < 0.99 or surface == ob:
            raise ValueError(('Missing support', ob.name, start[:], ok, surface))
        receivers.add(surface.name)
        gaps.append((start - hit).dot(forward) * 1000.0)
    if not gaps or min(gaps) < 0.5 or max(gaps) > 12.1:
        raise ValueError((ob.name, len(gaps), min(gaps, default=None), max(gaps, default=None)))
    return dict(rays=len(gaps), support=sorted(receivers), min_mm=min(gaps), max_mm=max(gaps))


def shoot(src, audit, dest, size, samples):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    eye, sun = studio(scene)
    scene.render.threads = 1
    scene.cycles.samples = samples
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    eye.data.lens = 61
    eye.data.sensor_fit = 'HORIZONTAL'
    sun.data.angle = 0.022
    objects = {k: scene.objects[v['name']] for k, v in audit.items()}
    for col in scene.collection.children:
        col.hide_render = col not in objects['north'].users_collection
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    result = {k: gap(o, scene, graph) for k, o in objects.items()}
    shots = {}
    for wall, anchor in [('north', 'north'), ('east', 'east2')]:
        ob = objects[anchor]
        pose = ob.matrix_world.to_quaternion()
        if wall == 'north':
            xy = (size, round(size * 0.31))
            offset = (-4.3, -3.9, 17.2)
        else:
            xy = (round(size * 0.571), size)
            offset = (-3.67, -2.2, 4.92)
        scene.render.resolution_x, scene.render.resolution_y = xy
        if ob.get('plate_text'):
            mids = ob.location - pose @ Vector(audit[anchor]['shift'])
        else:
            mids = ob.location.copy()
        target = mids + pose @ (Vector((-0.05, 0.06, 0)) if wall == 'north' else Vector((0.32, 0.15, 0)))
        # Round away sub-micron drift in the recomputed old mount position.
        target = Vector([round(x, 4) for x in target])
        eye.location = target + pose @ Vector(offset)
        eye.rotation_euler = (target - eye.location).to_track_quat('-Z', 'Y').to_euler()
        sun.rotation_euler = (pose @ Vector((1.17, -0.92, -0.84))).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        path = dest / (wall + '.png')
        scene.render.filepath = str(path.resolve())
        bpy.ops.render.render(write_still=True)
        shots[wall] = dict(
            camera=[list(r) for r in eye.matrix_world],
            sun=[list(r) for r in sun.matrix_world],
            lens=eye.data.lens,
            frame=list(bpy.data.images.load(str(path.resolve())).size),
            sha256=sha(path),
        )
        if shots[wall]['frame'] != list(xy):
            raise ValueError('Output size incorrect')
    return dict(gap=result, views=shots)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('before', 'after', 'audit', 'out'):
        cli.add_argument(arg, type=Path)
    cli.add_argument('--size', type=int, default=1440)
    cli.add_argument('--samples', type=int, default=16)
    args = cli.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    audit = json.loads((args.audit / 'audit.json').read_bytes())['landmarks.blend']
    result = dict(samples=args.samples)
    for which, key in (('after', 'sha256'), ('before', 'source_sha256')):
        src = getattr(args, which) / 'Libraries/landmarks.blend'
        if sha(src) != audit[key]:
            raise ValueError('Wrong library')
        target = args.out / which
        target.mkdir(exist_ok=False, parents=True)
        result[which] = shoot(src, audit['signs'], target, args.size, args.samples)
        if sha(src) != audit[key]:
            raise ValueError('Changed library')
    for label, old in result['before']['views'].items():
        new = result['after']['views'][label]
        if (
            any(old[k] != new[k] for k in ('camera', 'sun', 'lens', 'frame'))
            or old['sha256'] == new['sha256']
        ):
            raise ValueError('Check the paired photographs')
    with (args.out / 'mount.json').open('x') as f:
        json.dump(result, f, indent=2)
    print('Reopened two files, verified paired views and supports', result['after']['gap'])


if __name__ == '__main__':
    try:
        main()
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
