"""Add the calibrated North approach to an unopened copy of 06.
Inputs are immutable. Run in the Blender Python before the film exporter.
"""
from pathlib import Path
import sys,os,shutil,argparse,json
import numpy as np
import bpy
from math import sin,cos
from random import Random
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble6 import sha,array,load,open_scene,HEROES
from kit import mesh_check,uv0,json_write,Batch
from crown6 import stand


def stone(scene,source,target):
    o=scene.objects['gulou_terrain_site_02']
    prev=o.data
    if not np.array_equal(array(prev),np.array(source['vertices'],'f')):
        raise ValueError('Wrong surface')
    if len(prev.polygons)!=len(source['faces']):raise ValueError('Unexpected TIN')
    if not np.array_equal(array(prev),np.array(target['vertices'][:len(prev.vertices)],'f')):
        raise ValueError('Altered a control point')
    tags=np.asarray(source['index'])
    used=np.empty(len(tags),np.int32)
    prev.polygons.foreach_get('material_index',used)
    slots={}
    for i,key in enumerate(source['materials']):
        ids=np.unique(used[tags==i])
        if len(ids)!=1:raise ValueError((key,ids))
        slots[i]=int(ids[0])
    m=bpy.data.meshes.new('gulou_ground_court_06')
    m.from_pydata(target['vertices'],[],target['faces'])
    for mat in prev.materials:m.materials.append(mat)
    m.polygons.foreach_set('material_index',[slots[k] for k in target['index']])
    m.update()
    uv0(m)
    if mesh_check(m)!=len(target['faces']):raise ValueError('New untriangulated terrain')
    o.data=m
    o['revision']='06 | new courtyard and paths, identical underlying triangles subdivided in place'
    # Eighteen 05 overlay triangles used to give the stair foot a splayed
    # approach. 06 reproduces the flare in the TIN itself, so do not print
    # the old overlay on top of it. Retain all eight stone courses.
    obj=scene.objects['gulou_terrace_steps_05']
    m=obj.data
    coords=array(m)
    stop=len(coords)-54
    if any(len(p.vertices)!=3 or min(p.vertices)<stop for p in m.polygons[-18:]) or (
        any(max(p.vertices)>=stop for p in m.polygons[:-18])):
        raise ValueError('Unexpected 05 flared approach')
    keep=m.polygons[:-18]
    q=bpy.data.meshes.new('gulou_terrace_steps_stone_06')
    q.from_pydata(coords[:stop].tolist(),[],[tuple(p.vertices) for p in keep])
    for mat in m.materials:q.materials.append(mat)
    q.polygons.foreach_set('material_index',[p.material_index for p in keep])
    q.update()
    uv0(q)
    if mesh_check(q)+18!=len(m.loop_triangles):raise ValueError('Lost step')
    obj.data=q
    return dict(treads=8,stone_triangles=len(q.loop_triangles),removed_flare=18)


def transplant(sc,beds,grass):
    for name,point in beds['edit'].items():
        obj=sc.objects[name]
        obj.location=point
        if 'proxy06' in obj:bpy.data.objects[obj['proxy06']].location=point
    lamps=sc.objects['gulou_lamps_02'].data
    pos=array(lamps).reshape(-1,44,3)
    for k,delta in beds['lights'].items():pos[int(k)]+=delta
    lamps.vertices.foreach_set('co',pos.ravel())
    lamps.update()
    with np.load(grass) as file:
        for k in file.files:
            rows=file[k]
            size=beds['turf'][k]['size']
            ids=rows[:,0].astype(int)
            delta=rows[:,None,1:].astype('f')
            m=sc.objects[k].data
            xyz=array(m).reshape(-1,size,3)
            xyz[ids]+=delta
            m.vertices.foreach_set('co',xyz.ravel())
            if m.shape_keys:
                for layer in m.shape_keys.key_blocks:
                    layer.data.foreach_get('co',xyz.ravel())
                    xyz[ids]+=delta
                    layer.data.foreach_set('co',xyz.ravel())
            m.update()


def paths(src,det,out):
    """Keep every stone outside the new inlay and preserve its material.

    Re-author only the linked copy of street.blend. Avoid changing transforms
    and vertex positions of other objects, especially the animated plane trees.
    """
    from publicway import street_lip
    sc=open_scene(src/'street.blend')
    ob=sc.objects['gulou_way_edge_garden']
    data=ob.data
    if data.shape_keys is not None or ob.location.length>.0001:raise ValueError('Garden basis')
    pos=array(data).reshape(-1,8,3)
    f=np.empty(len(data.loops),'i')
    data.loops.foreach_get('vertex_index',f)
    f=f.reshape(-1,6,4)
    slots=np.empty(len(data.polygons),'i')
    data.polygons.foreach_get('material_index',slots)
    slots=slots.reshape(-1,6)
    if np.any(f//8!=np.arange(len(pos))[:,None,None]):raise ValueError('Stone order')
    a=det['angle']
    local=pos[:,:,:2]@np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
    bounds=np.array(det['bounds']).reshape(2,2)
    outside=np.any((np.min(local,1)>bounds[1]+.015)|(np.max(local,1)<bounds[0]-.015),axis=1)
    n=int(outside.sum())
    if n==len(pos) or len(pos)-n>1000:raise ValueError('Stone location')
    group=Batch()
    group.v=pos[outside].reshape(-1,3).tolist()
    group.f=((f[outside]%8)+8*np.arange(n)[:,None,None]).reshape(-1,4).tolist()
    group.m=slots[outside].ravel().tolist()
    rng=Random(1937)
    for e in det['stones']:
        x,y=np.asarray(e).reshape(2,3)
        delta=.003*(y-x)/np.linalg.norm(y-x)
        street_lip(group,rng.randrange(len(data.materials)),x+delta,y-delta,.077,.038,-.113)
    m=bpy.data.meshes.new('gulou_way_edge_court_06')
    m.from_pydata(group.v,[],group.f)
    for mat in data.materials:m.materials.append(mat)
    m.polygons.foreach_set('material_index',group.m)
    m.update()
    uv0(m)
    ob.data=m
    triangles=mesh_check(m)
    if triangles!=12*(n+len(det['stones'])):raise ValueError('Kerb count')
    note=dict(original=len(pos),kept=n,removed=len(pos)-n,new=len(det['stones']),triangles=triangles)
    ledger=load(src/'street.json')
    if ledger['street']['edge_garden']!=len(pos)*12:raise ValueError('Source mismatch')
    ledger['street']['edge_garden']=triangles
    ledger['court']=note
    json_write(out/'street.json',ledger)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'street.blend'),compress=True)
    return note


def apply(src,court,marks,out,link):
    b=load(marks/'beds.json')
    info=load(court/'court.json')
    if sha(src/'metric.json')!=info['basis_sha256'] or sha(court/'metric.json')!=b['ground']:
        raise ValueError('Incompatible site')
    if (src/'court.json').exists() or load(src/'campus.json')['draft']:
        raise ValueError('A fresh full assembly is required')
    out.mkdir(exist_ok=False,parents=True)
    # The optional local cache shares only immutable, complete input files.
    # Work on the opened project in memory. Store a *new* relative assembly.
    def record(folder,name):
        path=folder/name
        if not path.is_file() or path.is_symlink():raise FileNotFoundError(path)
        if link:os.link(path,out/name)
        else:shutil.copy2(path,out/name)
    for k in (*HEROES,'public','district','context'):record(src,k+'.blend')
    for k in (*[key+'-06' for key in HEROES],'public','district','context','contour','siting'):
        record(src,k+'.json')
    record(src,'cover.npz')
    for k in ('metric.json','court.json'):record(court,k)
    for k in ('beds.json','grass.npz','garden.json'):record(marks,k)
    street=paths(src,b['edging'],out)
    print('Replaced edging',street,flush=True)
    sc=open_scene(src/'campus.blend')
    if sc.get('court06'):raise ValueError('Already refitted')
    movement=load(src/'movement.json')
    base=load(src/'metric.json')
    design=load(out/'metric.json')
    note=stone(sc,base['surface'],design['surface'])
    print('Checked inlay',note,flush=True)
    transplant(sc,b,out/'grass.npz')
    stats=stand(sc,b)
    movement['court']=dict(steps=note,edging=street,templates=stats,trees=len(b['trees']),
                  changed=len(b['edit']),lights=len(b['lights']),new_lights=len(b['centreline_lamps']),
                  uv0=True,areas=info['mesh'])
    sc['court06']='VR59 f + d. Interpreted planting. First flight of eight steps kept.'
    print('New garden',stats,flush=True)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'campus.blend'),compress=True,relative_remap=False)
    json_write(out/'movement.json',movement)


def audit(sc,dest):
    b=load(dest/'beds.json')
    stats=load(dest/'movement.json')['court']
    if not sc.get('court06') or sha(dest/'metric.json')!=b['ground']:raise ValueError('Geometry edition')
    if len(b['trees'])!=stats['trees']:raise ValueError('Crown manifest')
    for j,item in enumerate(b['trees']):
        o=sc.objects[f'gulou_court_tree_{j:02}_06']
        if (Vector(item['xyz'])-o.location).length>.00006:raise ValueError(o.name)
        if o.instance_collection.name!='G06_court006_'+item['form']:raise ValueError('Species')
    for k,item in stats['templates'].items():
        form='lantern' if k=='lamp' else k
        ob=bpy.data.collections['G06_court006_'+form].objects[0]
        if mesh_check(ob.data)!=item['triangles']:raise ValueError(k)
    for j,pos in enumerate(b['centreline_lamps']):
        if (sc.objects[f'gulou_court_light_{j}_06'].location-Vector(pos)).length>.00004:
            raise ValueError('Garden lamp')
    if mesh_check(sc.objects['gulou_terrace_steps_05'].data)!=stats['steps']['stone_triangles']:
        raise ValueError('Stone treads')
    if mesh_check(bpy.data.objects['gulou_way_edge_garden'].data)!=stats['edging']['triangles']:
        raise ValueError('Outdated garden stones')
    return stats


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('court',type=Path)
    cli.add_argument('beds',type=Path)
    cli.add_argument('new',type=Path)
    cli.add_argument('--link-cache',action='store_true')
    a=cli.parse_args()
    apply(a.source.resolve(),a.court.resolve(),a.beds.resolve(),a.new.resolve(),a.link_cache)
