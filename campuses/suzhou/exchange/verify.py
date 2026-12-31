"""Reopen the written geometry in a fresh Blender scene and measure it.

Checks geometry matching including UV existence, material links, public source
instance matrices and complete local vertex sets before the world comparison.
"""
from pathlib import Path
from contextlib import contextmanager
import argparse
import hashlib
import json
from math import sin,cos
import os
import resource
import shutil
import sys
import time
from zipfile import ZipFile
import bpy
from mathutils import Matrix
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model,smooth_surface
from catalog import DEFAULT,bundles,local_pose,viewset


def canonical(v):
    v=np.ascontiguousarray(v,dtype='<f4')
    return np.unique(v,axis=0)


def edit_faces(mesh,v,f,m,p,materials):
    """Test every loop of the editable master against the source polygons."""
    n=len(f)
    start=np.empty(n,np.int32)
    mesh.polygons.foreach_get('loop_start',start)
    sizes=np.diff(np.r_[start,len(mesh.loops)])
    if not np.array_equal(sizes,3+(f[:,2]!=f[:,3])):
        raise ValueError(('face boundaries',p['key']))
    idx=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',idx)
    points=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',points.ravel())
    if not np.bincount(idx,minlength=len(points)).all():
        raise ValueError(('isolated vertices',p['key']))
    source=f[np.arange(4)<sizes[:,None]]
    if not np.array_equal(points[idx],v[source]):
        raise ValueError(('ordered corners',p['key']))
    mat=np.empty(n,np.int32)
    mesh.polygons.foreach_get('material_index',mat)
    ids={'suzhou_mat_'+a[0]+'_01':i for i,a in enumerate(materials)}
    if not np.array_equal(np.array([ids[s.name] for s in mesh.materials])[mat],m):
        raise ValueError(('material assignment',p['key']))
    axes=np.abs(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])).argmax(1)
    axes=np.repeat(axes,sizes)
    expected=np.column_stack((v[source,(axes==0).astype(int)],
                              v[source,2-(axes==2).astype(int)]))
    uv=np.empty((len(source),2),np.float32)
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    if not np.array_equal(expected,uv):raise ValueError(('UV0 by corner',p['key']))
    return dict(polygons=n,loops=len(source),pruned=len(v)-len(points))


def inspect_mesh(mesh,v,f,p):
    if not mesh.uv_layers or not mesh.uv_layers.active:raise ValueError(('missing UV',p['key']))
    if not mesh.materials or any(m is None for m in mesh.materials):
        raise ValueError(('material slots',p['key']))
    q=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',q.ravel())
    if not np.all(np.isfinite(q)):raise ValueError('invalid positions')
    mesh.calc_loop_triangles()
    triangles=len(mesh.loop_triangles)
    if triangles!=p['triangles']:raise ValueError(('topology',p['key'],triangles,p['triangles']))
    uv=np.empty(2*len(mesh.loops),np.float32)
    mesh.uv_layers.active.data.foreach_get('uv',uv)
    if not np.all(np.isfinite(uv)):raise ValueError(('UV coordinates',p['key']))
    if p['key']=='east_forecourt':
        # Test the actual corner normals, including normals imported from glTF.
        # Smooth interpolation on the slab produced a false curved reflection.
        water=[i for i,m in enumerate(mesh.materials) if '_pond_' in m.name]
        corners=[k for poly in mesh.polygons
                 if poly.material_index in water and poly.normal.z>.9999 for k in poly.loop_indices]
        if len(corners)<4 or min(mesh.corner_normals[k].vector.z for k in corners)<.9999:
            raise ValueError(('reflecting plane normals',p['key'],water,len(corners)))
    source=canonical(v[np.unique(f)])
    found=canonical(q)
    if len(found)!=len(source):raise ValueError(('vertices',p['key'],len(found),len(source)))
    max_delta=np.max(np.linalg.norm(source-found,axis=1))
    if max_delta>.00005:raise ValueError(('local vertex error',p['key'],max_delta))
    return dict(vertex_delta_m=float(max_delta),triangles=triangles,unique_positions=len(found),
                imported_vertices=len(q),radius=float(np.max(np.linalg.norm(found,axis=1))))


def check_views(scene,asset):
    """Project the reopened vertices through the actual Blender cameras."""
    depsgraph=bpy.context.evaluated_depsgraph_get()
    w=scene.render.resolution_x;h=scene.render.resolution_y
    if w*9!=h*16:raise ValueError(('asset frame aspect ratio',w,h))
    views={}
    for name,info in viewset(asset).items():
        cam=scene.objects[name]
        if ('ortho' in info)!=(cam.data.type=='ORTHO'):
            raise ValueError(('projection',name,cam.data.type))
        mat=cam.calc_matrix_camera(depsgraph,x=w,y=h)@cam.matrix_world.inverted()
        views[name]=(np.asarray(mat),np.full(3,np.inf),np.full(3,-np.inf))
    coords={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        mesh=obj.data
        if mesh not in coords:
            xyz=np.empty(len(mesh.vertices)*3,np.float32)
            mesh.vertices.foreach_get('co',xyz)
            coords[mesh]=xyz.reshape(-1,3)
        transform=np.asarray(obj.matrix_world)
        for name,(m,lo,hi) in views.items():
            t=m@transform
            p=coords[mesh]@t[:,:3].T+t[:,3]
            if p[:,3].min()<=0:raise ValueError(('behind view',asset['id'],name,obj.name))
            q=p[:,:3]/p[:,3:]
            np.minimum(lo,q.min(0),out=lo)
            np.maximum(hi,q.max(0),out=hi)
    result={}
    for name,(_,lo,hi) in views.items():
        if np.any(lo>=hi) or lo[2]<-1. or hi[2]>1.:
            raise ValueError(('depth clips',asset['id'],name,lo,hi))
        margins=np.r_[lo[:2]+1,1-hi[:2]]*.5
        fill=(hi[:2]-lo[:2])*.5
        if margins.min()<.05 or fill.max()<.84:
            raise ValueError(('framing',asset['id'],name,margins,fill))
        result[name]=dict(min_margin=float(margins.min()),fill_xy=fill.tolist())
    return result


def campus_views(scene,data):
    """Check all named camera poses, including tilt-shift and banked views."""
    maxima=np.zeros(4)
    shifted=rolled=ortho=0
    for name,c in data['cameras'].items():
        ob=scene.objects.get(name)
        if not ob or ob.type!='CAMERA':raise ValueError(('camera',name))
        cam=ob.data
        m=np.asarray(ob.matrix_world)
        eye=np.array(c['eye'])
        f=c['target']-eye
        f=f/np.linalg.norm(f)
        side=np.cross(f,[0,0,1] if abs(f[2])<.999999 else [0,1,0])
        side=side/np.linalg.norm(side)
        a=c.get('roll',0.)
        side=side*cos(a)+np.cross(side,f)*sin(a)
        expected=np.column_stack([side,np.cross(side,f),-f])
        if c.get('ortho'):
            if cam.type!='ORTHO':raise ValueError(('projection',name))
            size=abs(cam.ortho_scale-c['ortho'])
            ortho+=1
        else:
            if cam.type!='PERSP' or abs(cam.sensor_width-36.)>.0001:
                raise ValueError(('projection',name))
            size=abs(cam.lens-c['lens'])
        if 'offset' in c:
            shifted+=1
            if cam.sensor_fit!='HORIZONTAL':raise ValueError(('sensor',name))
        rolled+=int(bool(a))
        delta=np.subtract([-cam.shift_x,cam.shift_y],c.get('offset',[0.,0.]))
        err=np.array([np.linalg.norm(m[:3,3]-eye),abs(m[:3,:3]-expected).max(),
                      size,abs(delta).max()])
        if not np.all(err<[.00025,.00015,.00025,.000001]):
            raise ValueError(('camera pose',name,err))
        maxima=np.maximum(err,maxima)
    return dict(count=len(data['cameras']),off_axis=shifted,ortho=ortho,rolled=rolled,
                max_eye_m=float(maxima[0]),max_basis_component=float(maxima[1]),
                max_lens_mm_or_scale_m=float(maxima[2]),max_shift=float(maxima[3]))


@contextmanager
def member(src,name):
    if not src.is_file() or src.suffix.lower()!='.zip':
        file=src/name
        with file.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        yield str(file.resolve()),digest,None
        return
    if not name.endswith('.glb') or not hasattr(os,'memfd_create'):
        raise ValueError('ZIP readback uses Linux memfd for GLB. Unpack to a directory on other systems.')
    with ZipFile(src,'r') as archive:
        members=archive.namelist()
        if len(members)!=len(set(members)):raise ValueError('duplicate names in ZIP')
        doc=json.loads(archive.read('manifest.json'))
        entry,=[e for e in doc['entries'] if e['name']==name]
        if archive.getinfo(name).file_size!=entry['bytes']:raise ValueError(('size',name))
        with os.fdopen(os.memfd_create(name),'w+b') as f:
            with archive.open(name) as raw:shutil.copyfileobj(raw,f,1024*1024)
            f.seek(0)
            digest=hashlib.file_digest(f,'sha256').hexdigest()
            if digest!=entry['sha256']:raise ValueError(('digest',name))
            yield '/proc/self/fd/'+str(f.fileno()),digest,entry


def place_root(root,anchor):
    """Use one basis assignment for native Euler and imported quaternion roots."""
    if root.parent or abs(np.asarray(root.matrix_world)-np.eye(4)).max()>1.e-6:
        raise ValueError(('expected unparented local origin',root.name))
    x,y,z,theta=anchor
    c,s=cos(theta),sin(theta)
    goal=np.array([[c,-s,0,x],[s,c,0,y],[0,0,1,z],[0,0,0,1]],float)
    root.matrix_basis=Matrix(goal)
    bpy.context.view_layer.update()
    delta=np.asarray(root.matrix_world)-goal
    if np.linalg.norm(delta[:3,3])>.00015 or abs(delta[:3,:3]).max()>1.e-6:
        raise ValueError(('placement did not take effect',root.name,delta))


def pose_bound(obj,pose,summary):
    x,y,z,w,k=map(float,pose)
    c=k*cos(w);s=k*sin(w)
    M=np.array([[c,-s,0,x],[s,c,0,y],[0,0,k,z],[0,0,0,1]],float)
    q=np.array(obj.matrix_world)-M
    dt=float(np.linalg.norm(q[:3,3]))
    # Spectral norm bounds every vertex under the affine difference.
    error=dt+np.linalg.norm(q[:3,:3],2)*summary['radius']+summary['vertex_delta_m']*k
    if not np.isfinite(error):raise ValueError(('invalid pose',obj.name))
    return dt,float(error)


def verify(file,asset,data,read,preview=None,*,path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path is None:path=str(file.resolve())
    glb=file.suffix=='.glb'
    if glb:
        result=bpy.ops.import_scene.gltf(filepath=path,merge_vertices=False,import_shading='NORMALS',
                         import_pack_images=True,import_select_created_objects=False)
    else:result=bpy.ops.wm.open_mainfile(filepath=path,load_ui=False,use_scripts=False)
    if 'FINISHED' not in result:raise RuntimeError(result)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    ref={p['key'] for p in asset['pieces']} if asset else None
    anchor=asset['anchor'] if asset else DEFAULT
    root=scene.objects.get('root_'+asset['id']) if asset else None
    if asset and (not root or root.get('asset_id')!=asset['id']):
        raise ValueError(('missing root',file.name))
    split=bool(asset and 'alternate_of' in asset)
    attached=bool(asset and asset['map_id']==44 and 'gate_planting' in data['meta'])
    if attached and not set(data['meta']['gate_planting']).issubset(ref):
        raise ValueError(('missing gate garden',file.name))
    if split and (root.get('alternate_of')!=','.join(asset['alternate_of']) or
                  root.get('source_block')!=asset['source_block']):
        raise ValueError(('building provenance',file.name))
    lights=[o for o in scene.objects if o.type=='LIGHT' and o.get('interior_rig')]
    framing=None
    detail=None
    motion=None
    if not glb:
        rigs={1:'95_office',3:'96_teaching',4:'97_library',8:'91_interior',
              9:'92_tianshu',10:'93_wenzheng',11:'94_yuanhe',33:'89_east_track',
              21:'87_innovation',22:'86_zhi',35:'88_forum',29:'84_pool',30:'85_gym',
              37:'83_seventeen'}
        expected={rigs[asset['map_id']]} if asset and asset['map_id'] in rigs else set()
        if not asset:expected=set(rigs.values())
        if not asset or asset['map_id']==8:
            expected.add('98_road_dusk')
            if not bpy.data.collections['98_road_dusk'].hide_render:
                raise ValueError(('dusk enabled during daylight',file.name))
        if abs(scene.get('asset_yaw_rad',float('inf'))-anchor[3])>1e-6:
            raise ValueError(('local lighting axes',file.name))
        for label,n in [('83_seventeen',37),('84_pool',26),('85_gym',36),('86_zhi',8 if split else 30),('87_innovation',21),
                        ('88_forum',29),('89_east_track',10)]:
            if label in expected and sum(o['interior_rig']==label for o in lights)!=n:
                raise ValueError(('light count',file.name,label))
        if {o['interior_rig'] for o in lights}!=expected:
            raise ValueError(('interior light sets',file.name,expected))
        for obj in lights:
            if not obj.parent or (root and obj.parent!=root) or obj.data.energy<=0:
                raise ValueError(('detached interior light',obj.name))
        framing=check_views(scene,asset) if asset else campus_views(scene,data)
        if not asset and data.get('route'):
            from timeline import check
            motion=check(scene,data)
    summaries={}
    by_id={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        aid=obj.get('asset_id')
        if not aid:raise ValueError(('missing id',obj.name))
        if obj.parent is None or obj.matrix_world.to_3x3().determinant()<=0:
            raise ValueError(('bad hierarchy',obj.name))
        by_id.setdefault(aid,[]).append(obj)
    total=0; maximum=0.;ex=None;delta_translation=0.;count=0
    comparison=[]
    for p in data['parts']:
        if ref is not None and p['key'] not in ref:continue
        v,f,m,tr=read(p)
        rows=by_id.pop(p['asset_id'])
        low=0
        if split or attached:
            # Read offsets independently from the scene record. Both
            # authoring and GLB objects must carry the original row id.
            if attached:
                low,high=data['meta']['gate_planting'].get(p['key'],(0,len(tr)))
            else:
                original=data['meta']['residence_sets'][asset['source_block']]['ranges']
                low,high=original[p['key']]
            indices=sorted(o.get('source_index',-1) for o in rows)
            if indices!=list(range(low,high)):
                raise ValueError(('building indices',file.name,p['key'],indices))
            tr=tr[low:high]
        if len(rows)!=len(tr):raise ValueError(('instances',p['key'],len(rows),len(tr)))
        rows=sorted(rows,key=lambda obj:obj.get('source_index',-1))
        summary=inspect_mesh(rows[0].data,v,f,p)
        if not glb:
            mesh=rows[0].data
            summary.update(edit_faces(mesh,v,f,m,p,data['materials']))
            smooth=np.empty(len(mesh.polygons),dtype=bool)
            mesh.polygons.foreach_get('use_smooth',smooth)
            if not np.array_equal(smooth,np.array([smooth_surface(q[0],q[3]) for q in data['materials']])[m]):
                raise ValueError(('face shading',p['key']))
        summaries[p['key']]=summary
        total+=summary['triangles']*len(rows)
        for j,(a,obj) in enumerate(zip(tr,rows,strict=True)):
            if obj.get('source_index')!=low+j or (asset and obj.parent!=root) or (glb and obj.get('id')!=j):
                raise ValueError(('building instance',file.name,obj.name))
            if obj.data!=rows[0].data:raise ValueError(('mesh not shared',p['key']))
            dt,error=pose_bound(obj,local_pose(a,anchor),summary)
            delta_translation=max(delta_translation,dt)
            if asset:comparison.append((obj,tuple(a),summary))
            if error>maximum:maximum=error;ex=obj.name
            count+=1
    if by_id:raise ValueError(('unmatched',list(by_id)[:5]))
    if asset and (count!=len(asset['pieces']) or total!=asset['triangles']):
        raise ValueError(('asset totals',file.name,count,total))
    if maximum>.001:raise ValueError(('exceeds 1mm',ex,maximum))
    media=list(bpy.data.images) if glb else []
    missing=[m.name for m in media if not m.packed_file and m.source=='FILE']
    if missing:raise ValueError(('missing media',missing))
    if glb and not all(mat.use_nodes for mat in bpy.data.materials):
        raise ValueError('non-node material')
    if preview:
        if not glb:raise ValueError('--relight requires GLB')
        from blender import setup,camera,hall_light,studio,field_lights
        setup(scene,anchor[3])
        if asset:studio(scene)
        rig=bpy.data.collections.new('90_views')
        scene.collection.children.link(rig)
        for key,c in (viewset(asset,details=True) if asset else data['cameras']).items():
            obj=camera(rig,key,c)
            if asset and key in asset.get('details',{}):
                obj.parent=root
                obj['source_camera']=c['source_camera']
            if scene.camera is None or key=='All':scene.camera=obj
        if not asset:root=scene.objects['root_suzhou_bld_campus_01']
        land=data['meta'] if not asset and 'lawn_terraces' in data['meta'] else None
        hall_light(scene,anchor,asset['map_id'] if asset else None,root,land,
                   block=asset.get('block_code') if asset else None)
        if not asset or asset['map_id']==33:field_lights(scene,anchor,root)
        bpy.context.view_layer.update()
        framing=check_views(scene,asset) if asset else campus_views(scene,data)
        bpy.context.preferences.filepaths.save_version=0
        if preview.exists():raise FileExistsError(preview)
        bpy.ops.wm.save_as_mainfile(filepath=str(preview.resolve()),compress=True)
    if asset and asset.get('details') and (not glb or preview):
        campus={}
        for key,c in asset['details'].items():
            obj=scene.objects[key]
            if obj.parent!=root or obj.get('source_camera')!=c['source_camera']:
                raise ValueError(('local detail rig',file.name,key))
            campus[key]=data['cameras'][c['source_camera']]
        detail=campus_views(scene,dict(cameras=asset['details']))
    placed=None
    if asset and not asset.get('local_only'):
        # Check every child in the actual campus frame, even for raw GLBs
        # that carry no cameras. Restore the basis without saving changes.
        saved=root.matrix_basis.copy()
        try:
            place_root(root,anchor)
            worst,name=max((pose_bound(o,a,m)[1],o.name) for o,a,m in comparison)
            if worst>.001:raise ValueError(('placed error exceeds 1mm',name,worst))
            placed=dict(mode=root.rotation_mode,instances=len(comparison),worst_instance=name,
                        max_error_bound_m=worst)
            if detail:detail['placed']=campus_views(scene,dict(cameras=campus))
        finally:
            root.matrix_basis=saved
            bpy.context.view_layer.update()
    return dict(filename=file.name,instances=count,meshes=len(summaries),materials=len(bpy.data.materials),
                detail_cameras=detail,placed=placed,
                interior_lights=len(lights),framing=framing,motion=motion,
                local_attributes=summaries,triangles=total,packed_images=len(media),missing=missing,
                translation_error=delta_translation,max_world_error_bound=float(maximum),worst_instance=ex)


def main(args):
    args.out.mkdir(exist_ok=False,parents=True)
    data,read=read_model(args.model)
    groups=bundles(data,read)
    if args.keys:
        keys=args.keys
    else:keys=list(groups)
    started=time.monotonic()
    entries=[]
    for key in keys:
        asset=None if key=='campus' else groups[key]
        name='Suzhou' if not asset else asset['id']
        file=args.src/(name+('.blend' if args.blend else '.glb'))
        preview=args.out/(name+'.blend') if args.relight else None
        with member(args.src,file.name) as (path,digest,entry):
            q=verify(file,asset,data,read,preview,path=path)
            q['sha256']=digest
            if entry:
                for field in ('instances','meshes','triangles','materials','packed_images'):
                    expected=entry['maps' if field=='packed_images' else field]
                    if q[field]!=expected:raise ValueError((file.name,field,q[field],expected))
        with (args.out/(name+'.json')).open('x') as f:json.dump(q,f,ensure_ascii=False,indent=1)
        q.pop('local_attributes')
        entries.append(q)
        print(file.name,'error mm',q['max_world_error_bound']*1000,'packed',q['packed_images'],flush=True)
    with (args.out/'checks.json').open('x') as f:
        json.dump(dict(blender=bpy.app.version_string,items=entries,seconds=time.monotonic()-started,
                       peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),f,indent=2)
    print('OK',len(entries),'peak MiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path);ap.add_argument('src',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--keys',nargs='+')
    ap.add_argument('--blend',action='store_true')
    ap.add_argument('--relight',action='store_true')
    main(ap.parse_args())
