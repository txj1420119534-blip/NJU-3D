"""Photograph the standalone gate GLBs after a clean glTF import.

The contact rig fits to the Xianlin threshold and stone datums. Each shot
uses the same neutral matte receiver and two broad cards with a side sun.
No external textures or reference images, no fonts, no campus backdrop.
"""

import argparse
import hashlib
import json
from math import radians
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'campus'))
import tablets

# Eye and sight line in gate-local metres. Horizontal FOV given by 36 mm
# sensor width and the focal length. Positive side for the inward lintel.
SHOTS = {
    'South': {
        'Row': ((-26.4, -15.5, 5.86), (-9.85, -0.58, 0.8), 38.5, 2.24),
        'Lip': ((9.16, -2.06, 1.022), (9.868, -1.214, 1.46), 70, 1.78),
    },
    'West': {
        'Portal': ((-11.2, -18.55, 3.62), (-0.76, 0, 4.28), 42, 1.44),
        'University': ((0.3, -10.01, 6.63), (0, -0.959, 7.25), 54, 2.89),
        'Central': ((0, 10.21, 7.23), (0.05, 1.01, 7.28), 53, 3.0),
    },
}


def shots():
    for i in range(len(tablets.BASE)):
        x = (i - 1.5) * tablets.PITCH
        y = tablets.FRONT + 1.274 * tablets.TILT
        SHOTS['South']['Stone' + str(i + 1)] = (
            (x, y - 3.87, 1.274 + 3.87 * tablets.TILT),
            (x, y, 1.274),
            61.0,
            1.0,
        )
    return SHOTS


def toward(obj, start, end):
    obj.location = start
    obj.rotation_euler = (Vector(end) - Vector(start)).to_track_quat('-Z', 'Y').to_euler()


def studio(scene, samples, threads):
    def put(block):
        obj = bpy.data.objects.new(block.name, block)
        scene.collection.objects.link(obj)
        return obj

    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = threads
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.seed = 1027
    scene.cycles.max_bounces = 5
    scene.cycles.sample_clamp_indirect = 4.0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.look = 'None'

    world = bpy.data.worlds.new('North light')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs['Color'].default_value = (0.51, 0.682, 1, 1)
    sky.inputs['Strength'].default_value = 0.461
    scene.world = world
    bpy.ops.mesh.primitive_plane_add(size=5000, location=(0, 0, 0.01))
    mat = bpy.data.materials.new('Neutral projection surface')
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (0.226, 0.195, 0.177, 1)
    shader.inputs['Roughness'].default_value = 0.7
    bpy.context.object.data.materials.append(mat)

    scene.camera = put(bpy.data.cameras.new('Plate camera'))
    scene.camera.data.sensor_fit = 'HORIZONTAL'
    scene.camera.data.clip_start = 0.005
    scene.camera.data.clip_end = 2000
    sun = put(bpy.data.lights.new('Lateral sun', 'SUN'))
    sun.data.energy = 3.83
    sun.data.color = (1.0, 0.84, 0.697)
    sun.data.angle = radians(2.0)
    tall = put(bpy.data.lights.new('Vertical sky', 'AREA'))
    tall.data.shape = 'RECTANGLE'
    tall.data.size, tall.data.size_y = 1.88, 4.7
    tall.data.energy = 85
    tall.data.color = (1, 0.961, 0.844)
    arc = put(bpy.data.lights.new('Skylight', 'AREA'))
    arc.data.shape = 'RECTANGLE'
    arc.data.size, arc.data.size_y = 5.0, 1.235
    arc.data.energy = 122
    arc.data.color = (0.871, 0.942, 1.0)
    return sun, tall, arc


def signature(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def photograph(a):
    views = shots()[a.gate]
    keys = list(views) if not a.select else a.select
    if len(set(keys)) != len(keys) or not set(keys).issubset(views):
        raise ValueError(list(views))
    if not (32 <= a.width <= 8192 and 1 <= a.samples <= 4096 and 1 <= a.threads <= 128):
        raise ValueError('Review the output budget')
    a.dest.mkdir(parents=True, exist_ok=True)
    path = a.folder / (a.gate + '.glb')
    report = a.dest / (a.gate + '.json')
    if report.exists() or any((a.dest / (k + '.png')).exists() for k in keys):
        raise FileExistsError('Use new destinations')
    title = json.loads(path.with_suffix('.json').read_bytes())
    if signature(path) != title['sha256']:
        raise ValueError('Wrong version')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    done = bpy.ops.import_scene.gltf(
        filepath=str(path.resolve()), merge_vertices=False, import_shading='NORMALS'
    )
    if done != {'FINISHED'} or set(o.name for o in scene.objects) != {title['root']} | {
        'xl_' + k for k in title['meshes']
    }:
        raise ValueError('Unexpected contents')
    sun, tall, arc = studio(scene, a.samples, a.threads)
    saved = {}
    for key in keys:
        start = time.monotonic()
        eye, target, lens, ratio = views[key]
        scene.render.resolution_x = a.width
        scene.render.resolution_y = round(a.width / ratio)
        scene.camera.data.lens = lens
        toward(scene.camera, eye, target)
        side = -1 if eye[1] < 0 else 1
        add = Vector(target)
        if key in ('Row', 'Portal'):
            # Wide plates use the common rig high and far enough to
            # cover the entire elevation. No bright card on one character.
            reach = 5.6 if key == 'Row' else 3.15
            add.x = 0.0
        else:
            reach = 1.0
        tall.data.size, tall.data.size_y = reach * 1.88, reach * 4.7
        arc.data.size, arc.data.size_y = reach * 5.0, reach * 1.235
        tall.data.energy = 85 * reach
        arc.data.energy = 122 * reach
        toward(sun, add + Vector((8 * side, 3.29 * side, 3.4)), add)
        toward(tall, add + reach * Vector((2.36 * side, 3.75 * side, 0.08)), add)
        toward(arc, add + reach * Vector((0, 2.23 * side, 3.18)), add)
        out = a.dest / (key + '.png')
        scene.render.filepath = str(out.resolve())
        if bpy.ops.render.render(write_still=True) != {'FINISHED'}:
            raise ValueError(key)
        saved[key] = dict(
            eye=eye,
            target=target,
            lens=lens,
            size=[a.width, scene.render.resolution_y],
            sha256=signature(out),
            seconds=time.monotonic() - start,
        )
    with report.open('x') as h:
        json.dump(
            dict(sha256=title['sha256'], blender=bpy.app.version_string, shots=saved, samples=a.samples),
            h,
            indent=2,
        )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('dest', type=Path)
    p.add_argument('gate', choices=SHOTS)
    p.add_argument('--select', nargs='+')
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--samples', type=int, default=12)
    p.add_argument('--threads', type=int, default=2)
    photograph(p.parse_args())
