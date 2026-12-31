"""Create an editable Cycles reference board and a packed material library.

Run with bpy 4.5 after verifying the scans with layers.py. This file does not
read a campus project. Its raking lights illuminate the coatings in isolation.
"""

import argparse
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metric
import nodes


# Twelve samples on the first board and ten on the second.
# The keys are also the CC0 finish groups in the editable scene.
CHIPS = {
    'Wood': ('胡桃木', '5e3725', 0),
    'Lacquer': ('朱漆', '792b26', 0.08),
    'Bronze': ('铸铜', 'bc8546', 0.89),
    'Louvres': ('遮阳翼片', '9aa3a8', 0.82),
    'Gate': ('校门石墙', '777d84', 0),
    'Brickwork': ('砖墙', '905344', 0),
    'Lime': ('灰泥', 'd8cdb4', 0),
    'Terrazzo': ('磨石', '4d575a', 0.08),
    'Covers': ('书衣', '963449', 0),
    'Fabric': ('粗亚麻', '466266', 0),
    'Hide': ('皮面', '763f21', 0),
    'Gold': ('贴金', 'ffd25d', 0.96),
    'Brushed': ('拉丝金属', 'adb7bd', 0.74),
    'Ground': ('石铺地', '868484', 0),
    'Stone': ('细面石', '8b8174', 0),
    'Plinth': ('石基', '737179', 0),
    'Terracotta': ('陶板', '994e3a', 0),
    'Tablet': ('校名石面', '636570', 0),
    'Bitumen': ('柏油', '343436', 0),
    'Paper': ('纸', 'decea7', 0),
    'Linoleum': ('弹性地材', '847256', 0.02),
    'Facade': ('饰面板', '787c82', 0.03),
}


def colour(value):
    def convert(s):
        v = int(s, 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return tuple(convert(value[i : i + 2]) for i in (0, 2, 4)) + (1.0,)


def substrate(name, tint, metal=0.0, rough=0.59):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = colour(tint)
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = mat.diffuse_color
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    return mat


def look(obj, target=(0, 0, 0)):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, loc, size, watts, rgb, target=(0, 0, 0)):
    src = bpy.data.lights.new(name, 'AREA')
    src.shape = 'RECTANGLE'
    src.energy = watts
    src.size, src.size_y = size
    src.color = rgb
    obj = bpy.data.objects.new(name, src)
    obj.location = loc
    look(obj, target)
    bpy.context.scene.collection.objects.link(obj)


def tile(i, material, cols):
    # A plane and a rolled shoulder on the right. Keep arc length on UV,
    # so brushed highlights can turn without a change in texture density.
    points = [(-0.209, 0.0, 0.0), (0.15, 0.0, 0.359)]
    radius = 0.059
    for j in range(1, 33):
        theta = 0.5 * math.pi * j / 32
        points.append(
            (
                0.15 + radius * math.sin(theta),
                radius * (1 - math.cos(theta)),
                0.359 + radius * theta,
            )
        )
    points += [(0.209, 0.068, 0.461), (-0.209, 0.068, 0.879)]
    count = len(points)
    vertices = [(x, y, z) for z in (-0.142, 0.142) for x, y, _ in points]
    faces = []
    for a in range(count):
        b = (a + 1) % count
        faces.append((a, b, b + count, a + count))
    faces.extend([tuple(reversed(range(count))), tuple(range(count, 2 * count))])
    name = material.name
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    if mesh.validate():
        raise ValueError('Invalid chip ' + name)
    obj = bpy.data.objects.new(name, mesh)
    row, column = divmod(i, cols)
    obj.location = ((column - (cols - 1) / 2) * 0.448, 0, ((1 if cols == 4 else 0.5) - row) * 0.316)
    bpy.context.scene.collection.objects.link(obj)
    uv = mesh.uv_layers.new(name=metric.METRES)
    for f in mesh.polygons:
        f.use_smooth = f.index < 34
        for j in f.loop_indices:
            k = mesh.loops[j].vertex_index
            x, y, z = vertices[k]
            u = points[k % count][2] + i * 0.061
            if f.index == count - 1 and k % count == 0:
                u += 0.947
            uv.data[j].uv = (u, z + i * 0.092) if f.index < count else (x, y)
    bevel = obj.modifiers.new('3 mm', 'BEVEL')
    bevel.width = 0.003
    bevel.segments = 5
    bevel.limit_method = 'ANGLE'
    bevel.angle_limit = math.radians(29)
    bevel.harden_normals = True
    return obj


def board(scene, materials, width=2400, columns=4, *, imported=()):
    bpy.context.window.scene = scene
    world = bpy.data.worlds.new('Studio')
    world.use_nodes = True
    world.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.092, 0.113, 0.145, 1)
    scene.world = world
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 1350
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.sample_clamp_indirect = 7
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * (9 / 16 if columns == 4 else 5 / 16))
    chips = list(imported) or [tile(i, mat, columns) for i, mat in enumerate(materials)]
    first = chips[0]
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0.137, 0))
    slab = bpy.context.object
    slab.name = 'Backplate'
    slab.scale = (1.37, 0.05, 0.8)
    slab.data.materials.append(substrate('Backdrop', '22272b', rough=0.91))
    bpy.ops.object.camera_add(location=(0.075, -3.3, 0.318))
    cam = bpy.context.object
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 1.89 if columns == 4 else 2.32
    look(cam)
    scene.camera = cam
    light('Linen', (-1.2, -0.742, 1.38), (1.61, 0.76), 83, (1, 0.905, 0.797))
    light('Strip', (1.65, -1.1, 0.19), (0.36, 2.12), 54, (0.777, 0.872, 1.0))
    light('Bounce', (-0.71, -2.38, -1.68), (2.92, 0.81), 19, (1, 0.93, 0.84))
    light('Edge', (-0.41, -0.149, 1.129), (2.92, 0.15), 21, (1, 0.882, 0.753))
    bpy.ops.object.select_all(action='DESELECT')
    first.select_set(True)
    bpy.context.view_layer.objects.active = first
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.region_3d.view_perspective = 'CAMERA'
            space.overlay.show_overlays = False
            space.shading.color_type = 'MATERIAL'
    scene.use_fake_user = True
    bpy.context.view_layer.update()
    return chips


def display(folder, width):
    if CHIPS.keys() != nodes.RECIPES.keys():
        raise ValueError('Studio palette has diverged')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio = bpy.context.scene
    studio.name = '仙林  /  01   Detail'
    others = bpy.data.scenes.new('仙林  /  02   Building')
    images = nodes.load(folder)
    roles = {}
    for i, (role, (title, rgb, metal)) in enumerate(CHIPS.items()):
        mat = substrate(f'XL · {i + 1:02d} {title}  {role}', rgb, metal, nodes.RECIPES[role].rough)
        mat.asset_mark()
        mat.asset_data.description = f'仙林 · {title} / {role}   |   UV 「{metric.METRES}」  1 m'
        for tag in ('Xianlin', 'CC0 textures', role):
            mat.asset_data.tags.new(tag)
        mat.use_fake_user = True
        roles[mat] = role
    nodes.apply(roles, images)
    detail = board(studio, list(roles)[:12], width)
    campus = board(others, list(roles)[12:], width, 5)
    bpy.context.window.scene = studio
    text = bpy.data.texts.new('Start · 先读我.txt')
    text.write(
        '仙林  /  材质试样\n\n切换 01 和 02 场景查看全部 22 件弧边试样，可在着色器编辑器调色、调整起伏和粗糙度。\n'
        '22 种表面可在材质下拉菜单或资产浏览器中选取。\n'
        '移植时请保留名为 XL · Metres 的 UV 层，每米对应一个 UV 单位。\n'
        '这是材质试样库。建筑上还会叠加原有基底、雕刻、湿膜或植被透光。\n'
        '署名与来源见 Xianlin · Surfaces.txt。\n'
    )

    return [(studio, detail, 'Surfaces'), (others, campus, 'Architecture')]


def sample(scene, chips, dst, samples, threads):
    """Use the actual Cycles exposure for each asset-browser chip.

    Preview data is a byte copy of the display-referred RGB in the board,
    bounded by the half-pitch to avoid including the adjacent materials.
    """
    bpy.context.window.scene = scene
    r = scene.render
    r.threads_mode = 'FIXED'
    r.threads = threads
    scene.cycles.samples = samples
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'
    r.filepath = str(dst)
    if bpy.ops.render.render(write_still=True) != {'FINISHED'}:
        raise RuntimeError('Failed board render')
    r.filepath = '//' + dst.name
    photo = bpy.data.images.load(str(dst), check_existing=False)
    photo.colorspace_settings.name = 'Non-Color'
    w, h = photo.size
    data = np.empty((h, w, 4), dtype='f')
    photo.pixels.foreach_get(data.ravel())
    bpy.data.images.remove(photo)
    scale = w / scene.camera.data.ortho_scale
    pw = min(256, round(0.431 * scale))
    ph = round(pw * 0.305 / 0.431)
    stamped = {}
    for item in chips:
        u, v, _ = world_to_camera_view(scene, scene.camera, item.location + Vector((0, 0.029, 0)))
        x = np.floor(u * w + np.linspace(-0.215, 0.215, pw) * scale).astype(int)
        y = np.floor(v * h + np.linspace(-0.152, 0.152, ph) * scale).astype(int)
        if min(x) < 0 or max(x) >= w or min(y) < 0 or max(y) >= h:
            raise ValueError('Check framing of ' + item.name)
        rgb = np.round(data[y[:, None], x[None, :]] * 255).astype('u1')
        if rgb[:, :, 3].min() != 255 or rgb[:, :, :3].std() < 1:
            raise ValueError('Blank preview ' + item.name)
        mat = item.active_material
        icon = mat.preview_ensure()
        icon.image_size = (pw, ph)
        # RGBA bytes are stored as one native int per pixel.
        icon.image_pixels = rgb.copy(order='C').view(np.int32).ravel().tolist()
        stamped[mat.name] = rgb.tobytes()
    return stamped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--width', type=int, default=1920)
    p.add_argument('--samples', type=int, default=48)
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--check-only', action='store_true', help='Skip the two renders and preview icons')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if not (320 <= a.width <= 8192 and 1 <= a.samples <= 4096 and 1 <= a.threads <= 256):
        p.error('Invalid render settings')
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=False)
    dst = a.out / 'Surfaces.blend'
    boards = display(a.folder, a.width)
    pixels = {}
    if not a.check_only:
        for scene, chips, key in boards:
            pixels.update(sample(scene, chips, a.out / (key + '.png'), a.samples, a.threads))
    bpy.context.window.scene = boards[0][0]
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), relative_remap=False, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dst), use_scripts=False, load_ui=False)
    mats = [m for m in bpy.data.materials if m.asset_data]
    roles = {m.get('xl_finish') for m in mats}
    if (
        roles != CHIPS.keys()
        or bpy.data.libraries
        or len(bpy.data.scenes) != 2
        or not bpy.context.scene.name.endswith('Detail')
    ):
        raise ValueError('Missing board, asset or external library')
    if not a.check_only:
        for mat in mats:
            if np.array(mat.preview.image_pixels, dtype=np.int32).tobytes() != pixels[mat.name]:
                raise ValueError('Changed asset preview ' + mat.name)
    print(len(roles), 'assets,', len(pixels), 'icons,', nodes.check(), 'verified maps', flush=True)


if __name__ == '__main__':
    main()
