"""Reopen one landmark library and compare its physical gym roof edges to gym.py.

Usage with Blender's Python:
    .venv-bpy/bin/python -I campuses/xianlin/registration/gym_check.py \
        build/gym-poses/report.json build/base/landmarks.blend build/roof-check.json
"""
from pathlib import Path
import argparse
import json

import bpy
import numpy as np


def vertices(obj, material, z):
    mesh = obj.data
    index = mesh.materials.find('xl_mat_hero_'+material+'_01')
    if index < 0:
        raise KeyError(material)
    ids = sorted({i for p in mesh.polygons if p.material_index == index for i in p.vertices})
    world = np.array([obj.matrix_world @ mesh.vertices[i].co for i in ids])
    points = world[abs(world[:,2]-z) < .002]
    if not len(points):
        raise ValueError((material,z))
    return points


def check(report, source):
    data = json.loads(report.read_text(encoding='utf8'))
    origin = np.asarray(data['plate_anchor'])
    angle = data['plate_yaw_rad']
    c,s = np.cos(angle),np.sin(angle)
    basis = np.array([[c,-s],[s,c]])
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    edition = scene.get('xl_gym', 'film')
    group = scene.collection.children['xl_hero_gym']
    obj = group.objects['xl_gym_gym']
    if group['ids'] != 'w99814425,w187971155,w187971157,w448965349':
        raise ValueError('Unexpected inventory')
    hall = vertices(obj, 'aluminium', 20.10+.082*1.4/1.42)
    lobby = vertices(obj, 'zinc', 9.63) if edition == 'Survey 01' else vertices(obj,'steel',9.43)
    rows = {}
    for name, pts in (('hall',hall),('lobby',lobby)):
        # Horizontal nearest vertex, not assumed semantic corner correspondence.
        xy = (pts[:,:2]-origin) @ basis
        tags = (['gymSW','gymNW','gymNE','gymSE'] if name == 'hall'
                else ['return','junction','outer','wall'])
        wanted = np.array([data['points'][k]['local'] for k in tags])
        distances = np.linalg.norm(xy[None,:,:]-wanted[:,None,:2],axis=2)
        matched = np.argmin(distances,axis=1)
        diff = np.column_stack([xy[matched],pts[matched,2]])-wanted
        rows[name] = dict(marks=tags, closest_vertex_delta_xyz=diff.tolist(),
                          vertices=len(pts), xy_rms_m=float(np.sqrt(np.mean(np.sum(diff[:,:2]**2,axis=1)))),
                          max_abs_height_m=float(abs(diff[:,2]).max()))
        print(name, rows[name]['xy_rms_m'])
    sign = group.objects['xl_gym_sign']
    if sign['label'] != '方肇周体育馆':
        raise ValueError('Wrong sign')
    plaque = dict(location=list(sign.location), size=list(sign.dimensions))
    return dict(edition=edition, plaque=plaque, roofs=rows)


CROPS = {'GymVR': ('GymVR',500,2080,2700,1280),
         'Gym2010': ('Gym2010',0,280,3648,1824),
         'Lobby': ('GymVR',790,2240,790,550)}


def render(report, destination, crop, width, samples):
    """Optional fixed-camera studio rendering. Do not save the opened scene."""
    import sys
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    root = Path(__file__).resolve().parent.parent
    sys.path[:0] = [str(root/'landmarks'), str(root/'campus')]
    from review import studio
    from studio import camera

    key,x,y,w,h = CROPS[crop]
    data = json.loads(report.read_text(encoding='utf8'))
    config = json.loads(report.with_name('cameras.json').read_text(encoding='utf8'))[key]
    points = json.loads(report.with_name('projection.json').read_text(encoding='utf8'))[key]
    raw_w,raw_h = data['photo_fit'][key]['size']
    config['shift'] = [.5-(raw_w/2-x)/w, (raw_h/2-y-h/2)/w]
    config['lens'] *= raw_w/w
    config['aspect'] = w/h
    config['eye'][2] -= data['pad_z_m']
    config['aim'][2] -= data['pad_z_m']

    scene = bpy.context.scene
    for group in scene.collection.children:
        group.hide_render = group.name != 'xl_hero_gym'
    _,sun = studio(scene)
    sun.rotation_euler = Vector((-1.67,-1.12,-2.55)).to_track_quat('-Z','Y').to_euler()
    scene.view_settings.exposure = .1
    scene.render.threads = 1
    scene.cycles.samples = samples
    scene.camera = camera(scene.collection, key, **config)
    scene.render.resolution_x,scene.render.resolution_y = w,h
    bpy.context.view_layer.update()
    err = []
    for xyz,screen in points:
        xyz[2] -= data['pad_z_m']
        u,v,z = world_to_camera_view(scene, scene.camera, Vector(xyz))
        if z <= 0:
            raise ValueError('Point behind camera')
        err.append(np.array([u*w+x,(1.-v)*h+y])-screen)
    maximum = float(np.max(np.abs(err)))
    if maximum > .05:
        raise ValueError(('Camera transfer error',maximum))
    scene.render.resolution_x,scene.render.resolution_y = width, round(width*h/w)
    path = destination.with_suffix('.png')
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    scene.render.filepath = str(path.resolve())
    bpy.ops.render.render(write_still=True)
    return dict(crop=crop, samples=samples, width_px=width,
                transfer_max_px=maximum, points=len(points))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('library', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--render', choices=CROPS)
    parser.add_argument('--width', default=810, type=int)
    parser.add_argument('--samples', default=5, type=int)
    params = parser.parse_args()
    if params.destination.exists() or params.destination.is_symlink():
        raise FileExistsError(params.destination)
    if params.destination.suffix != '.json':
        parser.error('Expected a JSON destination')
    result = check(params.report, params.library)
    if params.render:
        result['render'] = render(params.report, params.destination, params.render,
                                  params.width, params.samples)
    with params.destination.open('x', encoding='utf8') as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False, indent=1)
    if result['edition'] == 'Survey 01':
        for roof in result['roofs'].values():
            if roof['xy_rms_m'] > .65 or roof['max_abs_height_m'] > .75:
                raise ValueError('Review gym survey geometry')
