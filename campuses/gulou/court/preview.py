"""Static GLB inspection copies, no baked procedural maps, lights or courtyard."""
import argparse
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def inspect():
    result = {}
    bpy.context.view_layer.update()
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH':
            continue
        mesh = ob.data
        if not mesh.uv_layers:
            raise ValueError('Missing UVs: '+ob.name)
        box = np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
        result[ob.name] = (len(mesh.loop_triangles),
                           sorted(m.name for m in mesh.materials),
                           np.stack((box.min(0),box.max(0))))
    return result


def transfer(folder,asset,out):
    bpy.ops.wm.open_mainfile(filepath=str(folder/(asset+'.blend')),load_ui=False,use_scripts=False)
    dst = out/(asset+'.glb')
    if dst.exists():
        raise FileExistsError(dst)
    if asset=='hall':
        for ob in list(bpy.data.collections['04 Courtyard'].objects):
            bpy.data.objects.remove(ob,do_unlink=True)
        anchor = bpy.data.objects.new('gulou_bld_chapel_01',None)
        bpy.context.scene.collection.objects.link(anchor)
    else:
        anchor = bpy.data.objects['gulou_bld_north_lobby_01']
    for ob in list(bpy.context.scene.objects):
        if ob.type=='MESH':
            ob.modifiers.clear()
            ob.parent = anchor
    meshes = {o.data for o in bpy.context.scene.objects if o.type=='MESH'}
    for mat in {m for mesh in meshes for m in mesh.materials}:
        shader = mat.node_tree.nodes.get('Principled BSDF')
        base = shader.inputs['Base Color']
        if base.is_linked:
            parent = base.links[0].from_node
            if parent.type=='VALTORGB':
                base.default_value = parent.color_ramp.evaluate(.5)
            else:
                base.default_value = mat.diffuse_color
        for socket in (base,shader.inputs['Normal']):
            for link in list(socket.links):
                mat.node_tree.links.remove(link)
    before = inspect()
    root_name = anchor.name
    status = bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',export_apply=False,
                                       export_yup=True,export_cameras=False,export_lights=False,
                                       export_texcoords=True,export_normals=True,
                                       export_animations=False,export_materials='EXPORT')
    if status!={'FINISHED'}:
        raise RuntimeError('Export cancelled')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(dst),merge_vertices=False)
    after = inspect()
    if before.keys()!=after.keys():
        raise ValueError(str(before.keys()^after.keys()))
    root = bpy.context.scene.objects[root_name]
    drift = 0.
    for name,(count,mats,box) in before.items():
        if after[name][:2]!=(count,mats) or bpy.context.scene.objects[name].parent!=root:
            raise ValueError('Mismatch: '+name+' '+str((count,mats,after[name][:2])))
        error = np.abs(box-after[name][2]).max()
        if not np.isfinite(error) or error>.0001:
            raise ValueError('Bounds: '+name+' '+str(error))
        drift = max(drift,float(error))
    return dict(mesh_objects=len(after), triangles=sum(t for t,_,_ in after.values()),
                materials=len({m for _,mats,_ in after.values() for m in mats}),
                root=root_name, max_bounds_error_mm=round(drift*1000,6),
                bytes=dst.stat().st_size,sha256=hashlib.sha256(dst.read_bytes()).hexdigest())


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    folder = args.directory.resolve()
    out = (args.output or folder/'preview').resolve()
    out.mkdir(parents=True,exist_ok=False)
    report = {key:transfer(folder,key,out) for key in ('north','hall')}
    with (out/'glb.json').open('x') as stream:
        json.dump(report,stream,indent=2)
        stream.write('\n')
    print(report)
