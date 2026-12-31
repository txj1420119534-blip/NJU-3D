"""Load the registered North and add editable, reusable return courses.

The site uses the same linked mesh as the static campus with a new object
material override on the grass. The preview avoids evaluating other parts
of the building. Only the complete assembly can be saved. No file is edited
in place. Run with the project's Blender Python.
"""
from pathlib import Path
import argparse,sys,json
import bpy
import numpy as np
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corner6 as joint
import courses6 as wall
import turf6 as grass
import walldailies6 as dailies
from stoneplate6 import sha,save_json
from portico6 import setup,mem
from rig6 import saved_view

SITE='gulou_terrain_site_02'
CROWN='Gulou-Crown'
FLOOR='VI | Studio floor'
VISTAS=[
    ('approach','沿墙望东',(-1.48,-3.926,.846),(3.946,-.646,.356),41.,8.5),
    ('base','墙脚低处',(.253,-1.975,-.461),(1.014,-.026,-.432),57.,7.1),
    ('seam','石缝',(2.618,-2.742,-.182),(2.57,0.,-.181),63.,6.3),
    ('moss','向西回看',(6.686,-2.238,.224),(.719,-.146,-.307),54.,8.),
    ('turn','西南转角',(-3.21,-3.936,.802),(.259,.226,.088),43.,8.5),
    ('autumn','草与落叶',(.247,-2.269,-.502),(1.458,-.343,-.741),55.,4.5),
    ('stair','西侧门廊',(-7.909,5.33,.748),(-.021,8.526,.272),38.,8.),
    ('back','北面收边',(2.047,25.252,1.12),(7.19,19.516,.337),44.,8.),
    ('eastend','东翼转角',(67.947,-5.217,.518),(63.951,.447,.192),42.,9.)]
FRAME='gulou_plate'


def shots(sc,tf,start):
    track=bpy.data.collections.new('VI | 近地机位')
    sc.collection.children.link(track)
    for idx,(key,label,eye,look,lens,stop) in enumerate(VISTAS,start):
        pos=tf@Vector(eye)
        to=tf@Vector(look)
        d=bpy.data.cameras.new('VI | '+label)
        d.lens=lens;d.sensor_width=36.;d.sensor_fit='HORIZONTAL'
        d.dof.use_dof=True;d.dof.aperture_blades=9
        d.dof.focus_distance=(to-pos).length
        d.dof.aperture_fstop=stop
        d.clip_start=.014;d.clip_end=1800.
        d.display_size=.102
        ob=bpy.data.objects.new('VI | '+label,d)
        track.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(to-pos).to_track_quat('-Z','Y').to_euler()
        ob[FRAME]=key
        ob['look']=list(to)
        sc.timeline_markers.new(label,frame=idx).camera=ob
    sc.frame_end=start+len(VISTAS)-1
    sc.frame_set(start)


def link(folder,key,tag):
    name=folder/(key+'.blend')
    receipt=joint.source(name,tag)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    first=bpy.context.scene
    with bpy.data.libraries.load(str(name),link=True) as (a,b):
        b.scenes=[s for s in a.scenes if ('塔顶与勒石' if key==CROWN else '近景材质总装') in s]
    source,=b.scenes
    sc=source.copy()
    bpy.context.window.scene=sc
    bpy.data.scenes.remove(first)
    bpy.context.view_layer.update()
    if len(sc.timeline_markers)!=len(receipt['inspection']['cameras']):raise ValueError('Cameras')
    return sc,receipt


def terrain(sc,folder):
    # Prefer the original object if it is already loaded indirectly.
    top=joint.BASE+'.blend'
    path=folder/top
    anchor=joint.source(path,'atelier')
    obj=joint.objects(path,[SITE])[SITE]
    if obj.data.name!='gulou_ground_court_06' or len(obj.data.polygons)!=55785:raise ValueError('Wrong TIN')
    if obj not in set(sc.objects):sc.collection.objects.link(obj)
    bpy.context.view_layer.update()
    if not np.allclose(obj.matrix_world,np.eye(4),atol=1.e-6):raise ValueError('Terrain transform')
    print('Terrain',len(obj.data.polygons),[m.material.name for m in obj.material_slots][:5],mem(),flush=True)
    return anchor['sha256']


def new(o):
    folder=o.file.parent
    sc,ref=link(folder,CROWN,'crown')
    plate=joint.one(sc.objects,FLOOR)
    if plate.visible_camera or plate not in set(sc.collection.objects):
        raise ValueError('Not the previous studio floor')
    sc.collection.objects.unlink(plate)
    receipt=terrain(sc,folder)
    north=joint.one(sc.objects,joint.NORTH)
    tf=north.matrix_world.copy()
    courses=wall.build(sc.collection,tf)
    wall.stagger(sc,north,courses)
    lawn=joint.one(sc.objects,SITE)
    change=grass.verge(lawn,tf)
    sc.collection.objects.unlink(lawn)
    sc.collection.objects.link(change)
    bpy.context.view_layer.update()
    grass.build(sc.collection,tf,change)
    shots(sc,tf@Matrix.Translation(Vector(joint.die.REGISTER)),18)
    sc.name='Gulou VI | 北大楼 · 草坪与石砌'
    sc.render.filepath='//Footing/view_'
    note=bpy.data.texts.new('00 | 北大楼 · 草坪与石砌')
    note.write('南京大学鼓楼校区 · 北大楼草坪与石砌\n\n'
        '1–17 帧保留南檐和塔顶工程机位。18–23 帧看向南墙、墙脚、石缝与草丛。\n'
        '24–26 帧复核西侧台阶、背面与东翼。每个画面单独对焦。按小键盘 0 查看相机。\n'
        'VI | North · 石砌勒脚与沿墙草丛为两个独立集合。关闭集合可单看植被或墙面。\n'
        '地形沿用全校的三角网。草坪材质在楼旁渐变。要修改石面，可在 Bond 对象上选取材质。\n'
        '参考南京大学档案馆《筑言·鼓楼》。近景以外的排石、土壤、落叶和草丛为推定。\n'
        '此项目的周围树木经选择，未加载其他校舍。底图 © OpenStreetMap contributors · ODbL 1.0。\n'
        '通用纹理 Poly Haven · CC0，见 https://polyhaven.com/license\n')
    for lib in bpy.data.libraries:
        if not lib.parent:lib.filepath='//'+Path(lib.filepath).name
    saved_view(sc)
    bpy.context.view_layer.update()
    return sc,dict(tower=ref['sha256'],terrain=receipt)


def audit(sc,folder):
    north=joint.one(sc.objects,joint.NORTH)
    face=joint.one(sc.collection.children,wall.FACING)
    res=wall.inspect(face,north.matrix_world)
    res['corner']=wall.check_edges(north)
    links={}
    for lib in bpy.data.libraries:
        key=Path(lib.filepath).name
        if not lib.parent and lib.filepath!='//'+key:raise ValueError('Path')
        if lib.is_missing or key in links:raise ValueError(('Duplicate or absent library',key))
        links[key]=(folder/key).stat().st_size
    for table in (bpy.data.meshes,bpy.data.objects,bpy.data.materials,bpy.data.collections,bpy.data.images):
        if any(x.is_missing for x in table):raise ValueError('Detached parts')
    if any(t.use_module for t in bpy.data.texts):raise ValueError('Scripts')
    tin=joint.one(sc.objects,SITE)
    if not any(s.link=='OBJECT' and s.material.name==grass.VERGE for s in tin.material_slots):
        raise ValueError('Lost turf shader')
    if len(tin.data.vertices)!=28323 or FLOOR in sc.objects:raise ValueError('Different terrain')
    mat=grass.inspect(joint.one(sc.collection.children,grass.BANK),north.matrix_world,tin)
    print('Meadow',mat,mem(),flush=True)
    poses={}
    base=joint.source(folder/(CROWN+'.blend'),'crown')['inspection']['cameras']
    for m in sorted(sc.timeline_markers,key=lambda m:m.frame):
        sc.frame_set(m.frame)
        cam=sc.camera
        k=cam[FRAME]
        if k in poses or m.camera!=cam:raise ValueError('Timeline')
        q=dict(frame=m.frame,matrix=[list(x) for x in cam.matrix_world],lens=cam.data.lens)
        if k in base:
            if q!=base[k]:raise ValueError(('Old camera changed',k))
        elif (cam.matrix_world@Vector((0,0,-cam.data.dof.focus_distance))-Vector(cam['look'])).length>2.e-5:
            raise ValueError('Defocus')
        poses[k]=dict(q,fstop=cam.data.dof.aperture_fstop,focus=cam.data.dof.focus_distance)
    if len(poses)!=sc.frame_end or not set(base)<=set(poses):raise ValueError('Missing camera')
    sc.frame_set(poses['ground']['frame'])
    bpy.context.view_layer.update()
    print('Verified',res['stones'],res['meshes'],res['instanced'],len(links),len(poses),mem(),flush=True)
    return dict(libraries=links,cameras=poses,objects=len(sc.objects),layers=res,meadow=mat,version=bpy.app.version_string)


def plates(sc,o,record):
    if not o.out:return
    o.out.mkdir()
    setup(sc,o.width,o.samples,o.threads,sc.view_settings.exposure)
    if o.before:
        plot=joint.one(sc.objects,SITE)
        grass_slot,=[slot for slot in plot.material_slots if slot.material.name==grass.VERGE]
        grass_slot.link='DATA'
        if grass_slot.material.name!='gulou_mat_site_green_01':raise ValueError('Original grass')
        master=joint.objects(o.file.parent/(CROWN+'.blend'),[joint.NORTH])[joint.NORTH]
        tower=joint.one(sc.objects,joint.NORTH)
        tower.instance_collection=master.instance_collection
        bpy.context.view_layer.update()
    if o.restrict:
        tower=joint.one(sc.objects,joint.NORTH)
        if tower not in set(sc.collection.objects):raise ValueError('Expected direct wrapper')
        copy=tower.copy()
        sc.collection.objects.unlink(tower);sc.collection.objects.link(copy)
        bpy.context.view_layer.update()
        dailies.section(copy)
    if o.before:
        for key in [wall.FACING,grass.BANK]:
            # Hide the two whole, local sets. Changing individual flags
            # invalidates Blender's live all_objects iterator mid-loop.
            layer=joint.one(sc.collection.children,key)
            layer.hide_render=True
        bpy.context.view_layer.update()
    refs=record['inspection']['cameras']
    photos={}
    for key in o.names:
        if o.restrict and key not in ['date','portrait','ground','return','passage']+[x[0] for x in VISTAS[:6]]:
            raise ValueError('Use full geometry for '+key)
        sc.frame_set(refs[key]['frame'])
        if sc.camera[FRAME]!=key:raise ValueError('Camera')
        photo=o.out/(key+'.jpg')
        sc.render.filepath=str(photo)
        bpy.ops.render.render(write_still=True)
        photos[key]=dict(sha256=sha(photo),**refs[key])
        print('Shot',key,photo.stat().st_size,mem(),flush=True)
    lamp=joint.one(sc.objects,'VI | Late sun')
    save_json(o.out/'proof.json',dict(photos=photos,source=record.get('sha256'),before=o.before,
            restricted=o.restrict,samples=o.samples,width=o.width,
            sun=[list(x) for x in lamp.matrix_world],ev=sc.view_settings.exposure))


def main(o):
    path=o.file
    if o.prepare or o.test:
        if o.prepare and (o.out or o.restrict or o.before or o.test or any(path.with_suffix(s).exists()
                            for s in ['.blend','.edge.json','.footing.json'])):
            raise ValueError('New complete project required')
        sc,links=new(o)
        check=audit(sc,path.parent)
        if o.test:return plates(sc,o,dict(inspection=check))
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
        info=dict(file=path.name,bytes=path.stat().st_size,inputs=links,inspection=check,sha256=sha(path))
        save_json(path.with_suffix('.edge.json'),info)
    else:
        record=joint.source(path,'edge')
        if sha(path.parent/(CROWN+'.blend'))!=record['inputs']['tower']:raise ValueError('Wrong tower')
        if sha(path.parent/(joint.BASE+'.blend'))!=record['inputs']['terrain']:raise ValueError('Terrain library')
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        if audit(sc,path.parent)!=record['inspection']:raise ValueError('Modified scene')
        to=path.with_suffix('.footing.json')
        if not to.exists():save_json(to,record)
        elif json.loads(to.read_bytes())!=record:raise ValueError('Stale receipt')
        plates(sc,o,record)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=lambda s:Path(s).absolute())
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--test',action='store_true')
    p.add_argument('--out',type=lambda s:Path(s).absolute())
    p.add_argument('--restrict',action='store_true')
    p.add_argument('--before',action='store_true')
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--samples',type=int,default=7)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--names',nargs='+',default=['ground','passage','seam','base','turn'])
    options=p.parse_args()
    if options.width%64 or options.file.suffix!='.blend' or options.samples<1:p.error('Format')
    main(options)
