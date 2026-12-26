"""Two independent studies. Run with the Blender 4.5 LTS environment."""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT),str(ROOT.parent/'study')]
OUTSIDE = {
    'east': ((54,0,1.45),(14.5,0,5.69),39),
    'court': ((45,-31,7.85),(1,0,4.66),36),
    'tiles': ((32,24.6,20.2),(6.4,0,6.96),33),
    'gate': ((28.55,-7,1.25),(16.95,-1.1,3.90),29),
    'elevation': ((65,0,6.31),(0,0,6.31),30),
    'flank': ((0,-65,6),(0,0,6),40),
    'west': ((-65,0,6.31),(0,0,6.31),30),
}
ORTHO = ('elevation','flank','west')
PLANTS = ('east','court','tiles','gate')


def group(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    layer = bpy.context.view_layer
    layer.active_layer_collection = layer.layer_collection.children[col.name]


def illuminate(scene):
    world = bpy.data.worlds.new('Gulou autumn')
    scene.world = world
    world.use_nodes = True
    world.cycles.sampling_method = 'MANUAL'
    world.cycles.sample_map_resolution = 128
    nodes = world.node_tree.nodes
    link = world.node_tree.links.new
    bg = nodes.get('Background')
    def node(kind,x,y):
        n = nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    direction = node('TexCoord',-1450,0).outputs['Generated']
    split = node('SeparateXYZ',-1190,0)
    link(direction,split.inputs[0])
    gradient = node('ValToRGB',-972,0)
    link(split.outputs[2],gradient.inputs[0])
    a,b = gradient.color_ramp.elements
    a.color,b.color,b.position = (1.03,1.26,1.58,1),(.078,.274,.574,1),.46
    clouds = node('TexNoise',-1200,-236)
    link(direction,clouds.inputs[0])
    clouds.inputs['Scale'].default_value = 4
    clouds.inputs['Detail'].default_value = 7
    mask = node('ValToRGB',-937,-255)
    link(clouds.outputs[0],mask.inputs[0])
    a,b = mask.color_ramp.elements
    a.position,b.position = .519,.695
    sky = node('MixRGB',-636,-107)
    link(mask.outputs[0],sky.inputs[0])
    link(gradient.outputs[0],sky.inputs[1])
    sky.inputs[2].default_value = (2.7,2.72,2.8,1)
    path = node('LightPath',-933,430)
    ray = node('Math',-667,393)
    ray.operation = 'MAXIMUM'
    for i,k in enumerate(['Is Camera Ray','Is Glossy Ray']):
        link(path.outputs[k],ray.inputs[i])
    light = node('MixRGB',-342,156)
    link(ray.outputs[0],light.inputs[0])
    light.inputs[1].default_value = (.51,.60,.745,1.)
    link(sky.outputs[0],light.inputs[2])
    link(light.outputs[0],bg.inputs[0])
    sun = bpy.data.lights.new('Morning sun','SUN')
    sun.energy = 4.5
    sun.angle = .052
    sun.color = (1.,.863,.703)
    obj = bpy.data.objects.new('Morning sun',sun)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = Vector((-.94,.75,-1.17)).to_track_quat('-Z','Y').to_euler()


def create(asset):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.seed = 1917
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2 if asset=='hall' else 3
    scene.cycles.transparent_max_bounces = 8
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_x,scene.render.resolution_y = 1280,800
    scene.render.resolution_percentage = 100
    if asset=='hall':
        import chapel, chapel_roof, auditorium
        group('01 Masonry and carpentry')
        palette = chapel.assembly()
        group('02 Tiled roofs')
        chapel_roof.build()
        group('03 Auditorium')
        views = {**OUTSIDE,**auditorium.build()}
        views['foyer'] = ((16.1,-.26,1.61),(-9.7,0,2.04),25)
        group('04 Courtyard')
        chapel.creeper(palette)
        chapel.grounds(palette)
    else:
        import north_lobby
        group('01 North entrance section')
        views = north_lobby.build()
    if asset=='hall':
        # Bounce from the court onto the deeply recessed east clerestory.
        lamp = bpy.data.lights.new('Court fill','AREA')
        lamp.energy, lamp.shape, lamp.size = 270, 'RECTANGLE', 9
        lamp.size_y = 2.7
        ob = bpy.data.objects.new('Court fill',lamp)
        bpy.context.collection.objects.link(ob)
        ob.visible_glossy = False
        ob.location = (19,0,6.25)
        ob.rotation_euler = Vector((-1,0,.11)).to_track_quat('-Z','Y').to_euler()
    from model import uv0
    for mesh in {o.data for o in scene.objects if o.type=='MESH'}:
        if not mesh.uv_layers:
            uv0(mesh)
    group('05 Light and cameras')
    illuminate(scene)
    for name,(eye,target,lens) in views.items():
        camera = bpy.data.cameras.new(name)
        camera.sensor_fit = 'HORIZONTAL'
        camera.clip_start,camera.clip_end = .025,500
        if name in ORTHO:
            camera.type = 'ORTHO'
            camera.ortho_scale = lens
        else:
            camera.lens = lens
        obj = bpy.data.objects.new(name,camera)
        bpy.context.collection.objects.link(obj)
        obj.location = eye
        obj.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    scene.camera = bpy.data.objects[next(iter(views))]
    scene['study'] = asset
    scene['views'] = ','.join(views)
    bpy.context.view_layer.update()
    return scene


def render(scene, out, views, width, samples):
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width*.625)
    scene.cycles.samples = samples
    for name in views or scene['views'].split(','):
        dest = out/(name+'.png')
        if dest.exists():
            raise FileExistsError(dest)
        scene.camera = scene.objects[name]
        if scene['study']=='hall':
            bpy.data.collections['04 Courtyard'].hide_render = name not in PLANTS
        scene.render.film_transparent = name in ORTHO
        scene.render.image_settings.color_mode = 'RGBA' if name in ORTHO else 'RGB'
        scene.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('asset',choices=['hall','north'])
    p.add_argument('action',choices=['build','render','draft'])
    p.add_argument('directory',type=Path)
    p.add_argument('--width',type=int,default=1024)
    p.add_argument('--samples',type=int,default=12)
    p.add_argument('--views',nargs='+')
    args = p.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True,exist_ok=True)
    project = out/(args.asset+'.blend')
    if args.action=='build':
        if project.exists():
            raise FileExistsError(project)
        scene = create(args.asset)
        bpy.ops.wm.save_as_mainfile(filepath=str(project),compress=True)
        return
    if args.action=='draft':
        scene = create(args.asset)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(project))
        scene = bpy.context.scene
        assert scene['study']==args.asset
    render(scene,out,args.views,args.width,args.samples)


if __name__=='__main__':
    main()
