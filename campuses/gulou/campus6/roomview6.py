"""Extract two self-contained cutaways from the checked Cycles window sets.

Run in the Blender Python interpreter. Each collection retains its own
quantization bounds so the thin pen strokes do not merge into the monitor.
Only the fitted camera ranges can see these models in the director view.
"""
from pathlib import Path
import argparse,json,sys
from collections import defaultdict
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chamber6 import check,SPEC
from roomlens6 import display_panel,read
from travelling6 import digest


def swatch(material):
    name=material.name
    colour=np.asarray(material.diffuse_color)[:3]
    if not name.startswith('G06 · '):
        # The real exterior trees include the twig and bark materials.
        mode=22 if 'bark' in name or 'twig' in name else 1
        return colour,mode
    key=name.split(' · ')[-1]
    if key=='glass':return colour,-1
    if key in ('ruling','diagram','amber','screen','bulb','cold'):
        return colour,8
    if key in ('oak','pine','sash','sash2','desk','ash','leg','base'):
        return colour*np.array([1.36,1.24,1.13]),17
    # Baked white balance for diffuse interiors with two daylight openings.
    return colour*np.array([1.396,1.294,1.166]),0


def bay(folder,key,rows,sweep,archive):
    name,first,count,anchor,*_=SPEC[key]
    ref=read(folder/(key+'.json'))
    file=folder/(key+'.blend')
    if (ref['sha256']!=digest(file) or ref['script']!=sweep['poses_sha256'] or
            ref['source']!=sweep['geometry_sha256'] or ref['source_id']!=anchor or
            (ref['first'],ref['frames'],ref['shot'])!=(first,count,name)):
        raise ValueError('Room and camera must match')
    transform=np.asarray(ref['local_to_ENU'])
    if transform.shape!=(3,4) or not np.allclose(transform[:,:3].T@transform[:,:3],np.eye(3)):
        raise ValueError('Room basis')
    bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False)
    scene=bpy.context.scene
    if key=='wu':display_panel(scene)
    # Replay the complete Blender camera in room coordinates before using
    # its inverse transform to carry the furniture back into campus ENU.
    poses=rows[first:first+count].copy()
    poses[:,:3]=(poses[:,:3]-transform[:,3])@transform[:,:3]
    poses[:,3]-=np.rad2deg(np.arctan2(transform[1,0],transform[0,0]))
    check(scene,poses)
    graph=bpy.context.evaluated_depsgraph_get()
    slots={}
    palette=[]
    groups=defaultdict(list)
    omitted=0
    lamps=[]
    def offset(mat):
        if mat.name not in slots:
            rgb,code=swatch(mat)
            if code<0:
                slots[mat.name]=-1
            else:
                slots[mat.name]=len(palette)
                palette.append(dict(label=mat.name,rgb=rgb.tolist(),mode=code))
        return slots[mat.name]
    for obj in sorted(scene.objects,key=lambda item:item.name):
        if obj.hide_render:continue
        if obj.type=='LIGHT':
            lamps.append(obj.name)
            continue
        if obj.type not in ('CURVE','MESH','FONT'):continue
        ev=obj.evaluated_get(graph)
        mesh=ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            v=np.empty(len(mesh.vertices)*3,dtype='<f4')
            t=np.empty(3*len(mesh.loop_triangles),dtype='<i4')
            ids=np.empty(len(t)//3,dtype='<i4')
            if not len(t):continue
            mesh.vertices.foreach_get('co',v)
            mesh.loop_triangles.foreach_get('vertices',t)
            mesh.loop_triangles.foreach_get('material_index',ids)
            ids=np.asarray([offset(m.material) for m in ev.material_slots],int)[ids]
            omitted+=int((ids<0).sum())
            visible=ids>=0
            if not visible.any():continue
            m=np.asarray(ev.matrix_world)
            v=(v.reshape(-1,3)@m[:3,:3].T+m[:3,3]).astype('<f4')
            t=t.reshape(-1,3)[visible]
            if not np.isfinite(v).all() or t.max()>=len(v) or t.min()<0:raise ValueError(obj.name)
            part=obj.users_collection[0].name[:2]
            if obj.name.startswith('North Building · study'):part='drawing'
            groups[part].append((v,t,ids[visible].astype('<u4')))
        finally:
            ev.to_mesh_clear()
    layers=[]
    for group,chunks in sorted(groups.items()):
        pos=[];faces=[];flat=[]
        start=0
        for p,t,k in chunks:
            pos.append(p)
            faces.append(t+start)
            flat.append(k)
            start+=len(p)
        q=key+'_'+group
        archive[q+'V']=np.concatenate(pos)
        archive[q+'T']=np.concatenate(faces).astype('<u4')
        archive[q+'K']=np.concatenate(flat)
        layers.append(dict(label=q,vertices=start,faces=len(archive[q+'K']),objects=len(pos)))
    if not omitted or len(groups)<6 or (key=='wu' and 'drawing' not in groups):raise ValueError('Sets')
    print(key,len(palette),len(layers),omitted,'pane triangles excluded',
          sum(x['faces'] for x in layers),'opaque triangles')
    return dict(key=key,origin=anchor,first=first,stop=first+count,pose=transform.tolist(),
                palette=palette,layers=layers,glass=omitted,lights=lamps,source=ref['sha256'])


def run(o):
    audit=read(o.take/'sweep.json')
    if audit['failures'] or digest(o.take/'camera.txt')!=audit['poses_sha256']:raise ValueError('Cut')
    rows=np.loadtxt(o.take/'camera.txt')
    archive={}
    scenes=[bay(o.rooms,k,rows,audit,archive) for k in ('jia','wu')]
    meta=dict(geometry=audit['geometry_sha256'],take=audit['poses_sha256'],scenes=scenes)
    with o.dest.open('xb') as f:
        np.savez_compressed(f,manifest=np.array(json.dumps(meta,ensure_ascii=False)),**archive)
    print(o.dest,o.dest.stat().st_size,digest(o.dest))


if __name__=='__main__':
    opt=argparse.ArgumentParser(description=__doc__)
    for field in ('rooms','take','dest'):opt.add_argument(field,type=Path)
    run(opt.parse_args())
