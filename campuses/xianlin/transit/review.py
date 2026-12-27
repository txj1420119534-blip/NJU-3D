"""Private inspection renders using the same material and geometry loader as campus."""
from pathlib import Path
import json
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'campus'))
from studio import new_mesh, camera
from surfaces import Surfaces
import numpy as np


def render(src, dst, size, samples, ids):
    def object_of(key):
        with np.load(src/(key+'.npz'), allow_pickle=False) as data:
            meta = json.loads((src/(key+'.json')).read_text())
            obj = new_mesh(key, data, mats, meta)
        stage.objects.link(obj)
        if obj.data.validate() or any(t.area <= 0 for t in obj.data.loop_triangles):
            raise ValueError(key)
        return obj

    dst.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage = scene.collection
    mats = Surfaces()
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = size
    scene.render.resolution_y = round(size*.5625)
    scene.render.image_settings.file_format = 'PNG'
    scene.world = bpy.data.worlds.new('Open sky')
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'NISHITA'
    sky.sun_rotation = 3.28
    sky.sun_elevation = .72
    sky.sun_intensity = .26
    bg = nt.nodes.get('Background')
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs['Strength'].default_value = .193
    lamp = bpy.data.lights.new('Key', 'SUN')
    lamp.energy = 2.21
    lamp.angle = .095
    sun = bpy.data.objects.new('Sun', lamp)
    stage.objects.link(sun)
    sun.rotation_euler = (.62, .59, 1.15)
    bpy.ops.mesh.primitive_plane_add(size=360, location=(0, 0, -.001))
    plane = bpy.context.object
    ground = bpy.data.materials.new('Private studio floor')
    ground.use_nodes = True
    nt = ground.node_tree
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (.11, .117, .128, 1)
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = 6000
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .009
    nt.links.new(tex.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs[0], bs.inputs['Normal'])
    plane.data.materials.append(ground)
    for key in ids:
        path = dst/(key+'.png')
        if path.exists():
            raise FileExistsError(path)
        front = key.endswith('_front')
        obj = object_of(key.removesuffix('_front'))
        bpy.context.view_layer.update()
        w, d, h = obj.dimensions
        scale = max(w, h*1.9)
        offset = (.81*scale, -1.21*scale, .5*h+.39*scale)
        if front:
            offset = (w/2+h*1.98, -h*1.18, h*.59)
            scene.camera = camera(stage, key, offset, (w/2-.29*h, 0, h*.47), 37)
        else:
            scene.camera = camera(stage, key, offset, (0, 0, h*.47), 42)
        scene.render.filepath = str(path.resolve())
        bpy.ops.render.render(write_still=True)
        print('Checked', key, list(obj.dimensions), len(obj.data.loop_triangles), flush=True)
        bpy.data.objects.remove(obj, do_unlink=True)


if __name__ == '__main__':
    src, dst, width, samples, *ids = sys.argv[1:]
    render(Path(src), Path(dst), int(width), int(samples), ids)
