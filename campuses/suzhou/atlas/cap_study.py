"""Apply verified horizontal trimmings to a separate Cycles study.

Keep the original mesh datablocks with fake users. Never save to or replace
the assembly used by the exchange reader, gallery lookups or simulation.
"""
from collections import Counter
from hashlib import file_digest,sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np
import bpy


def require(ok,why):
    if not ok:raise ValueError(why)


def digest(path):
    with path.open('rb') as src:return file_digest(src,'sha256').hexdigest()


def array(data,key,size=1,dtype=np.int32):
    a=np.empty(len(data)*size,dtype)
    data.foreach_get(key,a)
    return a if size==1 else a.reshape(-1,size)


def inspect(mesh):
    return (array(mesh.vertices,'co',3,np.float32),
            array(mesh.loops,'vertex_index'),
            array(mesh.polygons,'loop_total'),
            array(mesh.polygons,'use_smooth',1,np.bool_),
            array(mesh.polygons,'material_index'),
            array(mesh.uv_layers['UV0_m'].data,'uv',2,np.float32))


def fingerprint(buf):
    digest=sha256()
    for a in buf:
        digest.update(str(a.shape).encode())
        digest.update(a.tobytes())
    return digest.hexdigest()


def trim(ob,changes,down=()):
    """Keep unchanged corners, material and UV bit patterns. Index new caps."""
    old=ob.data
    require(old.users==1 and ob['source_index']==0 and not ob.modifiers and
            len(old.uv_layers)==1 and old.uv_layers.active.name=='UV0_m',ob.name)
    xyz,corner,size,smooth,slots,uv=inspect(old)
    first=size.cumsum()-size
    n=len(size)
    drop=np.zeros(n,dtype=np.bool_)
    source=[]
    points=[]
    edge_error=0.
    require(set(down)<={change[0] for change in changes},('unknown underside',ob.name))
    signs=[]
    for face,material,z,tri in changes:
        require(0<=face<n and not drop[face] and not smooth[face] and
                old.materials[slots[face]].name=='suzhou_mat_'+material+'_01',
                ('wrong face or material',ob.name,face))
        data=xyz[corner[first[face]:first[face]+size[face]]]
        height=data[0,2]
        actual=float(ob.matrix_world[2][2])*float(height)+float(ob.matrix_world[2][3])
        direction=-1 if face in down else 1
        require(np.ptp(data[:,2])<1.e-7 and abs(actual-z)<.00018 and
                old.polygons[face].normal.z*direction>.9999,
                ('cut orientation',ob.name,face,actual,z))
        drop[face]=True
        if not tri:continue
        q=np.array(tri,np.float32)
        require(q.shape==(len(tri),3,2) and np.isfinite(q).all(),(ob.name,face))
        a,b,c=q.astype('f8').transpose(1,0,2)
        cross=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
        require(np.all(direction*cross>1.e-10),('fragment orientation',ob.name,face))
        signs.extend([direction]*len(tri))
        # No new corner may go outside the original footprint AABB.
        lo,hi=data[:,:2].min(0),data[:,:2].max(0)
        spill=max(0.,float((lo-q).max()),float((q-hi).max()))
        require(spill<.00018,('outside source bounds',ob.name,face,spill))
        edge_error=max(spill,edge_error)
        points.append(np.column_stack((q.reshape(-1,2),np.full(len(tri)*3,height,np.float32))))
        source.extend([face]*len(tri))
    kept=~drop
    loops=np.repeat(kept,size)
    indices=np.asarray(source,np.int32)
    extra=np.vstack(points) if points else np.empty((0,3),'f4')
    src=np.concatenate((np.flatnonzero(kept).astype('i4'),indices))
    newsize=np.concatenate((size[kept],np.full(len(indices),3,np.int32)))
    positions=np.vstack((xyz,extra))
    newcorner=np.concatenate((corner[loops],np.arange(len(xyz),len(positions),dtype='i4')))
    newuv=np.vstack((uv[loops],extra[:,:2]))
    mesh=bpy.data.meshes.new(old.name+'.Top')
    mesh.vertices.add(len(positions))
    mesh.vertices.foreach_set('co',positions.ravel())
    mesh.loops.add(len(newcorner))
    mesh.loops.foreach_set('vertex_index',newcorner)
    mesh.polygons.add(len(src))
    mesh.polygons.foreach_set('loop_start',(newsize.cumsum()-newsize).astype('i4'))
    for mat in old.materials:mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',smooth[src])
    mesh.polygons.foreach_set('material_index',slots[src])
    mesh.update(calc_edges=True)
    uv0=mesh.uv_layers.new(name='UV0_m')
    uv0.data.foreach_set('uv',newuv.ravel())
    attr=mesh.attributes.new('source_face','INT','FACE')
    attr.data.foreach_set('value',src)
    require(not mesh.validate(verbose=False),('malformed mesh',old.name))
    if signs:
        raw=array(mesh.polygons,'normal',3,np.float32)
        require(np.all(raw[-len(signs):,2]*signs>.9999),('new normals',old.name))
    expected=fingerprint([positions,newcorner,newsize,smooth[src],slots[src],newuv,src])
    require(checksum(mesh)==expected,('altered coordinates',old.name))
    old.use_fake_user=True
    ob['original_mesh_for_render_study']=old.name
    ob.data=mesh
    return dict(before=old.name,after=mesh.name,faces=n,trimmed=len(changes),
                added=len(indices),spill_m=edge_error,sha256=expected)


def checksum(mesh):
    return fingerprint([*inspect(mesh),array(mesh.attributes['source_face'].data,'value')])


def edit(objects,patch):
    by_id=Counter(o.get('asset_id') for o in objects if o.type=='MESH')
    table={o['asset_id']:o for o in objects if o.type=='MESH' and o.get('asset_id') in patch['edits']}
    require(table.keys()==patch['edits'].keys() and all(by_id[k]==1 for k in table),'static parts only')
    checks={}
    down=patch.get('underside',{}).get('face_ids',{})
    require(down.keys()<=table.keys(),'unrecognised underside')
    for i,(key,rows) in enumerate(patch['edits'].items(),1):
        checks[key]=trim(table[key],rows,down.get(key,()))
        if i%30==0:print('trimmed',i,'of',len(table),flush=True)
    return checks


def save(out,report):
    require(not out.exists() and not report.exists(),out)
    result=bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()),compress=True)
    require('FINISHED' in result,out)


def verify(objects,checks):
    table={o.get('asset_id'):o for o in objects if o.type=='MESH'}
    for key,item in checks.items():
        ob=table[key]
        name=ob['original_mesh_for_render_study']
        require(name==item['before'] and bpy.data.meshes[name].use_fake_user and
                len(bpy.data.meshes[name].polygons)==item['faces'] and
                ob.data.name==item['after'] and checksum(ob.data)==item['sha256'],key)
    return len(checks)


def camera_gates(objects,names):
    gates={}
    for key in names:
        ob=objects[key]
        cam=ob.data
        require(ob.type=='CAMERA' and cam.type=='PERSP',key)
        gates[key]=dict(matrix=np.array(ob.matrix_world).tolist(),focal=cam.lens,
                        shift=[cam.shift_x,cam.shift_y],sensor=[cam.sensor_width,cam.sensor_height],
                        clip=[cam.clip_start,cam.clip_end],fit=cam.sensor_fit)
    return gates


def study(src,patch_path,out,report,recheck=None):
    data=json.loads(patch_path.read_text())
    require(data['version']=='SZ01-Cycles-caps/1' and digest(src)==data['project'],'source version')
    require(out.suffix=='.blend' and not report.exists() and not out.is_symlink(),out)
    if recheck is None:
        require(not out.exists(),out)
    else:
        # A previous job may have finished saving but not reading back.
        # Rebuild every edit from the original in memory. Open the saved
        # copy read-only, with exactly the same checks as an initial save.
        require(out.is_file() and not out.samefile(src) and digest(out)==recheck,out)
    opt=dict(load_ui=False,use_scripts=False)
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),**opt)
    scene=bpy.context.scene
    names=['SouthAir','PuAir']
    if 'underside' in data:names.append('BambooShade')
    cameras=camera_gates(scene.objects,names)
    scene['caps_source_sha256']=data['project']
    scene['caps_patch_sha256']=digest(patch_path)
    scene['caps_purpose']='Cycles 同高重叠面研究副本。交换、编辑和取点请用原整校。'
    checks=edit(scene.objects,data)
    stats=data['stats']
    require(sum(v['trimmed'] for v in checks.values())==stats['source_faces'] and
            sum(v['added'] for v in checks.values())==stats['new_triangles'],'patch count')
    if recheck is None:save(out,report)
    bpy.ops.wm.open_mainfile(filepath=str(out.resolve()),**opt)
    require(bpy.context.scene.get('caps_source_sha256')==data['project'] and
            bpy.context.scene.get('caps_patch_sha256')==digest(patch_path),'study identity')
    count=verify(bpy.context.scene.objects,checks)
    reread=camera_gates(bpy.context.scene.objects,names)
    for k,gate in cameras.items():
        other=reread[k]
        for p,value in gate.items():
            if p=='matrix':
                require(np.allclose(value,other[p],rtol=0.,atol=2.e-6),('pose changed',k))
            else:
                require(value==other[p],('camera changed',k,p))
    require(digest(src)==data['project'] and count==stats['objects'],'readback')
    record=dict(source=data['project'],model=data['model'],scene=data['scene'],
                patch=digest(patch_path),project=digest(out),blender=bpy.app.version_string,
                reopened=count,stats=stats,objects=checks,cameras=cameras,readback=reread)
    if recheck is not None:
        require(record['project']==recheck,'saved study changed during inspection')
        record['rechecked']=recheck
    with report.open('x',encoding='utf8') as f:json.dump(record,f,indent=1,allow_nan=False)
    print('verified alternative',record['project'],count,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('patch',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('--recheck',metavar='SHA256',help='Read a preserved save after an interruption')
    args=p.parse_args()
    study(args.source,args.patch,args.out,args.report,args.recheck)
