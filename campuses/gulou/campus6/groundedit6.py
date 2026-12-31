"""Place the two paint corrections in a new editable Blender scene.

Run with Blender 4.5's Python. Open the original assembly by link, or
start from an unpacked Gulou-Rolling take. Keep the new file beside
campus.blend. Never save over a library. No add-ons or drivers needed.
"""
from pathlib import Path
import argparse,hashlib,json,sys
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

GATE='gulou_gate_hankou_03'
PAVER='gulou_paving_06'
MARK='gulou_way_surface_crossing'
GOLD='gulou_mat_ochre_03'
APRON='gulou_mat_apron_wet_04'
STARTS=[1,85,157,241,313,415,481]
DOWN=Vector((0,0,-1))
EXPECTED={
 'campus.blend':'ef25c22c9bb1d0e66a1a46b0ef9025a8d00f7f1428dfab93a121d82600daa7b4',
 'street.blend':'991b8b55f856ec25a3a233a324b9705def600dc189bd34747ff456f4a252ddb4',
 'Gulou-Rolling.blend':'81aea9b726ec0167457054af5b120178e6fe8f40fc4a2e0493645876627c9194'}
TIMELINE='1803f65a605039329c85fb2d352135b2df388b0c216ab95e93213cc3dbcce8f7'


def sha(path):
    with path.open('rb') as fd:return hashlib.file_digest(fd,'sha256').hexdigest()


def in_folder(lib,path):
    # Blender expands indirect paths relative to the owning library.
    if lib.filepath=='//'+path.name:return True
    return bool(lib.parent and Path(lib.filepath).is_absolute() and
                Path(lib.filepath).resolve()==path.resolve())


def check_libraries(sc,root):
    refs={}
    for lib in bpy.data.libraries:
        p=root/Path(lib.filepath).name
        if (lib.is_missing or not in_folder(lib,p) or not p.is_file()
                or p.name in refs):raise ValueError(('Library',lib.name,lib.filepath))
        refs[p.name]=p.stat().st_size
    if (len(refs)!=11 or sc.library or sc.get('edition')!='campus-06' or sc.get('draft')
        or any(t.use_module for t in bpy.data.texts)):
        raise ValueError(('Wrong assembly',refs))
    for seq in [bpy.data.objects,bpy.data.meshes,bpy.data.collections,bpy.data.images,bpy.data.materials]:
        if any(a.is_missing for a in seq):raise ValueError('Broken links')
    return refs


def items(sc):
    gate,inst=(sc.objects[k] for k in (GATE,PAVER))
    if (gate.parent or gate.modifiers or len(gate.data.vertices)!=21700
        or len(gate.data.polygons)!=13514 or inst.instance_type!='COLLECTION'
        or (gate.matrix_world.translation-Vector((-30.3599,-342.85849,-9.30220))).length>.0001
        or inst.matrix_world!=Matrix.Identity(4) or inst.instance_collection.instance_offset.length>.00001
        or (gate.matrix_world.to_3x3()@DOWN-DOWN).length>.00001):
        raise ValueError('Unexpected gate location')
    white=inst.instance_collection.objects[MARK]
    if (white.parent or white.modifiers or len(white.data.vertices)!=252 or
        len(white.data.polygons)!=84 or white.data.materials[0].name!='gulou_way06_chalk_cross'):
        raise ValueError('Crossing model')
    return gate,inst,white


def yellow(m):
    faces=[f for f in m.polygons if m.materials[f.material_index].name==GOLD
        and all(abs(abs(m.vertices[k].co.x)-4.)<.061 for k in f.vertices)]
    ids={v for f in faces for v in f.vertices}
    selected={p.index for p in faces}
    if (len(ids)!=144 or len(faces)!=36 or any(k in ids for p in m.polygons
        if p.index not in selected for k in p.vertices)):raise ValueError('Check bands and bollards')
    return selected,ids


def survey(sc,shifted):
    gate,inst,white=items(sc)
    mesh=gate.data
    selected,ids=yellow(mesh)
    mesh.calc_loop_triangles()
    p=[gate.matrix_world@v.co for v in mesh.vertices]
    support=[]
    y=[]
    for t in mesh.loop_triangles:
        if mesh.materials[t.material_index].name==APRON:support.append(tuple(t.vertices))
        if t.polygon_index in selected:y.append(gate.matrix_world@t.center)
    # Objects inside a collection instance need not be evaluated as
    # standalone view-layer objects. Use their authored transform.
    w=[white.location+f.center for f in white.data.polygons]
    if (white.rotation_euler.to_matrix()!=Matrix.Identity(3) or
        (white.scale-Vector((1,1,1))).length>1.e-6 or
        (white.location-Vector((0,0,-.03 if shifted else 0))).length>1.e-6
        or len(support)!=1536 or len(y)!=72):
        raise ValueError(('Unexpected pavement',len(support),len(y)))
    tree=BVHTree.FromPolygons(p,support,all_triangles=True)
    def check(points,lo,hi):
        d=[]
        for v in points:
            hit,_,_,dist=tree.ray_cast(v,DOWN,.05)
            if hit is None:raise ValueError('Missing paving')
            d.append(1000*dist)
        if min(d)<lo or max(d)>hi:raise ValueError(('Grounding',min(d),max(d),lo,hi))
        return dict(tests=len(points),range_mm=[min(d),max(d)])
    delta=0 if shifted else 30
    yd=0 if shifted else 13
    return dict(white=check(w,.90+delta,3.75+delta),yellow=check(y,1.37+yd,2.57+yd),
        support=len(support),vertices=len(ids),objects=len(sc.objects),
        paving_objects=len(inst.instance_collection.all_objects))


def locate(root,target):
    def paths(col):
        if any(a==target for a in col.objects):yield []
        for child in col.children:
            for path in paths(child):yield [child]+path
    path,=list(paths(root))
    return path


def local_copy(parent,source):
    # Copy only each ancestor on the path to an edited object. Avoid
    # writing into a datablock belonging to another file or scene.
    for col in locate(parent,source):
        if col.library or col.users>1:
            c=col.copy()
            parent.children.unlink(col)
            parent.children.link(c)
            col=c
        parent=col
    duplicate=source.copy()
    if duplicate.data is not None:duplicate.data=duplicate.data.copy()
    parent.objects.unlink(source)
    parent.objects.link(duplicate)
    return duplicate


def revise(sc):
    a,b,c=items(sc)
    if not (a.library and b.library and c.library):raise ValueError('Start at the linked unedited version')
    gate=local_copy(sc.collection,a)
    paving=local_copy(sc.collection,b)
    paving.instance_collection=b.instance_collection.copy()
    white=local_copy(paving.instance_collection,c)
    white.location.z-=.03
    white['gulou_offset_mm']=-30
    _,ids=yellow(gate.data)
    for i in ids:gate.data.vertices[i].co.z-=.013
    gate.data.update()
    gate['gulou_yellow_offset_mm']=-13
    bpy.context.view_layer.update()
    if items(sc)!=(gate,paving,white):raise ValueError('Check relinking')
    return sc


def timeline(sc,rolling):
    if not rolling:return {}
    markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
    if ([m.frame for m in markers]!=STARTS or sc['timeline_sha256']!=TIMELINE
        or sc.frame_end!=576 or sc.render.fps!=24 or sc.render.fps_base!=1
        or (sc.render.resolution_x,sc.render.resolution_y)!=(3840,1620)
        or not sc.render.use_motion_blur or abs(sc.render.motion_blur_shutter-136/360)>1.e-6):
        raise ValueError('Check the riding sequence')
    summary={}
    for m in [*markers,markers[0]]:
        sc.frame_set(m.frame)
        if sc.camera!=m.camera:raise ValueError('Lost camera')
        summary[m.camera.name]=[m.frame,*sc.camera.matrix_world.translation,float(sc.camera.data.lens)]
    return summary


def reopen(path,rolling):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    refs=check_libraries(sc,path.parent)
    marks=timeline(sc,rolling)
    a,b,c=items(sc)
    if (any(data.library for data in [a,a.data,b,b.instance_collection,c,c.data])
        or a.get('gulou_yellow_offset_mm')!=-13 or c.get('gulou_offset_mm')!=-30
        or len(bpy.data.scenes)!=1 or sc['gulou_base']!=EXPECTED['campus.blend']):
        raise ValueError('Local objects')
    return dict(libraries=refs,markers=marks,result=survey(sc,True),sha256=sha(path),
                bytes=path.stat().st_size,version=bpy.app.version_string)


def certify(path,rolling):
    doc=reopen(path,rolling)
    origin=json.loads(path.with_suffix('.before.json').read_bytes())
    if any(doc[k]!=origin[k] for k in ['sha256','libraries','markers','result']):
        raise ValueError('Check the reopened numbers')
    doc.update(original=origin['original'])
    with path.with_suffix('.ground.json').open('x') as out:json.dump(doc,out,indent=2,allow_nan=False)
    return doc


def create(path,rolling,defer=False):
    src=path.with_name('campus.blend')
    if rolling:
        bpy.ops.wm.open_mainfile(filepath=str(path.with_name('Gulou-Rolling.blend')),
                                load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        sc.name='Gulou VI | Hankou to Zhongda'
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        empty=bpy.context.scene
        with bpy.data.libraries.load(str(src),link=True) as (db,link):
            link.scenes=db.scenes
        base,=link.scenes
        sc=base.copy()
        sc.use_fake_user=True
        bpy.context.window.scene=sc
        bpy.data.scenes.remove(empty)
        bpy.data.scenes.remove(base)
        for lib in bpy.data.libraries:
            if not lib.parent:lib.filepath='//'+Path(lib.filepath).name
        sc.name='Gulou VI | Hankou'
    bpy.context.view_layer.update()
    refs=check_libraries(sc,path.parent)
    cameras=timeline(sc,rolling)
    before=survey(sc,False)
    print('Original',before,flush=True)
    revise(sc)
    after=survey(sc,True)
    if any(before[k]!=after[k] for k in ['objects','paving_objects']):
        raise ValueError('Changed object count')
    print('Holding',after,flush=True)
    # Local copies can promote references from indirect to direct.
    for lib in bpy.data.libraries:
        lib.filepath='//'+Path(lib.filepath).name
    sc['gulou_base']=EXPECTED['campus.blend']
    sc.render.filepath='//arrival/shot_' if rolling else '//hankou/view_'
    sc.render.use_overwrite=False
    txt=bpy.data.texts.new('00 | 汉口路入口')
    txt.write('南京大学鼓楼校区 · 第六稿 · 汉口路入口复核\n\n'
        '模型米制，Z 轴向上。仅校门地面标线做了调整。漆层厚度为建模推定。\n'
        '黄线位于 gulou_gate_hankou_03 内，下降 13 毫米。\n'
        '白线位于 gulou_paving_06 的实例集合中，下降 30 毫米。\n'
        '以上两个物体和相应网格可在本文件内编辑，其余保留原有链接。\n'
        '请把本文件和基础工程解压后的 campus.blend 放在同一目录。\n'
        '底图 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright\n')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    with path.with_suffix('.before.json').open('x') as out:
        json.dump(dict(sha256=sha(path),libraries=refs,markers=cameras,result=after,original=before),
                  out,indent=2,allow_nan=False)
    if not defer:return certify(path,rolling)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--rolling',action='store_true')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--reopen',action='store_true')
    group.add_argument('--defer',action='store_true',help='Write and exit before reopening')
    group.add_argument('--certify',action='store_true',help='Check a deferred write in a fresh process')
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    path=o.output.resolve()
    if path.suffix!='.blend':p.error('Expected a new .blend file next to campus.blend')
    if o.reopen:
        doc=reopen(path,o.rolling)
        expected=json.loads(path.with_suffix('.ground.json').read_bytes())
        if any(expected[k]!=v for k,v in doc.items()):raise ValueError('Different assembly')
    elif o.certify:doc=certify(path,o.rolling)
    else:
        if any(path.with_suffix(s).exists() for s in ['.blend','.ground.json','.before.json']):
            raise FileExistsError(path)
        for name,want in EXPECTED.items():
            if (o.rolling or name!='Gulou-Rolling.blend') and sha(path.with_name(name))!=want:
                raise ValueError('Use the original distributed files, including '+name)
        doc=create(path,o.rolling,o.defer)
        if o.defer:
            print('Written, pending --certify',path.name)
            sys.exit(0)
    print('Reopened',doc['sha256'],doc['result'],len(doc['markers']))
