"""Reopen and inspect the three self-contained Gulou assets without saving them.

.venv-bpy/bin/python -I campuses/gulou/campus/check.py PROJECT_DIR NEW_REPORT.json

Counts use base meshes before modifiers. An instanced count includes each
mesh object sharing the same data. Blender-only landscape props are listed
separately when they have no UVs and do not sample images.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'court')]
import north
from verify import inspect as inspect_hall, require

LANDSCAPE = {'north':'Landscape', 'hall':'04 Courtyard', 'west':'04 West garden'}


def stats(objects):
    meshes = {o.data for o in objects}
    require(meshes, 'No base geometry')
    return {
        'mesh_objects':len(objects),
        'mesh_data':len(meshes),
        'uv_mesh_data':sum(m.uv_layers.active is not None for m in meshes),
        'vertices_unique':sum(len(m.vertices) for m in meshes),
        'vertices_instanced':sum(len(o.data.vertices) for o in objects),
        'triangles_unique':sum(len(m.loop_triangles) for m in meshes),
        'triangles_instanced':sum(len(o.data.loop_triangles) for o in objects),
        'materials':len({m for mesh in meshes for m in mesh.materials}),
        'top_z_m':round(max((o.matrix_world @ Vector(b)).z for o in objects for b in o.bound_box),5),
    }


def geometry(scene,key):
    require(scene.unit_settings.system=='METRIC' and scene.unit_settings.scale_length==1,
            f'{key}: one metre per unit required')
    require(not bpy.data.libraries,f'{key}: external .blend dependency')
    meshes = [o for o in scene.objects if o.type=='MESH']
    garden = bpy.data.collections[LANDSCAPE[key]]
    building = [o for o in meshes if garden not in o.users_collection[:]]
    assets = {o.data for o in building}
    cameras = {o.name for o in scene.objects if o.type=='CAMERA'}
    expected = set(north.CAMERAS if key=='north' else scene['views'].split(','))
    if key=='north':
        expected.update(['portal','hero','overview'])
    require(scene.camera and expected<=cameras,f'{key}: missing cameras {expected-cameras}')
    for ob in meshes:
        require(np.isfinite(np.asarray(ob.matrix_world)).all(),ob.name+' nonfinite transform')
        require(ob.material_slots and all(s.material for s in ob.material_slots),ob.name+' unassigned slot')
    materials = {slot.material for ob in meshes for slot in ob.material_slots}
    with_map = set()
    images = set()
    for m in materials:
        require(m.use_nodes and m.node_tree,m.name+' missing shader')
        require(any(n.type=='OUTPUT_MATERIAL' and n.is_active_output and n.inputs['Surface'].is_linked
                    for n in m.node_tree.nodes),m.name+' missing surface output')
        for node in m.node_tree.nodes:
            if node.type in {'TEX_IMAGE','TEX_ENVIRONMENT'}:
                require(node.image is not None,m.name+' empty image node')
                with_map.add(m)
                images.add(node.image)
    for image in bpy.data.images:
        if image.source=='FILE' or image in images:
            require(image.packed_file and image.packed_file.size>0 and min(image.size)>0,
                    f'{key}: unreadable or unpacked image {image.name}')
    no_uv = []
    for m in {o.data for o in meshes}:
        points = np.empty((len(m.vertices),3),dtype=np.float32)
        m.vertices.foreach_get('co',points.ravel())
        require(len(points)>0 and m.polygons and np.isfinite(points).all(),m.name+' empty or invalid geometry')
        slots = np.empty(len(m.polygons),dtype=np.int32)
        m.polygons.foreach_get('material_index',slots)
        require(0<=slots.min()<=slots.max()<len(m.materials),m.name+' invalid material index')
        if not m.uv_layers.active:
            require(m not in assets and not with_map.intersection(m.materials),
                    m.name+' missing architectural or textured UVs')
            no_uv.append(m.name)
            continue
        coords = np.empty((len(m.loops),2),dtype=np.float32)
        m.uv_layers.active.data.foreach_get('uv',coords.ravel())
        require(np.isfinite(coords).all() and np.ptp(coords,axis=0).min()>1.e-7,m.name+' invalid UVs')
    return dict(units='m',building=stats(building),scene=stats(meshes),cameras=sorted(cameras),
                packed_shader_images=len(images),image_materials=len(with_map),
                landscape_without_uv=sorted(no_uv))


def headroom(scene,graph,x,y,floor):
    p = Vector((x,y,floor+.015))
    hit,ceiling,_,_,obj,_ = scene.ray_cast(graph,p,Vector((0,0,1)))
    require(hit and ceiling.z-floor>1.96,f'Headroom at {p}, hit {obj} at {ceiling}')
    return round(ceiling.z-floor,4)


def north_rays():
    require(bpy.data.objects['gulou_bld_north_01'].get('revision')=='campus-01','Wrong North revision')
    result = north.verify()
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    clearance = {}
    for sign,side in ((-1,'west'),(1,'east')):
        central = [(sign*(1.47+.286*(i+.5)),-3.38) if i<4 else
                   (sign*3.45,-4.188-.286*(i-3.5)) for i in range(20)]
        wings = [(sign*(26.55+.28*(i+.5)),2.126) if i<14 else
                 (sign*(30.47-.28*(i-13.5)),-2.126) for i in range(20)]
        for key,points in ((side,central),('side_'+side,wings)):
            floors = result['staircase_m'][key]
            clearance[key] = [headroom(scene,graph,x,y,z) for (x,y),z in zip(points,floors,strict=True)]
    result['headroom_m'] = clearance
    result['min_headroom_m'] = {k:min(v) for k,v in clearance.items()}
    return result


def west_rays():
    scene = bpy.context.scene
    require(scene.get('study')=='west','Wrong West revision')
    graph = bpy.context.evaluated_depsgraph_get()
    floors,clearance = [],[]
    for i in range(9):
        z = .12+(1.548-.12)*(i+1)/9
        x = 5.386-.289*(i+.5)
        hit,floor,_,_,ob,_ = scene.ray_cast(graph,Vector((x,0,z+.29)),Vector((0,0,-1)))
        require(hit and abs(floor.z-z)<.001,f'West tread {i+1} at {floor}, {ob}')
        floors.append(round(floor.z,4))
        clearance.append(headroom(scene,graph,x,0,floor.z))
    for y in (-.57,0,.57):
        hit,p,_,_,ob,_ = scene.ray_cast(graph,Vector((15,y,2.34)),Vector((-1,0,0)),distance=15)
        require(not hit,f'West entry blocked by {ob} at {p}')
    return dict(staircase_m=floors,headroom_m=clearance,min_headroom_m=min(clearance),
                entry_clear_rays=3,footprint_m=[round(x,3) for x in scene['footprint_m']])


def inspect(path):
    key = path.stem
    if key=='hall':
        # Historical hall inspection already reopens the file and tests the
        # roof, seats, front stairs, two balcony flights and east aisle.
        rays = inspect_hall(path)
        require(bpy.context.scene.get('revision')=='gulou_bld_chapel_02','Wrong Day Chapel revision')
        for field in ('blend_bytes','sha256','cameras','materials','mesh_objects','mesh_data',
                      'base_triangles_instanced','base_triangles_unique'):
            rays.pop(field)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        rays = north_rays() if key=='north' else west_rays()
    result = geometry(bpy.context.scene,key)
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream,'sha256').hexdigest()
    result.update(blend_bytes=path.stat().st_size,sha256=digest,measurements=rays)
    print(key,result['building'],'packed images',result['packed_shader_images'],
          'landscape meshes without UVs',len(result['landscape_without_uv']),flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    folder = args.directory.resolve()
    result = dict(blender=bpy.app.version_string)
    for key in LANDSCAPE:
        result[key] = inspect(folder/(key+'.blend'))
    with args.output.open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')


if __name__=='__main__':
    main()
