"""Two auxiliary NJU archive photo comparisons, without changing the blend.

Reproject ten manually identified landmarks per frame with the physical
camera. Original article https://dawww.nju.edu.cn/info/1201/10651.htm .
These are in-sample residuals of an approximate fit to the exterior.
They cannot independently determine scale, crop or real camera metadata.
"""
import argparse
import json
from math import sin, cos
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from shoot import load, render

# Photo, raster height, eye in new metres, focal length on 36 mm horizontal
# sensor, elevation and horizontal rotation from west (radians). Pose fits
# used soft-L1 reprojection, 5 px scale, bounds 20-125 mm, and <= 2.2 m
# eye height on the entry photograph. This second fit hits both upper limits.
# Each control lists a point on the 01 working grid and its image estimate.
TAKES = {
    'west_photo_east': ('a00.png',635,(45.46881,.4571,9.48901),21.9383,.038889,.002297,[
        (11.48,-2.75,0,487,514),(11.48,2.75,0,573,514),
        (11.54,-2.86,5.644,486,430),(11.54,2.86,5.644,574,430),
        (0,-24.01,19.809,217,226),(0,24.01,19.809,841,225),
        (-3.84,-8.48,24.539,435,178),(-3.84,8.48,24.539,622,176),
        (11.54,29.79,11.695,1033,325),(11.54,0,10.41,530,347)]),
    'west_photo_entry': ('a10.png',721,(58.67928,-.58736,2.2),125.,.009078,.011504,[
        (11.48,-2.75,0,351,564),(11.48,2.75,0,734,564),
        (11.54,-2.845,5.341,345,196),(11.54,2.845,5.341,741,196),
        (11.06,-1.14,4.187,464,278),(11.06,1.14,4.187,619,278),
        (11.06,-.95,2.97,474,358),(11.06,.95,2.97,609,358),
        (9.98,-2.21,6.77,392,102),(9.98,2.21,6.77,690,102)])}


def fit(scene, key):
    source,h,eye,lens,pitch,yaw,points = TAKES[key]
    camera = bpy.data.cameras.new(key)
    camera.lens, camera.sensor_fit = lens, 'HORIZONTAL'
    ob = bpy.data.objects.new(key,camera)
    bpy.data.collections['05 West rig'].objects.link(ob)
    ob.location = eye
    direction = Vector((-cos(pitch)*cos(yaw),cos(pitch)*sin(yaw),sin(pitch)))
    ob.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
    ob['aspect'] = 1080/h
    scene.render.resolution_x,scene.render.resolution_y = 1080,h
    bpy.context.view_layer.update()
    dxdy = []
    for x,y,z,u,v in points:
        screen = world_to_camera_view(scene,ob,Vector((x,y,z))*scene['conversion'])
        dxdy.append((round(1080*screen.x-u,3),round(h*(1-screen.y)-v,3)))
    errors = [(x*x+y*y)**.5 for x,y in dxdy]
    return dict(source=source,image_px=[1080,h],dxdy_px=dxdy,
                rms_px=round((sum(x*x for x in errors)/len(errors))**.5,3),max_px=round(max(errors),3))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blend',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--width',type=int,default=720)
    parser.add_argument('--samples',type=int,default=4)
    args = parser.parse_args()
    scene = load(args.blend)
    if scene.get('revision')!='gulou_bld_west_02':
        raise ValueError('Expected West Building revision 02')
    args.out.mkdir(parents=True,exist_ok=True)
    data = {key:fit(scene,key) for key in TAKES}
    with (args.out/'west-registration.json').open('x') as out:
        json.dump(data,out,indent=2)
        out.write('\n')
    for key in TAKES:
        render(scene,args.out.resolve(),key,args.width,args.samples)
