"""Edit and light the east pavilion ornament in isolation, in metre units."""

from pathlib import Path
import argparse
import sys
import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinion

COLORS = {
    'brass': ((0.672, 0.442, 0.207), 0.715, 0.339),
    'brass_old': ((0.376, 0.247, 0.154), 0.76, 0.36),
    'bronze': ((0.099, 0.067, 0.042), 0.76, 0.412),
    'verdigris': ((0.061, 0.142, 0.127), 0.55, 0.48),
    'grit_cfc7b7': ((0.579, 0.513, 0.44), 0.0, 0.73),
    'grit_55545a': ((0.126, 0.117, 0.112), 0.0, 0.724),
}


def finish(name):
    colour, metal, rough = COLORS[name]
    m = bpy.data.materials.new('XXH · ' + name)
    m.use_nodes = True
    m.diffuse_color = (*colour, 1)
    tree = m.node_tree
    bsdf = tree.nodes.get('Principled BSDF')

    def node(kind, x, y):
        q = tree.nodes.new(kind)
        q.location = (x, y)
        return q

    def link(src, key, node, socket):
        tree.links.new(src.outputs[key], node.inputs[socket])

    coords = node('ShaderNodeTexCoord', -1100, 100)
    low = node('ShaderNodeTexNoise', -880, 270)
    low.inputs['Scale'].default_value = 28
    low.inputs['Detail'].default_value = 4
    link(coords, 'Object', low, 'Vector')
    grain = node('ShaderNodeTexNoise', -880, -100)
    grain.inputs['Scale'].default_value = 891
    link(coords, 'Object', grain, 'Vector')
    mix = node('ShaderNodeValToRGB', -610, 270)
    first, last = mix.color_ramp.elements
    first.position = 0.219
    last.position = 0.703
    first.color = (*((0.054, 0.108, 0.078) if metal else np.array(colour) * 0.65), 1)
    last.color = (*np.clip(np.array(colour) * 1.21, 0, 1), 1)
    value = mix.color_ramp.elements.new(0.409)
    value.color = (*colour, 1)
    link(low, 'Fac', mix, 'Fac')
    link(mix, 'Color', bsdf, 'Base Color')
    bsdf.inputs['Metallic'].default_value = metal
    bump = node('ShaderNodeBump', -193, -185)
    bump.inputs['Strength'].default_value = 0.243
    bump.inputs['Distance'].default_value = 0.000371
    link(grain, 'Fac', bump, 'Height')
    link(bump, 'Normal', bsdf, 'Normal')
    variation = node('ShaderNodeMapRange', -550, -157)
    variation.inputs['To Min'].default_value = rough - 0.094
    variation.inputs['To Max'].default_value = rough + 0.148
    link(grain, 'Fac', variation, 'Value')
    link(variation, 'Result', bsdf, 'Roughness')
    return m


def aim(obj, eye, target):
    obj.location = eye
    obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def assemble():
    v, f, names, n = pinion.casting()
    a, b, c = v[f].transpose(1, 0, 2)
    if np.linalg.norm(np.cross(b - a, c - a), axis=1).min() < 1e-12:
        raise ValueError('Degenerate triangles')
    me = bpy.data.meshes.new('XXH · wings / body / crown / lantern')
    me.from_pydata(v, [], f)
    me.update()
    if me.validate():
        raise ValueError('Unexpected repairs')
    used = sorted(set(names))
    for key in used:
        me.materials.append(finish(key))
    me.polygons.foreach_set('material_index', np.asarray([used.index(key) for key in names], dtype='i'))
    me.polygons.foreach_set('use_smooth', np.ones(len(f), dtype=bool))
    me.normals_split_custom_set_from_vertices(n)
    obj = bpy.data.objects.new('XL_Xiangxuehai_East_Crane', me)
    obj['subject'] = '南京大学仙林校区 · 香雪海园东亭'
    obj['reference'] = 'https://www.nju.edu.cn/info/3401/357501.htm'
    obj['accuracy'] = '开园短片 303 秒可见的轮廓与羽层。尺度为估算，梅枝浮雕为推断。'
    obj['seat_enu'] = [-622.8791, 590.7181, 4.572]
    obj['rotation_rad'] = 0.309
    return obj


def setup(width, samples, threads):
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
    sc.render.resolution_x = width
    sc.render.resolution_y = round(1.482 * width)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '16'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new('Dark blue fill')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.21, 0.247, 0.33, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.59
    sc.world = world

    def fixture(name, p, tint, power, size, width):
        light = bpy.data.lights.new(name, 'AREA')
        light.shape = 'RECTANGLE'
        light.color = tint
        light.energy = power
        light.size = size
        light.size_y = width
        lamp = bpy.data.objects.new(name, light)
        sc.collection.objects.link(lamp)
        aim(lamp, p, (0, 0, 0.714))

    fixture('Key', (-1.061, 1.341, 2.331), (1, 0.803, 0.641), 77, 1.11, 1.53)
    fixture('Edge', (1.016, -1.03, 1.491), (0.829, 0.915, 1), 97, 0.32, 1.41)
    fixture('Eye', (-0.981, -0.832, 1.332), (1, 0.843, 0.731), 24, 0.143, 1.17)
    # A matte cyc below the mounting plate.
    # Curve the floor behind all three views, including the profile.
    section = np.linspace(0.0, np.pi * 0.5, 27)
    r = np.r_[2.17 + 2.34 * np.sin(section), 4.51]
    z = np.r_[2.34 * (1 - np.cos(section)), 8.0] - 0.00021
    rings = pinion.circle(96)[None] * r[:, None, None] + (z[:, None] * [0, 0, 1])[:, None]
    index = np.arange(len(r) * 96).reshape(len(r), 96)
    near = index[:-1].ravel()
    edge = np.roll(index, -1, axis=1)[:-1].ravel()
    faces = np.column_stack([near, near + 96, edge + 96, edge]).tolist()
    cycle = bpy.data.meshes.new('Studio cyclorama')
    cycle.from_pydata(rings.reshape(-1, 3), [], [index[0].tolist()] + faces)
    cycle.update()
    cycle.polygons.foreach_set('use_smooth', np.ones(len(faces) + 1, dtype=bool))
    plinth = bpy.data.objects.new('Studio floor', cycle)
    sc.collection.objects.link(plinth)
    floor = bpy.data.materials.new('Slate')
    floor.use_nodes = True
    floor.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.048, 0.063, 0.092, 1)
    floor.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.881
    shadow = floor.node_tree.nodes['Principled BSDF']
    shadow.inputs['Emission Color'].default_value = (0.079, 0.124, 0.189, 1)
    shadow.inputs['Emission Strength'].default_value = 0.114
    plinth.data.materials.append(floor)
    for name, eye, target, lens in [
        ('Whole', (-1.07, 3.676, 1.741), (0, 0, 0.625), 90),
        ('Profile', (0.072, -3.71, 1.31), (0.0, 0.0, 0.901), 148),
        ('Back', (2.088, 2.6, 1.256), (0.0, 0.0, 0.913), 131),
    ]:
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.sensor_fit = 'VERTICAL'
        data.sensor_height = 36
        cam = bpy.data.objects.new(name, data)
        sc.collection.objects.link(cam)
        aim(cam, eye, target)
        if sc.camera is None:
            sc.camera = cam
    return sc


def frame_check(scene, asset):
    # Retain the whole decorative base in the first view. Both of the
    # narrower portraits include the bird and its feet, including the bill.
    co = np.empty(len(asset.data.vertices) * 3, dtype=np.float32)
    asset.data.vertices.foreach_get('co', co)
    points = co.reshape((-1, 3))
    graph = bpy.context.evaluated_depsgraph_get()
    for key in ('Whole', 'Profile', 'Back'):
        cam = scene.objects[key]
        matrix = cam.calc_matrix_camera(graph, x=scene.render.resolution_x, y=scene.render.resolution_y)
        select = points if key == 'Whole' else points[points[:, 2] >= 0.564]
        xyz = np.column_stack((select, np.ones(len(select))))
        clip = xyz @ np.array(matrix @ cam.matrix_world.inverted() @ asset.matrix_world).T
        if not np.isfinite(clip).all() or np.min(clip[:, 3]) <= 0:
            raise ValueError('Invalid camera depth at ' + key)
        extent = np.max(np.abs(clip[:, :2] / clip[:, 3:]), axis=0)
        if np.max(extent) > 0.97:
            raise ValueError(f'Leave room around the object at {key}: {extent}')
        print(key, 'NDC envelope', extent)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('directory', type=Path)
    ap.add_argument('--width', type=int, default=720)
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--render', action='store_true')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if min(a.samples, a.threads) < 1 or not 128 <= a.width <= 8192:
        raise ValueError('Check samples, width and positive thread count')
    root = a.directory.resolve()
    root.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = setup(a.width, a.samples, a.threads)
    obj = assemble()
    sc.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.context.view_layer.update()
    count = len(obj.data.polygons)
    print('Sculpture', len(obj.data.vertices), len(obj.data.polygons), tuple(obj.dimensions))
    sc.camera = bpy.data.objects['Whole']
    sc.render.filepath = '//Frames/Crane-'
    file = root / 'Crane.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False)
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    asset = bpy.data.objects['XL_Xiangxuehai_East_Crane']
    if len(asset.data.polygons) != count or asset.data.validate() or sc.camera.name != 'Whole':
        raise RuntimeError('Failed to reopen the editable casting')
    frame_check(sc, asset)
    if a.render:
        for key in ('Whole', 'Profile', 'Back'):
            sc.camera = bpy.data.objects[key]
            sc.render.filepath = str(root / (key + '.png'))
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
