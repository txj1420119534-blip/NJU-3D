"""Read the saved Blender geometry and transfer the measured cameras.

Run with .venv-bpy. Only new reports and optional study pictures are written.
The camera test checks numerical conventions, not the quality of resection.
"""
from pathlib import Path
import argparse
import json
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT/'landmarks'), str(ROOT/'campus')]
from review import studio
from studio import camera
import mass


def inspect(scene):
    group = scene.collection.children['xl_hero_conference']
    if group['ids'] != 'w350502475,w388029846':
        raise ValueError('Conference IDs changed')
    ob = group.objects['xl_conference_conference']
    vertices = np.empty((len(ob.data.vertices),3), np.float32)
    ob.data.vertices.foreach_get('co',vertices.ravel())
    a = np.asarray(ob.matrix_world)
    world = vertices @ a[:3,:3].T + a[:3,3]
    c, s = np.cos(mass.YAW), np.sin(mass.YAW)
    local = (world-[*mass.ANCHOR,0]) @ [[c,-s,0],[s,c,0],[0,0,1]]
    anchors = mass.marks()
    edition = scene.get('xl_conference','film')
    if edition == 'film':
        anchors = mass.previous()
    closest = {}
    for k,p in anchors.items():
        d = np.linalg.norm(local-p, axis=1)
        i = np.argmin(d)
        closest[k] = dict(point_m=local[i].tolist(), distance_m=float(d[i]))
    signs = []
    for obj in group.objects:
        if 'label' in obj:
            signs.append(dict(label=obj['label'], center=list(obj.location),
                              z_rotation=obj.rotation_euler.z))
    result = dict(edition=edition, targets=closest, signs=signs, objects=len(group.objects),
                  triangles=sum(len(m.loop_triangles) for m in {v.data for v in group.objects}))
    if edition != 'film':
        if max(row['distance_m'] for row in closest.values()) > .002:
            raise ValueError(closest)
        labels = [r['label'].replace('\n','') for r in signs]
        if sorted(labels) != sorted(['南大国际会议中心']*2+[
                '南京大学美术馆','会议中心','会议中心入口','星云楼']):
            raise ValueError(labels)
    return result


def compare(a, b, dst):
    sys.path.insert(0,str(ROOT/'teaching'))
    from guard import record
    previous, current = map(record, (a,b))
    if previous.keys() != current.keys():
        raise ValueError('Landmark collection sets differ')
    changed = sorted(k for k in current if previous[k] != current[k])
    with dst.open('x') as stream:
        json.dump(dict(changed=changed,before=previous,after=current), stream, indent=1)
    if changed != ['xl_hero_conference']:
        raise ValueError(changed)
    print('Changed', changed)


def verify(args):
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    result = inspect(scene)
    report = json.loads((args.calibration/'report.json').read_text(encoding='utf8'))
    probes = json.loads((args.calibration/'probes.json').read_text(encoding='utf8'))
    cameras = json.loads((args.calibration/'cameras.json').read_text(encoding='utf8'))
    for group in scene.collection.children:
        group.hide_render = group.name != 'xl_hero_conference'
    _,sun = studio(scene)
    scene.view_settings.exposure = .37
    scene.render.threads = 1
    scene.cycles.samples = args.samples
    result.update(width=args.width, samples=args.samples, cameras={})
    args.destination.mkdir(parents=True, exist_ok=False)
    if not set(args.render) <= cameras.keys():
        raise KeyError(set(args.render)-cameras.keys())
    for name,cam in cameras.items():
        for key in ('eye','aim'):
            cam[key][2] -= report['pad_z_m']
        scene.camera = camera(scene.collection,name,**cam)
        if name == 'EastAir02':
            w,h = report['air_crop_size']
        else:
            w,h = report['fixed_views'][name]['size']
        scene.render.resolution_x,scene.render.resolution_y = w,h
        bpy.context.view_layer.update()
        difference = []
        for xyz,pixel in probes[name]:
            xyz[2] -= report['pad_z_m']
            u,v,z = world_to_camera_view(scene,scene.camera,Vector(xyz))
            if z <= 0:
                raise ValueError(name)
            difference.append(np.array([u*w,(1.-v)*h])-pixel)
        maximum = float(np.max(np.abs(difference)))
        if maximum > .05:
            raise ValueError(('Camera transfer mismatch',name,maximum))
        result['cameras'][name] = dict(max_component_px=maximum,
                                      count=len(difference),rendered=name in args.render)
        if name in args.render:
            sun_ray = (1.65,1.06,-2.36) if name in ('WestStep','Xingyun2025') else (-1.52,1.13,-2.58)
            sun.rotation_euler = Vector(sun_ray).to_track_quat('-Z','Y').to_euler()
            scene.render.resolution_x = args.width
            scene.render.resolution_y = round(args.width*h/w)
            scene.render.filepath = str((args.destination/(name+'.png')).resolve())
            bpy.ops.render.render(write_still=True)
    with (args.destination/'verified.json').open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=1)
    print(result['edition'],result['triangles'],result['cameras'])
    if args.compare:
        compare(args.compare,args.source,args.destination/'groups.json')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('calibration',type=Path)
    p.add_argument('destination',type=Path)
    p.add_argument('--width',type=int,default=700)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--render',nargs='+',default=[])
    p.add_argument('--compare',type=Path)
    verify(p.parse_args())
