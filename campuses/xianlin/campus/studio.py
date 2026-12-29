"""Assemble local metric geometry, external architectural collections and cameras."""
import argparse
import json
import math
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector, Matrix
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from surfaces import Surfaces, uv_projection
import light
import alignment
import display


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def new_mesh(name, data, mat, meta):
    v, f, mids, smooth = data['v'], data['f'], data['mids'], data['smooth']
    p = np.arange(0, 3*len(f), 3, dtype='i')
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set('co', v.ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set('vertex_index', f.ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set('loop_start', p)
    for tag in meta['materials']:
        mesh.materials.append(mat(tag))
    mesh.polygons.foreach_set('material_index', np.int32(mids))
    mesh.polygons.foreach_set('use_smooth', smooth)
    mesh.update(calc_edges=True)
    uv_projection(mesh, v, f, meta['materials'], mids)
    obj = bpy.data.objects.new(name, mesh)
    if meta.get('note'):
        obj['source_notes'] = meta['note']
    if meta.get('bevel'):
        bevel = obj.modifiers.new('Edge highlight', 'BEVEL')
        bevel.width = meta['bevel']
        bevel.limit_method = 'ANGLE'
        bevel.angle_limit = math.radians(22)
        bevel.harden_normals = True
        bevel.segments = 2
        bevel.use_clamp_overlap = True
    return obj


def node_instance(name, obj, points, target):
    """Do not realize foliage. One GN instancer per shared botanical prototype."""
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co', np.ascontiguousarray(points[:, :3].ravel()))
    for attr, col in [('rotation_euler', 3), ('scale_xyz', 6)]:
        prop = mesh.attributes.new(attr, 'FLOAT_VECTOR', 'POINT')
        prop.data.foreach_set('vector', np.ascontiguousarray(points[:, col:col+3].ravel()))
    mesh.update()
    scatter = bpy.data.objects.new(name, mesh)
    scatter['species'] = obj.name
    target.objects.link(scatter)
    group = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')

    def node(kind, x, y):
        n = group.nodes.new(kind)
        n.location = (x, y)
        return n

    wire = group.links.new
    src = node('NodeGroupInput', -530, 219)
    end = node('NodeGroupOutput', 334, 195)
    emit = node('GeometryNodeInstanceOnPoints', 14, 202)
    info = node('GeometryNodeObjectInfo', -321, 83)
    info.inputs['Object'].default_value = obj
    info.inputs['As Instance'].default_value = True
    wire(info.outputs['Geometry'], emit.inputs['Instance'])
    wire(src.outputs['Geometry'], emit.inputs['Points'])
    wire(emit.outputs['Instances'], end.inputs['Geometry'])
    for y, attr, port in [(-183, 'rotation_euler', 'Rotation'), (-395, 'scale_xyz', 'Scale')]:
        n = node('GeometryNodeInputNamedAttribute', -324, y)
        n.data_type = 'FLOAT_VECTOR'
        n.inputs['Name'].default_value = attr
        wire(n.outputs['Attribute'], emit.inputs[port])
    scatter.modifiers.new('Point instances', 'NODES').node_group = group
    return scatter


def install_layers(source, layers, group, prefix):
    """Read temporary mesh and point layers into their own collection."""
    mats = Surfaces(None, fast=True)

    def surface(tag):
        key = 'xl_mat_' + tag
        material = bpy.data.materials.get(key)
        return material if material and not material.library else mats(tag)

    total = instances = 0
    for stem in layers:
        meta = json.loads((source / (stem + '.json')).read_bytes())
        with np.load(source / (stem + '.npz'), allow_pickle=False) as data:
            ob = new_mesh('xl_' + stem, data, surface, meta)
        if ob.data.validate() or not ob.data.uv_layers or len(ob.data.polygons) != meta['triangles']:
            raise ValueError('Inspect the detail layer ' + stem)
        group.objects.link(ob)
        total += meta['triangles']
        if meta.get('points'):
            with np.load(source / (stem + '.points.npz'), allow_pickle=False) as data:
                for tag, count in meta['points'].items():
                    asset = bpy.data.objects['xl_' + tag]
                    points = data[tag]
                    if count != len(points) or not np.all(np.isfinite(points)):
                        raise ValueError(tag)
                    node_instance(prefix + tag, asset, points, group)
                    instances += count
    return total, instances


def link(source, mapping, collection, shift=(0.,0.,0.)):
    """Link named collections only. Keep all pre-existing asset hierarchies editable."""
    with bpy.data.libraries.load(str(source.resolve()), link=True) as (available, external):
        missing = set(mapping)-set(available.collections)
        if missing:
            raise ValueError(f'{source} does not have {missing}')
        external.collections = list(mapping)
    for item in external.collections:
        n = bpy.data.objects.new('use_'+item.name, None)
        n.instance_type = 'COLLECTION'
        n.instance_collection = item
        n.empty_display_size = .85
        n.location = Vector(shift)+Vector((0., 0., mapping[item.name]))
        collection.objects.link(n)


def camera(target, tag, eye, aim, lens, **kwargs):
    data = bpy.data.cameras.new('xl_view_'+tag)
    obj = bpy.data.objects.new(data.name, data)
    target.objects.link(obj)
    data.type = 'PERSP'
    data.lens = lens
    data.sensor_width = 36.
    data.sensor_fit = 'HORIZONTAL'
    data.shift_x, data.shift_y = kwargs.get("shift", (kwargs.get("shift_x", 0.), kwargs.get("shift_y", 0.)))
    data.clip_start, data.clip_end = .045, 15500.
    obj.location = eye
    q = Vector(aim)-Vector(eye)
    rotation = q.to_track_quat('-Z', 'Y').to_matrix()
    obj.rotation_euler = (rotation @ Matrix.Rotation(-kwargs.get('roll_rad', 0.), 3, 'Z')).to_euler()
    if 'size' in kwargs:
        kwargs.setdefault('aspect', kwargs['size'][0]/kwargs['size'][1])
    data.dof.focus_distance = q.length
    obj['aim'] = aim
    for k in ('mood', 'ev', 'aspect', 'label'):
        if k in kwargs:
            obj[k] = kwargs[k]
    return obj


def build(opt):
    out = opt.blend.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    start = time.monotonic()
    base = read(opt.base/'pads.json')
    levels = base['levels']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'NJU · Xianlin / 01'
    scene['attribution'] = base['notice']
    scene['reference'] = 'WGS84 projected EPSG:32650 minus 684449.8279712782, 3554970.995896871; Z estimated'
    bpy.data.texts.new('Map sources').write(base['notice'])
    groups = {}

    def group(name):
        if name not in groups:
            c = bpy.data.collections.new('XL_'+name)
            scene.collection.children.link(c)
            groups[name] = c
        return groups[name]

    surfaces = Surfaces(opt.maps, opt.fast)
    light.build(surfaces, scene, group('Lighting'))
    views = {}
    if opt.library:
        info = read(opt.library.with_suffix('.json'))
        shift = tuple(base.get('library_shift_m',(0., 0., 0.)))
        if any(shift):
            if shift != alignment.OFFSET:
                raise ValueError('Library alignment differs from generated terrain')
            info = alignment.metadata(info)
        scene['xl_du_offset'] = shift
        link(opt.library, {info['root']: 0.}, group('DuXia'), shift)
        link(opt.library, {info['lights']: 0.}, group('DuXiaLamps'), shift)
        night = info.get('dusk_lights')
        if night:
            link(opt.library, {night: 0.}, group('DuXiaNight'), shift)
            scene['xl_library_dusk'] = 'use_'+night
        views.update({'du_'+k: v for k, v in info['cameras'].items()})
        if 'du_dusk' in views:
            views['du_dusk']['mood'] = 'dusk'
    for path, index in opt.district:
        data = read(index)
        mapping = {item['collection']: levels[item['key']] for item in data['groups']}
        absolute = data.get('absolute', [])
        if 'xl_science_environment' in mapping and not opt.garden:
            absolute = [*absolute, 'xl_science_gallery']
        mapping.update({name: 0. for name in absolute})
        link(path, mapping, group(index.stem.capitalize()))
    for name in opt.views:
        views.update(read(name))
    for k, v in views.items():
        camera(group('Cameras'), k, **v)
    if opt.camera:
        scene.camera = bpy.data.objects['xl_view_'+opt.camera]
    elif views:
        scene.camera = bpy.data.objects['xl_view_'+next(iter(views))]
    templates, points, seen = {}, {}, set()
    summary = {'direct_triangles': 0, 'instance_triangles': 0, 'points': 0, 'prototypes': {}}
    for path in opt.inputs:
        for fn in sorted(path.glob('*.json')):
            meta = read(fn)
            name = meta['name']
            if name in seen:
                raise ValueError('Duplicate batch '+name)
            seen.add(name)
            if 'materials' in meta:
                with np.load(fn.with_suffix('.npz'), allow_pickle=False) as data:
                    obj = new_mesh('xl_'+name, data, surfaces, meta)
                if meta.get('prototype'):
                    templates[name] = obj
                    summary['prototypes'][name] = meta['triangles']
                    if name.startswith(('tree_', 'reed_', 'willow_', 'maple_', 'grass_')):
                        wind(obj, name)
                else:
                    group(meta['group']).objects.link(obj)
                    if name == 'Banner':
                        flag(obj)
                    if name in ('Water_w608727939','Water_w99814416_2'):
                        waves(obj, name.endswith('939'))
                    summary['direct_triangles'] += meta['triangles']
            if 'points' in meta:
                with np.load(fn.with_suffix('.points.npz'), allow_pickle=False) as a:
                    for k in meta['points']:
                        points.setdefault((meta['group'], k), []).append(a[k])
    missing = sorted({tag for _, tag in points} - set(templates))
    if missing and not opt.partial:
        raise ValueError(f'Missing prototypes {missing}')
    for (group_name, tag), rows in sorted(points.items()):
        if tag not in templates:
            continue
        plate = np.concatenate(rows)
        node_instance('xl_array_'+group_name+'_'+tag, templates[tag], plate, group(group_name))
        summary['points'] += len(plate)
        summary['instance_triangles'] += len(plate)*summary['prototypes'][tag]
    if opt.actions:
        import actions
        summary['moving_objects']=actions.install(scene,group('Motion'),templates,opt.actions)
    if opt.show:
        if tuple(base.get('library_shift_m',())) != alignment.OFFSET:
            raise ValueError('Rebuild the campus height field before adding the display')
        display.install(scene, group('LakeDisplay'))
    summary['unresolved'] = missing
    summary['library_shift_m'] = list(scene.get('xl_du_offset',()))
    summary['lake_level_m'] = base.get('lake_level_m')
    summary['objects'] = len(bpy.data.objects)
    summary['source_triangles'] = sum(len(mesh.loop_triangles) for mesh in bpy.data.meshes)
    summary['cameras'] = len(views)
    summary['materials'] = len(bpy.data.materials)
    summary['images'] = len(bpy.data.images)
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.filepath = '//renders/xianlin_'
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    if scene.camera:
        view = scene.camera
        light.select(scene, opt.mood or view.get('mood','day'), view.get('ev'))
        for a in bpy.context.screen.areas:
            if a.type == 'VIEW_3D':
                space = a.spaces.active
                space.overlay.show_overlays = False
                space.clip_end = 15500
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_location = Vector(view['aim'])
                space.region_3d.view_distance = (view.location-Vector(view['aim'])).length
                space.shading.color_type = 'MATERIAL'
    scene.frame_set(1)
    for lib in bpy.data.libraries:
        lib.filepath = bpy.path.relpath(lib.filepath, start=str(out.parent))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), relative_remap=False, compress=True)
    summary['seconds'] = time.monotonic()-start
    summary['size'] = out.stat().st_size
    summary['libraries'] = [lib.filepath for lib in bpy.data.libraries]
    out.with_suffix('.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print({k: v for k, v in summary.items() if k != 'prototypes'})


def waves(obj,lake):
    """Dispersive gravity waves on the upper mesh only. The separate bed stays fixed."""
    obj.shape_key_add(name='Water level')
    vertices = obj.data.vertices
    co = np.empty((len(vertices),3),dtype='f')
    vertices.foreach_get('co',co.ravel())
    top = len(co)//2
    if not np.allclose(co[:top,:2],co[top:,:2]):
        raise ValueError('Lake is expected above a matching static bed')
    # Amplitude [m], wavelength [m], propagation direction [rad] and
    # initial phase. omega² = g k tanh(k h), h = 1.38 m, t = frame/24.
    modes = [(.0087,3.84,.861,0.),(.0041,2.253,1.924,1.843),(.0018,1.459,.913,2.4)]
    for j,(amp,length,angle,phase) in enumerate(modes if lake else modes[:1]):
        k = math.tau/length
        speed = math.sqrt(9.80665*k*math.tanh(1.38*k))/24.
        arg = k*(co[:top,0]*math.cos(angle)+co[:top,1]*math.sin(angle))+phase
        for basis,weight,sign in [(np.sin,'cos',1.),(np.cos,'sin',-1.)]:
            key = obj.shape_key_add(name=f'Swell {j+1} {weight}')
            key.slider_min = -1.
            v = co.copy()
            v[:top,2] += amp * basis(arg)*sign * (1. if lake else .48)
            key.data.foreach_set('co',v.ravel())
            key.driver_add('value').driver.expression=f'{weight}(frame*{speed})'


def flag(obj):
    """Propagate two travelling waves from the fixed hoist across the stars too."""
    obj.shape_key_add(name='Hoisted')
    pos = np.empty((len(obj.data.vertices),3), dtype='f')
    obj.data.vertices.foreach_get('co', pos.ravel())
    azimuth = math.radians(9.88+18.21)
    left = np.array([-math.sin(azimuth), math.cos(azimuth), 0.])
    radial = pos @ np.array([left[1],-left[0],0.])
    u = (radial-radial.min())/np.ptp(radial)
    v = pos[:,2]-pos[:,2].max()
    # Quadrature pairs allow the motion to play in Blender without a handler.
    for wave, (speed, freq, amp, rise) in enumerate(((.178,9.1,.134,1.6),(.31,15.,.063,-2.9))):
        for trig, envelope, sign in ((np.sin,'cos',1),(np.cos,'sin',-1)):
            shift = u*amp*trig(u*freq+v*rise)
            delta = shift[:,None]*left[None,:]
            delta[:,2] += u*amp*.294*trig(u*freq+v*rise+1.16)
            key = obj.shape_key_add(name=f'Wave {wave+1} {envelope}')
            key.data.foreach_set('co', (pos+delta).astype('f').ravel())
            key.slider_min = -1.
            key.driver_add('value').driver.expression = f'{sign}*{envelope}(frame*{speed})'


def wind(obj, tag):
    """Animate a shared crown prototype. Roots stay fixed."""
    obj.shape_key_add(name='Rest')
    key = obj.shape_key_add(name='Breeze')
    mesh = obj.data
    co = np.empty((len(mesh.vertices), 3), dtype='f')
    mesh.vertices.foreach_get('co', co.ravel())
    x, y, z = co.T
    h = max(.1, float(z.max()))
    gain = np.clip(z/h, 0., 1.)**2.1
    co[:, 0] += (.045 if h < 2. else .021)*gain*h*(.78+.23*np.sin(y*3.2+z*2.7))
    co[:, 1] += .007*gain*h*np.sin(.8*x+z)
    key.data.foreach_set('co', co.ravel())
    key.slider_min = -1.
    phase = (sum((i+1)*ord(c) for i, c in enumerate(tag)) % 611)*.01
    key.driver_add('value').driver.expression = (f'.61*sin(frame*.057+{phase})+.25*sin(frame*.101+{phase*3})')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('blend', type=Path)
    p.add_argument('base', type=Path)
    p.add_argument('maps', type=Path)
    p.add_argument('inputs', type=Path, nargs='+')
    p.add_argument('--views', action='append', default=[], type=Path)
    p.add_argument('--camera')
    p.add_argument('--actions', action='append', default=[], type=Path)
    p.add_argument('--mood', choices=light.MOODS)
    p.add_argument('--library', type=Path)
    p.add_argument('--district', type=Path, nargs=2, action='append', default=[])
    p.add_argument('--fast', action='store_true')
    p.add_argument('--show', action='store_true', help='Include switchable evening lake display')
    p.add_argument('--partial', action='store_true')
    p.add_argument('--garden', action='store_true',help='Use the new refitted Xiangxuehai gallery from inputs')
    build(p.parse_args())


if __name__ == '__main__':
    main()
