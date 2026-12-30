"""Reversible, hinged glass doors for the eastern exterior negative.

Only the chosen instance of the eastern block is exchanged. A local copy
of its collection retains references to the remaining linked objects.
No driver or script is needed to reopen the new file or to turn the pivots.
"""
from pathlib import Path
import json,sys,math
import bpy
from mathutils import Matrix,Vector
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from summeredit6 import make,create
from arts6 import SITE,NAMES,AXIS
from rig6 import book,rd

PANEL='gulou_bld_east_glass_06'
WING='Arts | East building'
JOINT={'Left':-1,'Right':1}


def local_instance(scene,info):
    old=scene.objects[SITE]
    ref=old.instance_collection
    if not ref or old.parent or len(ref.children):raise ValueError('East source collection')
    if np.max(abs(np.array(old.matrix_world)[:3]-info['ref']))>.00002:
        raise ValueError('East frame')
    expected={ob.as_pointer() for ob in scene.objects if ob!=old}
    group=ref.copy()
    group.name='Arts | Linked envelope'
    disabled=info['originals']
    for v in disabled:
        target=group.objects[v]
        if target!=ref.objects[v] or target.type!='MESH':raise ValueError(v)
        group.objects.unlink(target)
    if {ob.name for ob in group.objects}!={ob.name for ob in ref.objects}-set(disabled):
        raise ValueError('Collection copy')
    obj=old.copy()
    obj.name=WING
    obj['prior_name']=SITE
    obj['kept_links']=len(group.objects)
    obj.instance_collection=group
    def detach(c):
        if c.objects.get(SITE)==old:
            c.objects.unlink(old)
            c.objects.link(obj)
            return
        child,=[v for v in c.children if v.all_objects.get(SITE)==old]
        local=child.copy()
        c.children.unlink(child)
        c.children.link(local)
        detach(local)
    detach(scene.collection)
    if {ob.as_pointer() for ob in scene.objects if ob!=obj}!=expected:raise ValueError('Unrelated change')
    if not all(v in ref.objects for v in disabled) or old.instance_collection!=ref:
        raise ValueError('Original changed')
    return obj


def materials(layer):
    for row in layer.palette:
        mat=bpy.data.materials[row['label']]
        tree=mat.node_tree
        node=tree.nodes['Principled BSDF']
        inputs=node.inputs
        m=row['mode']
        if m in (19,45):
            inputs['Transmission Weight'].default_value=1.
            inputs['IOR'].default_value=1.51
            inputs['Roughness'].default_value=.031
            inputs['Base Color'].default_value=(.951,.967,.966,1.)
        if m==46:
            # Both local transfer meshes share the building frame.
            # Local -Y is the horizontal direction across the entrance.
            uv=tree.nodes.new('ShaderNodeTexCoord')
            xyz=tree.nodes.new('ShaderNodeSeparateXYZ')
            curve=tree.nodes.new('ShaderNodeMapRange')
            curve.inputs['From Min'].default_value=-1.
            curve.inputs['From Max'].default_value=1.
            gradient=tree.nodes.new('ShaderNodeValToRGB')
            gradient.color_ramp.interpolation='EASE'
            gradient.color_ramp.elements[0].color=(.044,.013,.126,1.)
            gradient.color_ramp.elements[1].color=(.189,.027,.038,1.)
            tree.links.new(uv.outputs['Object'],xyz.inputs['Vector'])
            tree.links.new(xyz.outputs['Y'],curve.inputs['Value'])
            tree.links.new(curve.outputs['Result'],gradient.inputs['Fac'])
            tree.links.new(gradient.outputs['Color'],inputs['Base Color'])
            for n,x in zip((uv,xyz,curve,gradient),(-1310,-1090,-888,-613)):
                n.location=(x,74)
            inputs['Coat Weight'].default_value=.122
            inputs['Roughness'].default_value=.48
        elif m in (47,49):
            inputs['Metallic'].default_value=.79 if m==47 else .37
            inputs['Roughness'].default_value=.264
        elif m==48:inputs['Roughness'].default_value=.49
        elif m==2:
            inputs['Metallic'].default_value=.29
            inputs['Roughness'].default_value=.164


def build(scene,layer,seal):
    spec=rd(layer.src/'arts.json')
    wing=local_instance(scene,spec)
    wing['overlay']=seal
    subset=book(scene,'08 | A10671 · 东大楼玻璃门')
    root=make(subset,layer,spec,PANEL)
    root['source']='A10671 / EA01. Closed photographic state. Pivots open inwards to 86 degrees.'
    root['overlay']=seal
    for tag,side in JOINT.items():
        pivot=create(subset,'Arts | '+tag+' hinge')
        ref=np.array(spec['ref'])
        pivot.location=ref@np.array([AXIS,-.955*side,0,1.])
        pivot.empty_display_type='ARROWS'
        pivot.empty_display_size=.175
        pivot.parent=root
        pivot.lock_location=(True,True,True)
        pivot.lock_rotation=(True,True,False)
        pivot['open_z_degrees']=-86.*side
        prefix='Arts | '+tag+' '
        for (name,_,k),m in zip(layer.objects,layer.instances):
            if name.startswith(prefix):
                piece=scene.objects[name]
                piece.parent=pivot
                piece.matrix_parent_inverse=Matrix.Translation(-pivot.location)@Matrix(np.vstack([m,[0,0,0,1]]))
    materials(layer)
    scene['arts']=seal


def verify(scene,layer,seal):
    root=scene.objects[PANEL]
    wing=scene.objects[WING]
    entry=wing.instance_collection
    if (wing['overlay']!=seal or root['overlay']!=seal or scene['arts']!=seal or
        wing['prior_name']!=SITE or scene.objects.get(SITE) or entry.library or
        len(entry.objects)!=wing['kept_links'] or
        any('gulou_bld_east_'+k in entry.objects for k in NAMES)):
        raise ValueError('Arts portal')
    pivots=[scene.objects['Arts | '+s+' hinge'] for s in JOINT]
    for p,side in zip(pivots,JOINT.values()):
        if (p.parent!=root or len(p.children)!=3 or p['open_z_degrees']!=-86.*side
            or abs(p.rotation_euler.z)>1.e-7):raise ValueError('Door joints')
    keys={m['label']:i for i,m in enumerate(layer.palette)}
    error=0.
    for (name,_,j),mat in zip(layer.objects,layer.instances):
        xyz,f,c=layer.geo[j]
        ob=scene.objects[name]
        value=np.array(ob.matrix_world)[:3]
        error=max(error,abs(mat-value).max())
        mesh=ob.data
        if (mesh.name!=layer.parts[j]['name'] or len(mesh.vertices)!=len(xyz)
                or len(mesh.polygons)!=len(f)):raise ValueError(name)
        pos=np.empty_like(xyz);corners=np.empty(f.shape,'i')
        mesh.vertices.foreach_get('co',pos.ravel());mesh.loops.foreach_get('vertex_index',corners.ravel())
        idx=np.empty(len(f),'i')
        mesh.polygons.foreach_get('material_index',idx)
        if (not np.array_equal(f,corners) or not np.array_equal(pos,xyz) or
            not np.array_equal(np.array([keys[m.name] for m in mesh.materials])[idx],c)):
            raise ValueError(('Glass or signage',name))
    if error>.00003:raise ValueError(('Door frame',error))
    # Exercise both handles in a temporary state, then restore the closed set.
    max_error=0.
    neighbours=[list(p.children) for p in pivots]
    world={q:np.array(q.matrix_world) for doors in neighbours for q in doors}
    try:
        for f in [.25,.50,.75,1.]:
            for p in pivots:p.rotation_euler.z=math.radians(f*p['open_z_degrees'])
            bpy.context.view_layer.update()
            for p,items in zip(pivots,neighbours):
                angle=p.rotation_euler.z
                r=np.array([[math.cos(angle),-math.sin(angle),0.],[math.sin(angle),math.cos(angle),0.],[0.,0.,1.]])
                origin=np.array(p.location)
                for ob in items:
                    v=np.array(ob.matrix_world)
                    prior=world[ob]
                    delta=abs(r@prior[:3,:3]-v[:3,:3]).max()
                    gap=np.linalg.norm(origin+r@(prior[:3,3]-origin)-v[:3,3])
                    if delta>.00001:raise ValueError('Hinge rotation')
                    max_error=max(float(gap),max_error)
    finally:
        for p in pivots:p.rotation_euler.z=0
        bpy.context.view_layer.update()
    if max_error>.000032:raise ValueError(('Hinge position',max_error))
    if any(abs(world[q]-np.array(q.matrix_world)).max()>.00001 for q in world):
        raise ValueError('Door failed to close')
    return dict(sha256=seal,links=wing['kept_links'],joints=len(pivots),objects=len(layer.objects),
                faces=sum(len(f) for _,f,_ in layer.geo),error=float(error),turn_mm=max_error*1000,
                readings=rd(layer.src/'arts.json')['caption'])


def study(o):
    from develop6 import arts
    from geometry6 import Stage
    from rig6 import saved_view,cameras,setup,sha
    from gardenedit6 import illumination,CREDIT
    file=o.out.resolve()
    meta=file.with_suffix('.audit.json')
    if file.suffix!='.blend' or file.exists() or meta.exists():raise FileExistsError(file)
    if o.proof and o.proof.exists():raise FileExistsError(o.proof)
    base=file.parent
    link=base/'east.blend'
    key,=[x[:64] for x in (base/'SHA256SUMS.txt').read_text().splitlines() if x[66:]==link.name]
    if sha(link)!=key:raise ValueError('Use east.blend from the verified kit')
    data=base/'数据'
    route=rd(data/'edit.json')
    swept=rd(data/'sweep.json')
    track=sha(data/'camera.txt')
    if route['hash']!=track or swept['poses_sha256']!=track or swept['failures']:raise ValueError('Route')
    seal=arts(o.layer,swept['geometry_sha256'],track)
    layer=Stage(o.layer)
    spec=rd(o.layer/'arts.json')
    shots=[q for q in route['shots'] if q['name'] in spec['shot']]
    if [(q['first'],q['stop']) for q in shots]!=[(3234,3336),(3336,3414)]:
        raise ValueError('Changed cut')
    rows=np.loadtxt(data/'camera.txt')[3234:3414]
    cut=dict(frames=180,hash=track,fps=24,shots=[dict(q,first=q['first']-3234,stop=q['stop']-3234)
                                                for q in shots])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    with bpy.data.libraries.load(str(link),link=True) as (origin,target):
        target.collections=['Asset east']
    col,=target.collections
    if not col:raise ValueError('Asset east missing')
    group=book(scene,'00 | 东大楼')
    original=create(group,SITE)
    original.instance_type='COLLECTION'
    original.instance_collection=col
    original.matrix_world=Matrix(np.vstack([spec['ref'],[0,0,0,1]]))
    bpy.context.view_layer.update()
    build(scene,layer,seal)
    setup(scene,cut)
    scene.name='Gulou VI | Arts'
    scene['frame_origin']='1 → 3234, 103 → 3336, 142 → 3375, 180 → 3413'
    scene.render.filepath='//proof/arts_'
    cameras(scene,cut,rows)
    illumination(scene)
    scene.frame_set(142)
    saved_view(scene)
    intro=bpy.data.texts.new('说明 · 东大楼.txt')
    intro.write('东大楼 · 第六稿\n\n与解压后的 east.blend 放在同一目录。第 1 到 180 帧对应正片第 34、35 镜。\n'
                '08 集合中可以编辑玻璃门、拉手和饰带。绕世界 Z 轴旋转 Left hinge 86°、Right hinge −86° 可以打开内门。\n'
                '复拍的关门状态及底纹根据档案馆照片估计，文字参考南京大学简介。各时代的门贴已有变化。\n'
                '这是单楼检查文件，未设四周校园，反射、光照和成片有差别。\n\n'+CREDIT)
    lib,=list(bpy.data.libraries)
    lib.filepath='//east.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(file),copy=True,relative_remap=False,compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if (len(bpy.data.libraries)!=1 or bpy.data.libraries[0].filepath!='//east.blend' or
        sha(link)!=key or len(scene.timeline_markers)!=2 or scene.frame_end!=180 or
        scene.frame_start!=1 or scene.render.fps!=24):raise ValueError('Reopen')
    report=verify(scene,layer,seal)
    worst=0.
    for i,row in enumerate(rows,1):
        scene.frame_set(i)
        a=scene.camera
        if a['first']!=(1 if i<=102 else 103):raise ValueError(('Active camera',i))
        view=Vector((-math.sin(math.radians(row[3]))*math.cos(math.radians(row[4])),
                     math.cos(math.radians(row[3]))*math.cos(math.radians(row[4])),math.sin(math.radians(row[4]))))
        params=np.array([a.data.lens,a.data.dof.focus_distance,a.data.dof.aperture_fstop])
        worst=max(worst,(a.matrix_world.translation-Vector(row[:3])).length,
                  ((a.matrix_world.to_3x3()@Vector((0.,0.,-1.)))-view).length,max(abs(params-row[5:8])))
    if worst>.00006:raise ValueError('Pose')
    report.update(max_key_error=float(worst),frames=len(rows),track=track,base=key,
                  file=file.name,file_sha256=sha(file),bytes=file.stat().st_size)
    print('Verified',report,flush=True)
    if o.proof:
        scene.frame_set(142)
        scene.render.resolution_percentage=50
        scene.render.threads_mode='FIXED'
        scene.render.threads=o.threads
        scene.render.filepath=str(o.proof.resolve())
        scene.cycles.samples=8
        bpy.ops.render.render(write_still=True)
        report['proof']=sha(o.proof)
    with meta.open('x') as f:json.dump(report,f,ensure_ascii=False,allow_nan=False,indent=2)


if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('layer',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('--proof',type=Path)
    a.add_argument('--threads',type=int,default=1)
    study(a.parse_args())
