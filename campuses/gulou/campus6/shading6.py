"""Read back the studio blend's exact split corner normals in joint space."""
import argparse,sys
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig,sha
from rig6 import rider_name


def dump(base,portrait,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(base.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    meta,v,b,t,rgb,poses=load_rig(portrait)
    if scene['rider_sha256']!=meta['rider']:raise ValueError('Not the same ride')
    values=dict(ride=meta['rider'],blend=sha(base))
    for i,label in enumerate(meta['parts']):
        mesh=scene.objects[rider_name(label)].data
        n=len(mesh.loops)
        xyz=np.empty((len(mesh.vertices),3),'f')
        indices=np.empty(n,'i')
        normals=np.empty((n,3),'f')
        mesh.vertices.foreach_get('co',xyz.ravel())
        mesh.loops.foreach_get('vertex_index',indices)
        mesh.corner_normals.foreach_get('vector',normals.ravel())
        points=t[b[t[:,0]]==i].ravel()
        if not np.array_equal(xyz[indices],v[points]):raise ValueError(('Topology',label))
        if not np.all(abs(np.linalg.norm(normals,axis=1)-1)<1.e-5):raise ValueError(('Normals',label))
        values[label]=normals
    with out.open('xb') as f:np.savez(f,**values)
    print(len(t)*3,'corner normals from',base,'saved as',sha(out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('blend','rider','out'):p.add_argument(k,type=Path)
    a=p.parse_args()
    dump(a.blend,a.rider,a.out)
