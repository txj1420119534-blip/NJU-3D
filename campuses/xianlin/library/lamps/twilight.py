"""Render and, optionally, transfer an isolated earlier lakefront. Blender 4.5."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / 'campus')]
import bank
from model import Batch, collection, MATERIALS
from surface import finish
import light
import alignment
import studio


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def lake(z):
    finish('era_pool', '090907', 0.067, 0.0)
    m = MATERIALS['era_pool']
    tree = m.node_tree
    create = tree.nodes.new
    link = tree.links.new
    bs = tree.nodes['Principled BSDF']
    bs.inputs['IOR'].default_value = 1.334
    bs.inputs['Coat Weight'].default_value = 0.064
    bs.inputs['Coat Roughness'].default_value = 0.063
    bs.inputs['Coat IOR'].default_value = 1.334
    coord = create('ShaderNodeTexCoord')
    coord.location = (-1200, -300)
    by = create('ShaderNodeVectorMath')
    by.location = (-930, -300)
    by.operation = 'MULTIPLY'
    by.inputs[1].default_value = (0.526, 1.428, 1.0)
    link(coord.outputs['Object'], by.inputs[0])
    wave = create('ShaderNodeTexNoise')
    wave.location = (-650, -300)
    wave.inputs['Scale'].default_value = 7.71
    wave.inputs['Detail'].default_value = 1.73
    wave.inputs['Roughness'].default_value = 0.424
    wave.inputs['Distortion'].default_value = 0.233
    link(by.outputs[0], wave.inputs[0])
    n = create('ShaderNodeBump')
    n.location = (-366, -230)
    n.inputs['Strength'].default_value = 0.628
    n.inputs['Distance'].default_value = 0.00517
    link(wave.outputs[0], n.inputs['Height'])
    link(n.outputs[0], bs.inputs['Normal'])
    link(n.outputs[0], bs.inputs['Coat Normal'])
    g = Batch()
    g.box('era_pool', 0.0, 0.0, z - 0.5, 520.0, 560.0, 1.0)
    g.finish('twilight_lake', 'XL_Dusk_Quay')


def sky(scene):
    """A soft cool zenith, warm western horizon and long blue-grey fill."""
    world = bpy.data.worlds.new('Du Xia · after sunset')
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree

    def make(name, x, y):
        n = tree.nodes.new('ShaderNode' + name)
        n.location = (x, y)
        return n

    link = tree.links.new
    coord = make('TexCoord', -1440, 50)
    local = make('SeparateXYZ', -1220, 119)
    link(coord.outputs['Generated'], local.inputs[0])
    level = make('MapRange', -963, 266)
    level.inputs['From Min'].default_value = -0.034
    level.inputs['From Max'].default_value = 0.569
    link(local.outputs['Z'], level.inputs[0])

    def ramp(colors, y):
        rgb = make('ValToRGB', -645, y)
        rb = rgb.color_ramp
        rb.interpolation = 'EASE'
        for i, (weight, colour) in enumerate(colors):
            stop = rb.elements[i] if i < 2 else rb.elements.new(weight)
            stop.position = weight
            stop.color = (*colour, 1.0)
        link(level.outputs[0], rgb.inputs[0])
        return rgb.outputs[0]

    high = ramp([(0, (0.737, 0.63, 0.657)), (1, (0.112, 0.154, 0.413)), (0.35, (0.231, 0.293, 0.582))], 356)
    low = ramp(
        [
            (0, (3.798, 2.959, 2.205)),
            (1, (0.169, 0.248, 0.517)),
            (0.315, (1.602, 1.266, 1.009)),
            (0.662, (0.486, 0.51, 0.875)),
        ],
        64,
    )
    facing = make('VectorMath', -1180, -356)
    facing.operation = 'DOT_PRODUCT'
    facing.inputs[1].default_value = (-0.998, -0.336, 0.0)
    link(coord.outputs['Generated'], facing.inputs[0])
    k = make('MapRange', -934, -316)
    k.interpolation_type = 'SMOOTHERSTEP'
    k.inputs[1].default_value = -0.45
    k.inputs[2].default_value = 1.02
    link(facing.outputs['Value'], k.inputs[0])
    rgb = make('MixRGB', -302, 135)
    link(k.outputs[0], rgb.inputs[0])
    link(high, rgb.inputs[1])
    link(low, rgb.inputs[2])
    bg = tree.nodes['Background']
    bg.inputs[1].default_value = 0.804
    link(rgb.outputs[0], bg.inputs['Color'])
    world.mist_settings.start = 12.0
    world.mist_settings.depth = 890.0
    world.mist_settings.falloff = 'LINEAR'


def interior(scene):
    scene.collection.children.unlink(bpy.data.collections['XL_Library_Sun'])
    # Broad, fading light towards the south elevation. The low camera
    # can see under the canopy. No assumption about the date or lux.
    fill = bpy.data.lights.new('Sky band · south', 'SUN')
    fill.energy = 0.842
    fill.angle = 0.387
    fill.color = (1.0, 0.768, 0.579)
    rim = bpy.data.objects.new(fill.name, fill)
    scene.collection.objects.link(rim)
    rim.rotation_euler = Vector((0.19, -0.959, 0.14)).to_track_quat('Z', 'Y').to_euler()
    # A second low energy lobe in the east simulates skylight from
    # across the lake. Keep a visible separation between the steel
    # pilasters and glass in the return of the main reading room.
    bounce = bpy.data.lights.new('Sky band · east', 'SUN')
    bounce.energy = 0.619
    bounce.angle = 0.792
    bounce.color = (1.0, 0.914, 1.0)
    bank_light = bpy.data.objects.new(bounce.name, bounce)
    scene.collection.objects.link(bank_light)
    bank_light.rotation_euler = Vector((0.957, 0.201, 0.341)).to_track_quat('Z', 'Y').to_euler()
    evening = bpy.data.collections['XL_Library_Dusk']
    if evening.name not in scene.collection.children:
        scene.collection.children.link(evening)
    for ob in evening.objects:
        if ob.type == 'LIGHT':
            ob.data.energy *= 0.298 if 'window' not in ob.name else 0.317
            # The occupied west reading bays show through the fins. In the
            # curved east return only two distinct strips reach full output.
            # Keep the portico independently warm throughout this study.
            if ob.name.startswith('xl_dx_twilight_soffit') and ob.location.x > 0:
                ob.data.energy *= 2.276 if 4.9 < ob.location.z < 15.6 else 0.232
                ob.data.color = (1.0, 0.931, 0.819)
                continue
            if ob.name.startswith(('xl_dx_twilight_reading', 'xl_dx_twilight_window')):
                ob.data.energy *= 1.778 if ob.location.x < -8 else 1.442
                ob.data.color = (0.83, 0.92, 1.0)
            if any(x in ob.name for x in ('portico', 'soffit', 'reveal', 'entrance', 'threshold')):
                ob.data.color = (1.0, 0.579, 0.156)
                ob.data.energy *= 3.485
                if ob.location.x < -10:
                    ob.data.color = (0.79, 0.854, 0.947)
                    ob.data.energy *= 0.614
    for ob in bpy.data.collections['XL_Library_Lamps'].objects:
        if ob.type == 'LIGHT' and ob.name.startswith(('xl_dx_portico', 'xl_dx_atrium')):
            ob.data.color = (1.0, 0.754, 0.371)
        if ob.type == 'LIGHT' and ob.name.startswith('xl_dx_window'):
            ob.data.energy *= 2.015 if ob.location.x < 0 else 0.621
            ob.data.color = (1.0, 0.834, 0.642)
    for m in bpy.data.materials:
        if m.name.startswith('xianlin_mat_duxia_') and m.use_nodes:
            node = m.node_tree.nodes.get('Principled BSDF')
            if m.name.endswith('_window_01'):
                # Increase the twilight reflection in the tall reading bays
                # while preserving the angle and shadow terms of the shader.
                opening = m.node_tree.nodes['Mix Shader'].inputs[0].links[0].from_node
                factor = opening.inputs[0].links[0].from_node
                if opening.operation != 'MAXIMUM' or factor.operation != 'MULTIPLY_ADD':
                    raise ValueError('Unexpected window surface')
                factor.inputs[2].default_value = 0.795
                node.inputs['Roughness'].default_value = 0.134
            if node and node.inputs['Emission Strength'].default_value > 2:
                node.inputs['Emission Strength'].default_value *= 0.61
                if 'strip' in m.name:
                    node.inputs['Emission Color'].default_value = (0.93, 0.886, 0.714, 1.0)


def verify(scene, document):
    camera = scene.camera
    control = document['controls']
    bpy.context.view_layer.update()
    pix = []
    for point in control['world']:
        p = world_to_camera_view(scene, camera, Vector(point))
        if p.z < 0.01:
            raise ValueError('Control behind camera')
        pix.append([1500 * p.x, 999 * (1.0 - p.y)])
    error = float(np.abs(np.array(pix) - control['screen']).max())
    if error > 0.003:
        raise ValueError(('Check camera transfer in native format', error))
    stage = bpy.data.collections['XL_Dusk_Quay']
    objects = [o for o in stage.objects if o.type == 'MESH']
    lights = [o for o in stage.objects if o.type == 'LIGHT']
    meshes = {m.data for m in objects}
    count = 0
    for m in meshes:
        area = np.empty(len(m.loop_triangles), 'f')
        m.loop_triangles.foreach_get('area', area)
        if area.min() < 1.0e-11 or not np.isfinite(area).all() or 'UV0' not in m.uv_layers:
            raise ValueError(('Check object', m.name))
        count += len(area)
    if len(lights) != 9 or len([x for x in objects if 'old_light' in x.name]) != 9:
        raise ValueError('Expected nine fixtures')
    return dict(
        transfer_px=error,
        objects=len(objects),
        meshes=len(meshes),
        lights=len(lights),
        triangles=count,
        expanded=sum(len(o.data.loop_triangles) for o in objects),
    )


def build(src, doc):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    if 'XL_Dusk_Quay' in bpy.data.collections or 'XL_Library_Dusk' not in bpy.data.collections:
        raise ValueError('Use the prepared standalone dense library')
    interior(scene)
    sky(scene)
    bank.palette()
    bank.stonework(doc)
    bank.lanterns(doc)
    bank.plant(doc)
    lake(doc['parameters'][11])
    scene.camera = studio.camera(collection('XL_Dusk_Quay'), 'StudyEvening', **doc['camera'])
    scene.camera.data.clip_start = 0.033
    scene.camera.data.clip_end = 1900.0
    scene.render.engine = 'CYCLES'
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 999
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.443
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.sample_clamp_indirect = 9.0
    scene.cycles.use_denoising = True
    scene.cycles.seed = 831
    scene.cycles.device = 'CPU'
    scene['study'] = 'Independent early shoreline conjecture. Not the present campus. ' + doc['source']
    light.compositor(scene)
    scene.node_tree.nodes['Air'].inputs[2].default_value = (0.361, 0.354, 0.462, 1.0)
    if 'AirDepth' in scene.node_tree.nodes:
        scene.node_tree.nodes['AirDepth'].inputs[1].default_value = 1740.0
    return scene


def main(args):
    args.out.mkdir(exist_ok=False)
    started = time.monotonic()
    table = json.loads(args.survey.read_text())
    digest = sha(args.source)
    scene = build(args.source, table)
    if args.inscription:
        sys.path.insert(0, str(HERE.parent / 'interchange'))
        from handoff import plaque

        title = plaque(args.inscription, scene.collection)
        for m in title.data.materials:
            node = m.node_tree.nodes['Principled BSDF']
            node.inputs['Roughness'].default_value = 0.311
            node.inputs['Emission Color'].default_value = (1.0, 0.832, 0.691, 1.0)
            node.inputs['Emission Strength'].default_value = 0.029
    checks = verify(scene, table)
    print('Test geometry', checks, flush=True)
    result = dict(controls=table['residual'], source=digest, survey=sha(args.survey), registration=checks)
    if args.inscription:
        result['title'] = dict(source=sha(args.inscription), triangles=len(title.data.loop_triangles))
    if args.save:
        target = args.out / 'Twilight.blend'
        if bpy.data.libraries or any(i.source == 'FILE' and not i.packed_file for i in bpy.data.images):
            raise ValueError('Expected a self-contained library')
        scene.cycles.samples = 48
        scene.render.filepath = '//Review/'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(target.resolve()), compress=True, copy=True, check_existing=True
        )
        bpy.ops.wm.open_mainfile(filepath=str(target.resolve()), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        if checks != verify(scene, table) or digest != sha(args.source):
            raise ValueError('Reopen changed the image geometry')
        if args.inscription:
            title = scene.objects.get('XL_DuXia_Title')
            if title is None or len(title.data.loop_triangles) != result['title']['triangles']:
                raise ValueError('The restored title is missing')
        result['scene'] = sha(target)
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(999 * args.width / 1500)
    scene.cycles.samples = args.samples
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = args.threads
    shot = args.out / 'Twilight.png'
    scene.render.filepath = str(shot.resolve())
    scene.render.use_persistent_data = False
    render = time.monotonic()
    bpy.ops.render.render(write_still=True)
    # The isolated project remains in the library frame. A gallery
    # receipt points to the equivalent camera on the assembled campus.
    station = alignment.camera(table['camera'])
    result.update(
        view='Twilight',
        eye=station['eye'],
        aim=station['aim'],
        local_camera=table['camera'],
        mood='historic evening',
        frame=scene.frame_current,
        lens=scene.camera.data.lens,
        aspect=1500 / 999,
        ev=scene.view_settings.exposure,
        seconds=time.monotonic() - render,
        sha256=sha(shot),
        width=args.width,
        height=scene.render.resolution_y,
        samples=args.samples,
        render_seconds=time.monotonic() - render,
        elapsed=time.monotonic() - started,
    )
    with (args.out / 'Twilight.json').open('x') as stream:
        json.dump(result, stream, indent=2)
    print('Dusk', result, flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('source', 'survey', 'out'):
        p.add_argument(arg, type=Path)
    p.add_argument('--width', type=int, default=750)
    p.add_argument('--samples', type=int, default=6)
    p.add_argument('--threads', type=int, default=2)
    p.add_argument('--inscription', type=Path, help='Local, registered DuXiaInscription.npz')
    p.add_argument('--save', action='store_true')
    args = p.parse_args()
    if args.width < 256 or min(args.samples, args.threads) < 1:
        p.error('Check output dimensions and sampling')
    try:
        main(args)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
