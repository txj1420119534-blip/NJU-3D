"""Editable companion to the Gulou VI camera negative, for Blender 4.5 LTS.

Keep the file next to its eleven linked libraries. Light, grain, focus falloff,
surface response and atmospheric effects in the film renderer are independent.
Timeline frame 1 corresponds to negative index 0.
"""
from pathlib import Path
from math import radians,pi,cos,sin
import argparse,hashlib,json,sys
from collections import defaultdict
import numpy as np
import bpy
from mathutils import Matrix,Vector,Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as fp:
        for b in iter(lambda:fp.read(1<<19),b''):h.update(b)
    return h.hexdigest()


def rd(path):return json.loads(path.read_text('utf8'))


def curves(block):
    # In 4.5 an Object and its Camera data can share one multi-slot Action.
    ad=block.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(ad.action_slot)
            if bag is not None:return bag.fcurves
    raise ValueError(('No action channel bag',block.name))


def keys(block,path,first,samples,constant=False):
    """Seed Blender's slot for this type of datablock, then fill linear keys."""
    ar=np.asarray(samples,dtype=float)
    if not np.isfinite(ar).all() or not len(ar):raise ValueError(path)
    if ar.ndim==1:ar=ar[:,None]
    if not block.keyframe_insert(data_path=path,frame=first):
        raise RuntimeError((path,block.name))
    channels=curves(block)
    for index in range(ar.shape[1]):
        curve=channels.find(path,index=index)
        if curve is None:raise RuntimeError((block.name,path,index))
        values=ar[:,index]
        use=np.unique(np.r_[0,np.flatnonzero(np.diff(values)!=0),
                            np.flatnonzero(np.diff(values)!=0)+1,len(values)-1])
        pts=curve.keyframe_points
        pts.add(len(use)-1)
        pts.foreach_set('co',np.column_stack((first+use,values[use])).astype(np.float32).ravel())
        for p in pts:p.interpolation='CONSTANT' if constant else 'LINEAR'
        curve.update()


def book(scene,title):
    c=bpy.data.collections.new(title)
    scene.collection.children.link(c)
    return c


def place(group,obj,loc):
    group.objects.link(obj)
    obj.location=loc
    return obj


def camera_name(i,t):return 'G06_%02d_%s'%(i+1,t['name'])


def cameras(scene,edit,rows):
    group=book(scene,'01 | Cameras · 24 fps')
    if len(scene.timeline_markers):scene.timeline_markers.clear()
    for i,t in enumerate(edit['shots']):
        name=camera_name(i,t)
        c=bpy.data.cameras.new(name)
        c.sensor_fit='HORIZONTAL'
        c.sensor_width=36
        c.dof.use_dof=True
        c.clip_start=.032
        c.clip_end=4700
        c.display_size=.142
        c.passepartout_alpha=1
        first=t['first']+1
        p=rows[first-1:t['stop']]
        o=place(group,bpy.data.objects.new(name,c),p[0,:3])
        o['title']=t['title']
        o['first']=first
        o['last']=t['stop']
        keys(o,'location',first,p[:,:3])
        yaw=np.unwrap(np.radians(p[:,3]))
        euler=np.column_stack((np.radians(90+p[:,4]),np.zeros(len(p)),yaw))
        keys(o,'rotation_euler',first,euler)
        keys(c,'lens',first,p[:,5])
        keys(c,'dof.focus_distance',first,p[:,6])
        keys(c,'dof.aperture_fstop',first,p[:,7])
        mark=scene.timeline_markers.new('%02d %s'%(i+1,t['title']),frame=first)
        mark.camera=o
        if not i:scene.camera=o
    # Retain original exposure compensation on an independently editable
    # property. The Cycles sky uses a separate base exposure.
    scene['negative_EV']=float(rows[0,8])
    keys(scene,'["negative_EV"]',1,rows[:,8])
    keys(scene,'view_settings.exposure',1,rows[:,8]-.625)


def visibility(o,a,b):
    # [a,b] inclusive, Blender indexing
    if a<=1 or b<a:raise ValueError((a,b))
    for path in ('hide_render','hide_viewport'):
        for f,value in ((1,True),(a,False),(b+1,True)):
            setattr(o,path,value)
            o.keyframe_insert(data_path=path,frame=f)
        for p in curves(o).find(path).keyframe_points:
            p.interpolation='CONSTANT'


def read_leaves(path):
    data=defaultdict(list)
    with path.open() as f:
        sig,nv,nt,n=f.readline().split()
        if sig!='GULOU06':raise ValueError('Invalid fall')
        p=[tuple(map(float,f.readline().split())) for _ in range(int(nv))]
        t=[tuple(map(int,f.readline().split())) for _ in range(int(nt))]
        for _ in range(int(n)):
            line=f.readline().split()
            data[int(line[1])].append(list(map(float,line)))
    return p,t,{k:np.asarray(v) for k,v in data.items()}


def make_material(name,rgb,emission=0):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(*rgb,1.)
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*rgb,1.)
    bsdf.inputs['Roughness'].default_value=.65
    if emission:
        bsdf.inputs['Emission Color'].default_value=(*rgb,1.)
        bsdf.inputs['Emission Strength'].default_value=emission
    return mat


def mesh_obj(group,name,pts,faces,mat,at=(0.,0.,0.)):
    m=bpy.data.meshes.new(name)
    m.from_pydata(pts,[],faces)
    m.update()
    m.materials.append(mat)
    return place(group,bpy.data.objects.new(name,m),at)


def leaf_name(k):return 'gulou_veg_autumn_%02d'%k


def leaves(scene,path,span,offset=0):
    group=book(scene,'02 | Plane leaves · 192 Hz integration')
    p,t,data=read_leaves(path)
    for k,rows in data.items():
        if np.any(np.diff(rows[:,0])!=1):raise ValueError(k)
        begin=int(rows[0,0])+1-offset
        end=int(rows[-1,0])+1-offset
        label=leaf_name(k)
        mat=make_material('gulou_mat_fall_%02d'%k,rows[0,-3:])
        o=mesh_obj(group,label,(np.asarray(p)*rows[0,14]).tolist(),t,mat)
        o.rotation_mode='QUATERNION'
        qq=[]
        for row in rows:
            q=Matrix(row[5:14].reshape(3,3).T).to_quaternion().normalized()
            if qq:q.make_compatible(qq[-1])
            qq.append(q)
        keys(o,'location',begin,rows[:,2:5])
        keys(o,'rotation_quaternion',begin,[list(q) for q in qq])
        visibility(o,max(span['first']+1-offset,begin),min(end,span['stop']-offset))
    return len(data)

def rider_name(k):return 'gulou_prop_rider_'+k


def cyclist(scene,ride):
    data,v,part,t,rgb,transforms=ride
    group=book(scene,'04 | Zhongda Road · Bicycle')
    scene['rider_sha256']=data['rider']
    colours,slots=np.unique(rgb,axis=0,return_inverse=True)
    mats=[make_material('gulou_mat_rider_%02d'%k,list(c)) for k,c in enumerate(colours)]
    first=data['rollin']+1
    for k,name in enumerate(data['parts']):
        verts=np.flatnonzero(part==k)
        if np.any(np.diff(verts)!=1):raise ValueError('Rider component order')
        mask=part[t[:,0]]==k
        choices,ix=np.unique(slots[mask],return_inverse=True)
        o=mesh_obj(group,rider_name(name),v[verts].tolist(),
                   (t[mask]-int(verts[0])).tolist(),mats[choices[0]])
        for n in choices[1:]:o.data.materials.append(mats[n])
        o.data.polygons.foreach_set('material_index',ix.astype('i'))
        q=[]
        o.rotation_mode='QUATERNION'
        for m in transforms[:,k,:,:3]:
            quat=Matrix(m).to_quaternion().normalized()
            if q:quat.make_compatible(q[-1])
            q.append(quat)
        keys(o,'location',first,transforms[:,k,:,3])
        keys(o,'rotation_quaternion',first,[list(z) for z in q])
        visibility(o,first+1,data['stop'])


def projector(scene,path):
    group=book(scene,'03 | Auditorium · Photographic slides')
    fixture=rd(path/'projection.json')
    if fixture['projection']!=sha(path/'slides.bin'):
        raise ValueError('Check slides')
    with (path/'slides.bin').open('rb') as f:
        if f.read(8)!=b'SLIDES06':raise ValueError('Projection data')
        _,w,h,a,b,c=map(int,np.fromfile(f,'<i4',6))
        matrix=np.fromfile(f,'<f4',14)
        centre,right,up,lamp=map(Vector,matrix[:12].reshape(-1,3))
        width,height=matrix[12:]
        prints=np.fromfile(f,'<f4',2*h*w*3).reshape(2,h,w,3)
    x=right.cross(up).normalized()
    if x.dot(lamp-centre)<0:raise ValueError('Screen direction')
    props=[]
    metal=make_material('gulou_mat_film_box_01',(.018,.022,.027))
    glass=make_material('gulou_mat_film_glow_01',(1,.89,.69),6)
    def corner(xyz):return x*xyz[0]+right*xyz[1]+up*xyz[2]
    for j,(dx,z,rx,ry,rz) in enumerate([
        (.278,.012,.224,.269,.126),(.152,-.132,.134,.231,.018),
        (.152,-.918,.043,.048,.768),(.085,-1.698,.150,.235,.012)]):
        pts=[corner((i*rx,j*ry,k*rz)) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        tri=[[0,2,3,1],[4,5,7,6],[0,1,5,4],[1,3,7,5],[3,2,6,7],[2,0,4,6]]
        props.append(mesh_obj(group,'gulou_prop_lamp_%02d'%j,pts,tri,metal,lamp+x*dx+up*z))
    n=40
    pts=[corner((s,r*cos(2*pi*i/n),r*sin(2*pi*i/n))) for s,r in
         ((0,.052),(0,.069),(.06,.069)) for i in range(n)]
    tri=[list(reversed(range(n)))]
    for j in range(2):
        for i in range(n):
            k=(i+1)%n
            tri.append([j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i])
    optic=mesh_obj(group,'gulou_prop_objective_01',pts,tri,metal,lamp)
    optic.data.materials.append(glass)
    optic.data.polygons[0].material_index=1
    props.append(optic)
    for o in props:visibility(o,a+1,c)

    paper=bpy.data.materials.new('gulou_mat_projection_01')
    paper.use_nodes=True
    nt=paper.node_tree
    nt.nodes.clear()
    slots=[]
    for i,data in enumerate(prints):
        img=bpy.data.images.new('gulou_prop_slide_%02d'%i,w,h,float_buffer=True,alpha=False)
        img.colorspace_settings.name='Non-Color'
        rgba=np.ones((h,w,4),'f')
        rgba[:,:,:3]=data[::-1]
        img.pixels.foreach_set(rgba.ravel())
        img.update()
        img.pack()
        node=nt.nodes.new('ShaderNodeTexImage')
        node.location=(-710,140-340*i)
        node.image=img
        slots.append(node)
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.location=(-350,0)
    for j,s in enumerate(slots):nt.links.new(s.outputs[0],mix.inputs[1+j])
    emit=nt.nodes.new('ShaderNodeEmission')
    emit.location=(-70,0)
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    out.location=(160,0)
    nt.links.new(mix.outputs[0],emit.inputs[0])
    nt.links.new(emit.outputs[0],out.inputs[0])
    for outpin,timing in [(mix.inputs[0],[(b+29,0),(b+57,1)]),
                          (emit.inputs[1],[(a+22,.18),(a+60,1.38)])]:
        for stamp,value in timing:
            outpin.default_value=value
            outpin.keyframe_insert(data_path='default_value',frame=stamp)
    uv=[(0.,0.),(1.,0.),(1.,1.),(0.,1.)]
    pts=[right*((u-.5)*width*.955)+up*((v-.5)*height*.955) for u,v in uv]
    scr=mesh_obj(group,'gulou_prop_slide_screen_01',pts,[(0,1,2,3)],paper,centre+x*.005)
    layer=scr.data.uv_layers.new(name='Print')
    for i,corn in enumerate(scr.data.loops):layer.data[i].uv=uv[corn.vertex_index]
    visibility(scr,a+23,c)

def setup(scene,edit):
    scene.name='Gulou VI | Film'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=32
    scene.cycles.preview_samples=8
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.cycles.transmission_bounces=5
    scene.cycles.diffuse_bounces=2
    scene.cycles.transparent_max_bounces=8
    scene.cycles.use_camera_cull=False
    scene.render.use_persistent_data=False
    scene.render.use_motion_blur=False
    scene.render.fps=24
    scene.render.fps_base=1
    scene.render.resolution_x=2048
    scene.render.resolution_y=864
    scene.render.resolution_percentage=100
    scene.render.pixel_aspect_x=1.
    scene.render.pixel_aspect_y=1.
    scene.frame_start=1
    scene.frame_end=edit['frames']
    scene.frame_step=1
    scene.render.use_file_extension=True
    scene.render.filepath='//proof/gulou_'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.use_overwrite=False
    scene.render.use_border=False
    scene['timeline_sha256']=edit['hash']
    scene['original_fps']=edit['fps']
    scene['source']='NJU-3D | Gulou campus 06'
    scene['lighting']='Cycles interpretation. See camera-06.md for the film negative.'
    scene['frame_origin']='Blender frame 1 = camera.txt row 1 = negative frame 0'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'


def saved_view(scene):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            view=area.spaces.active
            view.shading.type='SOLID'
            view.shading.color_type='MATERIAL'
            view.clip_start=.035
            view.clip_end=4700.
            view.overlay.show_overlays=False
            view.camera=scene.camera
            view.region_3d.view_location=(0.,-8.,7.)
            view.region_3d.view_distance=87.
            view.region_3d.view_rotation=Matrix.Rotation(radians(64),3,'X').to_quaternion()
            view.region_3d.view_perspective='CAMERA'
            view.region_3d.view_camera_zoom=10.


def make(path,cut,gust,lamp,edit,rows,ride):
    if path.exists():raise FileExistsError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    empty=bpy.context.scene
    with bpy.data.libraries.load(str(path.with_name('campus.blend')),link=True) as (db,link):
        link.scenes=db.scenes
    base,=link.scenes
    if base.get('edition')!='campus-06' or base.get('draft',False):raise ValueError('Wrong assembly')
    scene=base.copy()
    # In bpy background mode the local copy can keep zero real users
    # after a window switch. Keep this scene in the saved file and drop
    # the extra source Scene link, leaving all object libraries intact.
    scene.use_fake_user=True
    setup(scene,edit)
    cameras(scene,edit,rows)
    count=leaves(scene,gust/'drop.txt',rd(gust/'gust.json'))
    projector(scene,lamp)
    cyclist(scene,ride)
    print('Staged',len(scene.timeline_markers),count,'autumn leaves',flush=True)
    bpy.context.window.scene=scene
    bpy.data.scenes.remove(empty)
    bpy.data.scenes.remove(base)
    scene.frame_set(1)
    if bpy.context.scene!=scene or not scene.users or scene.library is not None:
        raise RuntimeError('Active local film scene')
    # A relative path on the top-level reference is needed at first save.
    # Its own dependencies are already relative to campus.blend.
    for library in bpy.data.libraries:
        if Path(library.filepath).name not in {x.name for x in path.parent.glob('*.blend')}:
            raise FileNotFoundError(library.filepath)
        if library.parent is None:
            library.filepath='//'+Path(library.filepath).name
    saved_view(scene)
    # Copy the small shot list into the .blend. No auto-execute scripts.
    doc=bpy.data.texts.new('00 | Read me')
    doc.write('南京大学鼓楼校区 · 第六稿摄影工程\n\n'
        '在布局视图按数字键盘 0 切换摄影机。时间轴标记与各镜头相机关联。\n'
        '第一帧对应轨迹首行。镜头、光圈、焦点、放映机、动态落叶与骑行动作在本文件可编辑。\n'
        '静态场景在 campus.blend。建筑与场地分库见同目录其余文件。\n'
        'Blender 用 Cycles 独立着色。影片用另附摄影程序，曝光、叶动和光效存在差异。\n\n'
        '© OpenStreetMap contributors • https://www.openstreetmap.org/copyright • ODbL 1.0\n\n')
    for t in edit['shots']:
        doc.write(f"{t['first']+1:04} – {t['stop']:04}    {t['title']}  ·  {t['name']}\n")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False,check_existing=True)
    print('Saved',path,path.stat().st_size,flush=True)

def values(block,path,axis,frames):
    c=curves(block).find(path,index=axis)
    if c is None:raise ValueError((block.name,path,axis))
    return np.array([c.evaluate(float(k)) for k in frames],float)


def inspect(scene,edit,rows,gust,offset=0):
    if scene.get('timeline_sha256')!=edit['hash']:raise ValueError('Wrong edition')
    if (scene.frame_start,scene.frame_end,scene.render.fps)!=(1,len(rows),24):
        raise ValueError('Timeline')
    if len(scene.timeline_markers)!=len(edit['shots']):raise ValueError('Markers')
    marks={t.frame:t.camera for t in scene.timeline_markers}
    samples=[]
    errors=np.zeros(5)
    for i,shot in enumerate(edit['shots']):
        start=shot['first']+1
        o=marks[start]
        p=rows[start-1:shot['stop']]
        frames=np.arange(start,shot['stop']+1)
        if o.name!=camera_name(i,shot) or np.any(p[:,-1]!=i):raise ValueError((i,o.name))
        f=lambda path:np.stack([values(o,path,k,frames) for k in range(3)],axis=1)
        g=lambda path:values(o.data,path,0,frames)
        q=f('location')
        rot=f('rotation_euler')
        angle=np.radians(p[:,3:5])
        d=np.column_stack((rot[:,2],rot[:,0]-pi/2))-angle
        if np.max(abs(rot[:,1]))>1.e-6:raise ValueError('Roll')
        error=np.array([np.linalg.norm(q-p[:,:3],axis=1).max(),
            np.degrees(np.max(abs(np.arctan2(np.sin(d),np.cos(d))))),
            np.max(abs(g('lens')-p[:,5])),np.max(abs(g('dof.focus_distance')-p[:,6])),
            np.max(abs(g('dof.aperture_fstop')-p[:,7]))])
        errors=np.maximum(errors,error)
        # Check actual camera binding at all cuts in the opened scene.
        scene.frame_set(start)
        if scene.camera!=o:raise ValueError(('Camera binding',start,scene.camera.name,o.name))
        pos=Vector(p[0,:3])
        a,b=angle[0]
        facing=Vector((-sin(a)*cos(b),cos(a)*cos(b),sin(b)))
        if (scene.camera.matrix_world.translation-pos).length>.0001:
            raise ValueError(('Position',o.name))
        if (scene.camera.matrix_world.to_quaternion()@Vector((0,0,-1))-facing).length>2.e-6:
            raise ValueError(('Angle',o.name))
        samples.append(dict(frame=start,camera=o.name,error=error.tolist()))
    if np.any(errors>[.0001,.0001,.0001,.0005,.0001]):
        raise ValueError(('Camera precision',errors))
    _,_,data=read_leaves(gust/'drop.txt')
    gap=0.
    for i,p in data.items():
        o=scene.objects[leaf_name(i)]
        frames=p[:,0]+1-offset
        loc=np.stack([values(o,'location',k,frames) for k in range(3)],axis=1)
        att=np.stack([values(o,'rotation_quaternion',k,frames) for k in range(4)],axis=1)
        basis=np.stack([np.asarray(Quaternion(q).normalized().to_matrix()).T for q in att])
        gap=max(gap,np.linalg.norm(p[:,2:5]-loc,axis=1).max())
        if np.max(abs(basis-p[:,5:14].reshape(-1,3,3)))>3.e-6:
            raise ValueError(('Fall orientation',i))
        if gap>.0001:raise ValueError(('Fall positions',i,gap))
        f=curves(o).find('hide_render')
        if f.evaluate(int(max(541-offset,frames[0])))>.5 or f.evaluate(int(frames[-1]+1))<.5:
            raise ValueError(('Leaf visibility',i))
    return dict(frames=len(rows),switches=len(samples),camera_max_error=errors.tolist(),
                unit=['m','degree','mm','m','f-number'],cuts=samples,
                leaves=len(data),keys=sum(map(len,data.values())),leaf_position_max_m=float(gap))


def rider_check(scene,ride):
    data,v,part,t,rgb,transforms=ride
    if scene.get('rider_sha256')!=data['rider']:raise ValueError('Rider edition')
    first=data['rollin']+1
    stop=data['stop']
    frames=np.arange(first,stop+1)
    loc_gap=axis_gap=0.
    for k,name in enumerate(data['parts']):
        o=scene.objects[rider_name(name)]
        p=np.stack([values(o,'location',i,frames) for i in range(3)],axis=1)
        q=np.stack([values(o,'rotation_quaternion',i,frames) for i in range(4)],axis=1)
        axes=np.stack([np.asarray(Quaternion(x).normalized().to_matrix()) for x in q])
        loc_gap=max(loc_gap,float(np.max(abs(p-transforms[:,k,:,3]))))
        axis_gap=max(axis_gap,float(np.max(abs(axes-transforms[:,k,:,:3]))))
        if loc_gap>.0001 or axis_gap>3e-6:raise ValueError((name,loc_gap,axis_gap))
        if len(o.data.vertices)!=sum(part==k) or len(o.data.polygons)!=sum(part[t[:,0]]==k):
            raise ValueError(('Rider mesh',name))
        for prop in ('hide_render','hide_viewport'):
            f=curves(o).find(prop)
            if [f.evaluate(int(a))>.5 for a in (first,first+1,stop,stop+1)]!=[True,False,False,True]:
                raise ValueError(('Rider visibility',name,prop))
    return dict(components=len(data['parts']),keys=len(frames)*len(data['parts']),
        first=first+1,last=stop,location_max_m=loc_gap,axes_max=axis_gap,sha256=data['rider'])


def audit(file,edit,rows,gust,ride):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    scene=bpy.context.scene
    if scene.library or len(bpy.data.scenes)!=1 or scene.name!='Gulou VI | Film':
        raise ValueError(('Unexpected opening scene',scene.name,[s.name for s in bpy.data.scenes]))
    libraries=[]
    for lib in bpy.data.libraries:
        name=Path(lib.filepath).name
        if not lib.parent and not lib.filepath.startswith('//'):
            raise ValueError(('Not local',name,lib.filepath))
        if lib.is_missing or not (file.parent/name).is_file():raise FileNotFoundError(lib.filepath)
        libraries.append(name)
    if len(libraries)!=11:raise ValueError(libraries)
    images=[i for i in bpy.data.images if i.type=='IMAGE' and i.source!='VIEWER']
    missing=[i.name for i in images if i.filepath and not i.packed_file]
    if missing:raise ValueError(('Unpacked image data',missing))
    if sum(bool(i.packed_file) for i in images if i.name.startswith('gulou_prop_slide_'))!=2:
        raise ValueError('Slide rack')
    if len([o for o in scene.objects if o.name.startswith('gulou_bld_')])!=131:
        raise ValueError('Building inventory')
    report=inspect(scene,edit,rows,gust)
    report['rider']=rider_check(scene,ride)
    report.update(blender=bpy.app.version_string,objects=len(scene.objects),libraries=sorted(libraries),
                  packed_images=sum(bool(i.packed_file) for i in images),sha256=sha(file))
    print('Verified',file,report['camera_max_error'],report['packed_images'],flush=True)
    with file.with_suffix('.audit.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,indent=1,allow_nan=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['make','audit'])
    for v in ('file','edit','gust','lamp'):p.add_argument(v,type=Path)
    p.add_argument('--rider',type=Path,required=True)
    opt=p.parse_args()
    dest=opt.file.resolve()
    edit=rd(opt.edit/'edit.json')
    if edit['fps']!=24 or edit['hash']!=sha(opt.edit/'camera.txt'):
        raise ValueError('Edit')
    g=rd(opt.gust/'gust.json')
    if g['flight']!=sha(opt.gust/'drop.txt') or g['script']!=edit['hash']:
        raise ValueError('Fall')
    if rd(opt.lamp/'projection.json')['track']!=edit['hash']:
        raise ValueError('Slides')
    rows=np.loadtxt(opt.edit/'camera.txt')
    if rows.shape!=(edit['frames'],16):raise ValueError('Camera list')
    ride=load_rig(opt.rider)
    if ride[0]['track']!=edit['hash']:raise ValueError('Check bicycle track')
    if opt.mode=='make':make(dest,opt.edit,opt.gust,opt.lamp,edit,rows,ride)
    else:audit(dest,edit,rows,opt.gust,ride)


if __name__=='__main__':main()
