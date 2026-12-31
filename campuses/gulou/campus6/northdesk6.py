"""Editable North Lawn shot. Optional complete campus (weather edition).

Place the full output next to the original campus.blend and its libraries.
The lens, sun and installed-light tracks are editable actions. They use
camera positions and cue values, never an image sequence or a movie.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig6 import keys,book,place,saved_view,values
from northread6 import sha,test,target,projected
from weatheredit6 import check_libraries

T=240
SUMMER='d8c7173cc17b072ac235451af54de4394002552c1ac5503be747bd06830dc6cf'
NAME='G06_NorthLawn'


def read_cue(path,score):
    d=json.loads(path.read_bytes())
    m=json.loads(score.with_suffix('.json').read_bytes())
    if (d['frames']!=T or d['fps']!=24 or d['at_half']!=103 or d['camera']!=m['camera']
        or m['hash']!=sha(score) or m['half_light_frame']!=103
        or m['stream']['duration_ts']!=480000 or len(d['lamps'])!=397 or len(d['rooms'])!=335
        or len(d['globes'])!=6 or d['aspect']!=[4,3]):
        raise ValueError('Unmatched camera and score')
    return d


def fade(x):
    s=np.clip(x,0.,1.)
    return s*s*(3.-2.*s)


def sky(sc,stage,t,v):
    # Two sky profiles cross over in direction space. W47 direct light
    # is replaced, not added to this sequence.
    sky=bpy.data.worlds.new('North | Zenith and horizon')
    sky.use_nodes=True
    tree=sky.node_tree
    nodes=tree.nodes
    bg=nodes.get('Background')
    tex=nodes.new('ShaderNodeTexCoord')
    tex.location=(-1190,150)
    axis=nodes.new('ShaderNodeSeparateXYZ')
    axis.location=(-980,100)
    tree.links.new(tex.outputs['Normal'],axis.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB')
    mix.name='Solar fade'
    mix.location=(-359,123)
    for i,colors in enumerate([[(.69,.38,.27,1),(.318,.474,.641,1),(.062,.19,.386,1)],
                               [(.15,.201,.376,1),(.061,.122,.278,1),(.008,.018,.064,1)]]):
        node=nodes.new('ShaderNodeValToRGB')
        node.location=(-762,320-320*i)
        node.name=['Rose light','Blue hour'][i]
        ramp=node.color_ramp
        ramp.elements[0].color=colors[0]
        ramp.elements[1].color=colors[-1]
        ramp.elements.new(.48).color=colors[1]
        tree.links.new(axis.outputs['Z'],node.inputs['Fac'])
        tree.links.new(node.outputs['Color'],mix.inputs[i+1])
    tree.links.new(mix.outputs['Color'],bg.inputs['Color'])
    keys(tree,mix.inputs[0].path_from_id('default_value'),1,fade((t[:,12]-.29)*1.74))
    keys(tree,bg.inputs['Strength'].path_from_id('default_value'),1,.71*2.**(-v[:,0]))
    sc.world=sky
    obj=sc.objects.get('Summer | Sun')
    if obj is None:obj=place(stage,bpy.data.objects.new('North | Sun',
        bpy.data.lights.new('North | Sun','SUN')),(-14.,-22.,24.))
    if obj.data.type!='SUN' or obj.data.library:raise ValueError('Key light')
    obj.name='North | Sun'
    obj.data.angle=.0142
    obj.rotation_mode='QUATERNION'
    qs=[]
    for az,el in v[:,4:6]:
        ray=(-math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))
        q=Vector(ray).to_track_quat('Z','Y')
        if qs:q.make_compatible(qs[-1])
        qs.append(q)
    keys(obj,'rotation_quaternion',1,[q[:] for q in qs])
    keys(obj.data,'energy',1,math.pi*v[:,1])
    s=fade(t[:,12]*2.06)
    keys(obj.data,'color',1,np.column_stack([np.ones(T),.563-.264*s,.236-.134*s]))
    for name,pos,aim,power,span in [
        ('Top silk',(-10.82,-19.13,23.1),(1.51,-9.5,18.),117.,3.8),
        ('Lawn silk',(-5.4,-59.1,6.2),(4.2,-42.,.4),88.,4.1),
        ('Warm return',(3.39,-46.12,.73),(6.4,-39.,0.),28.,2.34)]:
        lamp=bpy.data.lights.new('North | '+name,'AREA')
        ob=place(stage,bpy.data.objects.new(lamp.name,lamp),pos)
        ob.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        lamp.shape='DISK'
        lamp.size=span
        lamp.color=(1.,.567,.269)
        gain=.18+.67*v[:,2] if name=='Warm return' else fade((.543-t[:,12])*3.81)
        keys(lamp,'energy',1,math.pi*power*gain)


def fixtures(root,d,v):
    rows=np.array(d['lamps']+d['rooms'])
    gardens=set(d['globes'])
    bunch=[]
    for label in ['01 | 三头庭灯','02 | 道路与建筑补光','03 | 窗后']:
        c=bpy.data.collections.new(label)
        root.children.link(c)
        bunch.append(c)
    for i,r in enumerate(rows):
        cone=r[-1]
        label=f'Lamp {i+1:03d}'
        data=bpy.data.lights.new(label,'SPOT' if cone>0 else 'POINT')
        which=0 if i in gardens else 1 if i<397 else 2
        ob=place(bunch[which],bpy.data.objects.new(label,data),r[:3])
        base=max(r[3:6])
        ob['radiance']=list(r[3:6])
        ob['index']=i
        ob['garden']=i in gardens
        data.color=r[3:6]/base
        data.shadow_soft_size=.189 if i<397 else .24
        data.use_custom_distance=True
        data.cutoff_distance=r[6]
        if cone>0:
            data.spot_size=2*math.acos(cone)
            data.spot_blend=.776
            ob.rotation_euler=Vector(r[7:10]).to_track_quat('-Z','Y').to_euler()
        keys(data,'energy',1,29.4*base*v[:,2 if i<397 else 3])


def lens(sc,stage,t):
    if sc.camera:
        c=sc.camera
        if c.name!='W47 · Summer' or c.parent:raise ValueError('Source view')
        c.name=NAME
    else:
        c=place(stage,bpy.data.objects.new(NAME,bpy.data.cameras.new(NAME)),t[0,:3])
    c.rotation_mode='XYZ'
    data=c.data
    data.name='North | 36 × 27 mm'
    data.sensor_fit='HORIZONTAL'
    data.sensor_width,data.sensor_height=36.,27.
    data.clip_start,data.clip_end=.037,4300
    data.dof.use_dof=True
    keys(c,'location',1,t[:,:3])
    keys(c,'rotation_euler',1,np.radians(np.column_stack((90+t[:,4],np.zeros(T),t[:,3]))))
    keys(data,'lens',1,t[:,5])
    keys(data,'dof.focus_distance',1,t[:,6])
    keys(data,'dof.aperture_fstop',1,t[:,7])
    sc.camera=c


def author(o,d):
    if o.summer:
        if o.summer.parent!=o.out.parent or sha(o.summer)!=SUMMER:raise ValueError('Use the distributed summer scene')
        bpy.ops.wm.open_mainfile(filepath=str(o.summer),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        check_libraries(o.out.parent)
        if sc['summer_source']!=d['source']['layer'] or sc['campus_geometry']!=d['source']['scene']:
            raise ValueError('Changing set')
        people=[a for a in sc.objects if a.type=='MESH' and a.data.name.startswith('summer_walk_')]
        if len(people)!=8:raise ValueError('Summer visitors')
        for ob in people:ob.hide_render=ob.hide_viewport=True
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene
    sc.name='Gulou VI | 北园初灯'
    sc.use_fake_user=True
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    sc.frame_start,sc.frame_end,sc.frame_step=1,T,1
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=32
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    r=sc.render
    r.fps,r.fps_base=24,1.
    r.pixel_aspect_x,r.pixel_aspect_y=1.,1.
    r.resolution_x,r.resolution_y,r.resolution_percentage=1920,1440,100
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='16'
    r.use_overwrite=False
    r.use_motion_blur=True
    r.motion_blur_shutter=.425
    r.use_persistent_data=False
    r.filepath='//northlight/shot_'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.exposure=.22
    t=np.array(d['poses'])
    v=np.array(d['light'])
    crew=book(sc,'02 | 北园 · 镜头与天光')
    lens(sc,crew,t)
    sky(sc,crew,t,v)
    fixtures(book(sc,'03 | 北园 · 初灯'),d,v)
    sc.timeline_markers.clear()
    for f,k in [(1,'草坪'),(104,'庭灯半亮 · 钟音'),(121,'入暮'),(210,'檐角')]:
        sc.timeline_markers.new(k,frame=f)
    sc['gulou_negative']=d['camera']
    sc['gulou_keys']=sha(o.cue)
    sc['gulou_score']=sha(o.score)
    sc['scope']='Linked buildings, lawn and 35 tree placements' if o.summer else 'Camera, sound and lights only'
    ed=sc.sequence_editor_create()
    strip=ed.strips.new_sound('北园初灯',str(o.score),1,1)
    strip.sound.pack()
    strip.sound.filepath='//Gulou-North-Stereo.flac'
    strip.show_waveform=True
    # The sequencer is used for sound only, never as a replacement
    # picture source when rendering the camera.
    r.use_sequencer=False
    info=bpy.data.texts.new('00 | 北园初灯')
    info.write('北园初灯 · 南京大学鼓楼校区\n\n'+
        ('与基础总装和各库并排放置。保留夏日草坪，隐藏八位临时行人。\n' if o.summer else
         '独立机位、灯轨和声音。这里没有建筑物，需自行链接校园模型。\n')+
        '第 1 帧对应原片 0，第 104 帧在钟音处灯光过半。共 240 帧，每秒 24 帧。\n'
        '相机、焦距和对焦距离都能编辑。庭灯和室内灯分开控制。\n'
        '序列编辑器只含已打包的原创立体声，渲染由三维相机给出。\n'
        '电影由独立程序计算。Cycles 的颜色、空气散射、树叶、窗后和反射为近似。\n'
        '取景参考 Johnson0323 于 2017 年拍摄的北大楼。光照与天气均为创作。\n'+d['credit']+'\n')
    info.cursor_set(0)
    sc.frame_set(1)
    saved_view(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(o.out),compress=True,relative_remap=False)
    print('Blender',o.out.name,o.out.stat().st_size,flush=True)


def check(o,d):
    bpy.ops.wm.open_mainfile(filepath=str(o.out),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    campus=bool(o.summer)
    if campus:
        libs=check_libraries(o.out.parent)
        if sum(x.type=='MESH' and x.data.name.startswith('summer_walk_') and
            x.hide_render and x.hide_viewport for x in sc.objects)!=8:raise ValueError('Walkers')
    else:
        if bpy.data.libraries:raise ValueError('Unexpected dependencies')
        libs={}
    sound,=sc.sequence_editor.strips
    if (sound.type!='SOUND' or sound.mute or sound.frame_duration!=T or sound.frame_start!=1
        or sound.sound.channels!='STEREO' or sound.sound.samplerate!=48000
        or hashlib.sha256(sound.sound.packed_file.data).hexdigest()!=sha(o.score)
        or sc['gulou_keys']!=sha(o.cue) or sc['gulou_score']!=sha(o.score)
        or sc['gulou_negative']!=d['camera'] or sc.render.use_sequencer
        or (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)!=(1,240,24,1)
        or sorted(m.frame for m in sc.timeline_markers)!=[1,104,121,210]):
        raise ValueError('Check sound and playback')
    track=np.array(d['poses'])
    c=sc.camera
    # Check camera world matrices on the isolated rig. On the complete
    # campus, verify every channel and evaluate the four markers in scene.
    optical=None
    if not campus:optical=test(sc,c,track,d['star'],1)
    f=np.arange(1,T+1)
    components=[values(c,'location',j,f) for j in range(3)]
    components.extend(values(c,'rotation_euler',j,f) for j in range(3))
    components.extend(values(c.data,k,0,f) for k in ['lens','dof.focus_distance','dof.aperture_fstop'])
    expected=np.column_stack([track[:,:3],np.radians(90.+track[:,4]),np.zeros(T),
                              np.radians(track[:,3]),track[:,5:8]])
    errors=np.max(abs(np.stack(components,axis=1)-expected),axis=0)
    if errors.max()>.00005:raise ValueError(('Focus',errors))
    data=np.array(d['light'])
    rows=np.array(d['lamps']+d['rooms'])
    errs=[]
    for i,row in enumerate(rows):
        ob=sc.objects[f'Lamp {i+1:03d}']
        if ob['index']!=i or bool(ob['garden'])!=(i in d['globes']):raise ValueError('Lamp grouping')
        s=data[:,2 if i<397 else 3]
        env=values(ob.data,'energy',0,f)
        color=env[:,None]*np.array(ob.data.color[:])/29.4
        errs.append([np.max(abs(color-s[:,None]*row[3:6])),np.max(abs(ob.location[:]-row[:3]))])
    error=np.max(errs,axis=0)
    if error.max()>.0001:raise ValueError(('Lighting',error))
    lamp=sc.objects['Lamp %03d'%(d['globes'][0]+1)]
    spot={}
    for k in (104,121,210,1):
        sc.frame_set(k)
        seen=np.asarray(c.matrix_world)
        diff=abs(seen[:3,:]-target(track[k-1])).max()
        if diff>.00005 or abs(c.data.lens-track[k-1,5])>.00005:raise ValueError('Missed mark')
        if abs(lamp.data.energy-29.4*max(lamp['radiance'])*data[k-1,2])>.0005:
            raise ValueError('Light at marker')
        spot[k]=[float(a) for a in projected(seen,c.data.lens,d['star'])]
    return dict(sha256=sha(o.out),bytes=o.out.stat().st_size,blender=bpy.app.version_string,linked=libs,
        frames=T,lights=len(rows),light_tests=T*len(rows),lamp_rgb_xyz_max=error.tolist(),markers=spot,
        camera_max=errors.tolist(),isolated=optical,cue=sha(o.cue),score=sha(o.score),campus=campus)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['cue','score','out']:p.add_argument(k,type=Path)
    p.add_argument('--summer',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--reopen',action='store_true')
    mode.add_argument('--defer',action='store_true',help='Write and exit before reopening')
    mode.add_argument('--certify',action='store_true',help='Check a deferred write in a fresh process')
    o=p.parse_args()
    for k in ['cue','score','out','summer']:
        if getattr(o,k):setattr(o,k,getattr(o,k).resolve())
    if o.out.suffix!='.blend':p.error('New .blend output required')
    d=read_cue(o.cue,o.score)
    label=o.out.with_suffix('.desk.json')
    if not o.reopen and not o.certify:
        if o.out.exists() or label.exists():raise FileExistsError(o.out)
        author(o,d)
        if o.defer:
            print('Written, pending --certify',o.out.name,sha(o.out))
            sys.exit(0)
    if o.certify and label.exists():raise FileExistsError(label)
    audit=check(o,d)
    if not o.reopen:
        with label.open('x') as file:json.dump(audit,file,allow_nan=False,indent=2)
    elif json.loads(label.read_bytes())!=json.loads(json.dumps(audit)):raise ValueError('Different report')
    print('Verified',audit['sha256'],audit['light_tests'],audit['lamp_rgb_xyz_max'])
