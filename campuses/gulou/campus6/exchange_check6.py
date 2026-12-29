"""Reopen VI GLB in an empty Blender 4.5 session or inspect a building set.

A round trip and a file-format validation answer different questions. This
program checks transforms, surface placement and material slots after import.
The metric registration of a building to a map is a separate survey issue.
"""
from pathlib import Path
import argparse,hashlib,json,sys,zipfile,struct
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage


def parse(data):
    tag,version,size,n,typ=struct.unpack_from('<4sIIII',data)
    if tag!=b'glTF' or version!=2 or size!=len(data) or typ!=0x4e4f534a:
        raise ValueError('GLB header')
    doc=json.loads(data[20:20+n].decode('utf-8'))
    length,typ=struct.unpack_from('<II',data,20+n)
    if typ!=0x004e4942 or length+n+28!=size:raise ValueError('GLB buffers')
    return doc


def parts(folder,file):
    root=json.loads(file.with_suffix('.json').read_text())
    with zipfile.ZipFile(folder,'r') as bundle:
        index=json.loads(bundle.read('index.json').decode())
        if len(index)!=131:raise ValueError('Building count')
        keys=set()
        for name,meta in index.items():
            buf=bundle.read(name)
            if hashlib.sha256(buf).hexdigest()!=meta['sha256']:raise ValueError(name)
            d=parse(buf)
            key=Path(name).stem
            row=d['nodes'][0]
            if 'matrix' in row or row['name']!=key or d['scenes'][0]['nodes']!=[0]:
                raise ValueError(('Root',key))
            if root['buildings'][key]!=meta['buildings'][key]:
                raise ValueError(('Transform',key))
            refs={i['extras']['draw'] for i in d['nodes'] if 'mesh' in i}
            if len(refs)!=len(row['children']) or keys.intersection(refs):
                raise ValueError(('Repeated draw',name))
            keys.update(refs)
            if list(row['children'])!=list(range(1,len(d['nodes']))):raise ValueError(name)
    if set(root['buildings'])!={Path(k).stem for k in index}:raise ValueError('Inventory')
    with folder.open('rb') as f:archive=hashlib.file_digest(f,'sha256').hexdigest()
    return {'archive_bytes':folder.stat().st_size,'archive_sha256':archive,'assets':len(index),'parts':len(keys)}


def node_test(file,stage,info):
    import bpy
    first_faces,imported={},{}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result=bpy.ops.import_scene.gltf(filepath=str(file.resolve()),merge_vertices=False,
        import_shading='NORMALS',import_pack_images=True)
    if result!={'FINISHED'}:raise ValueError(result)
    print('Imported',len(bpy.data.meshes),'meshes',len(bpy.data.materials),'materials',flush=True)
    bpy.context.view_layer.update()
    if not file.is_file():raise ValueError(file)
    roots=info['buildings']
    selected=info['scope']!='campus'
    local=np.eye(4)
    diffs=[]
    if selected:
        label,=roots
        local=np.linalg.inv(np.asarray(roots[label]['local_to_campus_ENU']))
    for name,obj in roots.items():
        pivot=bpy.data.objects[name]
        expected=local@np.asarray(obj['local_to_campus_ENU'])
        delta=abs(np.asarray(pivot.matrix_world)-expected).max()
        diffs.append(float(delta))
        if delta>.00012 or len(pivot.children)!=obj['parts']:raise ValueError((name,delta))
    wanted=info['counts']
    if len(bpy.data.meshes)!=wanted['meshes'] or len(bpy.data.materials)!=wanted['materials']:
        raise ValueError('Mesh or material count')
    count=0
    samples=0
    translated=0.
    vertices=0
    triangles=0
    world_tri=0
    tone=0.
    origins=[]
    for mat in bpy.data.materials:
        j=int(mat.name.split('_')[2])
        if int(mat['slot'])!=j or mat.get('label')!=stage.palette[j]['label']:
            raise ValueError(('Material',mat.name))
        tone=max(tone,float(abs(np.asarray(mat.diffuse_color[:3])-np.clip(stage.rgb[j],0,1)).max()))
    if tone>1.e-4:raise ValueError(('Material transfer',tone))
    for m in bpy.data.meshes:
        triangles+=len(m.polygons)
        vertices+=len(m.vertices)
        if len(m.loops)!=3*len(m.polygons):raise ValueError(('Not triangulated',m.name))
        if not m.materials:raise ValueError(('Unassigned mesh',m.name))
    seen=set()
    for node in bpy.context.scene.objects:
        if node.type!='MESH':continue
        j=int(node['draw'])
        if j in seen:raise ValueError(('Duplicate node',j))
        seen.add(j)
        top,source,i=stage.objects[j]
        if int(node.data['prototype'])!=i or node.get('object')!=source:
            raise ValueError(('Mismatched ID',j))
        if top in roots and node.parent.name!=top:raise ValueError(('Parent',j))
        m=np.eye(4)
        m[:3,:4]=stage.instances[j]
        m=local@m
        w=np.asarray(node.matrix_world)
        if np.linalg.det(w[:3,:3])<=0:raise ValueError(('Mirrored node',j))
        scale=np.array(node.data['baked_scale'])
        diff=np.max(abs(w[:3,3]-m[:3,3]))
        origins.append(float(diff))
        basis=(w[:3,:3]*scale)-m[:3,:3]
        if np.max(abs(basis))>3.e-5:raise ValueError(('Basis',j))
        world_tri+=len(node.data.polygons)
        if int(node.data['lod'])==0:
            # Polygon material tags survive import as slots but their order
            # within each Blender mesh can change. Check sampled triangles
            # against the first nondegenerate source face of each material.
            p,t,k=stage.geo[i]
            if i not in first_faces:
                order=np.argsort(k,kind='stable')
                tags,idx=np.unique(k[order],return_index=True)
                start={}
                for tag,b,e in zip(tags,idx,np.r_[idx[1:],len(order)]):
                    for u in order[b:min(b+10,e)]:
                        a,c,d=p[t[u]].astype(float)
                        if np.sum(np.cross(c-a,d-a)**2)>1.e-28:
                            start[int(tag)]=p[t[u]]
                            break
                first_faces[i]=start
            # Per prototype and material, imported vertices are ordered by
            # this writer's 16-bit primitives. Test their world placement.
            if node.data.name not in imported:
                mesh=node.data
                elements=np.empty(len(mesh.polygons),'i')
                mesh.polygons.foreach_get('material_index',elements)
                ix={}
                for b,slot in enumerate(mesh.materials):
                    where=np.flatnonzero(elements==b)
                    if not len(where):continue
                    face=mesh.polygons[int(where[0])]
                    ix[int(slot['slot'])]=np.array([mesh.vertices[u].co[:] for u in face.vertices])
                imported[mesh.name]=ix
            for tag,orig in first_faces[i].items():
                pts=imported[node.data.name][tag]
                expected=orig@m[:3,:3].T+m[:3,3]
                actual=pts@w[:3,:3].T+w[:3,3]
                delta=np.max(abs(actual-expected))
                translated=max(translated,float(delta))
                if delta>.00032:raise ValueError(('Surface transfer',node.name,tag,delta))
                samples+=3
        count+=1
    if max(origins)>.0002 or (triangles,world_tri,count)!=(wanted['unique_triangles'],wanted['triangles'],wanted['drawable_nodes']):
        raise ValueError((max(origins),triangles,world_tri,count))
    return dict(blender=bpy.app.version_string,vertices=vertices,triangles=triangles,drawn=world_tri,
                assets=len(roots),nodes=count,materials=len(bpy.data.materials),sampled_vertices=samples,
                max_pivot_element=float(max(diffs)),max_origin_axis_m=float(max(origins)),
                max_colour_axis=tone,max_sample_component_m=translated)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('scene',type=Path)
    parser.add_argument('file',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--index',type=Path)
    args=parser.parse_args()
    if args.out.exists():raise FileExistsError(args.out)
    info=json.loads(args.file.with_suffix('.json').read_text())
    with args.file.open('rb') as fd:
        sha=hashlib.file_digest(fd,'sha256').hexdigest()
        if info['sha256']!=sha:raise ValueError('Media changed')
    if args.index:
        check=parts(args.index,args.file)
    else:
        check=node_test(args.file,Stage(args.scene),info)
    check['sha256']=sha
    print('Passed',check,flush=True)
    with args.out.open('x') as f:json.dump(check,f,indent=2,allow_nan=False)
