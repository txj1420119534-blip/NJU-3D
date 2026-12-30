"""Import the camera and cyclist GLBs into fresh Blender scenes.

No campus libraries or saved blend files are opened. Also expose a small
optional Cycles proof of the reimported vertex paint and moving object set.
"""
import argparse,json,sys,struct,time
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig,sha
import studio6


def read(path):
    return json.loads(path.read_text('utf8'))


def load(path):
    with path.open('rb') as f:
        magic,v,size,n,kind=struct.unpack('<4s4I',f.read(20))
        if magic!=b'glTF' or v!=2 or size!=path.stat().st_size or kind!=0x4e4f534a:raise ValueError(path)
        spec=json.loads(f.read(n))
    if spec['extras']['fps']!=24:raise ValueError('Timeline convention')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=24
    scene.render.fps_base=1
    if bpy.ops.import_scene.gltf(filepath=str(path.resolve()),merge_vertices=False,
                                 import_pack_images=True)!={'FINISHED'}:raise ValueError('Import')
    if scene.render.fps!=24:raise ValueError('Import changed fps')
    bpy.context.view_layer.update()
    return scene,spec


def camera(path,table,edit,lane=False):
    scene,spec=load(path)
    meta=spec['extras']
    count=7 if lane else 52
    if (meta['edit']!=edit['hash'] or len(bpy.data.cameras)!=count or len(meta['cuts'])!=count
        or len(edit['shots'])!=count or edit['frames']!=(576 if lane else 5742)):
        raise ValueError('Camera kit')
    samples=np.loadtxt(table)
    if sha(table)!=meta['edit']:raise ValueError('Wrong camera file')
    pos=[];error=[];vfov=[]
    for i,cut in enumerate(edit['shots']):
        tag=meta['cuts'][i];lo=cut['first'];hi=cut['stop']
        node=spec['nodes'][tag['node']]
        if ((lo,hi)!=(tag['first'],tag['stop']) or
                not np.array_equal(node['extras']['opticalSamples'],samples[lo:hi,5:9])):
            raise ValueError('Lost optics')
        ob=scene.objects['G06_%02d_%s'%(i+1,cut['name'])]
        if ob.type!='CAMERA' or not ob.animation_data:raise ValueError('Not animated')
        fy=spec['cameras'][tag['camera']]['perspective']['yfov']
        vfov.append(abs(fy-2*np.arctan(18*27/64/samples[lo,5])))
        # Test actual evaluated world matrices. This includes parent and
        # exporter/importer camera-axis conversions, not just raw key counts.
        for t in range(lo,hi):
            scene.frame_set(t)
            x=np.asarray(ob.matrix_world)
            a,b=np.radians(samples[t,3:5])
            front=np.array([-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
            right=np.array([np.cos(a),np.sin(a),0.])
            orientation=np.stack((right,np.cross(right,front),-front),axis=1)
            error.append(np.abs(x[:3,:3]-orientation).max())
            pos.append(np.linalg.norm(x[:3,3]-samples[t,:3]))
    print('Read',len(pos),'frames, position',max(pos),'orientation',max(error),flush=True)
    if max(pos)>.00024 or max(error)>.00008 or max(vfov)>1.e-8:raise ValueError('Camera error')
    return dict(sha256=sha(path),cameras=len(bpy.data.cameras),evaluated=len(pos),
            position_mm=round(float(max(pos))*1000,6),basis_error=float(max(error)),
            initial_yfov_rad=float(max(vfov)),embedded_optical_samples=len(pos))


def capture(scene,source,recipe,output,samples):
    rig=source[:]
    a,v,part,t,c,poses=rig
    # Frame 0 of this short glTF clip is F0540 (Blender 541). Move only
    # studio lights/cameras to that local clock. Keep the GLB as imported.
    local=(dict(a,rollin=-1),v,part,t,c,poses[1:])
    route=read(recipe)
    route['grid']=route['grid'][1:]
    route['roll']=route['roll'][1:]
    studio6.studio(scene,local,route)
    scene.render.resolution_x=640;scene.render.resolution_y=432
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.engine='CYCLES'
    scene.render.threads_mode='FIXED'
    scene.render.threads=1
    scene.cycles.device='CPU'
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    result=[]
    controls=[('road',752),('grip',759)]
    if a.get('drive'):controls.append(('chain',794))
    if route.get('bearing'):controls.insert(0,('tread',576))
    for tag,n in controls:
        scene.frame_set(n-a['rollin']-1)
        scene.camera=scene.objects['Inspection | '+tag]
        image=output/(tag+'.png')
        scene.render.filepath=str(image.resolve())
        if bpy.ops.render.render(write_still=True)!={'FINISHED'}:raise ValueError('Cycles import')
        result.append(dict(film=n,image=image.name,sha256=sha(image)))
    return result


def dye_reference(palette):
    # Blender 4.5 imports glTF COLOR_0 as an sRGB byte attribute. Establish
    # its exact codebook separately, without editing the imported meshes.
    unique,ids=np.unique(palette.view('<u4'),return_inverse=True)
    values=unique.view('<f4')
    if len(values)>65536:raise ValueError('Unexpected dye count')
    tmp=bpy.data.meshes.new('Gulou06 | BYTE_COLOR transfer probe')
    try:
        tmp.vertices.add(len(values))
        test=tmp.color_attributes.new('Dye transfer','BYTE_COLOR','POINT')
        sample=np.ones((len(values),4),'f')
        sample[:,:3]=values[:,None]
        test.data.foreach_set('color',sample.ravel())
        seen=np.empty_like(sample)
        test.data.foreach_get('color',seen.ravel())
        codes=np.empty_like(sample)
        test.data.foreach_get('color_srgb',codes.ravel())
        ideal=np.where(values<.0031308,values*12.92,1.055*values**(1/2.4)-.055)
        # Blender's conversion table is not exact rounding of the analytic
        # sRGB curve. Report the difference. Require byte-for-byte agreement
        # with this host transfer AND lossless colours in the binary stream.
        raw=codes[:,0].astype(float)*255.
        if (np.max(abs(raw-np.rint(raw)))>1.e-4 or np.any(np.diff(raw)<0)
                or np.any(np.abs(np.rint(raw)-ideal*255.)>=1.)):raise ValueError('Invalid byte transfer')
        notes=dict(input_levels=len(values),ideal_srgb_delta_codes=float(np.max(abs(raw-ideal*255.))),
                   non_nearest=int(np.count_nonzero(np.rint(raw)!=np.rint(ideal*255.))))
        return seen[ids.ravel(),0].reshape(palette.shape),notes
    finally:
        bpy.data.meshes.remove(tmp)


def corner_stream(path,tree):
    # Verify the unquantized glTF corner paint as well as the host result.
    raw=path.read_bytes()
    base=28+struct.unpack_from('<I',raw,12)[0]
    def get(i,kind,n):
        acc=tree['accessors'][i]
        view=tree['bufferViews'][acc['bufferView']]
        if 'byteStride' in view:raise ValueError('Unexpected interleaving')
        at=base+view.get('byteOffset',0)+acc.get('byteOffset',0)
        return np.ndarray((acc['count'],n),dtype=kind,buffer=raw,offset=at)
    for mesh in tree['meshes']:
        p,=mesh['primitives']
        ids=get(p['indices'],'<u4',1).ravel()
        n=get(p['attributes']['NORMAL'],'<f4',3)[ids]
        yield get(p['attributes']['COLOR_0'],'<f4',3)[ids],n[:,[0,2,1]]*[1,-1,1]


def rider(path,model,route,output,samples,lane=None):
    scene,spec=load(path)
    source=load_rig(model)
    a,v,owners,t,c,poses=source
    meta=spec['extras']
    offset=0
    if lane is not None:
        from lane6 import FIRST,detailed
        offset=FIRST
        if (not detailed(*source) or not a.get('drive') or a['drive']!=meta['drive'] or
            lane['source']!=meta['sourceJ'] or a['track']!=meta['sourceJ'] or lane['rider']!=a['rider']
            or meta['secondsIntoFilm']!=3.5 or lane['clock_start']!=offset):raise ValueError('Lane origin')
    if not (meta['model']==a['rider'] and meta['edit']==(a['track'] if lane is None else lane['hash']) and
            a['rollin']+1-offset==meta['first'] and a['stop']-offset==meta['stop'] and sha(route)==a['route']):
        raise ValueError('Cycle kit')
    objects=[scene.objects['rider_'+name] for name in a['parts']]
    if len(bpy.data.meshes)!=len(objects):raise ValueError('Mesh count')
    quantized,notes=dye_reference(c)
    stream=iter(corner_stream(path,spec))
    points=0;faces=0;max_error=0.;dyes=0.;peak_angle=0.;wide=0
    for i,ob in enumerate(objects):
        sel=owners[t[:,0]]==i
        m=ob.data
        if (not ob.animation_data or len(m.polygons)!=int(sel.sum()) or
                len(m.loops)!=3*len(m.polygons)):raise ValueError((i,'Topology'))
        xyz=np.empty((len(m.vertices),3),'f')
        idx=np.empty(len(m.loops),'i')
        m.vertices.foreach_get('co',xyz.ravel())
        m.loops.foreach_get('vertex_index',idx)
        delta=np.abs(xyz[idx]-v[t[sel].ravel()])
        max_error=max(max_error,float(np.max(delta)))
        attr=m.color_attributes.active_color
        if not attr:raise ValueError('Dye not imported')
        rgb=np.empty((len(attr.data),4),'f')
        attr.data.foreach_get('color',rgb.ravel())
        arr=rgb[idx] if attr.domain=='POINT' else rgb
        original=np.repeat(c[sel],3,axis=0)
        saved,reference=next(stream)
        if not np.array_equal(saved,original):raise ValueError('GLB dye mismatch')
        # Swizzling above can make reference Fortran-contiguous. bpy must
        # fill a C-contiguous array so ravel returns a writable view.
        normals=np.empty(reference.shape,'f',order='C')
        m.corner_normals.foreach_get('vector',normals.ravel())
        if not np.all(np.abs(np.linalg.norm(normals,axis=1)-1.)<1.e-5):
            raise ValueError(('Invalid corner normals',i))
        chord=np.linalg.norm(normals-reference,axis=1)*.5
        angle=np.degrees(2*np.arcsin(np.clip(chord,0.,1.)))
        peak_angle=max(peak_angle,float(np.max(angle)))
        wide+=int(np.count_nonzero(angle>.1))
        if np.max(angle)>.1:
            print(ob.name,'max degrees',np.max(angle),'over 0.1',np.count_nonzero(angle>.1),flush=True)
        expected=quantized if attr.data_type=='BYTE_COLOR' else c
        if not np.array_equal(arr[:,:3],np.repeat(expected[sel],3,axis=0)):
            raise ValueError(('Imported colour mismatch',i,attr.data_type))
        delta=np.abs(arr[:,:3]-original)
        dyes=max(dyes,float(delta.max()))
        points+=len(idx)
        faces+=len(m.polygons)
    if max_error>1.e-6:raise ValueError(('Corner mismatch',max_error))
    if wide:raise ValueError(('Unexpected split normal conversion',peak_angle,wide))
    motion=poses[1:]
    errors=[]
    for n in range(len(motion)+1):
        scene.frame_set(n)
        for i,ob in enumerate(objects):
            goal=motion[min(n,len(motion)-1),i]
            matrix=np.asarray(ob.matrix_world)[:3]
            errors.append(np.max(abs(matrix-goal),axis=0))
    peak=np.max(errors,axis=0)
    print('Read',faces,'triangles',points,'corners',len(errors),'poses, errors',peak,flush=True)
    if max(peak[:-1])>2.e-5 or peak[-1]>.0001:raise ValueError('Animation conversion')
    if lane is not None:
        notes['axles']=studio6.check_axles(objects,0,len(motion)-1)
    photos=capture(scene,source,route,output,samples) if samples else []
    return dict(sha256=sha(path),joints=len(objects),source_frames=len(motion),evaluated=len(errors),
                corners=points,triangles=faces,vertex_m=max_error,glb_rgb_error=0.,
                import_transfer_error=0.,import_linear_rgb_rounding=dyes,transfer=notes,
                peak_shading_degrees=peak_angle,corners_over_tenth_degree=wide,
                basis_error=float(max(peak[:-1])),position_mm=round(float(peak[-1])*1000,5),
                renders=photos)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['take','portrait','route','files','out']:p.add_argument(k,type=Path)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--lane',action='store_true')
    o=p.parse_args()
    o.out.mkdir(parents=True,exist_ok=False)
    result=dict(blender=bpy.app.version_string)
    prefix='Gulou-Lane-' if o.lane else 'Gulou-06-'
    cut=read(o.take/'edit.json')
    for mode in ['camera','rider']:
        start=time.monotonic()
        if mode=='camera':
            result[mode]=camera(o.files/(prefix+'Cameras.glb'),o.take/'camera.txt',cut,o.lane)
        else:
            result[mode]=rider(o.files/(prefix+'Cyclist.glb'),o.portrait,o.route,o.out,o.samples,cut if o.lane else None)
        result[mode]['seconds']=round(time.monotonic()-start,3)
        with (o.out/(mode+'.json')).open('x') as f:json.dump(result[mode],f,indent=2)
    with (o.out/'checks.json').open('x') as f:json.dump(result,f,indent=2)
    print('Verified',result,flush=True)
