"""Test the meeting stiles on a closed pair of doors in a transient copy."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from shoot import load, render

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project',type=Path)
    ap.add_argument('views',type=Path)
    a=ap.parse_args()
    scene=load(a.project)
    for side in 'we':
        hinge=scene.objects['gulou_bld_north_hinge_'+side]
        hinge.rotation_euler.z=0.
    cam=scene.objects['threshold']
    cam.name='closed'
    cam.data.lens=104.
    cam.location=(0.,-17.73,2.60)
    cam.rotation_euler=(Vector((0.,-11.345,2.485))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam['aspect']=840/516
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    for z in (1.21,1.7,2.2,2.51,2.92):
        hit,p,_,_,obj,_=scene.ray_cast(graph,(0,-11.67,z),(0,1,0),distance=.5)
        if not hit or not obj.name.startswith('gulou_bld_north_astragal'):
            raise ValueError(('gap',z,obj))
    a.views.mkdir(parents=True,exist_ok=True)
    render(scene,a.views,'closed',840,5)
