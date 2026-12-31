"""Appendable N8 cameras at original frame numbers. No geometry or linked data.

Prepare the specification in the GIS environment. Build and check native
cameras in Blender 4.5 LTS. Use two scenes to separate local and site space.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/d) for d in ('porch','campus','exchange','film')]
sys.path.append(str(BASE))
WALK='SZ08_Landing'
WING='SZ08_North'
POND='SZ08_Garden'
MAIN='SZ08 Campus'
LOCAL='SZ08 Garden'
FILE='Suzhou-Cameras.blend'
SPEC='cameras.json'


def need(ok,value):
    if not ok:raise ValueError(value)


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=1)+'\n'


def save(file,doc):
    with file.open('x',encoding='utf8',newline='\n') as out:out.write(encode(doc))


def sha(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(file):
    return json.loads(file.read_text(encoding='utf8'))


def design(root):
    # Only this stage uses Pillow. The .blend build requires bpy and NumPy.
    import garden_focus as garden
    import back_views as north
    import landing as motion
    site=root/'site'
    data=read(site/'campus.json')
    focus=garden.inspect_frames(root,root/'qa/gardenfocus2')
    extra=north.poses(data)
    route=motion.landing(data)
    play=motion.matches(data,route)
    shots={key:extra[key] for key in north.MOVES}
    local={'Garden_'+k[6:]:v['camera'] for k,v in focus['views'].items()}
    need(len(local)==6 and len(shots)==2 and not set(shots)&data['cameras'].keys(),'unique views')
    start,last=play['first'],play['last']
    return dict(model=focus['model'],scene=focus['scene'],format=1,
                fps=data['meta']['fps'],catalogue=focus['catalogue'],units='m',
                campus=dict(collection=WING,views=shots,coordinates='campus XY, grid north, Z up'),
                garden=dict(collection=POND,asset=focus['id'],views=local,
                            coordinates='local west_garden asset, Z up'),
                walk=dict(collection=WALK,first=start,last=last,route=route[start-1:last],
                          chapters=data['meta']['chapters'][17:20],movement=play))


def setup(scene,width):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.render.resolution_x=width
    scene.render.resolution_y=width*9//16
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.render.fps_base=1.


def attach(scene,doc,group):
    import bpy
    name=doc[group]['collection']
    col=bpy.data.collections.new(name)
    scene.collection.children.link(col)
    col['source_sha256']=doc['scene']
    col['space']=doc['garden']['asset'] if group=='garden' else 'campus'
    return col


def curves(cam):
    for block in (cam,cam.data):
        animation=block.animation_data
        bag=animation.action.layers[0].strips[0].channelbag(animation.action_slot)
        yield from bag.fcurves


def make(folder):
    import bpy
    import blender
    doc=read(folder/SPEC)
    output=folder/FILE
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    need(bpy.app.version==(4,5,16),bpy.app.version)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=MAIN
    setup(scene,1280)
    walk=doc['walk']
    rig=attach(scene,doc,'walk')
    blender.sequence(scene,rig,walk['route'])
    cam=scene.camera
    cam.name=cam.data.name=WALK
    cam['label']='中庭 · 前行转身'
    cam['first']=walk['first']
    cam['last']=walk['last']
    offset=walk['first']-1
    for curve in curves(cam):
        for p in curve.keyframe_points:p.co.x+=offset
        curve.update()
    for m in scene.timeline_markers:m.frame+=offset
    scene.frame_end=walk['last']
    scene.frame_start=walk['first']
    scene.frame_set(walk['first'])
    col=attach(scene,doc,'campus')
    for name,pose in doc['campus']['views'].items():blender.camera(col,name,pose)
    garden=bpy.data.scenes.new(LOCAL)
    garden.use_fake_user=True
    setup(garden,1536)
    col=attach(garden,doc,'garden')
    for name,pose in doc['garden']['views'].items():blender.camera(col,name,pose)
    garden.camera=garden.objects['Garden_View']
    note=bpy.data.texts.new('使用说明.txt')
    note.write('摄影机库，未带模型。仅追加所需的 Collection。\n'
               '整校 Suzhou.blend 使用 SZ08_Landing 和 SZ08_North。\n'
               '激活 SZ08_Landing 相机，24 fps，帧 1777 至 2328。\n'
               '仅在西园独立文件内使用 SZ08_Garden，不要放进整校。\n'
               'Append one collection. Local garden coordinates differ from the campus.\n'
               '16:9 landscape, square pixels. Source SHA-256 '+doc['scene']+'\n')
    note.use_fake_user=True
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True)
    print(output,sha(output),flush=True)

def check_track(scene,doc,*,appended=False):
    import bpy
    import numpy as np
    track=doc['walk']
    first,last=track['first'],track['last']
    route=track['route']
    cam=scene.objects[WALK]
    lens=cam.data
    need((first,last,len(route))==(1777,2328,552) and scene.camera==cam and
         (cam['first'],cam['last'])==(first,last) and cam.rotation_mode=='QUATERNION' and
         not cam.parent and not cam.constraints and lens.type=='PERSP' and
         lens.sensor_width==36 and not lens.shift_x and not lens.shift_y and
         scene.frame_start==first and scene.frame_end==last,'camera or range')
    marks=sorted((m.frame,m.name) for m in scene.timeline_markers)
    expected=[] if appended else [(v['first'],v['title']) for v in track['chapters']]
    need(marks==expected,'markers')
    keys=[]
    quats={}
    for c in curves(cam):
        keys.append((c.data_path,c.array_index))
        points=c.keyframe_points
        need(not c.mute and not c.modifiers and len(points)==len(route) and
             all(p.co.x==i and p.interpolation=='LINEAR' for i,p in enumerate(points,first)),
             ('keyframe',c.data_path,c.array_index))
        if c.data_path=='rotation_quaternion':
            quats[c.array_index]=np.asarray([p.co.y for p in points])
    need(sorted(keys)==sorted([(k,j) for k,size in (('rotation_quaternion',4),
         ('location',3),('lens',1)) for j in range(size)]),'channels')
    q=np.stack([quats[j] for j in range(4)],axis=1)
    need(np.max(abs(np.linalg.norm(q,axis=1)-1))<.00001 and
         np.all(np.sum(q[:-1]*q[1:],axis=1)>0),'quaternion flip')
    # Read back the evaluated world transform at every integer frame.
    observed=[]
    focals=[]
    for i in range(first,last+1):
        scene.frame_set(i)
        evaluated=cam.evaluated_get(bpy.context.evaluated_depsgraph_get())
        observed.append(np.asarray(evaluated.matrix_world,dtype=float).copy())
        focals.append(evaluated.data.lens)
    m=np.stack(observed)
    xyz=np.array([v['eye'] for v in route])
    forward=np.array([v['target'] for v in route])-xyz
    forward/=np.linalg.norm(forward,axis=1)[:,None]
    right=np.cross(forward,[0,0,1])
    right/=np.linalg.norm(right,axis=1)[:,None]
    basis=np.stack([right,np.cross(right,forward),-forward],axis=2)
    err=dict(eye_m=float(np.linalg.norm(xyz-m[:,:3,3],axis=1).max()),
             rotation=float(np.abs(m[:,:3,:3]-basis).max()),
             lens_mm=float(np.abs(np.subtract(focals,[v['lens'] for v in route])).max()))
    need(all(v<.000025 for v in err.values()),err)
    scene.frame_set(first)
    return dict(first=first,last=last,frames=len(route),markers=marks,channels=len(keys),
                keys=len(route)*len(keys),maximum=err)

def reopen(folder):
    import bpy
    from exchange.verify import campus_views
    from types import SimpleNamespace
    project=folder/FILE
    doc=read(folder/SPEC)
    need(bpy.app.version==(4,5,16),bpy.app.version)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(project.resolve()),load_ui=False,use_scripts=False)
    d=bpy.data
    need({s.name for s in d.scenes}=={MAIN,LOCAL} and not d.meshes and not d.lights and
         not d.libraries and len(d.objects)==len(d.cameras)==9 and
         {c.name for c in d.collections}=={WALK,WING,POND} and
         '使用说明.txt' in d.texts,'library contents')
    out=dict(blender=bpy.app.version_string,spec=sha(folder/SPEC),blend=sha(project),
             source=doc['scene'],mesh=doc['model'])
    for scope,title,width in [('campus',MAIN,1280),('garden',LOCAL,1536)]:
        sc=d.scenes[title]
        bpy.context.window.scene=sc
        # The headless context can retain the first scene's view layer
        # until the next event. Evaluate the requested scene explicitly.
        sc.frame_set(sc.frame_start)
        sc.view_layers[0].update()
        settings=sc.render
        need(settings.resolution_x==width and settings.resolution_y==width*9//16 and
             settings.resolution_percentage==100 and settings.pixel_aspect_x==settings.pixel_aspect_y
             and settings.fps/settings.fps_base==24 and sc.unit_settings.system=='METRIC' and
             sc.unit_settings.scale_length==1.,title)
        names=[scope,'walk'] if scope=='campus' else [scope]
        need(set(sc.collection.children.keys())=={doc[k]['collection'] for k in names},title)
        for key in names:
            group=d.collections[doc[key]['collection']]
            expect={WALK} if key=='walk' else set(doc[key]['views'])
            space='campus' if key!='garden' else doc['garden']['asset']
            need(set(group.objects.keys())==expect and group['space']==space and
                 group['source_sha256']==doc['scene'],group.name)
        if scope=='campus':out['walk']=check_track(sc,doc)
        else:need(sc.camera.name=='Garden_View','garden gate')
        # An inactive scene's original ID may still have an identity matrix
        # in background bpy. Inspect the evaluated camera used for rendering.
        with bpy.context.temp_override(scene=sc,view_layer=sc.view_layers[0]):
            graph=bpy.context.evaluated_depsgraph_get()
            need(graph.scene.original==sc or graph.scene==sc,'unrelated dependency graph')
            views=doc[scope]['views']
            observed={k:sc.objects[k].evaluated_get(graph) for k in views}
            out[scope]=campus_views(SimpleNamespace(objects=observed),dict(cameras=views))
    # Emulate Appending each collection to a new receiving project. Timeline
    # markers belong to a scene, not to the collection that the user appends.
    out['appended']={}
    for scope,names in [('campus',[WING,WALK]),('garden',[POND])]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene
        with bpy.data.libraries.load(str(project.resolve()),link=False) as (source,target):
            need(set(source.collections)=={WING,WALK,POND},source.collections)
            target.collections=names.copy()
        for c in target.collections:sc.collection.children.link(c)
        bpy.context.view_layer.update()
        pose=campus_views(sc,dict(cameras=doc[scope]['views']))
        ids=[*bpy.data.objects,*bpy.data.collections,*bpy.data.cameras,*bpy.data.actions]
        need(pose==out[scope] and all(block.library is None for block in ids),
             (scope,pose,out[scope],[(obj.name,obj.library.name) for obj in ids if obj.library]))
        out['appended'][scope]=pose
        if scope=='campus':
            sc.camera=sc.objects[WALK]
            sc.frame_end=doc['walk']['last']
            sc.frame_start=doc['walk']['first']
            other=check_track(sc,doc,appended=True)
            need(other==dict(out['walk'],markers=[]),'appended track')
            out['appended']['walk']=other
    return out


def inspect(root,folder,shots=False):
    spec=design(root)
    need(spec==read(folder/SPEC),'different setup')
    receipt=read(folder/'checks.json')
    need(receipt['spec']==sha(folder/SPEC) and receipt['blend']==sha(folder/FILE) and
         receipt['blender'].startswith('4.5.16') and receipt['source']==spec['scene'] and
         receipt['mesh']==spec['model'] and
         [receipt[k]['count'] for k in ('campus','garden')]==[2,6],'readback inputs')
    walk=receipt['walk']
    need([walk[k] for k in ('first','last','frames','channels','keys')]==[1777,2328,552,8,4416]
         and set(walk['maximum'])=={'eye_m','rotation','lens_mm'} and
         all(0<=x<.000025 for x in walk['maximum'].values()),'motion')
    for key in ['garden','campus']:
        c=receipt[key]
        need(c['max_eye_m']<.00025 and c['max_basis_component']<.00015 and
             c['max_lens_mm_or_scale_m']<.00025 and c['max_shift']<.000001 and
             c==receipt['appended'][key],key)
    need(dict(walk,markers=[])==receipt['appended']['walk'],'different appended walk')
    if shots:
        book=read(root/'sections/back/run.json')
        need(all(book['cameras'][k]==v for k,v in spec['campus']['views'].items()) and
             spec['walk']['route']==read(root/'landing/cameras.json'),'different render poses')
    return receipt


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('task',choices=['prepare','build','reopen','compare','inspect'])
    cli.add_argument('root',type=Path)
    cli.add_argument('folder',type=Path)
    a=cli.parse_args()
    if a.task=='prepare':
        source=design(a.root)
        a.folder.mkdir()
        save(a.folder/SPEC,source)
        print('prepared',sha(a.folder/SPEC))
    elif a.task=='build':make(a.folder)
    elif a.task=='reopen':
        check=reopen(a.folder)
        save(a.folder/'checks.json',check)
        print(check)
    elif a.task=='compare':
        need(encode(reopen(a.folder))==encode(read(a.folder/'checks.json')),'readback changed')
        print('consistent',sha(a.folder/FILE))
    else:print(inspect(a.root,a.folder,shots=True))
