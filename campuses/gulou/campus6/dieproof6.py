"""Reimport the closed glTF die in Blender and photograph the result.
The original study and files remain untouched. The comparisons use the
same cameras and lights with both the surroundings and leaf shadows off.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stoneplate6 import sha,save_json,survey
from bakedate6 import NX,NY


def coords(mesh):
    p=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',p.ravel())
    return p.astype(float)


def triangles(mesh):
    mesh.calc_loop_triangles()
    index=np.empty((len(mesh.loop_triangles),3),dtype='i')
    mesh.loop_triangles.foreach_get('vertices',index.ravel())
    if index.shape!=(609452,3):raise ValueError('Unexpected triangle count')
    return index


def geometry(mesh,master):
    # The importer may split corners at seams. Identify a site by its
    # exact position in the imported mesh, then weld only for this check.
    raw=coords(mesh)
    orig=coords(master)
    sites,ids=np.unique(raw,axis=0,return_inverse=True)
    ids=ids.reshape(-1)
    if len(sites)!=len(orig) or len(orig)!=304728:
        raise ValueError(('Site count',len(sites),len(orig)))
    sites+=np.array([.603,0.,.015])
    depth_front=sites[:,1]<.1
    top=NX*NY
    if depth_front.sum()!=top:raise ValueError('Unexpected grid size')
    def lattice(q):
        i=np.rint(q[:,0]*(NX-1)/1.206).astype(int)
        j=np.rint((q[:,2]+.164)*(NY-1)/.358).astype(int)
        return i+j*NX
    front_ids=lattice(sites[depth_front])
    if not np.array_equal(np.sort(front_ids),np.arange(top)):raise ValueError('Duplicate front')
    names=np.empty(len(sites),dtype='i')
    names[depth_front]=front_ids
    rear=np.full(top,-1,dtype='i')
    rear[lattice(orig[top:])]=np.arange(top,len(orig))
    names[~depth_front]=rear[lattice(sites[~depth_front])]
    if not np.array_equal(np.sort(names),np.arange(len(orig))):raise ValueError('Side wall')
    error=np.abs(sites-orig[names])
    maximum=error.max(axis=0)
    if maximum.max()>1.e-5:raise ValueError(('Registration',maximum))
    pts=ids.copy()
    pts[:]=names[ids]
    tri=triangles(mesh)
    ind=pts[tri].astype(np.int64)
    # Front must match the author's diagonals AND directed faces. The
    # cyclic choice of first corner in a triangle is immaterial.
    select=np.all(ind<top,axis=1)
    def codes(idx):
        if len(idx)!=601520:raise ValueError('Carved surface count')
        idx=idx.astype(np.int64)
        k=np.argmin(idx,axis=1)[:,None]
        i=np.take_along_axis(idx,(k+np.arange(3))%3,axis=1)
        return np.sort((i[:,0]*top+i[:,1])*top+i[:,2])
    old=triangles(master)
    if not np.array_equal(codes(ind[select]),codes(old[np.all(old<top,axis=1)])):
        raise ValueError('Wrong front splits / reversed faces')
    l=ind.ravel()
    r=ind[:,[1,2,0]].ravel()
    f=np.sort(l*len(orig)+r)
    if np.any(np.diff(f)==0) or not np.array_equal(f,np.sort(r*len(orig)+l)):
        raise ValueError('Non-manifold or reversed surface')
    if len(orig)-len(f)//2+len(ind)!=2:raise ValueError('Euler')
    volume=0.
    for start in range(0,len(tri),32768):
        a,b,c=(raw[d] for d in tri[start:start+32768].T)
        cross=np.cross(b-a,c-a)
        if (cross*cross).sum(axis=1).min()<=1.e-21:raise ValueError('Flat triangle')
        volume+=float((a*cross).sum()/6)
    if volume<=0:raise ValueError('Inside out')
    matidx=np.zeros(len(mesh.polygons),dtype='i')
    mesh.polygons.foreach_get('material_index',matidx)
    if not np.array_equal(matidx==0,select):raise ValueError('Material boundaries')
    # On import Blender has converted glTF +Y up and the top-left texture
    # convention back to +Z up, bottom-left UVs. Verify every front loop.
    u=mesh.uv_layers.active
    values=np.zeros((len(mesh.loops),2),dtype='f')
    u.data.foreach_get('uv',values.ravel())
    order=np.empty(len(mesh.loops),dtype='i')
    mesh.loops.foreach_get('vertex_index',order)
    mark=np.repeat(select,3)
    mapped=pts[order[mark]]
    truth=np.column_stack([(mapped%NX)/(NX-1),(mapped//NX)/(NY-1)])
    delta_uv=float(np.max(abs(values[mark]-truth)))
    if delta_uv>1.e-6:raise ValueError('Reversed or misplaced UVs')
    return dict(vertices=len(raw),sites=len(sites),triangles=len(tri),
                front_triangles=int(select.sum()),orientation='outward',volume_m3=volume,
                coordinate_errors_m=maximum.tolist(),uv_error=delta_uv)


def materials(ob,source):
    found=[]
    check={v['sha256']:k for k,v in source['channels'].items()}
    for mat in ob.data.materials:
        for n in mat.node_tree.nodes:
            if n.type!='TEX_IMAGE':continue
            img=n.image
            if not img.packed_file:raise ValueError('Unpacked map')
            key=check[hashlib.sha256(img.packed_file.data).hexdigest()]
            space='sRGB' if key=='albedo' else 'Non-Color'
            if img.colorspace_settings.name!=space:raise ValueError('Wrong colour transform on '+key)
            found.append(key)
    if sorted(set(found))!=['albedo','normals','orm']:raise ValueError('Missing maps')
    paint=ob.data.materials[0]
    p,=[n for n in paint.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    for pin in ['Base Color','Roughness','Normal']:
        if not p.inputs[pin].is_linked:raise ValueError(pin)
    if p.inputs['Normal'].links[0].from_node.type!='NORMAL_MAP':raise ValueError('Tangent frame')
    return sorted(set(found))


def prove(o):
    record=json.loads(o.glb.with_suffix('.json').read_bytes())
    if (sha(o.glb)!=record['glb']['sha256'] or sha(o.master)!=record['source']['blend']
            or record['study']):raise ValueError('Use original GLB and master')
    o.output.mkdir()
    bpy.ops.wm.open_mainfile(filepath=str(o.master),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if survey(sc)['geometry']!=json.loads(o.master.with_suffix('.stone.json').read_bytes())['geometry']:
        raise ValueError('Different photographic set')
    info=record['source']
    plate=sc.objects['North · 1919']
    original=plate.matrix_world.copy()
    if max(abs(a-b) for r,s in zip(info['local_to_campus'],original) for a,b in zip(r,s))>1.e-6:
        raise ValueError('Site placement')
    before=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(o.glb),merge_vertices=False,import_pack_images=True)
    die,=[ob for ob in sc.objects if ob not in before and ob.type=='MESH']
    if die.matrix_world!=Matrix.Identity(4):raise ValueError('Transformed mesh')
    result=geometry(die.data,plate.data)
    result.update(sha256=sha(o.glb),blend=sha(o.master),maps=materials(die,record),version=bpy.app.version_string)
    print('Checked',result,flush=True)
    save_json(o.output/'inspection.json',result)
    if o.skip:return
    die.matrix_world=original@Matrix.Translation(Vector((.603,0.,.015)))
    for ob in sc.objects:
        if ob.type not in ('LIGHT','CAMERA','EMPTY'):ob.hide_render=True
    bpy.context.view_layer.update()
    sc.render.resolution_x=o.width
    sc.render.resolution_y=o.width*2//3
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED'
    sc.render.threads=o.threads
    sc.render.use_overwrite=False
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=98
    sc.cycles.samples=o.samples
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_persistent_data=False
    photos={}
    for view in o.frames:
        sc.frame_set(view)
        key=sc.camera['gulou_cut']
        for source in ['nodes','bake']:
            plate.hide_render=source=='bake'
            die.hide_render=not plate.hide_render
            bpy.context.view_layer.update()
            out=o.output/(key+'-'+source+'.jpg')
            sc.render.filepath=str(out)
            bpy.ops.render.render(write_still=True)
            photos[out.name]=sha(out)
    save_json(o.output/'proof.json',dict(photos=photos,source=result['sha256'],samples=o.samples,width=o.width))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('master','glb','output'):p.add_argument(arg,type=lambda q:Path(q).resolve())
    p.add_argument('--width',type=int,default=828)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--frames',type=int,nargs='+',choices=[1,2,3,6],default=[2,6])
    p.add_argument('--skip',action='store_true')
    prove(p.parse_args())
