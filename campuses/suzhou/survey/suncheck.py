"""Render a clear panorama, then compare the brightest azimuth and SUN.

.venv-bpy/bin/python -I campuses/suzhou/survey/suncheck.py NEW_DIR
Requires Cycles CPU. No input scene, no solar disc or ground model.
"""
from pathlib import Path
import argparse
import json
import math
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from blender import setup
from geometry import AXIS,GRID,rotate
from render import summer


def check(out,yaw,hours,workers):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    setup(s,yaw)
    sky=next(it for it in s.world.node_tree.nodes if it.type=='TEX_SKY')
    source=next(o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN')
    data=bpy.data.cameras.new('Compass')
    data.type='PANO'
    data.panorama_type='EQUIRECTANGULAR'
    cam=bpy.data.objects.new('Compass',data)
    s.collection.objects.link(cam)
    s.camera=cam
    cam.rotation_euler=Vector([0,1,0]).to_track_quat('-Z','Y').to_euler()
    w,h=720,360
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.threads_mode='FIXED'
    s.render.threads=workers
    s.cycles.samples=1
    s.cycles.use_denoising=False
    s.render.image_settings.file_format='OPEN_EXR'
    s.render.image_settings.color_depth='16'
    for code,hour in hours:
        if hour is not None:
            summer(s,hour)
        target=out/(code+'.exr')
        s.render.filepath=str(target)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        a=bpy.data.images.load(str(target))
        rgb=np.array(a.pixels).reshape(h,w,4)[:,:,:3]
        bpy.data.images.remove(a)
        # Take the brightest direction in scene-linear RGB. A finite sky
        # lobe has a vertical bias even when its azimuth is correct.
        j,i=np.unravel_index(rgb.sum(2).argmax(),(h,w))
        sun=source.matrix_world.to_quaternion() @ Vector((0.,0.,1.))
        x,y=rotate(sun.x,sun.y,yaw)
        az=math.degrees(math.atan2(sun.x,sun.y))
        peak=(i+.5)*360/w-180
        alt=math.degrees(math.asin(sun.z))
        delta=(peak-az+180)%360-180
        report=dict(yaw_rad=yaw,hour=hour,world_sun=[x,y,sun.z],az_deg=az,alt_deg=alt,
                    peak_az=peak,peak_alt=(j+.5)*180/h-90,az_error=delta)
        print(code,report,flush=True)
        assert abs(delta)<1.
        assert abs(math.degrees(sky.sun_rotation)-az)<.001
        assert abs(math.degrees(sky.sun_elevation)-alt)<.001
        yield code,report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path)
    ap.add_argument('-j',type=int,default=2)
    args=ap.parse_args()
    out=args.directory.resolve()
    out.mkdir()
    rows={}
    for yaw,times in [(0.,[('base',None),('am',7.35),('pm',15.65)]),
                      (AXIS,[('east',None),('east_am',7.35)]),
                      (GRID,[('west_pm',15.65)])]:
        rows.update(check(out,yaw,times,args.j))
    for a,b in [('base','east'),('am','east_am'),('pm','west_pm')]:
        assert np.linalg.norm(np.subtract(rows[a]['world_sun'],rows[b]['world_sun']))<1e-5
    with (out/'sun.json').open('x') as f:
        json.dump(rows,f,indent=2)


if __name__=='__main__':
    main()
