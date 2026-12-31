"""Make a compact native study without importing imaging code in Blender.

Run stage with the GIS interpreter. Build and reopen with the 4.5.16 LTS
interpreter. Never replace anything in an existing project or site.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus'),str(HERE.parent/'exchange')]
from geometry import read_model,AXIS
from stair_frame import MODEL,SCENE,require

TRIAL='e56049632a48d6107d7d37a21ef0c87f268767a44415d0b98af1462bcc71e289'
BASE={'stand_letters','stand_tiles','south_trim','field_light','ridge_pair','ridge_links'}
ADS=BASE|{'south_cheek'}
CONTEXT=set('''
    stand_trees stand_beds field_canopy field_posts field_flanks field_fittings
    field_rooms field_lockers south_headers south_glass ridge_high ridge_deck
    ridge_slot ridge_stand ridge_garden ridge_veil ridge_glass ridge_grass
    ridge_furniture nanyong_slabs nanyong_yard nanyong_windows nanyong_glass
    nanyong_bridges nanyong_rooms court_paths mountain_return mountain_return_trim
    east_field lane_stripes lane_apron lane_drain report_envelope hall_floor
    garden_access nanyong_lecture welcome_rooms court_shell
'''.split())
MAIN='01 · F 研究版'
EARLY='02 · F 原版'
SHIFT='03 · A15 研究版'
ORIGINAL='04 · A15 原版'
NAME='Suzhou-South.blend'
CAM='SZ08_F69_72'
TAKE='SZ08_South'
BANK='SZ08_Gates'
ADD='SZ08_Trial'
DROP='SZ08_Original'
COMMON='SZ08_See'
LABEL={'Eye':'宽梯 · 1.63 米人眼','Over':'屋檐下回望梯段','Angle15':'A15 · 檐下斜视'}
GUIDE="""南雍楼以南的宽梯 ｜ 局部可编辑试装

场景 01、02 分别为试排与 N8 原版。按数字键盘 0 进入相机，
空格播放，或拖时间轴逐帧看。共 73 帧，首尾相差 3 秒。
F 七个时间点来自 2023 年校方视频。中间帧按模型坐标插值。
场景 03、04 用同一台 A15 斜视移轴相机，画幅 1080 × 769。
切换至 F 静帧、Eye 和 Over 时使用场景 01、02 的 16:9 画幅。

SZ08_Trial 含四组排字、对位灯槽、收暗的四组装饰灯和东侧墙。
SZ08_Original 保留改动前的构件，SZ08_See 是两版共用的周边。
四株乔木和 132 株灌木按原型共用网格，保留 N8 中的放置序号。
场景间共享原件和相机，试排集合独立。换用整校时不得重叠显示两版。
米制，X 东 Y 北 Z 上。编号、几何推定和授权见同校区 sources。
以 N8 的整校为背景依据，局部文件省略远景、部分内构和环境照明。
不含摄影原件。当前布置、遮挡、接缝和颜色均有待实测。
"""


def sha(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def save(p,value):
    with p.open('x') as out:
        json.dump(value,out,ensure_ascii=False,indent=2,allow_nan=False)
        out.write('\n')


def original(site):
    require(sha(site/'mesh.bin')==MODEL and sha(site/'campus.json')==SCENE,'expected N8')
    return read_model(site)


def stage(site,folder):
    from cheek import build,payload,dim,DAY
    from stair_frame import PATCH
    from stair_replay import cameras
    from stair_flight import flight
    d,streams=original(site)
    folder.mkdir()
    extras,wall=build(True)
    gable,values=payload(extras,0)
    eye={**cameras(),**cameras(True)}
    track=flight()
    out=dict(base=MODEL,scene=SCENE,wall=wall,cameras=eye,track=track,parts=[])
    require(set(DAY)|set(PATCH)==BASE,'component sources')
    h=hashlib.sha256()
    previous=0
    with (folder/'mesh.bin').open('xb') as f:
        for desc in d['parts']+[gable]:
            k=desc['key']
            if k=='south_cheek':
                row=values
            else:
                if desc['offset']>previous:
                    with (site/'mesh.bin').open('rb') as source:
                        source.seek(previous)
                        h.update(source.read(desc['offset']-previous))
                v,faces,mats,poses=streams(desc)
                if k in PATCH:
                    v=PATCH[k](v)
                if k in DAY:
                    mats=dim(desc,mats)
                row=(v,faces,mats,poses)
                previous=desc['offset']+sum(a.nbytes for a in row)
            for a in row:
                h.update(a)
            if k not in ADS:
                continue
            require(row[-1].shape==(1,5),'singleton')
            rec=dict(desc,offset=f.tell(),bounds=[op(row[0],axis=0).tolist() for op in (np.min,np.max)])
            out['parts'].append(rec)
            for a in row:
                a.tofile(f)
    require(previous==(site/'mesh.bin').stat().st_size and h.hexdigest()==TRIAL,'full study hash')
    out['trial']=h.hexdigest()
    out['delta']=sha(folder/'mesh.bin')
    save(folder/'campus.json',out)
    read(site,folder)
    print(len(out['parts']),'delta parts',out['trial'])


def read(site,folder):
    d,streams=original(site)
    delta,pack=read_model(folder)
    require((delta['base'],delta['scene'],delta['trial'],delta['delta'])==
            (MODEL,SCENE,TRIAL,sha(folder/'mesh.bin')),'study manifest')
    require(len(delta['track'])==73 and list(delta['track'])==[f'South{i:03}' for i in range(1,74)]
            and len(delta['cameras'])==10,'cameras')
    allparts={}
    for g,keys,block,load in [(COMMON,CONTEXT,d,streams),(DROP,BASE,d,streams),(ADD,ADS,delta,pack)]:
        items={p['key']:(p,load(p)) for p in block['parts'] if p['key'] in keys}
        require(set(items)==keys,(g,keys-set(items)))
        require(all(p['instances']==1 for p,_ in items.values()),'multiple objects per part')
        allparts[g]=items
    # Stand_trees contains the supports and grass, not the separately
    # instanced foliage. Select these by base point in the local field.
    context=allparts[COMMON]
    counts={}
    inverse=np.array([[math.cos(AXIS),-math.sin(AXIS)],[math.sin(AXIS),math.cos(AXIS)]])
    for p in d['parts']:
        k=p['key']
        if k not in {f'leaf_{i}_lsapling' for i in range(4)}|{f'shrub_{i}_close' for i in range(4)}:
            continue
        v,f,ma,poses=streams(p)
        x,y=(poses[:,:2]@inverse).T
        rows=np.flatnonzero((abs(x)<12)&(y<-129)&(y>-166)&(poses[:,2]>.2))
        for i in rows:
            context[f'{k}@{i}']=(dict(p,source_index=int(i)),(v,f,ma,poses[i:i+1]))
        counts[k]=len(rows)
    require([counts[f'leaf_{i}_lsapling'] for i in range(4)]==[1]*4 and
            [counts[f'shrub_{i}_close'] for i in range(4)]==[36,32,32,32],'plants')
    return d['materials'],delta,allparts


def curves(cam):
    for block in (cam,cam.data):
        a=block.animation_data
        yield from a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves


def rigs(data,stills,route):
    import blender
    for k,info in data['cameras'].items():
        blender.camera(stills,'SZ08_'+k,dict(info,label=LABEL.get(k,'宽梯 · '+k)))
    c=blender.camera(route,CAM,dict(data['track']['South001'],label='宽梯 · 69 至 72 秒'))
    c.rotation_mode='QUATERNION'
    previous=None
    for i,p in enumerate(data['track'].values(),1):
        c.location=p['eye']
        q=blender.camera_rotation(p)
        if previous is not None and q.dot(previous)<0:
            q.negate()
        c.rotation_quaternion=q
        previous=q
        c.data.lens=p['lens']
        for obj,key in ((c,'location'),(c,'rotation_quaternion'),(c.data,'lens')):
            obj.keyframe_insert(data_path=key,frame=i)
    for fc in curves(c):
        for pt in fc.keyframe_points:
            pt.interpolation='LINEAR'
        fc.update()
    return c


def scenes():
    for name,trial,moving in [(MAIN,True,True),(EARLY,False,True),(SHIFT,True,False),(ORIGINAL,False,False)]:
        yield name,(ADD if trial else DROP),moving


def make(site,folder):
    import bpy
    import blender
    require(bpy.app.version==(4,5,16),'Blender 4.5.16 LTS')
    output=folder/NAME
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    materials,data,groups=read(site,folder)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ids=sorted({int(i) for group in groups.values() for _,(_,_,slots,_) in group.values()
                for i in np.unique(slots)})
    palette={k:blender.shade(materials[k]) for k in ids}
    collection={k:bpy.data.collections.new(k) for k in (COMMON,ADD,DROP,BANK,TAKE)}
    for group,items in groups.items():
        col=collection[group]
        col['edition']=TRIAL if group==ADD else MODEL
        meshes={}
        for key,(p,(v,f,ma,poses)) in items.items():
            source=p.get('source_index',0)
            if p['key'] not in meshes:
                meshes[p['key']]=blender.to_mesh(p,v,f,ma,palette)
            suffix=f'_{source+1:04}' if p['instances']>1 else ''
            obj=bpy.data.objects.new(('Study_' if group==ADD else '')+p['asset_id']+suffix,meshes[p['key']])
            col.objects.link(obj)
            x,y,z,a,s=poses[0]
            obj.location=(x,y,z)
            obj.rotation_euler.z=a
            obj.scale=(s,)*3
            obj['label']=p['label']
            obj['asset_id']=p['asset_id']
            obj['lod']=p['lod']
            obj['source_index']=source
            obj['study_part']=key
            obj['study_group']=group
    track=rigs(data,collection[BANK],collection[TAKE])
    for name,group,moving in scenes():
        scene=bpy.context.scene if name==MAIN else bpy.data.scenes.new(name)
        scene.name=name
        scene.use_fake_user=True
        for k in (COMMON,group,BANK,TAKE):
            scene.collection.children.link(collection[k])
        blender.setup(scene)
        scene['mesh_sha256']=collection[group]['edition']
        scene['study_note']='参阅 00-导读.txt'
        scene.render.resolution_x,scene.render.resolution_y=(960,540) if moving else (1080,769)
        scene.camera=track if moving else bpy.data.objects['SZ08_Angle15']
        scene.frame_start=scene.frame_current=1
        scene.frame_end=73 if moving else 1
        if moving:
            for i in range(4):
                scene.timeline_markers.new(str(69+i)+' s',frame=24*i+1)
        scene.frame_set(1)
    note=bpy.data.texts.new('00-导读.txt')
    note.write(GUIDE)
    note=bpy.data.texts.new('01-来源.txt')
    note.write((HERE/'NOTICE.txt').read_text())
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                main=area.spaces.active
                main.clip_end=2600.
                main.clip_start=.05
                main.region_3d.view_perspective='CAMERA'
                main.region_3d.view_camera_zoom=5
                main.overlay.show_overlays=False
                main.shading.color_type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.update()
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True),'save')
    print(output,output.stat().st_size,sha(output),flush=True)


def inspect(site,folder):
    import bpy
    from types import SimpleNamespace
    from verify import campus_views,edit_faces,inspect_mesh
    def gates(scene,frames):
        graph=bpy.context.evaluated_depsgraph_get()
        require(graph.scene==scene,'camera graph')
        return campus_views(SimpleNamespace(objects={k:scene.objects[k].evaluated_get(graph)
                                                    for k in frames['cameras']}),frames)
    materials,doc,groups=read(site,folder)
    source=folder/NAME
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(source.resolve()),load_ui=False,
                                                    use_scripts=False),'reopen')
    require(bpy.app.version==(4,5,16) and not bpy.data.libraries,'native')
    require({s.name for s in bpy.data.scenes}=={i for i,_,_ in scenes()},'scenes')
    require(bpy.data.texts['00-导读.txt'].as_string().rstrip()==GUIDE.rstrip(),'guide')
    require(bpy.data.texts['01-来源.txt'].as_string().rstrip()==(HERE/'NOTICE.txt').read_text().rstrip(),'credits')
    report=dict(project=sha(source),bytes=source.stat().st_size,base=MODEL,trial=TRIAL,
                delta=doc['delta'],manifest=sha(folder/'campus.json'),geometry={},scenes={})
    statics=dict(cameras={'SZ08_'+key:info for key,info in doc['cameras'].items()})
    shared={}
    for name,group,moving in scenes():
        scene=bpy.data.scenes[name]
        # A loaded scene that was never visible can have the correct local
        # angles and a stale identity matrix. Evaluate its own graph.
        bpy.context.window.scene=scene
        scene.frame_set(1)
        bpy.context.view_layer.update()
        require(bpy.context.scene==scene,'active scene')
        main=CAM if moving else 'SZ08_Angle15'
        w,h=(960,540) if moving else (1080,769)
        r=scene.render
        require(scene.camera.name==main and r.resolution_percentage==100 and scene.frame_start==1 and
                scene.frame_end==(73 if moving else 1) and r.fps==24 and r.fps_base==1 and
                (r.resolution_x,r.resolution_y)==(w,h) and scene.unit_settings.system=='METRIC' and
                scene.unit_settings.scale_length==1,'format')
        require({c.name for c in scene.collection.children}=={group,COMMON,BANK,TAKE},'layers')
        require(scene['mesh_sha256']==(TRIAL if group==ADD else MODEL),'layer edition')
        expect=set(groups[COMMON])|set(groups[group])
        known={o['study_part']:o for o in scene.objects if o.type=='MESH'}
        require(set(known)==expect and sum(o.type=='MESH' for o in scene.objects)==len(expect),'assembly')
        record=report['scenes'][name]=dict(size=[w,h],static=gates(scene,statics),parts=len(known))
        graph=bpy.context.evaluated_depsgraph_get()
        for k,ob in known.items():
            col=COMMON if k in groups[COMMON] else group
            p,(v,f,mi,poses)=groups[col][k]
            require(ob['asset_id']==p['asset_id'] and ob['study_group']==col and
                    ob['source_index']==p.get('source_index',0) and
                    ob.name in bpy.data.collections[col].objects,'part id')
            x,y,z,a,s=poses[0]
            target=np.array([[s*math.cos(a),-s*math.sin(a),0,x],
                             [s*math.sin(a),s*math.cos(a),0,y],[0,0,s,z],[0,0,0,1]])
            err=max(np.abs(np.array(m)-target).max() for m in
                    (ob.matrix_basis,ob.evaluated_get(graph).matrix_world))
            require(err<.00001 and not ob.hide_render and not ob.hide_viewport and not ob.modifiers
                    and not ob.parent and not ob.constraints and ob.visible_get(),
                    (name,k,err))
            part=col+'/'+p['key']
            require(shared.setdefault(part,ob.data)==ob.data,'instance mesh')
            if part not in report['geometry']:
                inspect_mesh(ob.data,v,f,p)
                stats=edit_faces(ob.data,v,f,mi,p,materials)
                report['geometry'][part]=dict(stats,triangles=p['triangles'],matrix_error=0.,sources=[])
            entry=report['geometry'][part]
            if ob['source_index'] not in entry['sources']:
                entry['sources'].append(ob['source_index'])
            entry['matrix_error']=max(entry['matrix_error'],float(err))
        if moving:
            cam=scene.camera
            channels=list(curves(cam))
            require(len(channels)==8 and all(len(c.keyframe_points)==73 and
                    all(pt.interpolation=='LINEAR' and pt.co.x==j
                        for j,pt in enumerate(c.keyframe_points,1)) for c in channels),'curves')
            measures=[]
            for j,pose in enumerate(doc['track'].values(),1):
                scene.frame_set(j)
                measures.append(gates(scene,dict(cameras={CAM:pose})))
            scene.frame_set(1)
            record['track']=dict(frames=len(measures),channels=len(channels),
                                  rolled=sum(m['rolled'] for m in measures),
                                  **{k:max(m[k] for m in measures) for k in measures[0] if k.startswith('max_')})
    require(len(report['geometry'])==len(bpy.data.meshes)==len(CONTEXT)+len(BASE)+len(ADS)+8,'sharing')
    report['totals']={k:sum(v[k] for v in report['geometry'].values())
                      for k in ('polygons','loops','triangles')}
    report['counts']=dict(cameras=len(bpy.data.cameras),materials=len(bpy.data.materials),
                         meshes=len(bpy.data.meshes),scenes=len(bpy.data.scenes),
                         placements=sum(len(v['sources']) for v in report['geometry'].values()))
    require(report['counts']['placements']==len(CONTEXT)+len(BASE)+len(ADS)+136,'instances')
    print(report['totals'],report['counts'],report['scenes'][MAIN],flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['stage','build','check'])
    p.add_argument('site',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('--report',type=Path)
    a=p.parse_args()
    if a.action=='stage':
        stage(a.site,a.folder)
    elif a.action=='build':
        make(a.site,a.folder)
    else:
        doc=inspect(a.site,a.folder)
        if a.report:
            save(a.report,doc)
