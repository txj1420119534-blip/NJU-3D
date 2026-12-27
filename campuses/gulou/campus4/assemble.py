"""Turn a set of 04 libraries and an 03 layout rebuilt on the new ground into the 04 shot."""
from pathlib import Path
import sys,json,shutil
from math import radians,pi
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus3'),str(HERE.parent/'campus2'),str(HERE.parent/'campus')]
import assemble3,grove4,setlight,gate4,world,shoot
from export4 import export

def load(path):
    return json.loads(path.read_text())

def write(path,data):
    with path.open('x')as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')

def update(scene,rows):
    cam=scene.camera
    fc=[*assemble3.channels(cam),*assemble3.channels(cam.data)]
    for curve in fc:
        for idx,p in enumerate(curve.keyframe_points):
            x,y,z,yaw,pitch,lens=rows[idx]
            row={'location':(x,y,z),'rotation_euler':(pi/2+radians(pitch),0,radians(yaw)),'lens':(lens,)}
            p.co.y=row[curve.data_path][curve.array_index]
            p.interpolation='LINEAR'
        curve.update()
    scene.frame_set(1)

def setup(old,dest,maps,cache):
    main=dest/'campus.blend'
    tmp=dest/'source-03.blend'
    if main.exists() or tmp.exists():raise FileExistsError(dest)
    for k in world.SOURCES:
        if not (dest/(k+'.blend')).is_file():raise FileNotFoundError(k)
    with tmp.open('xb') as f, (old/'campus.blend').open('rb')as src:shutil.copyfileobj(src,f)
    scene=shoot.load(tmp)
    tmp.unlink()
    scene.name='Gulou | After rain'
    scene['edition']='campus-04'
    raw=load(dest/'metric.json')
    update(scene,load(dest/'shot.json')['poses'])
    scene.render.resolution_x=1920
    scene.render.resolution_y=1080
    scene.render.resolution_percentage=100
    setlight.light(scene,maps)
    world.group('08 | Hankou 04')
    report=dict(surface=setlight.stone(scene,maps),rig=gate4.rig(scene))
    world.group('09 | Outside campus - indicative only')
    report['horizon']=gate4.horizon(scene)
    world.group('10 | Autumn 04')
    report['landscape']=grove4.apply(scene,raw)
    scene.frame_set(1)
    scene.camera['shot']='Campus 04 / damp stone and autumn canopy'
    scene['paths']='metric.json has nominal tree positions. grove.json records shifts. look.json records the fourth detail pass.'
    scene['z']='North outdoor zero. 2017 NJU map readings blended with SRTM. Not surveyed.'
    camera=scene.objects['grass'].copy()
    camera.data=camera.data.copy()
    camera.name='tower'
    scene.collection.objects.link(camera)
    camera.data.lens=27.5
    camera.data.shift_y=.018
    camera['aspect']=1.59
    bpy.context.view_layer.update()
    print('Keyed, packed, planted',flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(main),compress=True,relative_remap=False)
    write(dest/'look.json',report)
    assemble3.run(dest,True)
    scene=bpy.context.scene
    if scene['edition']!='campus-04':raise ValueError('Edition')
    if any(im.type=='IMAGE' and not im.library and im.name in report['surface']['packed'] and not im.packed_file for im in bpy.data.images):
        raise ValueError('Unpacked image')
    links={}
    for item in raw['buildings']:
        k=item['asset']
        if k:
            c=scene.objects['gulou_bld_'+k+'_02'].instance_collection
            meshes=[o for o in c.all_objects if o.type=='MESH']
            links[k]=dict(meshes=len(meshes),base_triangles=sum(len(o.data.loop_triangles) for o in meshes))
    write(dest/'campus.json',dict(edition='04',linked=links,relative_libraries=sorted(l.filepath for l in bpy.data.libraries),
        frames=scene.frame_end,frames_per_second=scene.render.fps,lights=sum(o.type=='LIGHT' for o in scene.objects),
        blender=bpy.app.version_string,source=raw['report']['attribution']))
    export(cache)

if __name__=='__main__':
    setup(*(Path(s).resolve() for s in sys.argv[1:]))
