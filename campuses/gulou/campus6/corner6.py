"""Fit the inspection-scale stone into a fresh copy of the full North asset.

A separate deliverable. Keep the original three meshes read-only. Select
whole connected components by their registration in the actor frame.
An optional second pass connects the new North assembly to the campus.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inscribe6 as die
import tendril6 as ivy
import portico6 as south
from stoneplate6 import sha,save_json,survey,rect
from rig6 import saved_view


PROP='Gulou-1919'
PORCH='Gulou-South-Finish'
BASE='Gulou-Atelier'
LABEL='VI | SW registration'
TITLE='VI | SW fabric'
NORTH='gulou_bld_north_02'
PREFIX='gulou_bld_north_01_south_'
NEW='gulou_north_corner'
FIELDS={'stone':(2318,814),'sill':(64,32),'slate':(8,8)}
# Positions are offsets from the SW stone, prior to the building rotation.
VIEWS=[
    ('portrait','题年与藤影',(.434,-3.64,.191),(.554,0.,.018),77.,6.3),
    ('ground','墙脚',(-1.438,-3.321,1.067),(.582,-.015,.136),47.,8.),
    ('return','东侧回看',(2.754,-2.399,.788),(.751,-.034,.128),54.,9.),
    ('passage','沿墙步行',(-1.521,-3.76,.864),(2.7,-.72,.63),34.,9.5)]
# Extend both cut ends of the main stems. The lower end enters terrain
# near z=-0.816 m relative to the stone. Upper ends approach the existing
# growth above the moulding. Nothing here claims to date the vine.
GRAFTS=[
    ('tap',[(94,817,.146,.04),(89,871,.151,.042),(102,925,.167,.056),
            (100,969,.167,.061),(91,1011,.154,.067)]),
    ('heel',[(12,809,.175,.034),(16,870,.18,.043),(28,948,.194,.046),(4,1025,.191,.052)]),
    ('reach',[(173,-76,.087,.049),(177,-141,.082,.048),(149,-213,.052,.039),
              (194,-274,-.057,.043),(226,-361,-.158,.039),(233,-485,-.202,.014)]),
    ('horizontal',[(1376,74,.101,.029),(1453,67,.104,.029),(1544,33,.068,.024),
                   (1608,28,.041,.019),(1719,-27,-.046,.021),(1774,-92,-.181,.009)])]


def source(path,kind):
    receipt=json.loads(path.with_suffix('.'+kind+'.json').read_bytes())
    if sha(path)!=receipt['sha256']:raise ValueError('Wrong source '+path.name)
    return receipt


def objects(path,names):
    with bpy.data.libraries.load(str(path),link=True) as (a,b):
        if not set(names)<=set(a.objects):raise ValueError(('Missing asset',set(names)-set(a.objects)))
        b.objects=names
    if not all(b.objects):raise ValueError('Missing object')
    return {ob.name:ob for ob in b.objects}


def one(col,name):
    item,=[x for x in col if x.name==name]
    return item


def carve(ob,tf,expected):
    count,omit=expected
    mesh=ob.data
    if len(mesh.vertices)!=count or len(ob.modifiers):raise ValueError(('Source changed',ob.name))
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        pending=set(bm.verts)
        old=[]
        names=[]
        while pending:
            start=pending.pop()
            stack=[start]
            group=[start]
            while stack:
                v=stack.pop()
                for edge in v.link_edges:
                    q=edge.other_vert(v)
                    if q in pending:
                        pending.remove(q)
                        stack.append(q)
                        group.append(q)
            pts=np.array([tf@v.co for v in group])
            if (pts.min(axis=0)>[-.023,-.076,-.214]).all() and (
                    pts.max(axis=0)<[1.209,.104,.352]).all():
                old.extend(group)
                names.append((min(q.index for q in group),len(group)))
        if len(old)!=omit:raise ValueError((ob.name,'unexpected stone',len(old),omit))
        # Nothing is removed from ob.data. Make a new mesh containing
        # just the connected components outside the original die.
        doc=dict(source=ob.name,original=count,components=sorted([list(k) for k in names]),
                 omitted=omit,retained=count-omit)
        if count==omit:return None,doc
        bmesh.ops.delete(bm,geom=old,context='VERTS')
        copy=ob.copy()
        copy.name=ob.name+' · adjacent'
        copy.data=mesh.copy()
        bm.to_mesh(copy.data)
        copy.data.update()
        if len(copy.data.vertices)!=count-omit or copy.data.validate():
            raise ValueError('Invalid retained wall')
        if [s.material for s in copy.material_slots]!=[s.material for s in ob.material_slots]:
            raise ValueError('Lost wall finish')
        copy['sw_source']=ob.name
        return copy,doc
    finally:
        bm.free()


def isolate(tower):
    # Only collections on paths to the three objects become local.
    report={}
    anchor=Matrix.Translation(Vector(die.REGISTER)).inverted()
    if tower.instance_collection.instance_offset.length>1.e-7:raise ValueError('Collection offset')
    def copy(col):
        swaps=[]
        for c in col.children:
            alt=copy(c)
            if alt!=c:swaps.append(('children',c,alt))
        for ob in col.objects:
            if not ob.name.startswith(PREFIX):continue
            k=ob.name[len(PREFIX):]
            if k not in FIELDS:continue
            if k in report:raise ValueError('Duplicate source')
            m=anchor@ob.matrix_world
            if k=='slate':
                site=m@Vector((0,0,.122))
                if (site-Vector((.329,.023,0))).length>1.e-5:raise ValueError('Slate registration')
            alt,report[k]=carve(ob,m,FIELDS[k])
            swaps.append(('objects',ob,alt))
        if not swaps:return col
        out=col.copy()
        for name,before,after in swaps:
            group=getattr(out,name)
            group.unlink(before)
            if after:group.link(after)
        return out
    body=copy(tower.instance_collection)
    if set(report)!=set(FIELDS):raise ValueError(report)
    body.name='VI | North · Corner'
    tower.instance_collection=body
    return body,report


def graft(outer,folder,tower):
    section=bpy.data.collections.new(TITLE)
    outer.children.link(section)
    root=bpy.data.objects.new(LABEL,None)
    section.objects.link(root)
    root.empty_display_type='ARROWS'
    root.empty_display_size=.138
    root.location=die.REGISTER
    root[NEW]='origin'
    # Only the front two courses and plinth are needed at the door.
    # Do not bring in secondary world lights, proxies or backgrounds.
    names=['North · 1919','North · bead','Old vine','Root','Cordon','Tendrils']
    names+=['Ashlar %02d %d'%(k,n) for k,count in [(1,4),(2,3),(3,3),(4,2)] for n in range(count)]
    names+=['Boston ivy %02d'%k+end for k in range(1,11) for end in ('',' · ribs')]
    linked=objects(folder/(PROP+'.blend'),names)
    matrix=tower.matrix_world@Matrix.Translation(Vector(die.REGISTER))
    source_root=linked['North · 1919'].parent
    # Not yet part of a view layer. Use the explicit local transform
    # of the unparented control instead of its uninitialised world cache.
    if source_root.parent or max(abs(a-b) for x,y in zip(source_root.matrix_basis,matrix)
                                 for a,b in zip(x,y))>.00001:
        raise ValueError(('Linked die in the wrong frame',source_root.matrix_basis,matrix))
    def attach(q,tag):
        q.parent=root
        q[NEW]=tag
        section.objects.link(q)
        return q
    def local(label,mesh,material):
        ob=bpy.data.objects.new('SW | '+label,mesh)
        ob.data.materials.append(material)
        return attach(ob,'new')
    for k,src in linked.items():
        if src.parent!=source_root or src.location.length>1.e-6:raise ValueError(k)
        item=attach(src.copy(),k)
        item.name='SW | '+k
        item.matrix_parent_inverse=Matrix.Identity(4)
        item.matrix_basis=Matrix.Identity(4)
    bark=linked['Cordon'].data.materials[0]
    ashlar=linked['Ashlar 01 0'].data.materials[0]
    # The original plinth behind this one has its front at 36 mm,
    # stepping back to 82 mm at the old slate. Leave masonry joints.
    for label,sz,pos in [
        ('Mortar',   (2.263,.067,.535),(1.139,.066,-.5345)),
        ('Bed joint',(2.264,.087,.485),(1.138,.0715,-.017)),
        ('Upper lip',(1.195,.072,.103),(.604,.081,.190))]:
        mat=bpy.data.materials.new('SW | '+label)
        mat.use_nodes=True
        p=mat.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(.106,.096,.082,1.)
        p.inputs['Roughness'].default_value=.84
        ob=local(label,rect('Joint · '+label,sz),mat)
        ob.location=pos
    for seed,(n,pts) in enumerate(GRAFTS,785):
        ob=local(n,ivy.trunk('SW | '+n,pts,n=64,sub=17,seed=seed),bark)
        ob['end_xyz']=die.xyz(*pts[-1][:2],-pts[-1][2])
    # Model leaf clusters extending the two shoots, reusing articulated
    # leaf meshes and their original rib curves as paired instances.
    stems=[
       [(177,-141,.082),(252,-128,.145),(313,-162,.156),(378,-199,.117)],
       [(194,-274,-.057),(151,-265,.042),(112,-293,.064)],
       [(1453,67,.104),(1506,151,.134),(1560,162,.156),(1633,171,.172)],
       [(1608,28,.041),(1573,23,.097),(1611,47,.128)],
       [(1544,33,.068),(1521,-19,.074),(1550,-78,.043)]]
    pos=lambda t:die.xyz(t[0],t[1],-t[2])
    local('Leaders',ivy.shoot('SW | Shoots',[[pos(t) for t in q] for q in stems],.0032,.00088),
          linked['Tendrils'].data.materials[0])
    for j,(index,tip) in enumerate([(1,stems[0][-1]),(3,stems[0][1]),(7,stems[1][-1]),
                 (1,stems[2][-1]),(2,stems[2][1]),(7,stems[3][-1]),(4,stems[4][-1])]):
        name='Boston ivy %02d'%index
        ref=linked[name+' · ribs']
        knot=ref.data.splines[0].bezier_points[0].co
        move=Matrix.Translation(Vector(pos(tip)))@Matrix.Rotation((j-3)*.24,4,'Y')@Matrix.Translation(-knot)
        for suffix in ('',' · ribs'):
            q=attach(linked[name+suffix].copy(),'sprig')
            q.name='SW | Graft %d'%j+suffix
            q.matrix_parent_inverse=Matrix.Identity(4)
            q.matrix_basis=move
    return section


def more_cameras(sc,registration,first):
    cameras=bpy.data.collections.new('VI | 西南角镜头')
    sc.collection.children.link(cameras)
    for idx,(key,label,pos,aim,lens,fstop) in enumerate(VIEWS,first):
        d=bpy.data.cameras.new('SW | '+label)
        d.lens=lens;d.sensor_fit='HORIZONTAL';d.sensor_width=36.
        d.clip_start=.018;d.clip_end=1100.
        d.dof.use_dof=True;d.dof.aperture_fstop=fstop;d.dof.aperture_blades=9
        eye=registration@Vector(pos)
        target=registration@Vector(aim)
        d.dof.focus_distance=(eye-target).length
        d.display_size=.114
        ob=bpy.data.objects.new('SW | %02d · %s'%(idx,label),d)
        cameras.objects.link(ob)
        ob.location=eye
        ob.rotation_euler=(target-eye).to_track_quat('-Z','Y').to_euler()
        ob['gulou_plate']=key
        ob['sw_target']=list(target)
        sc.timeline_markers.new(label,frame=idx).camera=ob
    sc.frame_end=first+len(VIEWS)-1
    sc.frame_set(first)
    bpy.context.view_layer.update()


def check(sc,folder,tower):
    body=tower.instance_collection
    collection=one(body.children,TITLE)
    anchor=one(collection.objects,LABEL)
    guide=tower.matrix_world@anchor.matrix_basis
    ref=source(folder/(PROP+'.blend'),'stone')
    if (guide.translation-Vector(ref['datum'])).length>1.e-5:raise ValueError('Datum drift')
    links={}
    for lib in bpy.data.libraries:
        f=folder/Path(lib.filepath).name
        if (not f.is_file() or lib.is_missing or
            (not lib.parent and lib.filepath!='//'+f.name)):
            raise ValueError('Broken reference '+lib.name)
        links[f.name]=f.stat().st_size
    if not {PROP+'.blend',BASE+'.blend','north.blend','Gulou-Finishes.blend'}<=set(links):
        raise ValueError(links)
    for registry in (bpy.data.meshes,bpy.data.objects,bpy.data.materials,bpy.data.images,bpy.data.collections):
        if any(ob.is_missing for ob in registry):raise ValueError('Library item')
    if any(t.use_module for t in bpy.data.texts):raise ValueError('Auto-execution')
    remains={}
    for k,(n,lose) in FIELDS.items():
        if any(ob.name==PREFIX+k for ob in body.all_objects):raise ValueError('Old inscription remains')
        if n==lose:continue
        ob,=[ob for ob in body.all_objects if ob.get('sw_source')==PREFIX+k]
        if len(ob.data.vertices)!=n-lose:raise ValueError('Broken wall')
        remains[k]=len(ob.data.vertices)
    total=0;meshes=set()
    for ob in collection.objects:
        if ob==anchor:continue
        if ob.parent!=anchor:raise ValueError('Lost parent')
        if ob[NEW]!='new' and (not ob.data.library or Path(ob.data.library.filepath).name!=PROP+'.blend'):
            raise ValueError('Geometry detached '+ob.name)
        if ob.type=='MESH':
            total+=len(ob.data.loops)-2*len(ob.data.polygons)
            meshes.add(ob.data)
    plate=one(collection.objects,'SW | North · 1919')
    if len(plate.data.vertices)!=304728 or plate.matrix_basis!=Matrix.Identity(4):
        raise ValueError('Date grid')
    poses={}
    for mark in sorted(sc.timeline_markers,key=lambda a:a.frame):
        cam=mark.camera
        key=cam['gulou_plate']
        sc.frame_set(mark.frame)
        if cam!=sc.camera or key in poses:raise ValueError('Changed camera')
        if cam.get('sw_target'):
            target=cam.matrix_world@Vector((0,0,-cam.data.dof.focus_distance))
            if (target-Vector(cam['sw_target'])).length>1.e-5:raise ValueError('Defocused '+key)
        poses[key]=dict(frame=mark.frame,matrix=[list(r) for r in cam.matrix_world],lens=cam.data.lens)
    sc.frame_set(poses['portrait']['frame'])
    if 'date' not in poses or len(poses)!=sc.frame_end:raise ValueError('Retain all cameras')
    ends={}
    for name in ['heel','tap']:
        end=guide@Vector(one(collection.objects,'SW | '+name)['end_xyz'])
        if end.z>-.025:raise ValueError('Above ground')
        ends[name]=list(end)
    return dict(links=links,cameras=poses,retained=remains,actors=len(collection.objects),
                stone=ref['sha256'],root_tips=ends,mesh_data=len(meshes),triangles=total,
                pose=[list(r) for r in guide],version=bpy.app.version_string)


def assembled(path,asset):
    """Link a common Atelier once, even though the new North already uses it.

    Opening Atelier as the current .blend and then linking its derivative
    could load the same IDs as both local data and a nested library.
    Instead copy only its scene and the collections above North.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    initial=bpy.context.scene
    with bpy.data.libraries.load(str(path),link=True) as (a,b):
        b.scenes=[s for s in a.scenes if '砖石与叶脉' in s]
    donor,=b.scenes
    sc=donor.copy()
    bpy.context.window.scene=sc
    bpy.data.scenes.remove(initial)
    old=one(sc.objects,NORTH)
    before=set(sc.objects)
    changed=objects(asset,[NORTH])[NORTH]
    bpy.context.view_layer.update()
    survey=old.matrix_world.copy()
    if changed.parent or old.parent or any(abs(a-b)>1.e-6 for x,y in zip(old.matrix_basis,changed.matrix_basis)
               for a,b in zip(x,y)):raise ValueError(('Site placement',old.matrix_basis,changed.matrix_basis))
    def replace(col,master=False):
        patches=[]
        for item in col.children:
            if old in set(item.all_objects):patches.append((item,replace(item)))
        out=col if master else col.copy()
        if out.library:raise ValueError('Immutable parent')
        if old in set(col.objects):
            out.objects.unlink(old)
            out.objects.link(changed)
        for prior,new in patches:
            out.children.unlink(prior)
            out.children.link(new)
        return out
    replace(sc.collection,True)
    bpy.context.view_layer.update()
    if not np.allclose(changed.matrix_world,survey,rtol=0,atol=2.e-6):
        raise ValueError(('Shifted assembly',survey,changed.matrix_world))
    if set(sc.objects)-{changed}!=before-{old} or old in set(sc.objects):
        raise ValueError('Unexpected change outside the North instance')
    if old not in set(donor.objects) or changed in set(donor.objects):
        raise ValueError('Modified input scene')
    print('Linked campus',len(sc.objects),'original objects',south.mem(),flush=True)
    return sc,changed


def audit_campus(sc,folder,tower,detail,variant):
    from groundedit6 import survey as ground
    data=source(folder/(BASE+'.blend'),'atelier')['audit']
    site=ground(sc,True)
    baseline=dict(data['gate'])
    if {k:v for k,v in site.items() if k!='objects'}!={k:v for k,v in baseline.items() if k!='objects'}:
        raise ValueError(('Campus ground changed',site))
    linked=folder/Path(tower.library.filepath).name
    earlier=source(linked,variant)
    if len(sc.objects)!=baseline['objects']+len(detail['cameras'])-14:
        raise ValueError(('Unexpected scene size',len(sc.objects),baseline['objects']))
    for name,old in earlier['inspection']['cameras'].items():
        if name in ('motto','latch'):continue
        new=detail['cameras'][name]
        if (abs(old['lens']-new['lens'])>1.e-5 or
            not np.allclose(old['matrix'],new['matrix'],rtol=0,atol=1.e-5)):
            raise ValueError('Unregistered camera '+name)
    for name,size in data['libraries'].items():
        if detail['links'].get(name)!=size:raise ValueError('Detached campus library '+name)
    detail.update(tower=linked.name,gate=site,assembly=len(sc.objects))
    if variant=='crown':
        from crownpaint6 import geometry,distance,FACE
        items={ob['crown_original']:ob for ob in tower.instance_collection.all_objects if ob.get('crown_original')}
        if earlier['geometry']!={k:geometry(ob) for k,ob in items.items()}:
            raise ValueError('Roof data mismatch')
        detail.update(roof_objects=len(items),seam_corners=distance(items[FACE].data,False))


def build(o):
    dest=o.file
    folder=dest.parent
    inputs=[(PORCH,'portico'),(PROP,'stone')]
    variant='crown' if o.campus and o.campus.with_suffix('.crown.json').is_file() else 'corner'
    if o.campus:inputs+=[(BASE,'atelier'),(o.campus.stem,variant)]
    upstream={name:source(folder/(name+'.blend'),kind)['sha256'] for name,kind in inputs}
    primary=BASE if o.campus else PORCH
    original=folder/(primary+'.blend')
    if o.campus:
        sc,tower=assembled(original,o.campus)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(original),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
    timeline={m.camera['gulou_plate']:m.frame for m in sc.timeline_markers}
    if len(timeline)!=(14 if o.campus else 8):raise ValueError('Original cameras')
    if o.campus:
        omitted=source(o.campus,variant)['omitted']
    else:
        tower,=[x for x in sc.objects if x.get('gulou_portico')]
        if tower.library:raise ValueError('Uneditable wrapper')
        body,omitted=isolate(tower)
        graft(body,folder,tower)
    bpy.context.view_layer.update()
    guide=tower.matrix_world@Matrix.Translation(Vector(die.REGISTER))
    more_cameras(sc,guide,sc.frame_end+1)
    if variant=='crown':
        from crownpaint6 import camera
        camera(sc,tower.matrix_world)
    sc.name='Gulou VI | '+('鼓楼 · 近景材质总装' if o.campus else '北大楼 · 西南角')
    sc.render.filepath='//Corner/North_'
    sc['corner_variant']='campus' if o.campus else 'north'
    sc['corner_source']=upstream[primary]
    if not o.campus:
        for k in ('gulou_tower_inventory','gulou_optical_source'):
            if k in sc:sc['prior_'+k]=sc[k];del sc[k]
    intro=bpy.data.texts.new('00 | 西南角')
    start=len(timeline)+1
    intro.write('南京大学 · 鼓楼校区 · 北大楼西南角\n\n'
        '从第 '+str(start)+' 帧开始，题年与藤影、墙脚、东侧回看、沿墙步行各一帧。\n'
        '较早的 '+str(len(timeline))+' 个机位完整保留，原奠基石机位为第 '+str(timeline['date'])+' 帧。\n'
        '所有嵌套网格沿用原楼坐标。西南角有独立的 SW 集合，借用 Gulou-1919.blend。\n'
        '拍摄近景时可在该库修改材质。原北大楼库、南檐与校园总装保持不动。\n'
        '底图 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright\n'
        '通用纹理 Poly Haven · CC0 · https://polyhaven.com/license\n'
        '参考南京大学档案馆《筑言·鼓楼》。勒石尺度和藤蔓位置含推定。\n')
    saved_view(sc)
    bpy.context.view_layer.update()
    for lib in bpy.data.libraries:
        if not lib.parent:lib.filepath='//'+Path(lib.filepath).name
    detail=check(sc,folder,tower)
    if o.campus:
        audit_campus(sc,folder,tower,detail,variant)
        if variant=='crown':intro.write('第 19–23 帧为塔顶彩屏、红星折面、瓦当、瓦垄和脊饰。\n')
    if {k:detail['cameras'][k]['frame'] for k in timeline}!=timeline:raise ValueError('Camera order')
    print('Registration',detail['actors'],detail['triangles'],detail['root_tips'],south.mem(),flush=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    info=dict(file=dest.name,sha256=sha(dest),bytes=dest.stat().st_size,inputs=upstream,
              omitted=omitted,inspection=detail,campus=bool(o.campus))
    save_json(dest.with_suffix('.joint.json'),info)


def confirm(o):
    doc=source(o.file,'joint')
    for key,h in doc['inputs'].items():
        if sha(o.file.parent/(key+'.blend'))!=h:raise ValueError('Changed '+key)
    bpy.ops.wm.open_mainfile(filepath=str(o.file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    tower=one(sc.objects,NORTH)
    detail=check(sc,o.file.parent,tower)
    if doc['campus']:
        audit_campus(sc,o.file.parent,tower,detail,'crown' if 'roof_objects' in doc['inspection'] else 'corner')
    if detail!=doc['inspection']:
        raise ValueError(('Readback',[(k,detail[k]) for k in detail if detail[k]!=doc['inspection'][k]][:1]))
    rec=o.file.with_suffix('.corner.json')
    if rec.exists():
        if json.loads(rec.read_bytes())!=doc:raise ValueError('Inspection record')
    else:save_json(rec,doc)
    print('Checked',doc['sha256'],doc['bytes'],detail['actors'],len(detail['links']),south.mem(),flush=True)
    if not o.out:return
    o.out.mkdir()
    south.setup(sc,o.width,o.samples,o.threads,sc.view_settings.exposure)
    if o.isolate:
        # Small preview only. Preserve the real world and direct light,
        # but omit the rest of the facade and garden. Other images always
        # render the whole reference scene.
        if doc['campus']:raise ValueError('Use the full campus for confirmation')
        tower.instance_collection=one(tower.instance_collection.children,TITLE)
        for item in sc.objects:
            if item!=tower and item.instance_collection:item.hide_render=True
    if o.aim:
        if doc['campus']:raise ValueError('Use a new shot on the full site')
        sun=sc.objects['VI | Late sun']
        vec=Matrix.Rotation(die.ANGLE,3,'Z')@Vector(o.aim)
        sun.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
    plates=[]
    for key in o.names:
        frame=detail['cameras'][key]['frame']
        sc.frame_set(frame)
        if sc.camera['gulou_plate']!=key:raise ValueError('Wrong shot')
        shot=o.out/(key+'.jpg')
        sc.render.filepath=str(shot)
        bpy.ops.render.render(write_still=True)
        plates.append(dict(key=key,frame=frame,sha256=sha(shot),bytes=shot.stat().st_size))
        print('Proof',key,south.mem(),flush=True)
    save_json(o.out/'proof.json',dict(sha256=doc['sha256'],isolated=o.isolate,width=o.width,
              samples=o.samples,override=o.aim,plates=plates))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=lambda k:Path(k).absolute())
    p.add_argument('--make',action='store_true')
    p.add_argument('--campus',type=lambda k:Path(k).absolute(),help='Link a verified corner into a fresh copy of Atelier')
    p.add_argument('--out',type=lambda k:Path(k).absolute())
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--names',nargs='+',default=['date','portrait','ground','return','passage'])
    p.add_argument('--isolate',action='store_true')
    p.add_argument('--aim',nargs=3,type=float)
    o=p.parse_args()
    if o.file.suffix!='.blend' or o.width%64 or (o.campus and o.file.parent!=o.campus.parent):
        p.error('Adjacent libraries, new destination, width divisible by 64')
    if o.make:
        if o.out or any(o.file.with_suffix(k).exists() for k in ['.blend','.joint.json','.corner.json']):
            raise ValueError('Choose new edition')
        build(o)
    else:confirm(o)
