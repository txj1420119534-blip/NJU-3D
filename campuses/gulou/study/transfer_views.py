"""Render the entrance on the packed asset and the two imported buildings."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def show(folder, target, mode):
    source = str(folder/'north-study.blend')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if mode=='source':
        bpy.ops.wm.open_mainfile(filepath=source,load_ui=False,use_scripts=False)
        bpy.data.collections['Landscape'].hide_render = True
    else:
        path = str(folder/'exchange'/('north-study.'+mode))
        if mode=='glb':
            bpy.ops.import_scene.gltf(filepath=path)
        else:
            bpy.ops.import_scene.fbx(filepath=path,use_image_search=False)
        # Append only the test lighting and optics. Never load source meshes or
        # replace materials in either of the imported building scenes.
        with bpy.data.libraries.load(source) as (_,assets):
            assets.objects = ['South east','hero']
            assets.worlds = ['Autumn daylight']
        for obj in assets.objects:
            bpy.context.scene.collection.objects.link(obj)
        bpy.context.scene.world = assets.worlds[0]
    scene = bpy.context.scene
    camera = scene.camera = bpy.data.objects['hero']
    camera.location = (8,-27,5.5)
    camera.rotation_euler = (Vector((0,-10,5.6))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens = 36
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4
    scene.cycles.max_bounces = 3
    scene.cycles.seed = 1919
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_x,scene.render.resolution_y = 540,360
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(target/(mode+'.png'))
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    if not bpy.app.background:
        raise RuntimeError('Use a fresh background process')
    run = Path(sys.argv[1]).resolve()
    out = run/'exchange-check'
    out.mkdir()
    for fmt in ('source','glb','fbx'):
        show(run,out,fmt)
