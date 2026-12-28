"""Reproject a facade into the two observation windows, accounting for off-axis crops."""

from mathutils import Matrix, Vector
import bpy
from rebuild import datum, GROUP
from review import studio
from stamp import sha


def station(eye, origin, row, scene, edge):
    w, h, cx, cy = row['screen']
    xyz = Matrix(row['basis']).transposed() @ Matrix.Diagonal(Vector((1.0, -1.0, -1.0)))
    location = origin @ Vector(row['eye'])
    eye.matrix_world = Matrix.Translation(location) @ (origin.to_3x3() @ xyz).to_4x4()
    cam = eye.data
    cam.type = 'PERSP'
    cam.sensor_fit = 'HORIZONTAL'
    cam.sensor_width = 36
    cam.lens = 36 * row['f'] / w
    cam.shift_x = 0.5 - cx / w
    cam.shift_y = (cy - 0.5 * h) / w
    scene.render.resolution_x = round(edge * w / max(w, h))
    scene.render.resolution_y = round(edge * h / max(w, h))


def paint(scene, rig, out, edge, samples, exposure=-0.15):
    origin = datum(scene)
    eye, sun = studio(scene)
    scene.render.threads = 1
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 5
    scene.cycles.transparent_max_bounces = 12
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = exposure
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.image_settings.color_depth = '8'
    for c in scene.collection.children:
        c.hide_render = c.name != GROUP
    sky = next(n for n in scene.world.node_tree.nodes if n.type == 'TEX_SKY')
    sky.sun_elevation = 0.923
    sky.sun_intensity = 0.044
    sky.sun_rotation = 2.2
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.245
    sun.data.energy = 5.7
    sun.data.angle = 0.015
    sun.rotation_euler = (
        (origin.to_3x3() @ Vector((-0.685, 0.92, -1.75))).to_track_quat('-Z', 'Y').to_euler()
    )
    facts = {}
    for key, row in rig.items():
        station(eye, origin, row, scene, edge)
        bpy.context.view_layer.update()
        print('Camera', key, list(eye.location), eye.data.lens, flush=True)
        scene.render.filepath = str((out / f'{key}.png').resolve())
        values = dict(
            camera=dict(
                projection=[eye.data.lens, eye.data.shift_x, eye.data.shift_y],
                size=[scene.render.resolution_x, scene.render.resolution_y],
                pose=[list(r) for r in eye.matrix_world],
            ),
            sun=[list(r) for r in sun.matrix_world],
        )
        bpy.ops.render.render(write_still=True)
        path = out / (key + '.png')
        image = bpy.data.images.load(str(path.resolve()))
        if list(image.size) != values['camera']['size']:
            raise ValueError('Image dimensions differ from the station')
        values['sha256'] = sha(path)
        facts[key] = values
    return facts
