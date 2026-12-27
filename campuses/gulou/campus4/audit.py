"""Reopen the fourth shot without executing embedded scripts. Verify mapped surfaces and the approach."""
from pathlib import Path
import sys,hashlib,json
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus3')]
from assemble3 import run

def load(path):return json.loads(path.read_text())
def digest(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def verify(folder):
    run(folder,True)
    scene=bpy.context.scene
    if scene.get('edition')!='campus-04' or (scene.render.resolution_x,scene.render.resolution_y)!=(1920,1080):
        raise ValueError('Master projection or edition')
    data=load(folder/'campus.json')
    linked=sorted(l.filepath for l in bpy.data.libraries)
    if linked!=data['relative_libraries'] or len(linked)!=6:raise ValueError('Library drift')
    def counts(c):
        meshes=[o for o in c.all_objects if o.type=='MESH']
        return dict(meshes=len(meshes),base_triangles=sum(len(o.data.loop_triangles) for o in meshes))
    for key,expected in data['linked'].items():
        c=scene.objects['gulou_bld_'+key+'_02'].instance_collection
        if counts(c)!=expected:raise ValueError(('Library counts',key,counts(c)))
    if len(data['linked'])!=11:raise ValueError('Expected eleven buildings')
    if digest(folder/'north.blend')!=load(folder/'north.json')['sha256']:raise ValueError('North revision')
    if digest(folder/'poses.txt')!=load(folder/'vegetation.json')['path_sha256']:raise ValueError('Path changed')
    maps=load(HERE/'maps.json')
    for name,info in maps.items():
        im=bpy.data.images.get(name)
        if not im or not im.packed_file or hashlib.sha256(im.packed_file.data).hexdigest()!=info['sha256']:
            raise ValueError('Missing or different packed texture '+name)
    # In Blender the ray origin is at each stored camera centre, not its
    # projection on an abstract ground plane. Exclude the aerial segment.
    dg=bpy.context.evaluated_depsgraph_get()
    poses=np.loadtxt(folder/'poses.txt')
    sections={}
    for name,start,end in [('gate',0,5.71),('lawn',19,25.9),('steps',26,28.35),('inside',28.35,38)]:
        distances=[]
        for i in range(round(start*24),round(end*24)):
            origin=Vector(poses[i,:3])
            hit,pt,_,_,obj,_=scene.ray_cast(dg,origin,(0,0,-1),distance=10)
            if not hit:raise ValueError(('No geometry underneath',i+1))
            distances.append((float(origin.z-pt.z),i+1,obj.name))
        low=min(distances)
        if low[0]<.25:raise ValueError(('Low clearance',low))
        sections[name]=dict(range_m=[round(low[0],4),round(max(distances)[0],4)],minimum_frame=low[1],
                            hits=len(distances),object_at_minimum=low[2])
    length=np.linalg.norm(np.diff(poses[:,:3],axis=0),axis=1)
    return dict(edition=scene['edition'],frames=len(poses),keys=len(poses)*7,images_verified=len(maps),
                linked=len(data['linked']),base_triangles=sum(row['base_triangles']for row in data['linked'].values()),
                objects=sum(row['meshes']for row in data['linked'].values()),path_m=float(length.sum()),
                peak_mps=float(length.max()*24),z_peak_m=float(max(poses[:,2])),vertical_rays=sections,
                tested_files={name:digest(folder/name) for name in ['campus.blend',*(n[2:]for n in linked),'poses.txt','metric.json']})

if __name__=='__main__':
    folder,output=map(Path,sys.argv[1:])
    report=verify(folder.resolve())
    with output.open('x') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(report['vertical_rays'],flush=True)
