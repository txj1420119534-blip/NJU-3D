"""Blender regression for local roots imported with non-Euler rotation."""
from math import cos,pi,sin
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import place_root,pose_bound


def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    parent=bpy.data.objects.new('test_root',None)
    scene.collection.objects.link(parent)
    child=bpy.data.objects.new('test_child',None)
    scene.collection.objects.link(child)
    child.parent=parent
    u,v,z=-3.512,1.815,2.034
    child.location=(u,v,z)
    child.rotation_euler.z=.842
    child.scale=(.945,)*3
    bpy.context.view_layer.update()
    saved=parent.matrix_basis.copy()
    count=0
    for mode in ('XYZ','QUATERNION','AXIS_ANGLE'):
        parent.rotation_mode=mode
        for a in (0.,.55584252561,-.982,pi,1.57):
            x,y,h=-745.232,578.121,-3.67
            parent.matrix_basis=saved
            bpy.context.view_layer.update()
            place_root(parent,(x,y,h,a))
            if parent.rotation_mode!=mode:raise ValueError('mode changed')
            pose=(x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),h+z,a+.842,.945)
            dt,bound=pose_bound(child,pose,dict(radius=57.,vertex_delta_m=0.))
            if not 0<=dt<=bound<.0002:raise ValueError((mode,a,dt,bound))
            try:place_root(parent,(x,y,h,a))
            except ValueError:pass
            else:raise ValueError('repeated placement was accepted')
            count+=1
    parent.matrix_basis=saved
    bpy.context.view_layer.update()
    if np.max(np.abs(np.asarray(parent.matrix_world)-np.eye(4)))>1.e-6:
        raise ValueError('restore failed')
    print('placement, restore and negative tests:',count,bpy.app.version_string)


if __name__=='__main__':test()
