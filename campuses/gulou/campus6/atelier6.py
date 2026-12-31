"""Place the calibrated finishes onto linked Gulou geometry, in metres.

Build from the checked, paint-corrected Grounded scene. The saved project
requires the original geometry libraries and Gulou-Finishes.blend. There is
no run-time Python, auto-execute text, driver or network dependency.
"""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bindery6 as studio
import finishlist6 as table
import groundedit6 as gate
from emulsion6 import fresh_uv
from rig6 import saved_view

STOCK='Gulou-Finishes.blend'
GROUNDED='Gulou-Grounded.blend'
STEM='gulou_bld_north_shoots_06'
LAMINA='gulou_bld_north_lamina_06'
SHOTS='sprig star north gate museum timber east tiles hall foyer date threshold corridor reading'.split()
sha=gate.sha


def read(p):
    return json.loads(p.read_bytes())


def bank(folder):
    path=folder/STOCK
    receipt=read(path.with_suffix('.bindery.json'))
    if sha(path)!=receipt['sha256']:raise ValueError('Different finish studio')
    with bpy.data.libraries.load(str(path),link=True) as (src,ref):
        if not set(receipt['groups'])<=set(src.node_groups):raise ValueError(src.node_groups)
        ref.node_groups=receipt['groups']
    groups={n['gulou_finish']:n for n in ref.node_groups}
    if set(groups)!=set(studio.RECIPES):raise ValueError('Missing surface groups')
    lib=groups['blade'].library
    lib.filepath='//'+path.name
    return groups


def tuned(group):
    # A new leaf mesh has five concentric rings. Its veins begin further
    # up the chart than the old fans. Match the central rib and tip using
    # the continuous mapping of patina6.hpp, before the eight-way atlas.
    b=studio.Tree.__new__(studio.Tree)
    b.t=group.copy();b.tag='blade'
    b.t.name='G06_surf_blade_scalloped'
    b.t['gulou_chart']='centre + 5 rings'
    b.t.use_fake_user=False
    uv,=[n for n in b.t.nodes if n.type=='UVMAP']
    edge,=list(uv.outputs[0].links)
    dest=edge.to_socket
    b.t.links.remove(edge)
    u,v,_=b.split(uv.outputs[0])
    op=b.math
    dx=op('SUBTRACT',op('MULTIPLY',u,2.4),1.2)
    dy=op('SUBTRACT',1.558,op('MULTIPLY',v,2.4))
    x=op('ADD',.5,op('MULTIPLY',op('SUBTRACT',u,.5),1.071))
    k=op('ADD',.53,op('MULTIPLY',.879,op('GREATER_THAN',dy,0)))
    y=op('SUBTRACT',1.984,op('ADD',op('MULTIPLY',dy,k),
                              op('MULTIPLY',.195,op('MULTIPLY',dx,dx))))
    y=op('MINIMUM',.991,op('MAXIMUM',.009,op('DIVIDE',y,2.4)))
    x=op('MINIMUM',.991,op('MAXIMUM',.009,x))
    b.plug(b.combine(x,y),dest);b.layout()
    return b.t


def add_shoot_chart(obj):
    # This is the sole additional mesh copy. The other eight meshes
    # already have UV coordinates, including the five-ring leaf.
    src=obj.data
    if 'Blade' in src.uv_layers:return
    m=src.copy()
    leaves=np.asarray(['heritage06_leaf_' in mat.name and 'vein' not in mat.name
                       for mat in m.materials],dtype=bool)
    if not np.any(leaves):raise ValueError('Blade slots')
    # Branches and vein strips include quads. Use Blender's evaluated
    # triangle indices for the same fans as the camera export, then
    # assign the result to the original (non-triangulated) face corners.
    m.calc_loop_triangles()
    ids=np.empty(len(m.loops),'i')
    tris=np.empty((len(m.loop_triangles),3),'i')
    slots=np.empty(len(m.loop_triangles),'i')
    m.loops.foreach_get('vertex_index',ids)
    m.loop_triangles.foreach_get('vertices',tris.ravel())
    m.loop_triangles.foreach_get('material_index',slots)
    uv=fresh_uv(tris,len(m.vertices),slots,leaves)
    if (np.max(uv)>1.001 or not np.isfinite(uv).all()
        or (uv[tris[leaves[slots]]]<0).any()):
        raise ValueError('Bad shoot coordinates')
    print('Blade chart',m.name,len(m.vertices),len(tris),len(np.unique(tris[leaves[slots],0])),flush=True)
    layer=m.uv_layers.new(name='Blade',do_init=False)
    layer.data.foreach_set('uv',np.maximum(0,uv[ids]).ravel())
    m.update();obj.data=m
    m['gulou_chart_from']=src.name


class Painter:
    def __init__(self,folder,parts,exclude=()):
        self.groups=bank(folder)
        self.special=tuned(self.groups['blade'])
        self.cache={}
        self.objects={}
        self.collections={}
        self.tags={}
        self.traces=Counter()
        self.missing=set()
        self.locked=set()
        self.exclude=set(exclude)
        for row in table.classes(parts):
            old=self.tags.setdefault(row['label'],row['finish'])
            if old!=row['finish']:raise ValueError('Ambiguous surface name '+row['label'])

    def recipe(self,old,src):
        # Keep projections, lights, glass transmission, flower highlights,
        # thin branches and all unregistered materials unchanged.
        if not old:return
        tag=self.tags.get(old.name)
        if not tag:self.missing.add(old.name)
        if tag not in self.groups:return
        if old.diffuse_color[3]<.996:return
        chart=src.data.name in {STEM,LAMINA}
        if tag=='blade' and src.data.name!=STEM and 'Blade' not in src.data.uv_layers:return
        inside=table.interior(src.name+'_'+src.data.name)
        if tag not in ('lime','stone','wood','masonry','fired'):inside=False
        profile=(old,tag,inside,chart and tag=='blade')
        if profile in self.cache:return self.cache[profile]
        group=self.special if profile[3] else self.groups[tag]
        m=studio.plug_material('VI | '+old.name[:53],group,old.diffuse_color[:3],old)
        m['gulou_from_file']=Path(old.library.filepath).name if old.library else 'local'
        m['gulou_sheltered']=inside
        m['gulou_chart']='scalloped' if profile[3] else 'original'
        node,=[a for a in m.node_tree.nodes if a.type=='GROUP']
        if inside:
            node.inputs['Grain'].default_value*=.57
            node.inputs['Relief'].default_value*=.66
        if tag=='stripe' or old.name.endswith('apron_wet_04'):
            node.inputs['Varnish'].default_value=.137
        if tag=='wood' and ('vermilion' in old.name or 'teal' in old.name):
            node.inputs['Grain'].default_value=.39
        self.cache[profile]=m
        return m

    def object(self,src):
        if src in self.objects:return self.objects[src]
        inst=src.instance_collection
        actions=[]
        if src.type=='MESH':
            for i,k in enumerate(src.material_slots):
                m=self.recipe(k.material,src)
                if m is not None:actions.append((i,m))
        prototype=self.collection(inst) if inst else None
        if not actions and prototype==inst:
            self.objects[src]=src
            return src
        # The linked geometry is immutable. A local object contributes
        # only its material slots and a pointer to the same mesh.
        ob=src.copy() if src.library else src
        self.objects[src]=ob
        ob['gulou_link_origin']=src.name
        if src.data and src.data.name==STEM:add_shoot_chart(ob)
        for i,m in actions:
            slot=ob.material_slots[i]
            slot.link='OBJECT'
            slot.material=m
            if slot.link!='OBJECT' or slot.material!=m:raise ValueError('Slot '+src.name)
            self.traces[m['gulou_finish']]+=1
        if prototype and prototype!=inst:ob.instance_collection=prototype
        return ob

    def collection(self,src,root=False):
        if src in self.exclude:return src
        if not root and src in self.collections:return self.collections[src]
        if src in self.locked:raise ValueError('Cyclic collection')
        self.locked.add(src)
        changed=[];children=[]
        for child in list(src.children):
            new=self.collection(child)
            if new!=child:children.append((child,new))
        for obj in list(src.objects):
            ob=self.object(obj)
            if ob!=obj:changed.append((obj,ob))
        self.locked.remove(src)
        out=src
        if children or changed:
            if not root and src.library:out=src.copy()
            for a,b in children:
                out.children.unlink(a);out.children.link(b)
            for a,b in changed:
                out.objects.unlink(a);out.objects.link(b)
        if not root:self.collections[src]=out
        return out

    def apply(self,sc):
        self.collection(sc.collection,root=True)
        for src,obj in self.objects.items():
            if obj.parent and obj.parent in self.objects and self.objects[obj.parent]!=obj.parent:
                if obj.library:raise ValueError('Parent of unedited linked object '+obj.name)
                obj.parent=self.objects[obj.parent]
        bpy.context.view_layer.update()
        if set(self.traces)!=set(self.groups):
            raise ValueError(('Incomplete shader set',self.traces))
        print('Applied',self.traces,'unique finishes',len(self.cache),
              'unregistered names',len(self.missing),sorted(self.missing)[:8],flush=True)
        return dict(slots=dict(self.traces),materials=len(self.cache),
                    collection_copies=sum(k!=v for k,v in self.collections.items()),
                    object_copies=sum(k!=v for k,v in self.objects.items()),
                    unknown=sorted(self.missing))


def views(sc,book):
    if [r['key'] for r in book['plates']]!=SHOTS:raise ValueError('Use the fourteen-camera study')
    group=bpy.data.collections.new('VI | 材质观察机位')
    sc.collection.children.link(group)
    sc.timeline_markers.clear()
    sc.name='Gulou VI | 砖石与叶脉'
    sc.frame_start=1;sc.frame_end=len(SHOTS);sc.frame_step=1
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=48
    sc.cycles.preview_samples=8
    sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.use_camera_cull=False
    sc.cycles.transparent_max_bounces=8
    sc.cycles.max_bounces=5
    sc.render.resolution_x=2048;sc.render.resolution_y=864;sc.render.resolution_percentage=100
    sc.render.pixel_aspect_x=1;sc.render.pixel_aspect_y=1
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='16'
    sc.render.filepath='//Atelier/VI_'
    sc.render.use_overwrite=False
    sc.render.use_motion_blur=False
    sc.render.use_persistent_data=False
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
    for i,r in enumerate(book['plates'],1):
        x,y,z,yaw,pitch,lens,focus,stop=r['lens']
        label='%02d | %s'%(i,r['title'])
        d=bpy.data.cameras.new(label)
        d.lens=lens
        d.sensor_width=36;d.sensor_fit='HORIZONTAL'
        d.clip_start=.032;d.clip_end=4700
        d.dof.use_dof=True
        d.dof.focus_distance=focus
        d.dof.aperture_fstop=stop
        d.passepartout_alpha=1.
        d.display_size=.16
        ob=bpy.data.objects.new(label,d)
        group.objects.link(ob)
        ob.location=(x,y,z)
        ob.rotation_euler=(math.radians(90+pitch),0.,math.radians(yaw))
        ob['gulou_negative_frame']=r['frame']
        ob['gulou_plate']=r['key']
        marker=sc.timeline_markers.new(label,frame=i);marker.camera=ob
        if i==1:sc.camera=ob
    sc.frame_set(1);sc['gulou_camera_sha256']=book['camera']
    saved_view(sc)


def camera_check(sc,book):
    if (len(sc.timeline_markers)!=14 or sc.frame_start!=1 or sc.frame_end!=14 or
        (sc.render.resolution_x,sc.render.resolution_y)!=(2048,864) or
        sc['gulou_camera_sha256']!=book['camera']):raise ValueError('Camera list')
    error=np.zeros(5)
    for i,r in enumerate(book['plates'],1):
        sc.frame_set(i);c=sc.camera
        if c.get('gulou_plate')!=r['key'] or c.get('gulou_negative_frame')!=r['frame']:
            raise ValueError(('Wrong camera',i,c.name))
        p=r['lens'];yaw,pitch=map(math.radians,p[3:5])
        forward=Vector((-math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
        world=c.matrix_world
        delta=[(world.translation-Vector(p[:3])).length,
               (world.to_quaternion()@Vector((0,0,-1))-forward).length,
               abs(c.data.lens-p[5]),abs(c.data.dof.focus_distance-p[6]),
               abs(c.data.dof.aperture_fstop-p[7])]
        error=np.maximum(error,delta)
    sc.frame_set(1)
    if np.any(error>[.00015,.00001,.00005,.0001,.0001]):raise ValueError(error)
    return error.tolist()


def validate(sc,folder,book,stats,verify_cameras=camera_check):
    refs={}
    for lib in bpy.data.libraries:
        p=folder/Path(lib.filepath).name
        if (lib.is_missing or not gate.in_folder(lib,p) or not p.is_file()
            or p.name in refs):raise ValueError(('Broken library',lib.filepath))
        refs[p.name]=p.stat().st_size
    receipt=read((folder/STOCK).with_suffix('.bindery.json'))
    if (STOCK not in refs or len(refs)!=12 or sc.library or sc.get('edition')!='campus-06'
        or len(bpy.data.scenes)!=1 or sha(folder/STOCK)!=receipt['sha256']
        or any(t.use_module for t in bpy.data.texts)):raise ValueError(('Dependencies',refs))
    for seq in [bpy.data.objects,bpy.data.meshes,bpy.data.collections,bpy.data.images,
                bpy.data.node_groups,bpy.data.materials]:
        if any(a.is_missing for a in seq):raise ValueError('Broken links')
    hashes={}
    for im in bpy.data.images:
        if not im.get('gulou_source_sha256'):continue
        if not im.packed_file:raise ValueError('Unpacked image')
        hashes[im.name]=hashlib.sha256(im.packed_file.data).hexdigest()
    if hashes!=receipt['sources']:raise ValueError(('Changed image library',len(hashes)))
    objects=set()
    sites=set()
    def visit(col):
        if col in sites:return
        sites.add(col)
        for child in col.children:visit(child)
        for ob in col.objects:
            objects.add(ob)
            if ob.instance_collection:visit(ob.instance_collection)
    visit(sc.collection)
    slots=Counter();materials=set();models=set()
    for obj in objects:
        if obj.type!='MESH':continue
        for slot in obj.material_slots:
            m=slot.material
            if not m or not m.get('gulou_finish'):continue
            key=m['gulou_finish']
            if slot.link!='OBJECT' or obj.library or m.library:raise ValueError(('Not local',obj.name))
            if key=='blade' and 'Blade' not in obj.data.uv_layers:raise ValueError(('UV',obj.name))
            slots[key]+=1
            if m not in materials:
                group,=[n for n in m.node_tree.nodes if n.type=='GROUP']
                if (not group.node_tree or group.node_tree.get('gulou_finish')!=key
                    or not group.outputs[0].is_linked or any(not a.is_valid for a in group.node_tree.links)):
                    raise ValueError(('Shader',m.name))
            materials.add(m);models.add(obj)
    if (dict(slots)!=stats['slots'] or len(materials)!=stats['materials']
        or set(slots)!=set(studio.RECIPES)):raise ValueError(('Binding',slots,stats['slots']))
    counts=gate.survey(sc,True)
    return dict(libraries=refs,slots=dict(slots),local_materials=len(materials),models=len(models),
                objects=len(objects),packed=len(hashes),gate=counts,camera_error=verify_cameras(sc,book))


def open_check(dest,book):
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    summary=json.loads(sc['gulou_finish_log'])
    checks=validate(sc,dest.parent,book,summary)
    return dict(file=dest.name,sha256=sha(dest),bytes=dest.stat().st_size,version=bpy.app.version_string,
                source=sc['gulou_ground_sha256'],parts=sc['gulou_parts_sha256'],
                audit=checks,bindings=summary,camera=book['camera'])


def make(dest,parts,book,defer=False):
    folder=dest.parent
    prior=folder/GROUNDED
    proof=read(prior.with_suffix('.ground.json'))
    if (proof['sha256']!=sha(prior) or proof['markers'] or
        sha(folder/'campus.blend')!=gate.EXPECTED['campus.blend']):
        raise ValueError('Use the checked static Grounded scene and the original libraries')
    bpy.ops.wm.open_mainfile(filepath=str(prior),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    gate.check_libraries(sc,folder)
    before=gate.survey(sc,True)
    print('Opening scene',len(sc.objects),'objects',flush=True)
    stats=Painter(folder,parts).apply(sc)
    after=gate.survey(sc,True)
    if after!=before:raise ValueError(('Geometry or object count changed',before,after))
    sc['gulou_finish_log']=json.dumps(stats,ensure_ascii=False)
    sc['gulou_ground_sha256']=proof['sha256']
    sc['gulou_parts_sha256']=sha(parts)
    views(sc,book)
    msg=bpy.data.texts.new('00 | 砖石与叶脉')
    msg.write('南京大学鼓楼校区 · 材质工作台\n\n'
        '帧 1–14 按《砖石与叶脉》的顺序切换十四个独立视点。不是连续漫游。\n'
        '视点、焦距与对焦距离取自底片。Cycles 使用本文件里的灯光，和摄影版的着色不同。\n'
        '以米为单位，Z 向上。基准点和已调低的校门地面标线保留。\n'
        '在材质属性中寻找 VI | 开头的材质。修改节点组输入可同时调整共用这个材质的对象。\n'
        '若只需改变一个对象，先复制它的材质。大部分网格仍链接到原来的建筑库中。\n'
        '材质按对象覆盖。切换材质槽到数据可找回原材质。保留原文件并另存。\n'
        '请把本文件、Gulou-Finishes.blend 和基础包中的校园库放在同一目录。\n'
        '纹理参考 Poly Haven CC0 和原创叶片纹理。材料磨损、室内陈设与天光均为推定。\n'
        '底图 © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright\n')
    bpy.context.preferences.filepaths.save_version=0
    print('Writing material edition',len(sc.objects),'objects',flush=True)
    for lib in bpy.data.libraries:
        if not gate.in_folder(lib,folder/Path(lib.filepath).name):raise ValueError(lib.filepath)
        lib.filepath='//'+Path(lib.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    with dest.with_suffix('.binding.json').open('x') as f:
        json.dump(dict(sha256=sha(dest),bindings=stats,parts=sha(parts),source=proof['sha256'],
            camera=book['camera']),f,ensure_ascii=False,indent=2,allow_nan=False)
    if not defer:return certify(dest,book)


def certify(dest,book):
    record=read(dest.with_suffix('.binding.json'))
    report=open_check(dest,book)
    if any(report[k]!=v for k,v in record.items()):raise ValueError('Updated bindings')
    with dest.with_suffix('.atelier.json').open('x') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path)
    p.add_argument('study',type=Path,help='Surface.json or Gulou-Surface.json')
    p.add_argument('--new',type=Path,metavar='SURVEY.PARTS.JSON')
    p.add_argument('--defer',action='store_true',help='With --new, stop before reopening')
    p.add_argument('--certify',action='store_true',help='Reopen a deferred write')
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    name=o.dest.resolve()
    record=name.with_suffix('.atelier.json')
    if name.suffix!='.blend':raise ValueError('New .blend in the library folder')
    source=read(o.study)
    if o.defer and not o.new or o.certify and o.new:p.error('Use --new with --defer or --certify alone')
    if o.new:
        if name.exists() or record.exists() or name.with_suffix('.binding.json').exists():
            raise FileExistsError(name)
        report=make(name,o.new,source,o.defer)
        if o.defer:
            print('Written, pending --certify',name.name)
            sys.exit(0)
    elif o.certify:
        if record.exists():raise FileExistsError(record)
        report=certify(name,source)
    else:
        report=open_check(name,source)
        if read(record)!=report:raise ValueError('New results on reopening')
    print('Checked',report['file'],report['sha256'],report['bytes'],
        report['audit']['models'],report['audit']['local_materials'],report['audit']['camera_error'])
