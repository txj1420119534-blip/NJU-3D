"""Create, inspect or photograph the editable North portico close-up rig.

Use the original assembly and the checked Atelier links in one folder.
An opt-in film retake, independent of the lighting in campus.blend.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import portico6 as rig
from groundedit6 import sha,in_folder
from rig6 import saved_view
import pull6


def view(sc):
    result={}
    for i,name in enumerate(rig.SEQUENCE,1):
        sc.frame_set(i)
        c=sc.camera
        if not c or c.get('gulou_plate')!=name or not c.data.dof.use_dof:raise ValueError('Changed '+name)
        entry=dict(lens=c.data.lens,focus=c.data.dof.focus_distance,fstop=c.data.dof.aperture_fstop,
                   matrix=[list(row) for row in c.matrix_world])
        if name in rig.DETAIL:
            actual=c.matrix_world@Vector((0.,0.,-c.data.dof.focus_distance))
            target=Vector(rig.DETAIL[name][2])
            if (target-actual).length>.00002:raise ValueError('Shifted near focus')
            entry['target']=list(target)
        result[name]=entry
    sc.frame_set(rig.SEQUENCE.index('threshold')+1)
    return result


def write(record,path):
    with path.open('x') as f:
        json.dump(record,f,allow_nan=False,ensure_ascii=False,indent=2)
        f.write('\n')


def prepare(o):
    if o.file.exists() or o.record.exists() or o.intent.exists():raise FileExistsError(o.file)
    o.original=False;o.grove=True;o.without=[];o.card=True
    o.retake='brass' if o.flat else 'paint' if o.paint else 'colour'
    sc,tower,cams,recipe=rig.build(o)
    cameras=view(sc)
    tower.instance_collection.name='VI | North · Autumn'
    tower['gulou_portico']=True
    sc['gulou_tower_inventory']=recipe['model']['inventory']
    sc['gulou_optical_source']=sha(o.folder/rig.ATELIER)
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='16'
    sc.render.image_settings.color_mode='RGB'
    sc.render.threads_mode='AUTO'
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.018
    sc.cycles.adaptive_min_samples=10
    sc.cycles.samples=max(o.samples,32)
    sc.render.filepath='//Portico/Autumn_'
    sc.render.use_overwrite=False
    t=bpy.data.texts.new('00 | 南檐 · 打开说明')
    t.write('南京大学 · 鼓楼 · 北大楼南檐\n\n'
        '取自整校工程，保留北大楼、南草坪的七棵树、摄影棚的反光地面和灯。室外没有其他楼。\n'
        '1 爬山虎　2 屋脊　3 奠基石　4 正门　5 廊道　6 阅览室　7 匾额　8 铜把手。\n'
        '前六机位来自《砖石与叶脉》。后两机位根据实际网格坐标另设。逐帧切换观察角度。\n'
        '第 4 帧为默认。按 F12 渲染。可用太阳灯和世界天空节点调整玻璃反射。\n'
        '双面玻璃是直通和反射的近似。门把手接触区、螺钉、石料与叶面参数为建模推定。\n'
        '木牌使用思源宋体同系的 Noto Serif CJK 重新排字。没有复制原有书法。\n'
        '底图 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright\n'
        '纹理取自 Poly Haven 的 CC0 样本和原创叶脉。保留 Gulou-Atelier.blend、Gulou-Finishes.blend 和校园库。\n')
    saved_view(sc)
    for lib in bpy.data.libraries:
        path=o.folder/Path(lib.filepath).name
        if (not path.is_file() or lib.is_missing or
            not (in_folder(lib,path) or Path(lib.filepath).resolve()==path)):raise ValueError(lib.filepath)
        lib.filepath='//'+path.name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(o.file),compress=True,relative_remap=False)
    write(dict(file=o.file.name,sha256=sha(o.file),bytes=o.file.stat().st_size,views=cameras,
               source=sc['gulou_optical_source'],recipe=recipe),o.intent)
    print('Written. Use check in a new process.',mem(),flush=True)


def mem():
    return str(rig.mem())+' MiB'


def load(o):
    intent=json.loads(o.intent.read_bytes())
    if sha(o.file)!=intent['sha256'] or sha(o.folder/rig.ATELIER)!=intent['source']:
        raise ValueError('Edition or rig mismatch')
    bpy.ops.wm.open_mainfile(filepath=str(o.file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    tower,=[x for x in sc.objects if x.get('gulou_portico')]
    root=tower.instance_collection
    if sc['gulou_optical_source']!=intent['source'] or len(bpy.data.scenes)!=1:
        raise ValueError('Missing source reference')
    libs={}
    for lib in bpy.data.libraries:
        path=o.folder/Path(lib.filepath).name
        if lib.is_missing or not in_folder(lib,path) or not path.is_file() or path.name in libs:
            raise ValueError(('Invalid link',lib.name,lib.filepath))
        libs[path.name]=path.stat().st_size
    if not {'Gulou-Atelier.blend','north.blend','Gulou-Finishes.blend'}<=set(libs):
        raise ValueError(('Libraries',libs))
    for tab in [bpy.data.objects,bpy.data.meshes,bpy.data.collections,bpy.data.materials,bpy.data.images]:
        if any(obj.is_missing for obj in tab):raise ValueError('Broken link')
    if any(t.use_module for t in bpy.data.texts) or sc.frame_end!=len(rig.SEQUENCE):
        raise ValueError('Check frame span and autoexec')
    cams={m.camera['gulou_plate']:m.camera for m in sc.timeline_markers}
    if set(cams)!=set(rig.SEQUENCE) or view(sc)!=intent['views']:raise ValueError('Changed camera')
    model=rig.count(tower)
    if model!=intent['recipe']['model']:raise ValueError(('Geometry',model,intent['recipe']['model']))
    data=intent['recipe']['retake']
    counts=Counter()
    heads=set()
    for ob in root.all_objects:
        if ob.get('gulou_estimated_detail'):
            if (ob.parent.name not in pull6.PARTS or ob.data.library or
                 abs(abs(ob.location.y)-.0615)>.000001):raise ValueError('Check plate '+ob.name)
            heads.add(ob)
        for slot in ob.material_slots:
            m=slot.material
            if m and m.get('gulou_retake'):
                if slot.link!='OBJECT' or m.library:raise ValueError('External coating')
                counts[m['gulou_retake']]+=1
    if (dict(counts)!=data['slots'] or len(heads)!=16 or len({h.data for h in heads})!=1):
        raise ValueError(('Fittings',counts,len(heads)))
    for name,entry in data['lights'].items():
        obj=root.all_objects[name]
        v=[obj.data.size,obj.data.size_y,obj.data.energy]
        if (obj.data.shape!='RECTANGLE' or obj.data.library or obj.visible_glossy!=entry['glossy'] or
            max(abs(a-b) for a,b in zip(v,entry['after']))>.00001):
            raise ValueError(('Historic fill',name,v))
    if any(name not in sc.objects for name in rig.GROVE):raise ValueError('Missing trees')
    if sc.render.image_settings.color_depth!='16' or sc.render.engine!='CYCLES':raise ValueError('Output')
    info=dict(**intent,libraries=libs,materials=dict(counts),heads=len(heads),version=bpy.app.version_string)
    print('Reopened',intent['sha256'],len(libs),model['triangles'],dict(counts),mem(),flush=True)
    if o.action=='check':write(info,o.record)
    elif json.loads(o.record.read_bytes())!=info:raise ValueError('Different readback')
    if o.action=='render':
        if not o.output:raise ValueError('Specify a new --output folder')
        o.output=o.output.resolve()
        rig.setup(sc,o.width,o.samples,o.threads,intent['recipe']['light']['ev'])
        result=intent['recipe']
        result.update(negative=sha(o.file),samples=o.samples,width=o.width)
        rig.shoot(sc,cams,result,o)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['make','check','reopen','render'])
    p.add_argument('file',type=Path)
    p.add_argument('--output',type=Path)
    layers=p.add_mutually_exclusive_group()
    layers.add_argument('--flat',action='store_true',help='Earlier study without inherited pigment maps')
    layers.add_argument('--paint',action='store_true',help='Vary the gold leaf and finish the soffit')
    p.add_argument('--names',nargs='+',choices=rig.SEQUENCE,default=['threshold'])
    p.add_argument('--width',type=int,default=2048)
    p.add_argument('--threads',type=int,default=3)
    p.add_argument('--samples',type=int,default=40)
    for name,value in dict(sun=3.9,sky=.154,ev=.12,angle=1.12,elevation=36.,azimuth=-48.).items():
        p.add_argument('--'+name,type=float,default=value)
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    o.file=o.file.resolve();o.folder=o.file.parent
    o.record=o.file.with_suffix('.portico.json')
    o.intent=o.file.with_suffix('.settings.json')
    if o.file.suffix!='.blend' or o.width%64 or o.width<256:p.error('Use a .blend file and the 64:27 frame')
    if o.action=='make':prepare(o)
    else:load(o)
