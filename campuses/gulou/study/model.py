"""Build the Gulou North Building exterior from source in a fresh bpy process."""
import sys
import time
from pathlib import Path
from math import radians
import bpy
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import garden
import lamps
import roofs
import walls
import viewpoints

ASSET = 'gulou_bld_north_01'


def finishes(directory):
    for key, hexcode in dict(brick='827e76',stone='c4bdb0',sill='e6decd',plinth='91887e',
                             slate='40414a',tile='646775',ridge='78797f',wood='49352c',
                             panel='754439',glass='2e3b3f',brass='b67834',red='dc071a',
                             ivory='eee1ca',glass_cloud='56626a',glass_tree='3b4844',
                             bronze='886035',curtain='b4aea2',interior='4d443d').items():
        color = tuple((v/255)**2.2 for v in bytes.fromhex(hexcode))+(1.,)
        mat = bpy.data.materials.new(key)
        mat.diffuse_color = color
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Roughness'].default_value = {
            'brass':.39,'red':.32,'bronze':.35,'interior':.88,'curtain':.91}.get(key,.82)
        shader.inputs['Metallic'].default_value = {'brass':.48,'red':.20,'bronze':.63}.get(key,0)
        if key.startswith('glass'):
            # Alpha on each face of a closed pane. Straight transmission keeps the
            # net and curtain visible even with short paths in the portable rig.
            shader.inputs['Alpha'].default_value = {
                'glass':.29,'glass_tree':.35,'glass_cloud':.48}[key]
            shader.inputs['Metallic'].default_value = .28
            shader.inputs['Roughness'].default_value = .058
            shader.inputs['IOR'].default_value = 1.53
            mat.surface_render_method = 'DITHERED'
        if key in {'brick','stone','sill','plinth','tile','ridge','slate','wood','panel'}:
            for i, (suffix, socket) in enumerate([('color','Base Color'), ('rough','Roughness'),
                                                    ('normal','Normal')]):
                node = nodes.new("ShaderNodeTexImage")
                node.location = (-795, 350-345*i)
                im = bpy.data.images.load(str(directory/f'{key}_{suffix}.png'))
                if i:
                    im.colorspace_settings.name = 'Non-Color'
                im.pack()
                im.filepath = '//textures/'+im.name
                node.image = im
                output = node.outputs['Color']
                if suffix == 'normal':
                    normal = nodes.new('ShaderNodeNormalMap')
                    normal.location = (-456,-315)
                    links.new(output, normal.inputs['Color'])
                    output = normal.outputs['Normal']
                links.new(output,shader.inputs[socket])


def uv0(mesh):
    """Metric box projection. Local z=0 anchors the first course across all walls."""
    vertices = np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',vertices.ravel())
    n = len(mesh.loops)
    indices = np.empty(n,dtype=np.int32)
    mesh.loops.foreach_get('vertex_index', indices)
    normal = np.empty((len(mesh.polygons),3),dtype='f')
    mesh.polygons.foreach_get('normal',normal.ravel())
    lengths = np.empty(len(mesh.polygons),dtype=np.int32)
    mesh.polygons.foreach_get('loop_total',lengths)
    axis = np.repeat(abs(normal).argmax(axis=1), lengths)
    xy = np.stack((vertices[indices,(axis==0).astype(int)],
                   vertices[indices,np.where(axis==2,1,2)]),axis=-1)
    uv = mesh.uv_layers.new(name='UV0',do_init=False)
    pitch = 5.28 if any(m.name=='brick' for m in mesh.materials) else 2.88
    uv.data.foreach_set('uv',(xy/pitch).ravel())
    mesh.update()


def group(name):
    scene = bpy.context.scene
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    vl = bpy.context.view_layer
    vl.active_layer_collection = vl.layer_collection.children[col.name]
    return col


def parent(name, where=(0,0,0), root=None):
    obj = bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_size = .4
    obj.location = where
    obj.parent = root
    return obj


def assemble():
    group('00 | North building')
    root = parent(ASSET)
    root['origin'] = 'Main hall centre at grade. Metres, +X east, +Y local north.'
    root['revision'] = 'study-03'
    for name, build, anchor in [('Hall',walls.hall,(0,0,0)),
                                 ('Tower',walls.tower,(0,walls.CY,0)),
                                 ('Roofs',roofs.build,(0,0,0))]:
        col = group(name)
        build()
        part = parent(ASSET+'_'+name.lower(),anchor,root)
        bpy.context.view_layer.update()
        for o in col.objects:
            if o.type!='MESH':
                continue
            o.parent = part
            o.location -= Vector(anchor)
            if not o.data.uv_layers:
                uv0(o.data)
                if o.data.users==1:
                    # Pivots of non-repeating parts sit at the foot of their own geometry.
                    lo,hi = Vector(o.bound_box[0]),Vector(o.bound_box[6])
                    pivot = Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
                    o.data.transform(Matrix.Translation(-pivot))
                    o.location += o.rotation_euler.to_matrix() @ pivot
            o.name = ASSET+'_'+o.name.lower().replace('.','_')
    for m in list(bpy.data.materials):
        m.name = 'gulou_mat_'+m.name+'_01'


def rig(scene):
    group('Cameras and daylight')
    world = bpy.data.worlds.new('Autumn daylight')
    scene.world = world
    world.use_nodes = True
    world.cycles.sampling_method = "MANUAL"
    world.cycles.sample_map_resolution = 128
    nodes, links = world.node_tree.nodes,world.node_tree.links
    bg = nodes.get('Background')
    def node(kind, x, y):
        n = nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n
    direction = node('TexCoord',-1310,0).outputs['Generated']
    axes = node('SeparateXYZ',-1110,50)
    links.new(direction,axes.inputs[0])
    ramp = node('ValToRGB',-882,65)
    links.new(axes.outputs['Z'],ramp.inputs[0])
    low,high = ramp.color_ramp.elements
    low.color = (.86,1.18,1.57,1.)
    high.position = .49
    high.color = (.079,.314,.757,1.)
    cloud = node('TexNoise',-903,-248)
    links.new(direction,cloud.inputs[0])
    cloud.inputs['Scale'].default_value = 4.3
    cloud.inputs['Detail'].default_value = 8
    cloud.inputs['Roughness'].default_value = .55
    mask = node('ValToRGB',-615,-254)
    links.new(cloud.outputs[0],mask.inputs[0])
    a,b = mask.color_ramp.elements
    a.position,b.position = .521,.69
    sky = node('MixRGB',-315,0)
    links.new(mask.outputs[0],sky.inputs[0])
    links.new(ramp.outputs[0],sky.inputs[1])
    sky.inputs[2].default_value = (2.51,2.54,2.62,1.)
    path = node('LightPath',-311,336)
    mix = node('MixRGB',-90,258)
    mix.inputs[1].default_value = (.477,.565,.72,1.)
    # Use the same sky for direct camera rays and window reflections.
    visibility = node('Math',-147,485)
    visibility.operation = 'MAXIMUM'
    links.new(path.outputs['Is Camera Ray'],visibility.inputs[0])
    links.new(path.outputs['Is Glossy Ray'],visibility.inputs[1])
    links.new(visibility.outputs[0],mix.inputs[0])
    links.new(sky.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0], bg.inputs[0])
    bg.location, nodes.get('World Output').location = (142,258),(398,260)
    sun = bpy.data.lights.new('South east', 'SUN')
    sun.energy = 5.25
    sun.color = (1.,.855,.682)
    sun.angle = radians(4)
    light = bpy.data.objects.new('South east',sun)
    bpy.context.collection.objects.link(light)
    light.rotation_euler = Vector((-.84,1,-1.11)).to_track_quat('-Z','Y').to_euler()
    def camera(name,pos,target,lens,aspect,orth=False):
        data = bpy.data.cameras.new(name)
        data.sensor_fit = 'HORIZONTAL'
        data.clip_end = 600
        if orth:
            data.type = 'ORTHO'
            data.ortho_scale = lens
        else:
            data.lens = lens
        ob = bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        ob['aspect'] = aspect
        return ob

    camera('south',(0,-100,16),(0,0,16),80,2,True)
    camera('east',(100,-2,16),(0,-2,16),40,1,True)
    camera('roof',(0,-2,95),(0,-2,0),80,2,True)
    camera('lawn',(0,-54,1.6),(0,-6,15),21.25,16/9)
    # Keep the comparison viewpoint, shift the gate clear of the terrain edge.
    overview = camera('overview',(64,-167,83),(0,-19.6,6.1),46.25,1.5)
    overview.data.shift_y = -.036
    camera('tower',(0,-46,19.45),(0,-6.6,24.70),66,1)
    camera('cornerstone',(-32.242,-11.42,.948),(-31.609,-9.76,.884),43,1.5)
    scene.camera = camera('hero',(32,-86,10),(2.1,-4,14.6),36.5,1.5)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.max_bounces = 3
    scene.cycles.seed = 1919
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0
    scene.render.resolution_x,scene.render.resolution_y = 1800,1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = '//preview/'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.overlay.show_overlays = False
                view.shading.color_type = 'MATERIAL'
                view.region_3d.view_perspective = 'CAMERA'
                view.region_3d.view_camera_zoom = 4


def main(out):
    start = time.perf_counter()
    target = out/'north-study.blend'
    if not bpy.app.background or target.exists():
        raise ValueError('Use a fresh background job and an unused output directory')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.
    finishes(out/'textures')
    assemble()
    print('Masonry and roof',time.perf_counter()-start,flush=True)
    group('Landscape')
    garden.build()
    lamps.build()
    rig(scene)
    viewpoints.install()
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    print('Model saved',time.perf_counter()-start,flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
