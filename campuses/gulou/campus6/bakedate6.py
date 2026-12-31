"""Sample original stone in Cycles. Export the relief field plus three maps.

Only the rectilinear carved face is unwrapped. The return and the flat
back use a separate untextured stone material in the exchange version.
The production master stays closed during export. No external textures.
"""
from pathlib import Path
import json
import sys
import argparse
import resource

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inscribe6 import fast_mesh,lattice,W
from stoneplate6 import sha,survey
NX=1031
NY=293


def raw(mesh):
    if mesh['surface_samples']!=NX*NY:raise ValueError('Full stone required')
    p=np.empty(len(mesh.vertices)*3,dtype='f')
    mesh.vertices.foreach_get('co',p)
    v=p.reshape((-1,3))[:NX*NY].reshape((NY,NX,3)).copy()
    if (np.max(abs(v[:,:,0]-np.linspace(0,W,NX)))>1.e-6 or
        np.max(abs(v[:,:,2]-np.linspace(-.164,.194,NY)[:,None]))>1.e-6):
        raise ValueError('Not a single-valued relief grid')
    d=np.empty(len(mesh.vertices),dtype='f')
    mesh.attributes['tool_patina'].data.foreach_get('value',d)
    return v,d[:NX*NY].copy()


def isolate(o):
    if o.blend:
        bpy.ops.wm.open_mainfile(filepath=str(o.blend),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        record=json.loads(o.blend.with_suffix('.stone.json').read_bytes())
        facts=survey(sc)
        if sha(o.blend)!=record['sha256'] or any(facts[k]!=record[k] for k in facts):
            raise ValueError('Check production scene')
        parent=record['sha256']
        plate=sc.objects['North · 1919']
        main=plate.matrix_world.copy()
        v,weight=raw(plate.data)
        pigment=plate.data.materials[0].copy()
    else:
        # Standalone pipeline test. Use the same grid and graph.
        import inscribe6 as st
        import fossil6 as colors
        from mathutils import Matrix
        bpy.ops.wm.read_factory_settings(use_empty=True)
        main=Matrix.Rotation(st.ANGLE,4,'Z')
        main.translation=main.to_3x3()@Vector(st.REGISTER)
        v,weight,_=st.surface()
        v=v.astype('f')
        pigment=colors.stone('Calibration','c5c1bc',True)
        parent='calibration'
    # Bake only the visible face, in the identical world frame. Avoid
    # coplanar backfaces with duplicate UVs on the side and back.
    s=bpy.data.scenes.new('Relief | Transfer')
    bpy.context.window.scene=s
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=o.samples
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    s.render.threads_mode='FIXED'
    s.render.threads=o.threads
    s.render.bake.margin=0
    s.render.bake.use_clear=True
    s.cycles.max_bounces=0
    s.cycles.seed=91619
    grid=lattice(NX,NY)
    mesh=fast_mesh('North | Inscription · PBR transfer',v,grid)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(grid),dtype=bool))
    a=mesh.attributes.new('tool_patina','FLOAT','POINT')
    a.data.foreach_set('value',np.ascontiguousarray(weight,dtype='f').ravel())
    uv=mesh.uv_layers.new(name='Ink')
    xy=np.stack(np.meshgrid(np.linspace(0,1,NX,dtype='f'),np.linspace(0,1,NY,dtype='f')),axis=-1)
    uv.data.foreach_set('uv',np.ascontiguousarray(xy.reshape((-1,2))[grid]).ravel())
    mesh.update()
    ob=bpy.data.objects.new('Incised stone',mesh)
    s.collection.objects.link(ob)
    mesh.materials.append(pigment)
    ob.matrix_world=main
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.context.view_layer.update()
    return ob,v,parent,main


def linear_byte(x):
    x=np.asarray(x).clip(0.,1.)
    return np.rint(x*255).astype('u1')


def srgb(x):
    a=x.clip(0.,1.)
    return linear_byte(np.where(a<=.0031308,a*12.92,1.055*np.power(a,1/2.4)-.055))


def bake(o):
    if o.out.exists() or o.out.with_suffix('.json').exists():raise FileExistsError(o.out)
    if o.width%64 or o.out.suffix!='.npz':raise ValueError('Choose an integer multiple of 64 and an NPZ path.')
    ob,v,parent,matrix=isolate(o)
    mat=ob.data.materials[0]
    t=mat.node_tree
    out,=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL']
    p=out.inputs['Surface'].links[0].from_node
    if p.type!='BSDF_PRINCIPLED':raise ValueError('Unknown finish')
    emit=t.nodes.new('ShaderNodeEmission')
    target=t.nodes.new('ShaderNodeTexImage')
    w=o.width;h=w*19//64
    im=bpy.data.images.new('Relief transfer',width=w,height=h,float_buffer=True,alpha=False)
    im.colorspace_settings.name='Non-Color'
    target.image=im
    for n in t.nodes:n.select=False
    target.select=True
    t.nodes.active=target
    entries={}
    for key,source in [('albedo','Base Color'),('rough','Roughness'),('normals','Normal')]:
        if source!='Normal':
            t.links.new(p.inputs[source].links[0].from_socket,emit.inputs['Color'])
            t.links.new(emit.outputs[0],out.inputs['Surface'])
            mode='EMIT'
        else:
            t.links.new(p.outputs[0],out.inputs['Surface'])
            mode='NORMAL'
        r=bpy.ops.object.bake(type=mode,margin=0,normal_space='TANGENT',
                normal_r='POS_X',normal_g='POS_Y',normal_b='POS_Z',use_selected_to_active=False)
        if 'FINISHED' not in r:raise RuntimeError('Failed '+key)
        a=np.empty(w*h*4,dtype='f')
        im.pixels.foreach_get(a)
        a=a.reshape(h,w,4)[::-1,:,:3].copy()
        if not np.isfinite(a).all() or np.ptp(a[:,:,0])<.03:raise ValueError(key+' blank')
        b=(srgb if source=='Base Color' else linear_byte)(a)
        if source=='Roughness':b=b[:,:,0]
        entries[key]=b
        print('Baked',key,b.shape,'mean',np.mean(b,axis=(0,1)),'range',b.min(),b.max(),flush=True)
    # The texture rows were flipped when reading the Blender pixels.
    # Preserve the actual Blender tangent frame and green channel.
    # The explicit normal-map bitangent points up the inscription.
    y=v[:,:,1]
    microns=np.rint(y*1.e6).astype('i')
    off=int(microns.min())
    if np.ptp(microns)>65535:raise ValueError('Range exceeds 16 bits')
    delta=(microns-off).astype('<u2')
    if np.max(np.abs((delta.astype(float)+off)*1.e-6-y))>.00000051:
        raise ValueError('Quantization shift')
    me=ob.data
    me.calc_loop_triangles()
    corner=np.empty(len(me.loop_triangles)*3,dtype='i')
    me.loop_triangles.foreach_get('vertices',corner)
    diagonal=corner.reshape((-1,2,3))
    v0=np.min(diagonal,axis=(1,2))
    if not np.array_equal(v0,lattice(NX,NY)[:,0]):raise ValueError('Check face order')
    original=np.sum(diagonal==v0[:,None,None],axis=(1,2))==2
    entries['diagonal']=np.packbits(original,bitorder='little')
    info=dict(blend=parent,grid=[NX,NY],origin_um=off,scale_m=[W,.358],rear_y_m=.159,
              diagonals=int(original.sum()),normal_map='OpenGL +Y',
              texture=[w,h],samples=o.samples,version=bpy.app.version_string,
              local_to_campus=[list(q) for q in matrix],relief_range_m=[float(y.min()),float(y.max())])
    with o.out.open('xb') as f:np.savez_compressed(f,depth=delta,**entries)
    info.update(sha256=sha(o.out),bytes=o.out.stat().st_size)
    with o.out.with_suffix('.json').open('x') as f:json.dump(info,f,indent=2,allow_nan=False)
    print('Baked',o.out.name,info['bytes'],info['sha256'],'RSS',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=lambda x:Path(x).resolve())
    p.add_argument('--blend',type=lambda x:Path(x).resolve())
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--width',type=int,default=1536)
    bake(p.parse_args())
