"""Read the emitted USD and glTF cameras into separate blank Blender scenes."""
from pathlib import Path
import argparse,hashlib,json,math,struct
import numpy as np
import bpy


def sha(f):
    with f.open('rb') as data:return hashlib.file_digest(data,'sha256').hexdigest()


def open_camera(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.resolution_x,sc.render.resolution_y=1920,1440
    sc.render.resolution_percentage=100
    sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1.
    sc.render.fps,sc.render.fps_base=24,1.
    if f.suffix=='.glb':
        op=bpy.ops.import_scene.gltf(filepath=str(f))
    else:
        op=bpy.ops.wm.usd_import(filepath=str(f),set_frame_range=True)
        if not (sc.frame_start==1 and sc.frame_end==240):raise ValueError('USD time codes')
    if op!={'FINISHED'} or sc.render.fps!=24 or sc.render.fps_base!=1:
        raise ValueError('Import or rate')
    c,=[ob for ob in sc.objects if ob.type=='CAMERA']
    # Blender reads the USD xform from a time-varying external cache,
    # while focal length and focus distance become camera-data curves.
    cached=any(k.type=='TRANSFORM_CACHE' and not k.mute and k.cache_file for k in c.constraints)
    active=(c.animation_data if f.suffix=='.glb' else cached and c.data.animation_data)
    if c.name!='G06_NorthLawn' or not active:
        raise ValueError(('Camera name and motion',c.name))
    sc.camera=c
    return sc,c


def target(p):
    yaw,pitch=np.deg2rad(p[3:5])
    right=np.array([np.cos(yaw),np.sin(yaw),0.])
    forward=np.array([-np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)])
    return np.stack([right,np.cross(right,forward),-forward,p[:3]],axis=1)


def projected(m,lens,star):
    v=m[:3,:3].T@(star-m[:3,3])
    if v[-1]>=0.:raise ValueError('Wrong facing')
    return [.5-v[0]*lens/(36*v[2]),.5+v[1]*lens/(27*v[2])]


def test(sc,ob,table,star,first,glass=True):
    """Measure all camera moves, including star drift in native pixels."""
    if table.shape!=(240,16):raise ValueError('Optical samples')
    errors=[]
    for j,p in enumerate(table):
        sc.frame_set(first+j)
        m=np.array(ob.matrix_world)
        q=target(p)
        lens=ob.data.lens if glass else p[5]
        e=np.subtract(projected(m,lens,star),projected(q,p[5],star))*[1920,1440]
        errors.append([np.linalg.norm(m[:3,3]-q[:,3])*1.e3,np.max(abs(m[:3,:3]-q[:,:3])),
                       np.linalg.norm(e),abs(lens-p[5]),abs(ob.data.dof.focus_distance-p[6])*1.e3,
                       abs(ob.data.dof.aperture_fstop-p[7]),abs(ob.data.sensor_width-36),
                       abs(ob.data.sensor_height-27)])
    keys=['position_mm','basis','projection_px','focal_length_mm','focus_mm',
          'f_number','sensor_width_mm','sensor_height_mm']
    maxima=np.max(errors,axis=0)
    n=8 if glass else 3
    result=dict(zip(keys[:n],maxima[:n].tolist()))
    if (not np.isfinite(maxima).all() or
        np.any(maxima[:n]>np.array([.05,8.e-6,.03,.0001,.05,.0001,.0001,.0001])[:n])):
        raise ValueError(('Evaluated lens',ob.name,result))
    return dict(maxima=result,first=first,count=len(errors),
                projection_lens='imported camera' if glass else 'opticalSamples in node extras')


def gltf(f,doc,table):
    with f.open('rb') as data:
        tag,v,size,chunk,k=struct.unpack('<4s4I',data.read(20))
        if (tag,v,size,k)!=(b'glTF',2,f.stat().st_size,0x4e4f534a):raise ValueError('GLB')
        model=json.loads(data.read(chunk))
    camera,=model['cameras']
    extra=model['nodes'][1]['extras']
    s=camera['perspective']
    if (model['extras']['edit']!=doc['camera'] or model['extras']['fps']!=24
        or not np.array_equal(extra['opticalSamples'],table[:,5:9])
        or abs(s['yfov']-2*math.atan(13.5/table[0,5]))>1.e-8
        or abs(s['aspectRatio']-4./3)>1.e-8):raise ValueError('glTF optics')
    sc,ob=open_camera(f)
    report=test(sc,ob,table,doc['star'],0,False)
    sc.frame_set(240)
    if np.max(abs(np.array(ob.matrix_world)[:3,:]-target(table[-1])))>.00005:
        raise ValueError('Missing terminal key')
    report.update(raw_optics=len(extra['opticalSamples']),hold=240,initial_yfov=s['yfov'])
    return report


def compare(stem,out):
    info=stem.with_suffix('.json')
    doc=json.loads(info.read_bytes())
    table=np.asarray(doc['poses'])
    usd=stem.with_suffix('.usda')
    glb=stem.with_suffix('.glb')
    if doc['files']!={'usda':sha(usd),'glb':sha(glb)}:raise ValueError('Changed plates')
    report=dict(files=doc['files'],version=bpy.app.version_string,cue=sha(info))
    report['glb']=gltf(glb,doc,table)
    sc,cam=open_camera(usd)
    report['usda']=test(sc,cam,table,doc['star'],1,True)
    with out.open('x') as fd:json.dump(report,fd,indent=2,allow_nan=False)
    print('glTF',report['glb']['maxima'])
    print('USD',report['usda']['maxima'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('camera',type=Path)
    p.add_argument('out',type=Path)
    o=p.parse_args()
    compare(o.camera.resolve(),o.out.resolve())
