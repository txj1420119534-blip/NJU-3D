"""Build an editable approximation to the film window pass for Cycles.

For each illuminated panel extract only its vertical glass faces. Each panel
stays aligned with its original glazing. Window use is fictional. The film
models recess and blinds in the ray shader. This accessory does not.
"""
from pathlib import Path
import json,sys,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage


def random_cell(i,j):
    # Same unsigned arithmetic as campus4/stage.hpp. Do not depend on the
    # Python process hash seed. These indices select lit bays and colour.
    z=(i.astype(np.int64)*668265263+j.astype(np.int64)*374761393)&0xffffffff
    z=((z^(z>>13))*1274126177)&0xffffffff
    return (z^(z>>16)).astype(np.float32)*np.float32(2.3283064e-10)


def luminous_faces(stage,info,hour=.255):
    with Path(info).open('rb') as f:
        def read(n,dtype='<u4'):
            data=np.fromfile(f,dtype,count=n)
            if len(data)!=n:raise ValueError('Incomplete windows')
            return data
        if f.read(8)!=b'EVEN0601':raise ValueError('Window file')
        nm,ni,ns,sp,post,milk,groups=map(int,read(7))
        if (nm,ni,ns)!=(len(stage.geo),len(stage.objects),len(stage.palette)):raise ValueError('Assembly')
        modes=read(2*sp,'<i4').reshape(-1,2)
        allowed=set(modes[modes[:,1]==3,0])
        seen=0
        for _ in range(groups):
            ob,count,rooms=map(int,read(3))
            face,block=read(2*count).reshape(-1,2).T
            panes=read(rooms*6,'<f4').reshape(-1,6)
            seen+=rooms
            if not face.size or int(block.max())>=rooms:raise ValueError('Window block')
            v,t,idx=stage.geo[stage.ids[ob]]
            if not set(idx[face]).issubset(allowed):raise ValueError('Non-glass')
            a=stage.instances[ob]
            points=v[t[face]]@a[:,:3].T+a[:,3]
            normal=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
            length=np.linalg.norm(normal,axis=1)
            normal/=np.maximum(1.e-9,length)[:,None]
            x,y,z=panes[block,:3].T
            u=.98743*x+.15805*y
            w=-.15805*x+.98743*y
            side=np.abs(normal[:,0])>.7071
            bay=np.floor((np.where(side,w,u)+2.43)/5.64).astype(int)
            floor=np.floor((z+.4)/3.77).astype(int)
            wing=np.floor(np.where(side,u,w)/6.8).astype(int)
            level=random_cell(bay+113*wing,floor-9382)
            valid=(level>=.476+.079*hour)&(length>1.e-7)&(np.abs(normal[:,2])<=.57)
            if not valid.any():continue
            cool=random_cell(9231+floor+wing,bay)>.758
            energy=(.189+.511*level)*(.72+.28*np.clip(panes[block,5],0,1))
            slots=np.minimum(3,np.maximum(0,np.floor((energy-.33)/.096))).astype(int)+4*cool
            # 1.35 mm on either side of the pane; keep the frame and
            # intermediate mullions in front. Backfaces remain opaque.
            lift=normal[valid,None,:]*.00135
            yield (ob,points[valid]+lift,points[valid,::-1]-lift,
                   slots[valid],len(np.unique(block[valid])))
        if f.read(1):raise ValueError('Window trailer')
    if seen!=json.loads(Path(info).with_name('source.json').read_text())['panels']:
        raise ValueError('Panel count')


def build(group,stage,path,hour):
    import bpy
    mats=[]
    for prefix,rgb in [('暖',(1.,.56,.27)),('冷',(.793,.865,1.))]:
        for i in range(4):
            m=bpy.data.materials.new('Window | %s %d'%(prefix,i+1))
            m.use_nodes=True
            m.diffuse_color=(*rgb,1.)
            n=m.node_tree.nodes
            n.clear()
            out=n.new('ShaderNodeOutputMaterial')
            lit=n.new('ShaderNodeEmission')
            lit.inputs['Color'].default_value=(*rgb,1.)
            lit.inputs['Strength'].default_value=.347+.106*i
            out.location=(220,0)
            m.node_tree.links.new(lit.outputs[0],out.inputs['Surface'])
            if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
            mats.append(m)
    batches={}
    count=0
    total=0
    for ob,front,back,idx,lit in luminous_faces(stage,path,hour):
        count+=lit
        total+=len(front)
        u,v=np.floor(np.mean(front,axis=(0,1))[:2]/83).astype(int)
        record=batches.setdefault((u,v),[[],[]])
        record[0].extend([front,back])
        record[1].extend([idx,idx])
    for (u,v),(pieces,ids) in batches.items():
        name=f'Window light | {u} {v}'
        mesh=bpy.data.meshes.new(name)
        vertices=np.concatenate(pieces).reshape(-1,3)
        mesh.from_pydata(vertices.tolist(),[],np.arange(len(vertices)).reshape(-1,3).tolist())
        for mat in mats:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.concatenate(ids).astype('<i4'))
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        ob.visible_shadow=False
        ob.visible_diffuse=False
        ob.visible_volume_scatter=False
        group.objects.link(ob)
    return dict(groups=len(batches),vertical_panes=count,faces=total*2)


if __name__=='__main__':
    stage=Stage(Path(sys.argv[1]))
    info=Path(sys.argv[2])/'panes.bin'
    with info.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=json.loads(info.with_name('source.json').read_text())['panes']:
            raise ValueError('Window digest')
    f=s=0
    for _,front,back,slots,n in luminous_faces(stage,info):
        if not np.isfinite(front).all() or not np.isfinite(back).all():raise ValueError('Invalid panes')
        f+=len(front)*2
        s+=n
    print('Lit panels',s,'faces',f)
