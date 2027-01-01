"""Hand off the Fanlight GLB as an editable studio scene in Blender 4.5.

The rig is an inspection light, separate from the architectural mesh.
Load only the two recorded 512 exports. Never overwrite a prior review.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import subprocess
import bpy
from mathutils import Vector

KEYS = ('Axial', 'Transom', 'Ivy', 'Wick')
ROOT = 'G06_North_Portal'
OFFSET = Vector((0, -11.7, 0))
# Node 24 Linux x64. The independent JS build is recorded in the camera JSON.
NODE_SHA = '286d67bfb90ecbedb26f0fcd67e5b34549f90f733d31144d4b4256b415961db9'


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def point(p):
    x, y, z = p
    return OFFSET + Vector((x, -z, y))


def shadows(rig):
    # Reuse the light blockers from the published ray-traced photograph.
    # Blender casts both faces, so skip the reversed copies.
    code = """const mesh=require('./hallgrove6.cjs').grove({leaves:29})
    process.stdout.write(JSON.stringify([Array.from(mesh.p),Array.from(mesh.i)]))"""
    p, ind = json.loads(subprocess.check_output(
        ['node', '-e', code], cwd=Path(__file__).resolve().parent))
    faces = [ind[i:i+3] for i in range(0, len(ind), 3) if ind[i]<ind[i+1]]
    verts = [point(p[i:i+3]) for i in range(0, len(p), 3)]
    if len(ind)!=38100*3 or len(verts)!=len(faces)*3:
        raise ValueError('Changed grove')
    tree = bpy.data.meshes.new('Lighting canopy')
    tree.from_pydata(verts, [], faces)
    tree.update()
    shade = bpy.data.materials.new('G06 / Reflection foliage')
    shade.diffuse_color = (.10, .146, .047, 1)
    tree.materials.append(shade)
    obj = bpy.data.objects.new('外景树影 · 仅供布光', tree)
    rig.objects.link(obj)
    obj.visible_camera = False
    obj.hide_set(True)
    obj['lighting_only'] = True


def build(src, dest, book):
    digest = sha(src)
    if digest not in {NODE_SHA, book['glb']['sha256']}:
        raise ValueError('Unregistered exchange file')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.ops.import_scene.gltf(filepath=str(src)) != {'FINISHED'}:
        raise RuntimeError('glTF import failed')
    sc = bpy.context.scene
    sc.name = '鼓楼 · 北大楼南门与内厅'
    sc['source_glb_sha256'] = digest
    sc['scope'] = '入口局部，米制。第 1 至 4 帧看正门、窗柱、藤叶、铜拉手。近处灯光为观察材质设置。'
    sc.unit_settings.system = 'METRIC'
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.render.resolution_x, sc.render.resolution_y = 1728, 888
    sc.render.resolution_percentage = 100
    sc.render.filepath = '//Portal/Shot-'
    sc.render.use_overwrite = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = .30
    sc.world = bpy.data.worlds.new('天光')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (.60, .765, 1, 1)
    bg.inputs[1].default_value = .57
    rig = bpy.data.collections.new('摄影机与观察灯')
    sc.collection.children.link(rig)

    shadows(rig)

    def place(data, p, q):
        ob = bpy.data.objects.new(data.name, data)
        rig.objects.link(ob)
        ob.location = p
        ob.rotation_euler = (q-p).to_track_quat('-Z','Y').to_euler()
        return ob

    def lamp(name, kind, pos, at, rgb, watts, size):
        data = bpy.data.lights.new(name, kind)
        place(data, point(pos), point(at))
        data.color, data.energy = rgb, watts
        if kind == 'SUN':
            data.angle = math.radians(size)
        else:
            data.shape, data.size = 'DISK', size

    lamp('秋阳', 'SUN', (6.2, 3.43, 5.7), (0,0,0), (1,.79,.54), 4.4, .70)
    lamp('廊灯', 'AREA', (0,3.95,-2.55), (0,1.3,-4.7), (1,.68,.38), 140, 2.25)
    lamp('内厅', 'AREA', (-1.3,3.74,-6.4), (0,3.2,-9.8), (1,.71,.41), 46, 2.05)
    sc.frame_start, sc.frame_end = 1, len(KEYS)
    for n, key in enumerate(KEYS, 1):
        r = book['cameras'][key]
        cam = bpy.data.cameras.new('View '+key)
        obj = place(cam, point(r['eye']), point(r['at']))
        cam.sensor_fit, cam.sensor_width, cam.lens = 'HORIZONTAL', 36, r['lens']
        cam.shift_y = r.get('shiftY',0) * cam.lens / 36
        cam.dof.focus_distance = r.get('focus', math.dist(r['at'],r['eye']))
        cam.clip_start = .018
        cam.display_size = .18
        sc.timeline_markers.new(key, frame=n).camera = obj
        if n == 1:
            sc.camera = obj
    sc.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


def check(path, book, proof):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    sc = bpy.context.scene
    meshes = [ob.data for ob in sc.objects if ob.type=='MESH' and ob.parent==sc.objects[ROOT]]
    mats = {m.name for mesh in meshes for m in mesh.materials}
    if len([ob for ob in sc.objects if ob.get('lighting_only')])!=1:
        raise ValueError('Missing lighting geometry')
    measurements = dict(meshes=len(meshes), materials=len(mats),
        images=len(bpy.data.images), triangles=sum(len(m.loop_triangles) for m in meshes))
    ref = book['glb']
    if measurements != {**{k:ref['checks'][k] for k in ('meshes','materials','images')},
                        'triangles':ref['geometry']['triangles']}:
        raise ValueError(measurements)
    if bpy.data.libraries or (sc.objects[ROOT].location-OFFSET).length > 1.e-5:
        raise ValueError('Missing folder or double transform')
    for mesh in meshes:
        if not mesh.uv_layers or any(p.area<=0 for p in mesh.polygons):
            raise ValueError(mesh.name)
    for im in bpy.data.images:
        if not im.packed_file or not im.users or min(im.size)<256:
            raise ValueError(im.name)
    if proof:
        proof.mkdir()
        sc.cycles.samples = 6
        sc.render.resolution_percentage = 40
        sc.render.threads_mode, sc.render.threads = 'FIXED', 2
        sc.render.image_settings.file_format = 'PNG'
    print('Reopened', bpy.app.version_string, sha(path), measurements, flush=True)
    for n, key in enumerate(KEYS, 1):
        sc.frame_set(n)
        r = book['cameras'][key]
        if (sc.camera.name != 'View '+key or (sc.camera.location-point(r['eye'])).length > 1.e-5 or
                abs(sc.camera.data.lens-r['lens']) > 1.e-4):
            raise ValueError('Camera '+key)
        if proof:
            sc.render.filepath = str(proof/(key+'.png'))
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('model', type=Path)
    p.add_argument('project', type=Path)
    p.add_argument('--proof', type=Path)
    args = p.parse_args()
    file = args.project.absolute()
    if file.suffix != '.blend' or file.exists() or file.is_symlink():
        p.error('Choose a new .blend path')
    doc = Path(__file__).resolve().parents[3]/'docs/evidence/campus-06/Fanlight-Check.json'
    evidence = json.loads(doc.read_bytes())
    build(args.model.resolve(), file, evidence)
    check(file, evidence, args.proof.absolute() if args.proof else None)
