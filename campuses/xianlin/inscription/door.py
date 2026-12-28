"""Compare archive, canopy and vertical titles in two editions at the original building locations."""

import argparse
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plates import digest, studio

# Eye offset in units of the expected sign span. Local +Y points up the
# wall. A name on a narrow pier needs a portrait view and the full column.
SHOTS = {
    'humanities.blend': {
        'archive': ('xl_archive_sign', 6.0, 56.0, (0.28, -0.20, 1.82), 3.85, (-0.24, -0.43, -0.934)),
        'eaves': ('xl_archive_sign.001', 5.2, 52.0, (-0.27, -0.23, 1.69), 3.65, (0.37, -0.73, -0.837)),
    },
    'landmarks.blend': {
        'hall': ('xl_teach1_sign.001', 3.8, 50.0, (0.42, -0.48, 1.528), 0.57, (-0.572, -0.447, -0.701))
    },
}


def render(src, views, w, q, out):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    eye, sun = studio(scene)
    scene.render.threads = 1
    scene.cycles.samples = q
    scene.view_settings.view_transform = 'AgX'
    scene.render.image_settings.color_depth = '8'
    scene.view_settings.exposure = -0.23
    scene.view_settings.look = 'AgX - Medium High Contrast'
    result = {}
    for key, (name, width, lens, v, aspect, light) in views.items():
        ob = scene.objects[name]
        for coll in scene.collection.children:
            coll.hide_render = coll not in ob.users_collection
        # The mounting feet behind the letters affect their bounding box.
        # Aim at the original object datum instead.
        target = ob.location
        rot = ob.matrix_world.to_quaternion()
        eye.data.lens = lens
        eye.data.sensor_width = 36
        eye.location = target + rot @ Vector(v) * width
        eye.rotation_euler = (target - eye.location).to_track_quat('-Z', 'Y').to_euler()
        sun.rotation_euler = (rot @ Vector(light)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x = w if aspect > 1 else round(w * aspect)
        scene.render.resolution_y = w if aspect <= 1 else round(w / aspect)
        bpy.context.view_layer.update()
        outfile = (out / (key + '.png')).resolve()
        scene.render.filepath = str(outfile)
        bpy.ops.render.render(write_still=True)
        result[key] = dict(
            eye=[list(row) for row in eye.matrix_world],
            sun=[list(row) for row in sun.matrix_world],
            lens=eye.data.lens,
            size=list(bpy.data.images.load(str(outfile)).size),
            sha256=digest(outfile),
        )
        if result[key]['size'] != [scene.render.resolution_x, scene.render.resolution_y]:
            raise ValueError('Unexpected image size')
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ('original', 'mounted', 'audit', 'output'):
        cli.add_argument(k, type=Path)
    cli.add_argument('--edge', type=int, default=640)
    cli.add_argument('--samples', type=int, default=5)
    a = cli.parse_args()
    if a.edge < 320 or a.samples < 1:
        cli.error('Use a long edge >= 320 and a positive sample count')
    receipt = json.loads(a.audit.read_text())
    roles = [('before', a.original, 'source_sha256'), ('after', a.mounted, 'sha256')]
    for _, root, field in roles:
        for file in SHOTS:
            if digest(root / 'Libraries' / file) != receipt[file][field]:
                raise ValueError('Library differs from sign audit ' + file)
    a.output.mkdir()
    doc = {}
    for tag, root, _ in roles:
        point = a.output / tag
        point.mkdir()
        poses = {}
        for file, shots in SHOTS.items():
            poses.update(render(root / 'Libraries' / file, shots, a.edge, a.samples, point))
        doc[tag] = poses
    for k, x in doc['before'].items():
        y = doc['after'][k]
        if x['sha256'] == y['sha256'] or any(
            x[field] != y[field] for field in ('eye', 'sun', 'size', 'lens')
        ):
            raise ValueError('Review the lettering and camera ' + k)
    with (a.output / 'manifest.json').open('x') as stream:
        json.dump(dict(samples=a.samples, **doc), stream, indent=2)


if __name__ == '__main__':
    try:
        main()
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
