"""Build a fresh, editable three-scene assembly for the Gulou VI camera cut.

Open the published film on disk. Keep the eleven relative links, exchange
one house, refit two entrances and append two independent Cycles rooms.
Each of the 52 strips is a Scene strip. No movies, soundtracks, frame
buffers, handlers or executable Text blocks are required by the assembly.
"""
from pathlib import Path
import argparse,hashlib,json,sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig6 import rd,sha,book,inspect,load_rig,rider_check,camera_name,keys,values
from chamber6 import check as room_check
from roomlens6 import display_panel
from gardenedit6 import NAME,surface,make,garden,Stage,CREDIT,check_libraries
from develop6 import museum,arts
import artsedit6

MAIN='Gulou VI | Film'
MASTER='00 · 梧桐深处'
ROOMS={'office':'wu','bottle':'jia'}
GUIDE='00 · 三维底片使用说明.txt'
ROOT='gulou_bld_rabe_court_06'
FRONT='gulou_bld_museum_plates_06'


def source(o):
    dest=o.file.resolve()
    if dest.suffix!='.blend':raise ValueError('Use a .blend name')
    data=dest.parent/'数据'
    route=rd(data/'edit.json')
    prior=rd(data/'film.audit.json')
    sweep=rd(data/'sweep.json')
    film=dest.parent/'Gulou-Film.blend'
    roll=np.loadtxt(data/'camera.txt')
    if (len(route['shots'])!=52 or roll.shape!=(5742,16) or route['frames']!=len(roll)
        or route['hash']!=sha(data/'camera.txt') or sweep['poses_sha256']!=route['hash']
        or sweep['failures'] or prior['sha256']!=sha(film)
        or prior['objects']!=2978 or prior['switches']!=52 or route['fps']!=24):
        raise ValueError('Extract a complete Blender volume')
    sums={s[66:]:s[:64] for s in (dest.parent/'SHA256SUMS.txt').read_text('utf8').splitlines()}
    if len(sums)!=47 or any(Path(f).is_absolute() or not (dest.parent/f).resolve().is_relative_to(dest.parent)
                           or sha(dest.parent/f)!=d for f,d in sums.items()):
        raise ValueError('Changed source kit')
    layer=Stage(o.garden)
    yard=garden(o.garden,sweep['geometry_sha256'],route['hash'])
    if not rd(o.garden/'courtyard.json').get('replacement'):raise ValueError('New house required')
    rooms={}
    for name,key in ROOMS.items():
        path=o.rooms/(key+'.blend')
        r=rd(path.with_suffix('.json'))
        t,=[s for s in route['shots'] if s['name']==name]
        if (sha(path)!=r['sha256'] or r['script']!=route['hash'] or r['shot']!=name
            or r['first']!=t['first'] or r['frames']!=t['frames'] or
            r['source']!=sweep['geometry_sha256']):raise ValueError('Changed room geometry or alignment')
        rooms[name]=r
    plaques=Stage(o.brass)
    plaque=museum(o.brass,sweep['geometry_sha256'],route['hash'])
    doors=Stage(o.arts)
    closed=arts(o.arts,sweep['geometry_sha256'],route['hash'])
    return data,film,route,roll,layer,yard,rooms,plaques,plaque,doors,closed


def new_plates(scene,layer,seal):
    subset=book(scene,'07 | VR34 · 校史馆门牌')
    root=make(subset,layer,rd(layer.src/'brass.json'),FRONT)
    root['source']='VR34 / A10631 / MH01–03. Typeset reconstruction, inferred readings.'
    root['overlay']=seal
    scene['door_plates']=seal
    for v in layer.palette:
        m=bpy.data.materials[v['label']]
        graph=m.node_tree
        shader=graph.nodes.get('Principled BSDF')
        if v['mode']==31:
            shader.inputs['Metallic'].default_value=.78
            shader.inputs['Roughness'].default_value=.26
            shader.inputs['Coat Weight'].default_value=.106
            coord=graph.nodes.new('ShaderNodeTexCoord')
            noise=graph.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=10.
            noise.inputs['Detail'].default_value=3.
            bump=graph.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=.132
            bump.inputs['Distance'].default_value=.0071
            graph.links.new(coord.outputs['Object'],noise.inputs['Vector'])
            graph.links.new(noise.outputs['Fac'],bump.inputs['Height'])
            graph.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
            coord.location=(-1160,-130);noise.location=(-930,-145);bump.location=(-607,-135)
        elif v['mode']==32:
            shader.inputs['Base Color'].default_value=(.045,.041,.032,1.)
            shader.inputs['Metallic'].default_value=.28
            shader.inputs['Roughness'].default_value=.121
            shader.inputs['Coat Weight'].default_value=.58
        elif v['mode']==33:
            shader.inputs['Roughness'].default_value=.386
            shader.inputs['Coat Weight'].default_value=.248
        elif v['mode']==0:
            shader.inputs['Roughness'].default_value=.415
            shader.inputs['Coat Weight'].default_value=.045


def check_plates(scene,layer,seal):
    root=scene.objects[FRONT]
    if root.get('overlay')!=seal or scene.get('door_plates')!=seal:raise ValueError('Plate source')
    diff=0.
    for (name,_,k),m in zip(layer.objects,layer.instances):
        ob=scene.objects[name]
        xyz,faces,slots=layer.geo[k]
        part=ob.data
        if (ob.parent!=root or part.name!=layer.parts[k]['name'] or
            len(part.vertices)!=len(xyz) or len(part.polygons)!=len(faces)):
            raise ValueError(('Plate shape',name))
        diff=max(diff,float(abs(np.array(ob.matrix_world)[:3]-m).max()))
        pos=np.empty_like(xyz)
        part.vertices.foreach_get('co',pos.ravel())
        corners=np.empty(faces.shape,'i')
        part.loops.foreach_get('vertex_index',corners.ravel())
        if not np.array_equal(pos,xyz) or not np.array_equal(corners,faces):
            raise ValueError(('Letter detail',name))
        idx=np.empty(len(faces),'i')
        part.polygons.foreach_get('material_index',idx)
        names={v['label']:i for i,v in enumerate(layer.palette)}
        if not np.array_equal(np.array([names[x.name] for x in part.materials])[idx],slots):
            raise ValueError(('Plate materials',name))
    if diff>1.e-5:raise ValueError(('Museum placement',diff))
    return dict(sha256=seal,objects=len(layer.objects),faces=sum(len(t) for _,t,_ in layer.geo),
                error=diff,readings=rd(layer.src/'brass.json')['text'])


def new_house(scene,layer,seal):
    # Copy only the branch containing the old instance. Other objects
    # must remain linked, including users of the same prototype elsewhere.
    old=scene.objects[NAME]
    if not old.instance_collection:raise ValueError('Expected one linked instance')
    expected={ob.as_pointer() for ob in scene.objects if ob!=old}
    def detach(c):
        if c.objects.get(NAME)==old:
            c.objects.unlink(old)
            return
        child,=[g for g in c.children if g.all_objects.get(NAME)==old]
        replacement=child.copy()
        c.children.unlink(child)
        c.children.link(replacement)
        detach(replacement)
    detach(scene.collection)
    if {ob.as_pointer() for ob in scene.objects}!=expected:raise ValueError('Extra object changed')
    subset=book(scene,'06 | VR08 · 拉贝故居和庭院')
    root=make(subset,layer,rd(layer.src/'courtyard.json'),ROOT)
    root['replaced']=NAME
    root['source']='JJC4 50b, 51a / VR08 / OSM 156229064. Estimated metres.'
    root['overlay']=seal
    surface(layer)
    scene['courtyard']=seal


def separate(o,name,r):
    file=o.rooms/(ROOMS[name]+'.blend')
    with bpy.data.libraries.load(str(file.resolve()),link=False) as (src,dst):
        if len(src.scenes)!=1:raise ValueError(file)
        dst.scenes=src.scenes
    s,=dst.scenes
    if (s.library or s['shot']!=name or len(s.objects)!=r['objects']
          or not s.camera or s.frame_start!=1 or s.frame_end!=r['frames']):raise ValueError(name)
    s.use_fake_user=True
    if name=='office':s['monitor_curves']=display_panel(s)
    s['source_file_sha256']=r['sha256']
    s.render.filepath='//Live/'+name+'_'
    s.render.use_overwrite=False
    s.frame_set(1)
    return s


def layout(master):
    win=bpy.context.window
    win.scene=master
    board=win.screen
    area=max(board.areas,key=lambda a:a.width*a.height)
    # Keep the image preview off on first load. A full campus preview may
    # build a large path-tracing scene before a user has selected a shot.
    area.type='SEQUENCE_EDITOR'
    ed=area.spaces.active
    ed.view_type='SEQUENCER'
    ed.show_seconds=True
    ed.show_region_ui=False
    ed.show_markers=True
    for r in area.regions:
        if r.type=='WINDOW':
            with bpy.context.temp_override(window=win,area=area,region=r):
                if bpy.ops.sequencer.view_all.poll():bpy.ops.sequencer.view_all()
    for q in board.areas:
        if q.type=='PROPERTIES':
            q.type='TEXT_EDITOR'
            q.spaces.active.text=bpy.data.texts[GUIDE]
            q.spaces.active.show_word_wrap=True
            q.spaces.active.font_size=13
            q.spaces.active.show_line_numbers=False
            q.spaces.active.top=0
    win.workspace.name='三维剪辑'


def gains(base,rooms,route):
    # With a linear sequencer a Scene strip supplies linear pixels. AgX
    # must therefore use the active camera's EV in the *parent* scene.
    gain=values(base,'view_settings.exposure',0,np.arange(1,route['frames']+1))
    for shot in route['shots']:
        if shot['name'] in rooms:
            gain[shot['first']:shot['stop']]=rooms[shot['name']].view_settings.exposure
    return gain


def assemble(base,rooms,route):
    master=bpy.data.scenes.new(MASTER)
    master.use_fake_user=True
    master.frame_start=1
    master.frame_end=route['frames']
    master['edition']=route['hash']
    master['source_scene']=base.name
    master.unit_settings.system='METRIC'
    master.unit_settings.scale_length=1
    master.view_settings.view_transform='AgX'
    master.view_settings.look='AgX - Medium High Contrast'
    master.sequencer_colorspace_settings.name='Linear Rec.709'
    keys(master,'view_settings.exposure',1,gains(base,rooms,route))
    r=master.render
    r.engine='CYCLES'
    r.resolution_x=2048
    r.resolution_y=864
    r.resolution_percentage=100
    r.fps=24
    r.fps_base=1.
    r.filepath='//Live/frames_'
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.use_overwrite=False
    r.use_sequencer=True
    ed=master.sequence_editor_create()
    ed.use_cache_raw=False
    ed.use_cache_final=False
    lines=['南京大学鼓楼校区 · 第六稿','《梧桐深处》三维底片','',
        '本时间线只包含可重渲的三维场景。全片 5,742 帧，24 帧每秒，不含声音和片尾。',
        '拖动蓝线选择帧，按 F12 重渲。校园场景较大，默认关闭自动预览。建议先降低分辨率及各场景的 Cycles 采样。',
        '在顶部场景选择器切换到摄影场景和两个窗边布景。切换到 Modeling 等三维工作区可以编辑摄影机、物体和材质。',
        '第 12、13 镜校史馆门框有五块可拆卸铭牌。第 07 集合可独立开关。部分文字依据校档案馆资料推定，未摹写落款。',
        '第 20 镜和全校使用同一座新版拉贝故居。原住宅实例已在工作副本内单独移除。校园原件仍在同目录的库中。',
        '第 28、29 镜转到各自的摄影布景，局部第 1 帧分别对应影片 F2700 和 F2790。场景属性 local_to_ENU 可换回校园米制坐标。',
        '第 34、35 镜按档案馆照片合拢东大楼内门。第 08 集合中将 Left hinge 绕 Z 旋转 86°、Right hinge 旋转 −86° 可以恢复通行。',
        '总时间线使用线性剪辑，每帧有独立的曝光关键帧。改变局部布景的曝光或挪动场景片段时，同步调整总时间线的曝光曲线。',
        '本文件使用 Cycles 和场景剪辑。玻璃、曝光、灯光、景深与正片存在差异。布景、天气及人物带有创作推断。',
        '需要重剪有声成片时，请使用另附的电影剪辑文件。',
        '',CREDIT,'','本表使用 Blender 帧号，从 1 开始。','']
    for i,t in enumerate(route['shots']):
        s=rooms.get(t['name'],base)
        cam=s.objects[camera_name(i,t)] if s==base else s.camera
        start,stop=t['first']+1,t['stop']
        label=f"{i+1:02} · {t['title']}"
        strip=ed.strips.new_scene(label,s,channel=3 if s!=base else 1+i%2,frame_start=start if s!=base else 1)
        strip.scene_input='CAMERA'
        strip.scene_camera=cam
        strip.strobe=1
        strip.frame_final_start=start
        strip.frame_final_end=stop+1
        strip.color_tag='COLOR_03' if s!=base else ('COLOR_02' if i==19 else ['COLOR_04','COLOR_06'][i%2])
        strip.blend_type='REPLACE'
        strip.select=False
        master.timeline_markers.new(label,frame=start)
        lines.append(f'{start:04}–{stop:04}   {label}  /  {s.name}')
    ed.strips[0].select=True
    ed.active_strip=ed.strips[0]
    note=bpy.data.texts.new(GUIDE)
    note.write('\n'.join(lines)+'\n')
    note.cursor_set(0)
    master.frame_set(1)
    layout(master)
    return master


def produce(o):
    dest=o.file.resolve()
    if dest.exists() or dest.with_suffix('.audit.json').exists():raise FileExistsError(dest)
    data,film,route,roll,layer,yard,meta,plaques,plaque,doors,closed=source(o)
    bpy.ops.wm.open_mainfile(filepath=str(film),load_ui=False,use_scripts=False)
    base=bpy.context.scene
    if base.name!=MAIN or base['timeline_sha256']!=route['hash']:raise ValueError('Unrecognized edition')
    base.use_fake_user=True
    new_house(base,layer,yard)
    new_plates(base,plaques,plaque)
    artsedit6.build(base,doors,closed)
    base.frame_set(1)
    base.render.filepath='//Live/campus_'
    check_libraries(dest.parent)
    rooms={name:separate(o,name,r) for name,r in meta.items()}
    # Blender retains an unused Library ID for each append until close.
    # No imported ID can still refer to either room on disk.
    if any(lib.users_id for lib in bpy.data.libraries if Path(lib.filepath).name in ('jia.blend','wu.blend')):
        raise ValueError('Room still linked')
    master=assemble(base,rooms,route)
    mapping(master,base,rooms,route)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),copy=True,relative_remap=False,
                                compress=True,check_existing=True)
    print('Saved',dest.name,dest.stat().st_size,flush=True)


def mapping(master,base,rooms,route):
    strips=sorted(master.sequence_editor.strips,key=lambda s:s.frame_final_start)
    marks=sorted(t.frame for t in master.timeline_markers)
    if (len(strips)!=52 or master.frame_start!=1 or master.frame_end!=route['frames']
        or master.render.fps!=24 or master.render.fps_base!=1 or master.get('edition')!=route['hash']
        or marks!=[s.frame_final_start for s in strips]):raise ValueError('Cuts')
    exposure=values(master,'view_settings.exposure',0,np.arange(1,route['frames']+1))
    if np.max(abs(exposure-gains(base,rooms,route)))>1.e-6:raise ValueError('Sequence gain')
    end=0
    checked=[]
    for i,(row,k) in enumerate(zip(route['shots'],strips)):
        scene=rooms.get(row['name'],base)
        cam=scene.objects[camera_name(i,row)] if scene==base else scene.camera
        local=int(k.frame_final_start-k.frame_start)+scene.frame_start
        if (k.type!='SCENE' or k.scene!=scene or k.scene_input!='CAMERA' or k.scene_camera!=cam
              or k.mute or k.use_reverse_frames or k.frame_final_start!=end+1
              or k.frame_final_end!=row['stop']+1 or k.frame_final_duration!=row['frames']
              or k.frame_duration!=scene.frame_end or local!=(1 if scene!=base else row['first']+1)
              or scene.render.fps!=24 or scene.render.fps_base!=1 or k.strobe!=1
              or k.animation_offset_start!=0 or k.animation_offset_end!=0):
            raise ValueError(('Mismatch',k.name,k.frame_start,k.frame_final_start,k.frame_final_end,local))
        checked.append(dict(shot=i+1,first=k.frame_final_start,last=k.frame_final_end-1,
                            scene=scene.name,camera=cam.name,local=local))
        end=row['stop']
    return checked


def activate(scene):
    # A scene reached through a scene strip starts with an evaluated camera
    # matrix, but on headless 4.5 the original ID matrix may still be the
    # identity. Check the evaluated first pose before seeking, then return
    # to it to exercise the normal frame-change writeback used by inspect().
    bpy.context.window.scene=scene
    graph=bpy.context.evaluated_depsgraph_get()
    scene.frame_set(1)
    original=np.array(scene.camera.evaluated_get(graph).matrix_world)
    scene.frame_set(2)
    scene.frame_set(1)
    if abs(np.array(scene.camera.matrix_world)-original).max()>1.e-5:
        raise ValueError(('Initial camera differs on return',scene.name))


def plates():
    # An internally generated, packed slide or leaf has no external path.
    rows=[]
    for i in bpy.data.images:
        if i.type!='IMAGE' or i.source=='VIEWER':continue
        if not i.packed_file:raise ValueError(('Missing embedded image',i.name))
        rows.append((Path(i.library.filepath).name if i.library else '',i.name,
                     hashlib.sha256(i.packed_file.data).hexdigest()))
    return sorted(rows)


def verify(o):
    dest=o.file.resolve()
    ds,film,route,roll,layer,seal,meta,plaques,plaque,doors,closed=source(o)
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
    master=bpy.context.scene
    base=bpy.data.scenes[MAIN]
    rooms={s['shot']:s for s in bpy.data.scenes if 'shot' in s}
    libs=check_libraries(dest.parent)
    if (master.name!=MASTER or len(bpy.data.scenes)!=4 or set(rooms)!=set(ROOMS)
          or base.objects.get(NAME) or base['courtyard']!=seal or base.objects[ROOT]['overlay']!=seal
          or len(base.objects)!=2982+len(layer.objects)+len(plaques.objects)+len(doors.objects)
          or len(libs)!=11 or any(s.library for s in bpy.data.scenes)
          or rooms['office'].get('monitor_curves')!=6):raise ValueError('Incomplete local assembly')
    routes=mapping(master,base,rooms,route)
    print('Mapped',len(routes),'live scene strips',flush=True)
    activate(base)
    report=inspect(base,route,roll,ds)
    report.pop('cuts')
    report['rider']=rider_check(base,load_rig(ds/'rider.bin'))
    report['door_plates']=check_plates(base,plaques,plaque)
    report['arts']=artsedit6.verify(base,doors,closed)
    diff=0.
    for (name,_,k),m in zip(layer.objects,layer.instances):
        ob=base.objects[name]
        if ob.data.name!=layer.parts[k]['name'] or ob.parent!=base.objects[ROOT]:raise ValueError(name)
        diff=max(diff,float(abs(np.array(ob.matrix_world)[:3]-m).max()))
    if diff>1.e-5:raise ValueError(('Garden',diff))
    report.update(court_objects=len(layer.objects),court_error=diff,court=seal,rooms={})
    for name,s in rooms.items():
        activate(s)
        r=meta[name]
        T=np.array(r['local_to_ENU'])
        first=r['first']
        poses=roll[first:first+r['frames']].copy()
        poses[:,:3]=(poses[:,:3]-T[:,3])@T[:,:3]
        poses[:,3]-=np.degrees(np.arctan2(T[1,0],T[0,0]))
        if (s['source_file_sha256']!=r['sha256'] or s['camera_table']!=route['hash']
            or len(s.objects)!=r['objects'] or not np.allclose(np.array(s['local_to_ENU']).reshape(3,4),T)):
            raise ValueError(name)
        report['rooms'][name]=dict(objects=len(s.objects),frames=len(poses),
                                   source=r['sha256'],max_errors=room_check(s,poses))
    bpy.context.window.scene=master
    images=plates()
    bpy.ops.wm.open_mainfile(filepath=str(film),load_ui=False,use_scripts=False)
    if len(images)<38 or images!=plates():raise ValueError('Changed embedded image set')
    report['image_sha256']=images
    report.update(libraries=libs,live=routes,packed_images=len(images),base=sha(film),track=route['hash'],
                  file=dest.name,sha256=sha(dest),bytes=dest.stat().st_size,version=bpy.app.version_string)
    with dest.with_suffix('.audit.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Verified',report['frames'],report['court_objects'],report['packed_images'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['build','check'])
    for k in ('file','garden','rooms'):p.add_argument(k,type=Path)
    p.add_argument('--brass',required=True,type=Path)
    p.add_argument('--arts',required=True,type=Path,help='East Building doorway used for the two replacement shots')
    o=p.parse_args()
    (produce if o.action=='build' else verify)(o)
