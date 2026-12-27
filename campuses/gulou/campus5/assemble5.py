"""Build the walk from the immutable 04 assembly and the six newly detailed libraries."""
from pathlib import Path
import sys,json,shutil,subprocess,hashlib
from math import radians,pi
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),*(str(HERE.parent/k) for k in ('campus4','campus3','campus2','campus'))]
import season,assemble3,world,shoot,survey5,grove5,shoot5
from export5 import export

def load(path):return json.loads(path.read_text())

def write(path,data):
    with path.open('x') as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=None if 'metric' in path.name else 2)
        f.write('\n')

def curve_data(cam,rows):
    x,y,z,yaw,pitch,lens=np.array(rows).T
    values=dict(location=(x,y,z),rotation_euler=(np.pi/2+np.radians(pitch),x*0,np.radians(yaw)),lens=(lens,))
    for fc in [*assemble3.channels(cam),*assemble3.channels(cam.data)]:
        yield fc,np.column_stack((np.arange(len(x))+1,values[fc.data_path][fc.array_index])).astype('f')

def animate(scene,shot):
    poses=shot['poses']
    for fc,data in curve_data(scene.camera,poses):
        points=fc.keyframe_points
        points.clear()
        points.add(len(poses))
        points.foreach_set('co',data.ravel())
        for p in points:p.interpolation='LINEAR'
        fc.update()
    scene.timeline_markers.clear()
    for i,(frame,title) in enumerate(shot['chapters'],1):
        scene.timeline_markers.new('%02d  %s'%(i,title),frame=1+frame)
    scene.frame_end=len(poses)
    scene.frame_set(1)
    scene.camera.name='Gulou_05_Walk'
    scene.camera['shot']='Campus 05 | A walk from Hankou Road'
    scene.render.fps=shot['fps']
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1920
    scene.render.resolution_y=1080
    scene.render.engine='CYCLES'
    scene.cycles.samples=128
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.014
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath='//frames/walk_'
    scene.render.use_overwrite=False
    scene.render.film_transparent=False
    scene.render.use_motion_blur=True
    scene.render.motion_blur_shutter=.36

def audit(dest):
    scene=shoot.load(dest/'campus.blend')
    raw=load(dest/'metric.json')
    shot=load(dest/'shot.json')
    if scene['edition']!='campus-05' or not scene['survey05'] or not scene['grove5'] or not scene['season05']:raise ValueError('Edition')
    if (scene.frame_start,scene.frame_end,scene.render.fps)!=(1,len(shot['poses']),24):raise ValueError('Frame range')
    if not np.array_equal(np.loadtxt(dest/'poses.txt'),shot['poses']):raise ValueError('Motion data')
    curves=0
    for fc,data in curve_data(scene.camera,shot['poses']):
        buf=np.empty_like(data)
        fc.keyframe_points.foreach_get('co',buf.ravel())
        if not np.array_equal(buf,data):raise ValueError(fc.data_path)
        curves+=1
    if curves!=7:raise ValueError('Pose channels')
    libraries=sorted(l.filepath for l in bpy.data.libraries)
    if libraries!=sorted('//'+key+'.blend' for key in world.SOURCES):raise ValueError(libraries)
    for k in world.SOURCES:
        with (dest/(k+'.blend')).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=load(dest/(k+'-craft.json'))['sha256']:raise ValueError(k)
    links={}
    for item in raw['buildings']:
        k=item['asset']
        if k:
            c=scene.objects['gulou_bld_'+k+'_02'].instance_collection
            meshes=[o for o in c.all_objects if o.type=='MESH']
            if not meshes or not any('patina_05' in o.name for o in meshes):raise ValueError(k+' collection')
            links[k]=dict(meshes=len(meshes),base_triangles=sum(len(o.data.loop_triangles) for o in meshes))
    if len(links)!=11:raise ValueError('Linked buildings')
    maps=[x.name for x in bpy.data.images if not x.library and x.packed_file]
    if len(maps)<7:raise ValueError(maps)
    return dict(edition='05',linked=links,relative_libraries=libraries,packed=maps,frames=scene.frame_end,
                checked_keys=curves*scene.frame_end,frames_per_second=scene.render.fps,
                lights=sum(o.type=='LIGHT' for o in scene.objects),blender=bpy.app.version_string,source=raw['report']['attribution'])

def setup(old,dest,cache,python):
    main=dest/'campus.blend'
    tmp=dest/'source-04.blend'
    if main.exists() or tmp.exists():raise FileExistsError(dest)
    for k in world.SOURCES:
        if not (dest/(k+'.blend')).is_file():raise FileNotFoundError(k)
    with tmp.open('xb') as f, (old/'campus.blend').open('rb')as src:shutil.copyfileobj(src,f)
    scene=shoot.load(tmp)
    tmp.unlink()
    scene.name='Gulou | Late autumn walk'
    scene['edition']='campus-05'
    raw=load(old/'metric.json')
    world.group('11 | Northern terrace')
    report=dict(terrace=survey5.apply(scene,raw))
    world.group('12 | Under the canopy')
    report['landscape']=grove5.apply(scene,raw)
    # A transverse joint between hall floor panels at v=-2.41 was open.
    # Put a recessed stone bed under the joint. Do not edit the linked floor.
    from fabric import Parts
    from model import uv0
    slab=Parts()
    slab.box('stone',0,-2.41,1.016,2.65,.22,.072)
    mesh=slab.mesh('gulou_hall_backing_05',{'stone':bpy.data.materials['gulou_mat_site_walk_01']})
    uv0(mesh)
    bed=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(bed)
    bed.rotation_euler.z=.15872
    bed['note']='Recessed joint bedding at v = -2.41 m in north hall'
    bpy.context.view_layer.update()
    shoot5.autumn(scene)
    scene['paths']='metric.json is nominal. See grove.json and look.json for planting and terrace changes.'
    write(dest/'metric.json',raw)
    write(dest/'look.json',report)
    export(cache/'final.geo')
    def walk(*args):subprocess.run([python,'-I',HERE/'walk.py',dest,*args],check=True)
    trial=cache/'plan.txt'
    walk(trial)
    with (cache/'height.txt').open('xb') as f:
        subprocess.run([cache/'floor',cache/'final.geo',trial],stdout=f,check=True)
    walk(dest,cache/'height.txt')
    animate(scene,load(dest/'shot.json'))
    write(dest/'wind.json',season.extend(scene))
    bpy.ops.wm.save_as_mainfile(filepath=str(main),compress=True,relative_remap=False)
    write(dest/'campus.json',audit(dest))

if __name__=='__main__':
    if len(sys.argv)==2:print(audit(Path(sys.argv[1]).resolve()))
    else:setup(*(Path(s).absolute() for s in sys.argv[1:]))
