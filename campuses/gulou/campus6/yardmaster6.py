"""Static master with the weathered North plinth, new ground and 32 views.

Use the actual scene, its time, lights and terrain. Replace only two
object references. Introduce neither a studio floor nor studio lights.
At render time --near is optional, for uses such as a laptop test. It
preserves the building, ground, planting, paving and the campus lights.
It is never persisted or represented as a full-campus exposure.
"""
import argparse,sys,json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corner6 as joint
import groundedit6 as gate
import footing6 as foot
import crownpaint6 as crown
import courses6 as wall
import turf6 as grass
from walldailies6 import local_basis
from stoneplate6 import sha,save_json
from portico6 import setup,mem
from rig6 import saved_view

VILLAGE='Gulou-Reunion'
STUDY='Gulou-Footing'
KEEP=[wall.FACING,grass.BANK]
ACTORS=[joint.NORTH,foot.SITE]


def populate(folder):
    sc,prior=foot.link(folder,VILLAGE,'corner')
    building=folder/(STUDY+'.blend')
    joint.source(building,'footing')
    with bpy.data.libraries.load(str(building),link=True) as (src,link):
        if not (set(ACTORS)<=set(src.objects) and set(KEEP)<=set(src.collections)):
            raise ValueError('Wrong foundation library')
        link.objects=ACTORS[:]
        link.collections=KEEP[:]
    before=set(sc.objects)
    changes={}
    for item in link.objects:
        old=joint.one(sc.objects,item.name)
        if old.parent or item.parent or not np.allclose(old.matrix_basis,item.matrix_basis,rtol=0,atol=2.e-6):
            raise ValueError(('Position',old.name))
        if item.name==foot.SITE and old.data!=item.data:raise ValueError('Terrain mesh replaced')
        changes[old]=item
    def substitute(group,master=False):
        nested=[]
        for c in group.children:
            if changes.keys()&set(c.all_objects):nested.append((c,substitute(c)))
        col=group if master else group.copy()
        if col.library:raise ValueError('Linked source')
        for original,revised in nested:
            col.children.unlink(original)
            col.children.link(revised)
        for prev in set(group.objects)&changes.keys():
            col.objects.unlink(prev)
            col.objects.link(changes[prev])
        return col
    substitute(sc.collection,True)
    bpy.context.view_layer.update()
    if (before-set(changes))|set(changes.values())!=set(sc.objects):raise ValueError('Changed the set')
    for c in link.collections:sc.collection.children.link(c)
    bpy.context.view_layer.update()
    for prev,after in changes.items():
        if not np.allclose(prev.matrix_basis,after.matrix_world,rtol=0,atol=2.e-6):
            raise ValueError('Changed site transform')
    north=joint.one(sc.objects,joint.NORTH)
    if len(sc.timeline_markers)!=23 or sc.frame_end!=23:raise ValueError('Need the 23-camera campus')
    foot.shots(sc,north.matrix_world@Matrix.Translation(Vector(joint.die.REGISTER)),24)
    sc.name='Gulou VI | 鼓楼 · 砖石与秋草'
    sc['garden_base']=prior['sha256']
    sc.render.filepath='//Garden/Frame_'
    for lib in bpy.data.libraries:
        if not lib.parent:lib.filepath='//'+Path(lib.filepath).name
    bpy.context.view_layer.update()
    note=bpy.data.texts.new('00 | 鼓楼 · 砖石与秋草')
    note.write('南京大学 · 鼓楼校区 · 第六稿\n\n'
        '在时间轴选择帧号。每帧是一台独立的相机。小键盘 0 切换相机视图。\n'
        '1–14 沿用校区视角，15–18 西南角，19–23 彩屏、红星、瓦当、瓦垄、脊饰。\n'
        '24–29 前往北大楼墙脚与沿墙的草丛。30–32 朝向西门廊、北立面和东翼。\n'
        '基础网格、材质、石刻、塔顶和墙脚分别链接。请和源库放在同一个文件夹。\n'
        '工程内部共用米制坐标。排石、湿度、室内陈设和季节均有艺术推定。\n'
        '底图 © OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0\n'
        '参考南京大学档案馆《筑言·鼓楼》。通用纹理 Poly Haven · CC0 · https://polyhaven.com/license\n')
    return sc


def inspect(sc,path):
    parent=path.parent
    sources={key:joint.source(parent/(key+'.blend'),tag) for key,tag in (
        (VILLAGE,'corner'),(STUDY,'footing'),(foot.CROWN,'crown'))}
    campus=sources[VILLAGE]['inspection']
    study=sources[STUDY]['inspection']
    if sc['garden_base']!=sources[VILLAGE]['sha256'] or sources[STUDY]['inputs']['tower']!=sources[foot.CROWN]['sha256']:
        raise ValueError('Changed dependency')
    bpy.context.view_layer.update()
    north=joint.one(sc.objects,joint.NORTH)
    plot=joint.one(sc.objects,foot.SITE)
    if any(not item.library or Path(item.library.filepath).stem!=STUDY for item in [north,plot]):
        raise ValueError('Lost building or terrain')
    if not any(s.link=='OBJECT' and s.material.name==grass.VERGE for s in plot.material_slots):
        raise ValueError('Lawn surface')
    scene=gate.survey(sc,True)
    datum=campus['gate'].copy()
    datum['objects']+=len(foot.VISTAS)+sum(len(joint.one(sc.collection.children,n).all_objects) for n in KEEP)
    if datum!=scene:raise ValueError(('Gate or assembly',scene,datum))
    if foot.FLOOR in sc.objects or crown.LIGHT in sc.objects:raise ValueError('Studio lighting leaked')
    items={ob['crown_original']:ob for ob in north.instance_collection.all_objects if ob.get('crown_original')}
    # A collection several links deep is not necessarily a member of
    # this view layer. Use the authored transform down the parent chain.
    original=sources[foot.CROWN]['geometry']
    computed={k:crown.geometry(ob,local_basis(ob)) for k,ob in items.items()}
    if original!=computed:
        raise ValueError(('Unexpected roof',len(items),[k for k,v in original.items() if computed.get(k)!=v]))
    fac=wall.inspect(joint.one(sc.collection.children,wall.FACING),north.matrix_world)
    fac['corner']=wall.check_edges(north)
    turf=grass.inspect(joint.one(sc.collection.children,grass.BANK),north.matrix_world,plot)
    if fac!=study['layers'] or turf!=study['meadow']:raise ValueError(('Not the requested planting',fac['signature'],turf))
    links={}
    for lib in bpy.data.libraries:
        name=Path(lib.filepath).name
        if lib.is_missing or name in links or not lib.parent and lib.filepath!='//'+name:
            raise ValueError(('Library',lib.name))
        links[name]=(parent/name).stat().st_size
    for k,n in {**campus['links'],**study['libraries']}.items():
        if links.get(k)!=n:raise ValueError(('Changed library',k))
    for table in (bpy.data.meshes,bpy.data.objects,bpy.data.materials,bpy.data.collections,bpy.data.images):
        if any(x.is_missing for x in table):raise ValueError('Lost datablock')
    if any(t.use_module for t in bpy.data.texts):raise ValueError('Auto-execute')
    cameras={}
    for mark in sorted(sc.timeline_markers,key=lambda m:m.frame):
        sc.frame_set(mark.frame)
        c=sc.camera
        key=c[foot.FRAME]
        if key in cameras or c!=mark.camera:raise ValueError('Markers')
        pose=dict(frame=mark.frame,matrix=[list(v) for v in c.matrix_world],lens=c.data.lens)
        if mark.frame<=23:
            if pose!=campus['cameras'][key]:raise ValueError('Changed original camera')
        else:
            ref=study['cameras'][key]
            if (not np.allclose(pose['matrix'],ref['matrix'],rtol=0,atol=2.e-6) or
                 pose['frame']!=ref['frame']+6 or pose['lens']!=ref['lens'] or
                 c.data.dof.focus_distance!=ref['focus']):raise ValueError(key)
        cameras[key]=dict(**pose,focus=c.data.dof.focus_distance,fstop=c.data.dof.aperture_fstop)
    if len(cameras)!=32 or sc.frame_end!=32:raise ValueError('Camera count')
    sc.frame_set(24)
    bpy.context.view_layer.update()
    print('Garden',len(sc.objects),len(links),len(cameras),fac['stones'],turf['roots'],mem(),flush=True)
    return dict(inputs={k:v['sha256'] for k,v in sources.items()},objects=len(sc.objects),links=links,
        layers=fac,turf=turf,cameras=cameras,gate=scene,roof=len(items),version=bpy.app.version_string)


def render(o,sc,doc):
    output=o.out
    output.mkdir()
    kept=None
    if o.near:
        # Copy the scene root only. Linked trees and lights remain
        # intact. No camera-space geometry or background replacement.
        stage=bpy.data.scenes.new('Near | North')
        stage.world=sc.world
        stage.view_settings.exposure=sc.view_settings.exposure
        stage.frame_end=sc.frame_end
        for c in KEEP:stage.collection.children.link(joint.one(sc.collection.children,c))
        for ob in sc.objects:
            if (ob.name in ACTORS or ob.name in ('gulou_paving_06',) or ob.name.startswith('gulou_court_tree_')
                      or ob.type in ('CAMERA','LIGHT')):
                stage.collection.objects.link(ob)
        for mark in sc.timeline_markers:stage.timeline_markers.new(mark.name,frame=mark.frame).camera=mark.camera
        stage.camera=sc.camera
        bpy.context.window.scene=stage
        sc=stage
        kept=len(sc.objects)
        print('Near',kept,mem(),flush=True)
    setup(sc,o.width,o.samples,o.threads,sc.view_settings.exposure)
    photos={}
    for key in o.names:
        pose=doc['inspection']['cameras'][key]
        sc.frame_set(pose['frame'])
        if sc.camera[foot.FRAME]!=key:raise ValueError('Mismatched')
        bpy.context.view_layer.update()
        path=output/(key+'.jpg')
        sc.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        photos[key]=dict(sha256=sha(path),**pose)
        print('Shot',key,path.stat().st_size,mem(),flush=True)
    save_json(output/'proof.json',dict(sha256=doc['sha256'],near=o.near,kept=kept,
                    width=o.width,samples=o.samples,photos=photos))


def main(o):
    path=o.file
    if o.prepare:
        if o.near or o.out or any(path.with_suffix(x).exists() for x in ('.blend','.site.json','.garden.json')):
            raise ValueError('Use a new complete project')
        sc=populate(path.parent)
        result=inspect(sc,path)
        saved_view(sc)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
        save_json(path.with_suffix('.site.json'),dict(sha256=sha(path),bytes=path.stat().st_size,
                    file=path.name,inspection=result))
        return
    doc=joint.source(path,'site')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    result=inspect(sc,path)
    if result!=doc['inspection']:
        raise ValueError(('Readback',[k for k in result if result[k]!=doc['inspection'][k]]))
    rec=path.with_suffix('.garden.json')
    if not rec.exists():save_json(rec,doc)
    elif json.loads(rec.read_bytes())!=doc:raise ValueError('Inspection record')
    if o.out:render(o,sc,doc)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=lambda s:Path(s).absolute())
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--out',type=lambda s:Path(s).absolute())
    p.add_argument('--near',action='store_true')
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--samples',type=int,default=7)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--names',nargs='+',default=['passage','ground','turn','gable','stair','back','eastend'])
    options=p.parse_args()
    if options.file.suffix!='.blend' or options.width%64 or options.samples<1:p.error('Format')
    main(options)
