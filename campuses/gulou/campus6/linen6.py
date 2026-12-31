"""Attach the Atelier finishes to the seven-camera riding scene.

Run once with make and again with check in a new process. Both take
the camera, autumn and rider inputs of lanerig6.py. The static finish
receipt verifies that the same set of slots was actually reached.
"""
from pathlib import Path
import argparse
import sys
import json
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from atelier6 import Painter,validate,read
from groundedit6 import sha,survey,in_folder,timeline,check_libraries
from lanerig6 import sources,motion_check
from rig6 import saved_view

PROTECTED={'01 | Cameras · 24 fps','02 | Plane leaves · 192 Hz integration',
           '03 | Camera bounce','01 | Zhongda Road · Portrait'}


def write(file,doc):
    with file.open('x') as f:
        json.dump(doc,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write('\n')


def author(o,file,record):
    folder=file.parent
    if file.exists() or record.exists() or file.with_suffix('.linen.json').exists():raise FileExistsError(file)
    before=folder/'Gulou-Arrival.blend'
    ref=read(before.with_suffix('.ground.json'))
    still=read(folder/'Gulou-Atelier.atelier.json')
    if (sha(before)!=ref['sha256'] or len(ref['markers'])!=7 or
        sha(o.parts)!=still['parts']):raise ValueError('Check Arrival and Atelier records')
    bpy.ops.wm.open_mainfile(filepath=str(before),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if (check_libraries(sc,folder)!=ref['libraries'] or survey(sc,True)!=ref['result']
        or timeline(sc,True)!=ref['markers']):raise ValueError('Unexpected stage')
    extra=[c for c in sc.collection.children if c.name in PROTECTED and not c.library]
    if len(extra)!=len(PROTECTED):raise ValueError(('Moving collections',[c.name for c in sc.collection.children]))
    stats=Painter(folder,o.parts,extra).apply(sc)
    if stats!=still['bindings']:raise ValueError(('Different static objects',stats))
    if survey(sc,True)!=ref['result']:raise ValueError('Gate changed')
    sc['gulou_finish_log']=json.dumps(stats,ensure_ascii=False)
    sc['gulou_ground_sha256']=ref['sha256']
    sc['gulou_parts_sha256']=still['parts']
    sc.name='Gulou VI | 骑过中大路 · 材质版'
    sc.render.filepath='//linen/frame_'
    sc.render.use_overwrite=False
    t=bpy.data.texts.new('00 | 骑行材质版')
    t.write('南京大学鼓楼校区 · 第六稿 · 骑过中大路\n\n'
        '第 1–576 帧，24 帧每秒。七个机位的运动、骑手、车轮、补光和落叶保持原来的关键帧。\n'
        '材质面板中以 VI | 开头的材质可调纹理、起伏、粗糙度和涂层。切换到数据可查看旧材质。\n'
        '需同时保存 Gulou-Finishes.blend 和基础包的 11 个校园库。无需另外打开拍摄脚本。\n'
        '三维场景用于再创作。影片中的临时云影、空气散射、车窗反射、曝光与调色需另行匹配。\n'
        '纹理源为 Poly Haven CC0 参考样本及原创叶脉，磨损程度为推定。底图 © OpenStreetMap contributors。\n'
        'https://www.openstreetmap.org/copyright · ODbL 1.0\n')
    for lib in bpy.data.libraries:
        if not in_folder(lib,folder/Path(lib.filepath).name):raise ValueError(lib.filepath)
        lib.filepath='//'+Path(lib.filepath).name
    sc.frame_set(1);saved_view(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,relative_remap=False)
    doc=dict(file=file.name,bytes=file.stat().st_size,sha256=sha(file),base=ref['sha256'],
             geometry=ref['result'],bindings=stats,parts=still['parts'],markers=ref['markers'])
    write(record,doc)
    print('Saved for checking',file.name,doc['bytes'],doc['sha256'],flush=True)


def check(o,file,record):
    doc=read(record)
    if doc['sha256']!=sha(file) or doc['parts']!=sha(o.parts):raise ValueError('Different files')
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if (doc['base']!=sc['gulou_ground_sha256'] or sc['gulou_parts_sha256']!=doc['parts'] or
        doc['bindings']!=json.loads(sc['gulou_finish_log']) or survey(sc,True)!=doc['geometry']):
        raise ValueError('Different bindings')
    status=validate(sc,file.parent,None,doc['bindings'],lambda scene,book:timeline(scene,True))
    if status.pop('camera_error')!=doc['markers']:raise ValueError('Moved cameras')
    motion=motion_check(sc,o,*sources(o))
    if motion['frames']!=576 or motion['switches']!=7:raise ValueError('Incomplete timeline')
    doc.update(version=bpy.app.version_string,audit=status,motion=motion)
    target=file.with_suffix('.linen.json')
    if o.mode=='check':write(target,doc)
    elif read(target)!=json.loads(json.dumps(doc)):raise ValueError('Different reopen result')
    print('Verified',doc['sha256'],status['models'],motion['camera_max_error'],motion['rider']['keys'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['make','check','reopen'])
    for k in ['cut','autumn','rider','parts','output']:p.add_argument(k,type=lambda s:Path(s).resolve())
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if args.output.suffix!='.blend':p.error('New .blend output required')
    (author if args.mode=='make' else check)(args,args.output,args.output.with_suffix('.binding.json'))
