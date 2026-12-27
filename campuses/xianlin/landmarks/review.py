"""Read-only Cycles modelling plates. The grey-green studio ground is temporary."""
from pathlib import Path
from math import cos, sin
import bpy
from mathutils import Vector
import json
import time
import sys

CAMERAS = {
    'pan': ('pan', (-117, 11.9, 2.1), (-59, 11, 6.6), 35),
    'zhu': ('zhu', (-108, -7.6, 2.3), (-48, 0, 7.6), 36),
    'kunshan': ('kunshan', (-74.5, 35.8, 2.05), (-22, 10, 6.8), 30),
    'changzhou': ('changzhou', (-59, -44.67, 2.04), (-34, -6, 7.95), 22),
    'east': ('pan', (-193, 145, 87), (-24, 86, 3), 29),
    'south_east': ('pan', (0, -192, 119), (41, 46, 3), 36),
    'gym': ('gym', (187, -11, 43), (18, 11, 11.4), 41),
    'gym_roof': ('gym', (-4, -123, 61), (8, 6, 8), 39),
    'gym_entry': ('gym', (116, -14, 26), (23, 2, 15), 37),
    'classes': ('teach1', (18, -52, 17), (12, -27, 14), 44),
    'dorm_roof': ('res01', (7, -205, 83), (-3, -22, 6.8), 51),
    'wing': ('res01', (-22, -71.4, 13), (-17, -53, 11.2), 42),
    'arena': ('gym', (128, -75, 10.5), (31, -11, 10), 30),
    'court': ('gym', (-11, -23, 7), (0, 3, 5.2), 26),
    'teach1': ('teach1', (78, -101.2, 27.7), (0, -5.2, 10.1), 38),
    'gatecourt': ('teach1', (-33.03, -57.42, 1.85), (-21, -25, 8.85), 23),
    'link': ('teach1', (-49.47, 41.04, 2.13), (-28, 48, 6.63), 20),
    'zuo': ('south', (-43, 56, 2.13), (-62.8, 31, 8.1), 21),
    'yifu': ('south', (-41.73, 52.06, 2.1), (-19, 18, 9.28), 19),
    'entry': ('res02', (-63.22, 26.57, 1.81), (-41, 23, 4.63), 22),
    'teach': ('teach2', (-63, 116, 23.4), (0, 0, 9.6), 37),
    'pair': ('teach2', (-199, -31, 96), (12, -39, 3), 33),
    'ramp': ('teach2', (3, 65, 2.8), (11, 24, 9), 24),
    'res12': ('res12', (-53, -87, 28), (0, 4, 10.33), 28),
    'res15': ('res15', (41, -54, 21), (0, 4, 10.33), 33),
    'north': ('dining11', (106, -251, 53), (23, 59, 21), 32),
    'court24': ('res24', (2, -98, 16), (0, -17, 11), 29),
    'res26': ('res26_27', (-145, -83, 54), (0, -6, 5), 29),
    'tower': ('res16', (52, -73, 20), (0, 0, 30), 21),
    'hall11': ('dining11', (68, 4, 3), (25, 3, 9), 21),
    'market': ('dining11', (18, -125, 18), (1, 0, 11), 39),
    'dining89': ('dining89', (33, -83, 41), (0, -10, 9), 32),
    'dining10': ('dining10', (54, -84, 57), (0, 0, 9), 29),
    'res': ('res02', (-61.4, -138, 35), (-50, -5, 9), 30),
    'street': ('res02', (-60.6, -46, 1.75), (-58, 34, 8), 25),
    'balconies': ('res02', (-24, -83, 12.6), (-6, -53, 10.3), 38),
    'weihua': ('weihua', (65, -32, 28), (-56, 0, 4.5), 39),
    'track2': ('track2', (58, -62, 34), (-59, 1, 5), 37),
    'hotel': ('conference', (206, -81, 44), (52, -4, 17.7), 46),
    'hotel_grid': ('conference', (105, -2.7, 22), (69, -1.7, 19), 49),
    'hotel_street': ('conference', (132, -96, 2.6), (48, -8, 14), 34),
    'star_side': ('conference', (-122, -36, 2.11), (-64, .93, 9.97), 38),
    'star': ('conference', (-111, -21, 2.57), (-66, 4, 9.27), 26),
    'hotel_court': ('conference', (-36, -87, 39), (31, -10, 22), 26),
    'suite': ('conference', (62.23, -14.56, 15.21), (67.6, -14.59, 14.84), 24),
    'eastgate': ('conference', (236, -93, 61), (10, -28, 10.34), 31),
    'admin': ('admin', (-7, -72, 5.08), (2, 0, 19), 31),
    'south': ('south', (17, -143, 55), (-21, -9, 11), 28),
    'dining': ('dining', (56.17, -11.85, 2.2), (31, -6.7, 6.13), 20),
    'pool': ('pool', (7, -88, 9), (0, 0, 7), 26),
    'pool_facade': ('pool', (-7, -64, 3), (-12, -16, 4), 28),
    'pool_inside': ('pool', (-18, 2, 2.63), (16, 9, 2.3), 23),
    'sports2end': ('sports2', (118, 10, 3.04), (41, 2, 7.2), 47),
    'sports2': ('sports2', (53, -111, 18), (0, 0, 6.8), 35),
    'office': ('office', (-2, -73, 3), (-2, -9, 10.8), 28),
}


def studio(scene):
    s = scene
    s.render.engine = 'CYCLES'
    s.render.use_persistent_data = True
    s.render.threads_mode = 'FIXED'
    s.render.threads = 2
    s.render.image_settings.file_format = 'PNG'
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 3
    s.cycles.transparent_max_bounces = 10
    s.render.resolution_percentage = 100
    s.world = bpy.data.worlds.new('Temporary review sky')
    s.world.use_nodes = True
    tree = s.world.node_tree
    sky = tree.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'NISHITA'
    sky.sun_elevation = .71
    sky.sun_rotation = 2.82
    sky.sun_intensity = .18
    tree.links.new(sky.outputs[0], tree.nodes.get('Background').inputs['Color'])
    tree.nodes.get('Background').inputs['Strength'].default_value = .14
    sun = bpy.data.lights.new('Temporary sun', 'SUN')
    sun.energy = 3.7
    sun.angle = .084
    sun.color = (1, .92, .8)
    light = bpy.data.objects.new('Sun', sun)
    s.collection.objects.link(light)
    bpy.ops.mesh.primitive_plane_add(size=5100, location=(0, 0, -.015))
    m = bpy.data.materials.new('Review ground')
    m.use_nodes = True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.16, .181, .14, 1)
    bpy.context.object.data.materials.append(m)
    cam = bpy.data.cameras.new('Study')
    cam.clip_start = .06
    cam.clip_end = 2800
    eye = bpy.data.objects.new('Camera', cam)
    s.collection.objects.link(eye)
    s.camera = eye
    return eye, light


def run(src, index, dest, width, samples, names):
    dest.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    rows = {row['key']: row for row in json.loads(index.read_text())['groups']}
    eye, lamp = studio(scene)
    scene.render.resolution_x, scene.render.resolution_y = width, round(width*.66667)
    scene.cycles.samples = samples
    for key in names:
        path = dest/(key+'.png')
        if path.exists():
            raise FileExistsError(path)
        dusk = key.startswith('dusk_')
        key = key.removeprefix('dusk_')
        sky = next(node for node in scene.world.node_tree.nodes if node.type == 'TEX_SKY')
        sky.sun_elevation = .063 if dusk else .71
        sky.sun_intensity = .12 if dusk else .18
        sky.sun_rotation = 1.39 if dusk else 2.82
        scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .235 if dusk else .14
        lamp.data.energy = .56 if dusk else 3.7
        lamp.data.color = (1, .55, .32) if dusk else (1, .92, .8)
        k, origin, target, lens = CAMERAS[key]
        row = rows[k]
        a, b = row['anchor']
        yaw = row['yaw']
        def point(x, y, z):
            return Vector((a+x*cos(yaw)-y*sin(yaw), b+x*sin(yaw)+y*cos(yaw), z))
        eye.location = point(*origin)
        delta = point(*target)-eye.location
        eye.rotation_euler = delta.to_track_quat('-Z', 'Y').to_euler()
        lamp.rotation_euler = Vector((.36*delta.x+.71*delta.y, .36*delta.y-.71*delta.x,
                                      (-.136 if dusk else -.69)*delta.length)).to_track_quat('-Z', 'Y').to_euler()
        scene.view_settings.exposure = (1.3 if key in ('court', 'suite', 'pool_inside') else 0)+.47*dusk
        eye.data.lens = lens
        scene.render.filepath = str(path.resolve())
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        print('View', key, round(time.monotonic()-start, 3), flush=True)


if __name__ == '__main__':
    src, index, dest, width, samples, *names = sys.argv[1:]
    run(Path(src), Path(index), Path(dest), int(width), int(samples), names)
