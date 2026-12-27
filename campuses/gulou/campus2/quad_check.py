"""Read back the six linkable study assets and sample circulation paths.

.venv-bpy/bin/python -I campuses/gulou/campus2/quad_check.py quads.blend report.json
The tests exercise camera-height rays only, not accessibility or solid collision.
"""
import hashlib
import json
from math import pi
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

# Reference test oracles in survey XY. Do not use the generator's scene instances.
# (turn, plan width, depth, main door axes in canonical drawing)
ASSETS = {
    'se': (-1,48.,80.,[0]),
    'sw': (1,48.,80.,[0]),
    'jia': (-1,11.96,31.56,[-7.89,7.89]),
    'bing': (0,31.56,11.96,[-7.89,7.89]),
    'wu': (1,12.48,45.,[-15.,0.,15.]),
    'xin': (1,12.48,45.,[-11.25,11.25]),
}


def dorm_clearance(mesh, half_depth, truss=True):
    """Conservative separation of the timber trusses and tiled weather skin.

    The six roof slope strips define a piecewise linear profile in section.
    A minimum along a straight truss edge occurs at its endpoints or where
    the edge crosses a strip boundary. Ignore the non-negative corner lift.
    """
    name = '_panel_' if truss else '_cream_'
    timber = next(i for i,m in enumerate(mesh.materials) if name in m.name)
    edges = np.empty(len(mesh.edges)*2,dtype=np.int32)
    lengths = np.empty(len(mesh.polygons),dtype=np.int32)
    mats = np.empty(len(mesh.polygons),dtype=np.int32)
    selected = np.empty(len(mesh.loops),dtype=np.int32)
    points = np.empty(len(mesh.vertices)*3,dtype='f')
    mesh.vertices.foreach_get('co',points)
    mesh.edges.foreach_get('vertices',edges)
    mesh.polygons.foreach_get('loop_total',lengths)
    mesh.polygons.foreach_get('material_index',mats)
    mesh.loops.foreach_get('edge_index',selected)
    target = np.unique(selected[np.repeat(mats==timber,lengths)])
    if not len(target):
        raise ValueError('Missing truss geometry')
    yz = points.reshape(-1,3)[edges.reshape(-1,2)[target],1:].astype('d')
    limits = np.linspace(-half_depth-.50,half_depth+.50,13)
    t = 1-abs(limits)/(half_depth+.50)
    heights = 7.44+4.45*(.546*t+.454*t*t)
    clearance = np.min(np.interp(yz[:,:,0],limits,heights)-yz[:,:,1])
    for boundary,h in zip(limits,heights):
        crossed = (yz[:,0,0]-boundary)*(yz[:,1,0]-boundary)<0
        if not np.any(crossed):
            continue
        a,b = yz[crossed,0],yz[crossed,1]
        k = (boundary-a[:,0])/(b[:,0]-a[:,0])
        clearance = min(clearance,np.min(h-a[:,1]-k*(b[:,1]-a[:,1])))
    if clearance<(.04 if truss else .12):
        raise ValueError(f'{mesh.name}: {name} clearance {clearance:.4f} m')
    return round(float(clearance),5)


def check_wall_bases(ob, key, axes):
    """Shoot 18 mm above each slab across transverse walls, outside the trim.

    Furniture belongs to a different object, so it cannot mask a floating wall.
    Probe the room side of each stair enclosure before reaching its lining.
    """
    long = key in ('wu','xin')
    length = 45. if long else 31.56
    bays = 15 if key=='wu' else 14 if long else 10
    count = 0

    def solid(x,y,z,sign,half):
        nonlocal count
        start = Vector((x+sign*.18,y,z+.018))
        hit, point, _, _ = ob.ray_cast(start,Vector((-sign,0,0)),distance=.24)
        if not hit or abs(point.x-(x+sign*half))>.002:
            raise ValueError(f'{key}: open wall base at {x:.3f}, {y}, {z}')
        count += 1

    for level in ([-3.,.48,3.96] if long else [.48,3.96]):
        for centre in axes:
            for side in (-1,1):
                solid(centre+side*1.494,-2.5,level,side,.058)
        if key=='wu':
            continue  # The converted research floor is open plan.
        for i in range(1,bays):
            x = length*(i/bays-.5)
            solid(x,2.5,level,-1,.068)
            if min(abs(x-a) for a in axes)>length/bays:
                solid(x,-2.5,level,-1,.068)
    return count


def check(key):
    turns, width, depth, axes = ASSETS[key]
    big = key in ('sw','se')
    long = key in ('wu','xin')
    col = bpy.data.collections['Asset '+key]
    objects = [o for o in col.all_objects if o.type=='MESH']
    result = dict(meshes=len(objects), lights=sum(o.type=='LIGHT' for o in col.all_objects),
                  vertices=0, triangles=0, uv_meshes=0, min_area_m2=1., circulation_rays=0)
    if not result['lights']:
        raise ValueError(f'{key}: expected lighting')
    points = []
    mats = set()
    for ob in objects:
        m = ob.data
        result['vertices'] += len(m.vertices)
        result['triangles'] += len(m.loop_triangles)
        mats.update(x.name for x in m.materials)
        uv = np.empty(len(m.loops)*2,dtype='f')
        m.uv_layers['UV0'].data.foreach_get('uv',uv)
        if not np.isfinite(uv).all():
            raise ValueError(ob.name+' invalid UV')
        result['uv_meshes'] += 1
        areas = np.empty(len(m.polygons),dtype='f')
        m.polygons.foreach_get('area',areas)
        if not np.isfinite(areas).all() or areas.min()<=1.e-10:
            raise ValueError(ob.name+' degenerate geometry')
        result['min_area_m2'] = min(result['min_area_m2'],float(areas.min()))
        q = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        points.extend(q)
        if not big and '_roof_' in ob.name:
            result['truss_to_tile_min_m'] = dorm_clearance(m,min(width,depth)/2)
        if not big and '_interior_' in ob.name:
            result['guard_to_tile_min_m'] = dorm_clearance(m,min(width,depth)/2,False)
            result['wall_base_rays'] = check_wall_bases(ob,key,axes)
        if 'envelope' in ob.name:
            span = np.ptp(q,axis=0)
            # The composite includes doors standing open and projecting steps.
            # Measure the lowest plinth course separately (63 mm projection).
            v = np.empty((len(m.vertices),3),dtype='f')
            m.vertices.foreach_get('co',v.ravel())
            floor = v[v[:,2] < v[:,2].min()+1e-4]
            survey = floor @ np.array(ob.matrix_world.to_3x3()).T
            measured = np.ptp(survey,axis=0)[:2]-.126
            if np.max(np.abs(measured-[width,depth]))>.002:
                raise ValueError(f'{key}: plinth {measured}')
            result['trim_span_m'] = np.round(span,4).tolist()
    result['materials'] = len(mats)
    result['bounds_m'] = np.round([np.min(points,axis=0),np.max(points,axis=0)],4).tolist()
    result['plan_m'] = [width,depth]

    def clear(p,q):
        rotate = Matrix.Rotation(turns*pi/2,3,'Z')
        for ob in objects:
            inv = ob.matrix_world.inverted()
            a = inv @ (rotate @ Vector(p))
            b = inv @ (rotate @ Vector(q))
            hit, point, _, _ = ob.ray_cast(a,(b-a).normalized(),distance=(b-a).length)
            if hit:
                raise ValueError(f'{key}: {p} to {q} blocked by {ob.name} at {point}')
        result['circulation_rays'] += 1

    for eye in (1.,1.64):
        for z in ([.48,4.52,8.56] if big else ([-3.,.48,3.96] if long else [.48,3.96])):
            reach = 29. if big else max(width,depth)/2-1
            y = -5. if big else 0.
            clear((-reach,y,z+eye),(reach,y,z+eye))
        for x in axes:
            if big:
                clear((x,-16.25,4.52+eye),(x,-5.,4.52+eye))
            else:
                # Vestibule bypass follows the wall to the left of each stair.
                clear((x,-7.4,.48+eye),(x,-5.10,.48+eye))
                clear((x,-5.10,.48+eye),(x-1.02,-5.10,.48+eye))
                clear((x-1.02,-5.10,.48+eye),(x-1.02,0.,.48+eye))
    return result


def main(path, out):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    if bpy.context.scene.unit_settings.system!='METRIC' or bpy.data.libraries:
        raise ValueError('Expected a self-contained metric project')
    bpy.context.view_layer.update()
    report = dict(units='m',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  blend_bytes=path.stat().st_size,assets={k:check(k) for k in ASSETS})
    with out.open('x') as f:
        json.dump(report,f,indent=2)
    print(json.dumps(report))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
