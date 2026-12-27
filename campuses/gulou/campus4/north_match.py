"""Fit the independent NJU autumn view and check its projection from Blender.

The input image is never distributed. Nominal roof landmarks in metres come
from study/roofs.py; the star tips are checked against the actual mesh.
The camera exists only during this test. No .blend is written.
"""
import argparse
import json
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

W, H = 1530, 860
URL = 'https://www.nju.edu.cn/__local/1/F2/B8/7D2602A368E28553CDDAC8ACE8A_DE0F5CB7_366DE.jpg'
PHOTO_SHA = '8e016994b91a47d8358e537a13ce81ae0856d24ecec53149f45380a9a76d8f9f'

# Pixel coordinates are estimates from the full photograph, y downwards.
# Eaves are straight in this region. Their ordinate is measured at x = 432 / 1094 px.
CONTROL = {
    'hall_w': (-28.05, 0, 18.915, 257, 440),
    'hall_e': (28.05, 0, 18.915, 1263, 436),
    'crown': (0, -6.69, 32.225, 761, 158),
    'hip_w': (-6.35, -13.04, 26.512, 619, 215),
    'hip_e': (6.35, -13.04, 26.512, 905, 217),
}
EAVES = ((432, 573), (1094, 570))
HOLDOUT = {
    'star_top': (0, -9.522, 29.16, 761, 190),
    'star_w': (-1.312*sin(2*pi/5), -9.522, 27.848+1.312*cos(2*pi/5), 735, 208),
    'star_e': (1.312*sin(2*pi/5), -9.522, 27.848+1.312*cos(2*pi/5), 789, 209),
    'cross_w': (-2.614, -6.69, 30.364, 693, 200),
    'cross_e': (2.614, -6.69, 30.364, 828, 200),
}
N = len(CONTROL)
ROWS = CONTROL | HOLDOUT
LANDMARKS = np.array(list(ROWS.values()))
XYZ = np.vstack((LANDMARKS[:, :3], [(-24, -11.4, 10.862), (24, -11.4, 10.862)]))


def project(params):
    x, y, z, yaw, pitch, roll, lens = params
    right = np.array([cos(yaw), -sin(yaw), 0.])
    forward = np.array([sin(yaw)*cos(pitch), cos(yaw)*cos(pitch), sin(pitch)])
    up = np.cross(right, forward)
    offset = XYZ - [x, y, z]
    uv = offset @ np.stack([right, up]).T / (offset @ forward)[:, None]
    u, v = (uv*lens*W/36).T
    return np.stack([W/2+u*cos(roll)-v*sin(roll), H/2-u*sin(roll)-v*cos(roll)], axis=1)


def residual(params):
    uv = project(params)
    y = np.interp(np.array(EAVES)[:, 0], uv[-2:, 0], uv[-2:, 1])
    return np.r_[(uv[:N]-LANDMARKS[:N, 3:]).ravel(), y-np.array(EAVES)[:, 1]]


def fit(dest):
    from scipy.optimize import least_squares

    result = least_squares(residual, [0, -59, 4, 0, .24, 0, 24], loss='soft_l1', f_scale=3,
                           bounds=([-15, -120, 0, -.35, 0, -.2, 12], [15, -25, 25, .35, .6, .2, 80]))
    if not result.success:
        raise ValueError(result.message)
    uv = project(result.x)[:-2]
    delta = uv - LANDMARKS[:, 3:]
    errors = dict(zip(ROWS, delta.round(4).tolist()))
    report = dict(url=URL, sha256=PHOTO_SHA, size=[W, H], control=CONTROL,
                  eaves_y=EAVES, holdout=HOLDOUT, camera=result.x.tolist(),
                  error_xy_px=errors, prediction_px=dict(zip(ROWS, uv.round(4).tolist())),
                  fit_rms_per_coordinate_px=round(float(np.sqrt(np.mean(result.fun**2))), 4),
                  star_rms_per_point_px=round(float(np.sqrt(np.mean(np.sum(delta[N:N+3]**2, axis=1)))), 4),
                  cross_span_px=round(float(uv[-1, 0]-uv[-2, 0]), 4))
    dest.mkdir(exist_ok=False, parents=True)
    (dest/'fit.json').write_text(json.dumps(report, indent=2)+'\n')
    print(report)


def render(dest, source, width, samples):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'campus'))
    import shoot

    scene = shoot.load(source)
    if 'gulou_bld_north_portal_04' not in scene.objects:
        raise ValueError('Expected a campus-04 North library')
    pose = json.loads((dest/'fit.json').read_text())['camera']
    x, y, z, yaw, pitch, roll, lens = pose
    name = 'north_autumn_04'
    optics = bpy.data.cameras.new(name)
    optics.lens, optics.sensor_fit, optics.sensor_width = lens, 'HORIZONTAL', 36.
    camera = bpy.data.objects.new(name, optics)
    camera.location = x, y, z
    look = Vector((sin(yaw)*cos(pitch), cos(yaw)*cos(pitch), sin(pitch)))
    camera.rotation_euler = (look.to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(-roll, 3, 'Z')).to_euler()
    camera['aspect'] = W/H
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = W, H
    bpy.context.view_layer.update()

    def project_pixel(xyz):
        point = world_to_camera_view(scene, camera, Vector(xyz))
        return [point.x*W, (1-point.y)*H]

    error = np.max(np.abs([project_pixel(p) for p in XYZ] - project(pose)))
    star = scene.objects['gulou_bld_north_01_towerroof_s_red']
    verts = np.array([star.matrix_world @ v.co for v in star.data.vertices])
    mismatch = max(np.min(np.linalg.norm(verts-p, axis=1)) for p in XYZ[N:N+3])
    if error > .002 or mismatch > .0001:
        raise ValueError((error, mismatch))
    camera['max_projection_error_px'] = float(error)
    check = dict(projection_discrepancy_px=float(error), max_star_vertex_distance_m=float(mismatch))
    for obj in ('gulou_bld_north_portal_04', 'gulou_bld_north_hall_04'):
        mesh = scene.objects[obj].data
        tiny = sum(p.area < 1e-10 for p in mesh.polygons)
        if tiny or not mesh.uv_layers.get('UV0') or len(mesh.uv_layers['UV0'].data) != len(mesh.loops):
            raise ValueError(obj)
        check[obj] = dict(uv0_loops=len(mesh.loops), zero_area_faces=tiny, polygons=len(mesh.polygons))
    with (dest/'mesh.json').open('x') as stream:
        json.dump(check, stream, indent=2)
        stream.write('\n')
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.cycles.use_denoising = True
    # Keep the ivy and the actual roofline. Remove foreground proxy trees for inspection.
    for ob in bpy.data.collections['Landscape'].objects:
        if ob.name.startswith(('Garden_Tree_', 'Garden_Belt_', 'Garden_Column_', 'Garden_Border_')):
            ob.hide_render = True
    shoot.render(scene, dest, name, width, samples)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--render', type=Path, metavar='NORTH_BLEND')
    parser.add_argument('--width', type=int, default=765)
    parser.add_argument('--samples', type=int, default=4)
    args = parser.parse_args()
    if args.render:
        render(args.directory, args.render, args.width, args.samples)
    else:
        fit(args.directory)
