"""Render external entry studies without adding lighting or cameras to the asset."""
import json, sys
from pathlib import Path
from math import cos, sin
import bpy
from mathutils import Vector


def review(folder, dest, size=420, samples=3, *keys):
    data=json.loads((folder/'humanities.json').read_text())
    dest.mkdir(exist_ok=False)
    size,samples=int(size),int(samples)
    bpy.ops.wm.open_mainfile(filepath=str((folder/'humanities.blend').resolve()))
    scene=bpy.context.scene
    r=scene.render
    r.engine='CYCLES'
    r.threads_mode='FIXED'
    r.threads=1
    r.resolution_percentage=100
    r.resolution_x=size
    r.resolution_y=size*2//3
    scene.cycles.device='CPU'
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    src=bpy.data.worlds.new('Test sky')
    scene.world=src
    src.use_nodes=True
    bg=src.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.704,.818,1.,1.)
    bg.inputs[1].default_value=.83
    bpy.ops.mesh.primitive_plane_add(size=2500)
    plane=bpy.context.object
    plane.location=(0,650,-.018)
    ground=bpy.data.materials.new('Ground')
    ground.diffuse_color=(.26,.25,.24,1.)
    plane.data.materials.append(ground)
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.object
    sun.data.energy=2.82
    sun.data.color=(1.,.888,.748)
    sun.data.angle=.064
    bpy.ops.object.camera_add()
    camera=bpy.context.object
    scene.camera=camera
    for g in data['groups']:
        key=g['key']
        if keys and key not in keys:
            continue
        for row in data['groups']:
            bpy.data.collections[row['collection']].hide_render=row['key']!=key
        f=g['front']
        face=f['axis']
        def point(x,y,z):
            u,v=f['xy']
            return Vector((u+x*cos(face)-y*sin(face),v+x*sin(face)+y*cos(face),z))
        sun.rotation_euler=(point(0,0,0)-point(-.74,-.59,.94)).to_track_quat('-Z','Y').to_euler()
        eye=point(6.7,-22,2.25)
        look=point(0,0,6.29)
        lens=23
        if key=='journalism':
            eye=Vector((-125,623,2.28))
            look=Vector((-101,651,7.25))
            lens=22
        if key=='journalism' and 'corner' in keys:
            eye=Vector((-27.,583.,2.5))
            look=Vector((-25.,654.,9.1))
            lens=33
        if key=='archive':
            eye=Vector((-43.3,108.6,2.2))
            look=point(2.,0,5.83)
            lens=19
        if key=='network':
            eye=point(-2,-24,2.)
            look=point(3.,0,7.24)
        if key=='letters':
            eye=point(-3,-16,2.27)
            look=point(2.6,0,5.23)
            lens=17
        if key in ('foreign','astronomy'):
            eye=point(25,-49,27.)
            look=point(1,6,11.)
            lens=31
        camera.location=eye
        camera.rotation_euler=(look-eye).to_track_quat('-Z','Y').to_euler()
        camera.data.lens=lens
        r.filepath=str((dest/(key+'.png')).resolve())
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    src,dest,*args=sys.argv[1:]
    review(Path(src),Path(dest),*args)
