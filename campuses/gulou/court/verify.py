"""Reopen each saved study and test actual surfaces, not builder variables."""
import argparse
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def require(ok, why):
    if not ok:
        raise ValueError(why)


def geometry(scene):
    objects = [o for o in scene.objects if o.type=='MESH']
    meshes = set(o.data for o in objects)
    for mesh in meshes:
        v = np.empty((len(mesh.vertices),3),dtype=np.float32)
        mesh.vertices.foreach_get('co',v.ravel())
        require(len(v)>0 and np.isfinite(v).all(),mesh.name)
        require(mesh.materials and mesh.uv_layers.active,mesh.name+' missing UV or material')
        uv = np.empty(2*len(mesh.loops),dtype=np.float32)
        mesh.uv_layers.active.data.foreach_get('uv',uv)
        require(np.isfinite(uv).all() and np.ptp(uv)>.00001,mesh.name+' UV')
    require(not bpy.data.libraries,'Unexpected external link')
    require(not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file],
            'Unpacked image dependency')
    return {
        'mesh_objects':len(objects),
        'mesh_data':len(meshes),
        'base_triangles_unique':sum(len(m.loop_triangles) for m in meshes),
        'base_triangles_instanced':sum(len(o.data.loop_triangles) for o in objects),
        'materials':len({mat for m in meshes for mat in m.materials}),
        'cameras':scene['views'].split(',')
    }


def inspect(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    require(scene['study']==path.stem and scene.unit_settings.scale_length==1 and
            scene.unit_settings.system=='METRIC', 'Wrong project or units')
    result = geometry(scene)
    for key in result['cameras']:
        require(scene.objects[key].type=='CAMERA',key)
    graph = bpy.context.evaluated_depsgraph_get()

    def ray(p,d,length=80):
        hit,point,_,_,obj,_ = scene.ray_cast(graph,Vector(p),Vector(d),distance=length)
        return (point,obj.name) if hit else (None,'')

    def clear(a,b):
        d = Vector(b)-Vector(a)
        p,ob = ray(a,d.normalized(),d.length)
        require(p is None,f'Blocked segment {a} to {b} by {ob} at {p}')

    def flight(points):
        floors, head = [], []
        for x,y,level in points:
            p = (x,y,level+.23)
            hit,name = ray(p,(0,0,-1))
            require(hit is not None and abs(hit.z-level)<.003, f'Wrong level {name}, {p} hit {hit}')
            floors.append(round(hit.z,4))
            ceiling,name = ray(p,(0,0,1))
            if ceiling is not None:
                head.append(ceiling.z-hit.z)
                require(head[-1]>1.96,f'Headroom {p} at {name}, {head[-1]}')
        return dict(z_m=floors, min_headroom_m=round(min(head),3) if head else None)

    if path.stem=='north':
        for s,key in [(-1,'west'),(1,'east')]:
            result[key] = flight([
                (s*(1.47+.286*(i+.5)),-3.38,1.065+.175*(i+1)) if i<4 else
                (s*3.45,-4.188-.286*(i-3.5),1.065+.175*(i+1)) for i in range(20)])
            clear((s*3.45,-8.63,5.88),(s*3.45,-9.97,5.88))
        clear((0,.66,2.58),(0,-10.85,2.58))
    else:
        roof = bpy.data.collections['02 Tiled roofs']
        high = max((o.matrix_world@Vector(b)).z for o in roof.objects for b in o.bound_box)
        require(abs(high-13.727)<.01,f'Ridge {high}')
        result['roof_z_m'] = round(high,4)
        count = sum(o.type=='MESH' and o.data.name=='gulou_hall_seat' for o in scene.objects)
        require(count==666,'Seat instance loss')
        result['seat_instances'] = count
        result['front_steps'] = flight([(19.175-(i+.5)*2.225/6,0,-.85+(i+1)*.85/6) for i in range(6)])
        for s,key in [(-1,'south'),(1,'north')]:
            result[key] = flight([
                (13.14+.21*(i+.5),5.31*s,4.15*(i+1)/24) if i<11 else
                (15.45-.245*(i-10.5),6.4*s,4.15*(i+1)/24) for i in range(24)])
            clear((12.67,s*3.88,1.46),(12.67,s*5.18,1.46))
            clear((12.42,s*6.4,5.64),(11.47,s*6.4,5.64))
            for height in (.18,.76,1.56,1.92):
                clear((17.32,s*.47,height),(-7.59,s*.47,height))
        clear((19.35,0,1.63),(-11.1,0,1.63))
        result['east_axis'] = 'Clear to stage at z=1.63. Sampled aisle at y=+/-0.47.'
        result['inscription_meshes'] = sum(o.name.startswith('gulou_bld_chapel_script') for o in scene.objects)
    result['blend_bytes'] = path.stat().st_size
    result['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    folder = parser.parse_args().directory.resolve()
    data = {'blender':bpy.app.version_string,'north':inspect(folder/'north.blend'),
            'hall':inspect(folder/'hall.blend')}
    with (folder/'inspection.json').open('x') as f:
        json.dump(data,f,indent=2)
        f.write('\n')
    print('Verified both scenes, 94 treads and sampled sightlines')
