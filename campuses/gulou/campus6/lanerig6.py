"""Seven movable cameras and a full detail cyclist in the original Gulou libraries.

Keep the original .blend files untouched. Put the new local .blend next
to campus.blend. Run in Blender 4.5's Python interpreter. No drivers.
"""
from pathlib import Path
import argparse,sys,json
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig6 import (setup,cameras,book,sha,rd,keys,visibility,place,saved_view,
                  leaves,inspect,values)
import studio6
from rider6 import load_rig
from lane6 import FIRST,WIDTH,HEIGHT,FPS,CUTS,detailed
from weatheredit6 import check_libraries,CREDIT


def sources(o):
    q=rd(o.cut/'edit.json')
    test=rd(o.cut/'sweep.json')
    rows=np.loadtxt(o.cut/'camera.txt')
    gust=rd(o.autumn/'gust.json')
    ride=load_rig(o.rider)
    m=ride[0]
    if (sha(o.cut/'camera.txt')!=q['hash'] or q['clock_start']!=FIRST
        or q['hash']!=test['poses_sha256'] or test['failures'] or q['fps']!=FPS
        or q['frames']!=576 or rows.shape!=(576,16)
        or [(s['name'],s['title'],s['frames']) for s in q['shots']]!=CUTS
        or q['rider']!=sha(o.rider) or m['rider']!=q['rider'] or m['track']!=q['source']
        or q['leaves']!=sha(o.autumn/'drop.txt') or gust['flight']!=q['leaves']
        or not m.get('portrait_head') or not detailed(*ride) or not m['grips']
        or not m.get('drive',{}).get('pivots')
        or gust['script']!=q['source'] or (m['rollin'],m['stop'])!=(539,870)):
        raise ValueError('Road, timebase or library')
    m['rollin']-=FIRST
    m['stop']-=FIRST
    return q,rows,gust,ride


def lighting(rows,bones,which):
    # Two editable area emitters approximate the board and return in
    # rider6.hpp. Keep steps at cuts to avoid a long flash of stray light
    # as Cycles integrates the shutter. Motion inside each shot is linear.
    vectors=[]
    last=None
    powers=[]
    for index,pose in enumerate(bones[1:],84):
        row=rows[index]
        p=pose[0]@np.array([0.,0.,.89,1.])
        forward=Vector(row[:3]-p).normalized()
        a=np.radians(row[3])
        right=Vector((np.cos(a),np.sin(a),0))
        if which=='Key':toward=forward*.81-right*.783+Vector((0,0,.564))
        else:toward=right*.826-forward*.45+Vector((0,0,.427))
        delta=toward.normalized()*(2.94 if which=='Key' else 3.12)
        loc=Vector(p)+delta
        quat=(-delta).to_track_quat('-Z','Y')
        if last is not None:quat.make_compatible(last)
        last=quat
        vectors.append([*loc,*quat])
        powers.append((143. if which=='Key' else 116.)*
                      {1:.815,2:1.247,3:.973,4:.65}[int(row[-1])])
    return np.asarray(vectors),np.array(powers)


def boards(scene,rows,ride):
    from rig6 import curves
    group=book(scene,'03 | Camera bounce')
    for name in ('Key','Return'):
        table,power=lighting(rows,ride[-1],name)
        data=bpy.data.lights.new('Cyclist '+name,'AREA')
        data.shape='RECTANGLE'
        data.size,data.size_y=(2.21,1.76) if name=='Key' else (.914,1.83)
        data.color=(1.,.943,.831) if name=='Key' else (.736,.879,1.)
        ob=place(group,bpy.data.objects.new('Cyclist '+name,data),table[0,:3])
        ob.rotation_mode='QUATERNION'
        keys(ob,'location',85,table[:,:3])
        keys(ob,'rotation_quaternion',85,table[:,3:])
        keys(data,'energy',85,power,constant=True)
        for curve in curves(ob):
            for p in curve.keyframe_points:
                if p.co.x in (156,240,312):p.interpolation='CONSTANT'
            curve.update()
        visibility(ob,85,414)


def make(o,q,rows,gust,ride):
    path=o.output
    if path.exists() or path.suffix!='.blend':raise FileExistsError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    empty=bpy.context.scene
    with bpy.data.libraries.load(str(path.with_name('campus.blend')),link=True) as (db,link):
        link.scenes=db.scenes
    base,=link.scenes
    if base.get('edition')!='campus-06' or base.get('draft',False):raise ValueError('Assembly')
    sc=base.copy()
    sc.use_fake_user=True
    setup(sc,q)
    sc.name='Gulou VI | Zhongda Road'
    sc.render.use_motion_blur=True
    sc.render.motion_blur_shutter=136./360.
    sc.render.resolution_x,sc.render.resolution_y=WIDTH,HEIGHT
    sc.render.filepath='//road/shot_'
    sc['source_offset']=FIRST
    sc['frame_origin']='Frame 1 = original J frame 457. No change in running speed.'
    sc['source_j']=q['source']
    sc['lighting']='Cycles approximation. Area lights are adjustable in collection 03.'
    cameras(sc,q,rows)
    leaves(sc,o.autumn/'drop.txt',gust,FIRST)
    # The portrait head alone has thousands of dye samples. Store them
    # as per-corner colours under one shader to make editing practical.
    studio6.character(sc,ride)
    sc['timeline_sha256']=q['hash']
    boards(sc,rows,ride)
    bpy.context.window.scene=sc
    bpy.data.scenes.remove(empty)
    bpy.data.scenes.remove(base)
    for library in bpy.data.libraries:
        if library.parent is None:library.filepath='//'+Path(library.filepath).name
    doc=bpy.data.texts.new('00 | 骑过中大路')
    doc.write('南京大学鼓楼校区 · 骑过中大路\n\n'
              '首帧取正片第 457 帧的场景时间，轨迹独立。七组摄影机在 01 集合中，需要整段移动时同时修改关键帧。\n'
              '骑手和自行车每帧都能调整。两盏面灯跟随机位补光。环境光、体积光、色调与外部摄影程序有差异。\n'
              '24 帧每秒。第 85–414 帧可见骑行。配乐另附，尾声另有三秒的署名画面。\n'
              '将此文件放在 campus.blend 与各库的同一层。\n\n'+CREDIT+'\n\n')
    for t in q['shots']:doc.write(f"{t['first']+1:04} – {t['stop']:04}     {t['title']}\n")
    sc.frame_set(1)
    saved_view(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False,check_existing=True)
    print('Saved',path,path.stat().st_size)


def motion_check(sc,o,q,rows,gust,ride):
    if (sc.get('source_offset')!=FIRST or sc.get('source_j')!=q['source'] or
        (sc.render.resolution_x,sc.render.resolution_y)!=(WIDTH,HEIGHT) or
        not sc.render.use_motion_blur or abs(sc.render.motion_blur_shutter-136/360)>1e-6):
        raise ValueError('Wrong edition or shutter')
    r=inspect(sc,q,rows,o.autumn,FIRST)
    rider=studio6.inspect(sc,ride)
    delta={}
    for name in ('Key','Return'):
        ob=sc.objects['Cyclist '+name]
        vals,power=lighting(rows,ride[-1],name)
        f=np.arange(85,415)
        pos=np.column_stack([values(ob,'location',i,f) for i in range(3)])
        angles=np.column_stack([values(ob,'rotation_quaternion',i,f) for i in range(4)])
        err=max(float(abs(vals-np.column_stack((pos,angles))).max()),
                float(abs(values(ob.data,'energy',0,f)-power).max()))
        if err>.00006:raise ValueError(name)
        delta[name]=err
    r.update(rider=rider,emitters=delta,
             timeline=q['hash'],clock_start=FIRST,resolution=[WIDTH,HEIGHT],shutter=136)
    return r


def check(o,q,rows,gust,ride):
    path=o.output
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    r=motion_check(bpy.context.scene,o,q,rows,gust,ride)
    r.update(sha256=sha(path),libraries=check_libraries(path.parent),size=path.stat().st_size)
    with path.with_suffix('.audit.json').open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
    print('Verified',r['sha256'],r['camera_max_error'],r['emitters'],r['rider']['keys'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['make','check'])
    for k in ['cut','autumn','rider','output']:p.add_argument(k,type=lambda s:Path(s).resolve())
    arg=p.parse_args()
    (make if arg.mode=='make' else check)(arg,*sources(arg))
