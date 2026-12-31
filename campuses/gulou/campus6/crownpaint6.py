"""Lay the roof finishes over the registered Gulou-Corner assembly.

This is a derivative project. It never edits a linked file or saves a
cull. The optional A/B cut contains only the gable and the tower roof.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corner6 as joint
import kiln6
import laps6
import screenfit6 as seat
from stoneplate6 import sha,save_json
from portico6 import setup,mem
from rig6 import saved_view

BASE='Gulou-Corner'
ROOF='gulou_bld_north_01_towerroof_'
HIGH='gulou_bld_north_high_06'
FACE=ROOF+'s_red'
VIEWS=[
  ('gable','彩屏',(1.217,-35.471,31.064),(.058,-9.59,28.612),49.,7.1),
  ('fold','折面',(-2.69,-12.09,28.18),(-.488,-9.636,28.046),77.,7.1),
  ('cap','瓦当',(2.976,-11.827,28.15),(1.481,-9.8,28.26),73.,8.5),
  ('courses','瓦垄',(-5.67,-14.43,26.98),(-2.197,-12.517,25.96),62.,7.1),
  ('spirelet','脊饰',(3.861,-12.802,32.679),(.692,-8.907,30.439),60.,9.5)]
LIGHT='VI | Late sun'


def member(name):
    return name.startswith(ROOF) or name==HIGH


def geometry(ob,pose=None):
    data=ob.data
    h=hashlib.sha256()
    for items,key,dtype,n in [(data.vertices,'co','<f4',3),(data.loops,'vertex_index','<u4',1),
                              (data.polygons,'loop_total','<i4',1),(data.polygons,'material_index','<i4',1)]:
        a=np.empty(n*len(items),dtype)
        items.foreach_get(key,a)
        h.update(a)
    h.update(np.ascontiguousarray(ob.matrix_world if pose is None else pose,dtype='<f4'))
    return h.hexdigest()


def distance(mesh,write):
    """Corner attributes give metric distances, not UV or mesh-sized masks.

    Across each triangular facet, affine interpolation of one nonzero
    altitude per coordinate gives exact distances to the three edge lines.
    For the clasp, the rim is opposite vertex zero or one. A raised tip
    has even index. The opposite low tip controls its ridge distance.
    """
    if len(mesh.vertices)!=12 or len(mesh.polygons)!=20:raise ValueError('Star topology')
    field=kiln6.CREASE
    if write:
        if field in mesh.attributes:raise ValueError('Existing field')
        mesh.attributes.new(name=field,type='FLOAT_VECTOR',domain='CORNER')
    prop=mesh.attributes[field]
    if prop.domain!='CORNER' or prop.data_type!='FLOAT_VECTOR':raise ValueError('Wrong field')
    for poly in mesh.polygons:
        if len(poly.vertices)!=3:raise ValueError('Star triangle')
        got=set()
        for loop in poly.loop_indices:
            n=mesh.loops[loop].vertex_index
            v=mesh.vertices[n].co
            a,b=[mesh.vertices[j].co for j in poly.vertices if j!=n]
            val=(a-v).cross(b-v).length/(a-b).length
            channel=0 if n<2 else (2 if n%2==0 else 1)
            expected=Vector((0.,0.,0.))
            expected[channel]=val
            if write:prop.data[loop].vector=expected
            if val<.03 or (prop.data[loop].vector-expected).length>1.e-6:
                raise ValueError('Projection of folded edge')
            got.add(channel)
        if len(got)!=3:raise ValueError('Seams')
    return len(prop.data)


def camera(sc,north):
    start=sc.frame_end+1
    col=bpy.data.collections.new('VI | 塔顶镜头')
    sc.collection.children.link(col)
    for j,(key,label,p,q,f,stop) in enumerate(VIEWS,start):
        name='Roof | %02d · %s'%(j,label)
        d=bpy.data.cameras.new(name)
        ob=bpy.data.objects.new(name,d)
        col.objects.link(ob)
        d.sensor_fit='HORIZONTAL';d.sensor_width=36.
        a=north@Vector(p);b=north@Vector(q)
        d.lens=f;d.clip_start=.015;d.clip_end=1600.
        d.dof.use_dof=True;d.dof.aperture_fstop=stop;d.dof.aperture_blades=9
        d.dof.focus_distance=(b-a).length
        d.display_size=.18
        ob.location=a
        ob.rotation_euler=(b-a).to_track_quat('-Z','Y').to_euler()
        ob['gulou_plate']=key
        ob['sw_target']=list(b)
        sc.timeline_markers.new(label,frame=j).camera=ob
    sc.frame_end=start+len(VIEWS)-1
    sc.frame_set(start)
    bpy.context.view_layer.update()


def apply(tower,advance,control=False):
    materials={}
    count={}
    roof=tower.instance_collection
    reference=seat.by_name(tower)
    def alter(col):
        swaps=[]
        for child in col.children:
            c=alter(child)
            if c!=child:swaps.append((True,child,c))
        for ob in col.objects:
            if not member(ob.name) or ob.name.endswith('_ivory'):continue
            if ob.name in count:raise ValueError('Duplicate geometry')
            copy=ob.copy()
            count[ob.name]=geometry(ob)
            copy['crown_original']=ob.name
            copy.name='Roof | '+ob.name.removeprefix('gulou_bld_north_01_')
            panel=ob.name==FACE
            if advance and ob.name in (FACE,HIGH):
                copy.data=ob.data.copy()
                seat.shim(copy,ob,seat.SHIFT)
                count[ob.name]=geometry(copy)
            if panel and not control:
                if copy.data==ob.data:copy.data=ob.data.copy()
                distance(copy.data,True)
            if not control and ob.name.rsplit('_',1)[-1] in laps6.KINDS:
                copy.data=ob.data.copy()
                test=laps6.field(copy.data,ob.matrix_world,ob.name,True)
                print('Courses',ob.name,test,flush=True)
            slots={p.material_index for p in ob.data.polygons}
            for idx in ([] if control else sorted(slots)):
                label=ob.material_slots[idx].material.name
                k=kiln6.recipe(label if panel or ob.name==HIGH else ob.name.split('towerroof')[1])
                if (k,panel) not in materials:
                    materials[k,panel]=kiln6.material(k,panel)
                dst=copy.material_slots[idx]
                dst.link='OBJECT'
                dst.material=materials[k,panel]
            swaps.append((False,ob,copy))
        if not swaps:return col
        new=col.copy()
        for flag,a,b in swaps:
            entries=new.children if flag else new.objects
            entries.unlink(a);entries.link(b)
        return new
    tower.instance_collection=alter(roof)
    tower.instance_collection.name='VI | North · Crown'
    bpy.context.view_layer.update()
    if advance:
        seat.difference(tower,reference,seat.SHIFT)
        print('Seats',seat.posts(tower,True),flush=True)
    print('Roof',len(count),len(materials),'peak',mem(),flush=True)
    return count


def check(sc,folder,tower,expected):
    inspection=joint.check(sc,folder,tower)
    meshes={}
    mats={}
    active={}
    counts={}
    firing={}
    vertices=triangles=0
    for ob in tower.instance_collection.all_objects:
        if not (key:=ob.get('crown_original')):
            if member(ob.name) and not ob.name.endswith('_ivory'):raise ValueError('Original object in derivative')
            continue
        if key in meshes:raise ValueError(key)
        meshes[key]=geometry(ob)
        vertices+=len(ob.data.vertices)
        triangles+=len(ob.data.loops)-2*len(ob.data.polygons)
        if key==FACE:counts['corners']=distance(ob.data,False)
        if key.rsplit('_',1)[-1] in laps6.KINDS:
            firing[key]=laps6.field(ob.data,ob.matrix_world,key,False)
        layer=[]
        for idx in sorted({p.material_index for p in ob.data.polygons}):
            slot=ob.material_slots[idx]
            mat=slot.material
            if slot.link!='OBJECT' or mat.library or not mat.get('crown_finish'):raise ValueError('Lost material')
            lit=mat.node_tree
            names={x.type for x in lit.nodes}
            if not {'TEX_COORD','TEX_NOISE','BUMP','BSDF_PRINCIPLED','OUTPUT_MATERIAL'}<=names:
                raise ValueError(('Missing node',mat.name))
            if bool(mat.get('seam_field'))!=(key==FACE):raise ValueError('Missing seam shading')
            mats[mat.name]=len(lit.nodes)
            layer.append(mat.name)
        active[key]=layer
    if meshes!=expected or len(meshes)!=22 or counts.get('corners')!=60:
        raise ValueError(('Surface registration',len(meshes),counts,[n for n in meshes if meshes[n]!=expected[n]]))
    if len(inspection['cameras'])!=17:raise ValueError('Expected twelve retained and five new cameras')
    if len(firing)!=8:raise ValueError('Kiln lots')
    if sc.get('standoff_mm'):
        inspection.update(stand=sc['standoff_mm'],pitch=sc['roof_pitch'],mounts=seat.posts(tower,False))
    inspection.update(nodes=sum(mats.values()),materials=mats,layers=active,courses=firing,
                      roof_vertices=vertices,roof_triangles=triangles,star_corners=counts['corners'])
    sc.frame_set(inspection['cameras']['gable']['frame'])
    bpy.context.view_layer.update()
    return inspection


def corner(folder):
    path=folder/(BASE+'.blend')
    ref=joint.source(path,'corner')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    tower=joint.one(sc.objects,joint.NORTH)
    camera(sc,tower.matrix_world)
    return ref,sc,tower


def generate(o):
    path=o.file
    folder=path.parent
    ref,sc,tower=corner(folder)
    early=ref['inspection']['cameras']
    expected=apply(tower,o.mount)
    if o.mount:
        sc['standoff_mm']=seat.SHIFT
        sc['roof_pitch']=seat.PITCH
    sc.name='Gulou VI | 北大楼 · 塔顶与勒石'
    sc.render.filepath='//Crown/view_'
    sc['crown_source']=ref['sha256']
    intro=bpy.data.texts.new('00 | 北大楼 · 塔顶')
    intro.write('南京大学 · 鼓楼校区 · 塔顶与勒石\n\n'
      '本工程保留 12 个已有机位。13–17 帧依次为彩屏、折面、瓦当、瓦垄与脊饰。\n'
      'F12 使用当前相机。更换物件材质请在 VI | North · Crown 集合内选择 Roof 开头的对象。\n'
      '材质按米计算。红星沿每个三角面的三条边传入 VI_seam_m 距离。改拓扑或缩放后需重新标定。\n'
      '参考南京大学档案馆《筑言·鼓楼》。涂层、釉料和风化均为近景推定。\n'
      '通用材质取自 Poly Haven · CC0。底图 © OpenStreetMap contributors · ODbL 1.0。\n')
    report=check(sc,folder,tower,expected)
    if o.mount:intro.write('红星与边扣向南调整 %d 毫米，绕楼体横轴转 %.2f°。五根支座为装配推定。原网格留在 Gulou-Corner。\n'%(seat.SHIFT,seat.PITCH))
    if any(report['cameras'][k]!=v for k,v in early.items()):raise ValueError('Earlier camera changed')
    saved_view(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    doc=dict(file=path.name,sha256=sha(path),bytes=path.stat().st_size,inputs={BASE:ref['sha256']},
             geometry=expected,inspection=report,omitted=ref['omitted'])
    save_json(path.with_suffix('.gable.json'),doc)
    print('Saved',doc['sha256'],doc['bytes'],report['nodes'],mem(),flush=True)


def read(o):
    path=o.file
    if o.before:
        ref,sc,tower=corner(path.parent)
        if path.name!=BASE+'.blend':raise ValueError('Choose Gulou-Corner for a control')
        if o.mount:
            apply(tower,True,control=True)
            sc['standoff_mm']=seat.SHIFT
            sc['roof_pitch']=seat.PITCH
    else:
        ref=joint.source(path,'gable')
        if sha(path.parent/(BASE+'.blend'))!=ref['inputs'][BASE]:
            raise ValueError('Wrong corner')
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        tower=joint.one(sc.objects,joint.NORTH)
        current=check(sc,path.parent,tower,ref['geometry'])
        if current!=ref['inspection']:raise ValueError('Reopen mismatch')
        rec=path.with_suffix('.crown.json')
        if not rec.exists():save_json(rec,ref)
        elif json.loads(rec.read_bytes())!=ref:raise ValueError('Stale receipt')
        print('Checked',ref['sha256'],ref['bytes'],current['roof_triangles'],mem(),flush=True)
    if not o.out:return
    o.out.mkdir()
    setup(sc,o.width,o.samples,o.threads,sc.view_settings.exposure)
    if o.roof:
        local=bpy.data.collections.new('Cut | Roof only')
        for ob in tower.instance_collection.all_objects:
            if member(ob.get('crown_original',ob.name)) or ob.name==seat.FIT:local.objects.link(ob)
        if len(local.objects)!=26+bool(sc.get('standoff_mm')):raise ValueError('Incomplete roof')
        tower.instance_collection=local
        for ob in sc.objects:
            if ob!=tower and ob.instance_collection:ob.hide_render=True
    if o.sun:
        sun=sc.objects[LIGHT]
        ray=tower.matrix_world.to_3x3()@Vector(o.sun)
        sun.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    frames={m.camera['gulou_plate']:m.frame for m in sc.timeline_markers}
    proof={}
    shape={ob.get('crown_original',ob.name):geometry(ob) for ob in tower.instance_collection.all_objects
           if member(ob.get('crown_original',ob.name)) or ob.name==seat.FIT}
    lighting={ob.name:dict(matrix=[list(r) for r in ob.matrix_world],energy=ob.data.energy,
              color=list(ob.data.color)) for ob in sc.objects if ob.type=='LIGHT'}
    for key in o.names:
        sc.frame_set(frames[key])
        cam=sc.camera
        if cam['gulou_plate']!=key:raise ValueError('Camera')
        shot=o.out/(key+'.jpg')
        sc.render.filepath=str(shot)
        bpy.ops.render.render(write_still=True)
        proof[key]=dict(sha256=sha(shot),bytes=shot.stat().st_size,lens=cam.data.lens,
                        focus=cam.data.dof.focus_distance,matrix=[list(r) for r in cam.matrix_world])
        print('Rendered',key,mem(),flush=True)
    save_json(o.out/'proof.json',dict(sha256=ref['sha256'],control=o.before,roof=o.roof,sun=o.sun,
              width=o.width,samples=o.samples,standoff=sc.get('standoff_mm',0),
              pitch=sc.get('roof_pitch',0.),lighting=lighting,geometry=shape,photos=proof))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=lambda x:Path(x).absolute())
    p.add_argument('--out',type=lambda x:Path(x).absolute())
    p.add_argument('--make',action='store_true')
    p.add_argument('--before',action='store_true')
    p.add_argument('--mount',action='store_true',help='Seat the folded star and all of its edge strips together')
    p.add_argument('--roof',action='store_true')
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--samples',type=int,default=7)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--sun',nargs=3,type=float)
    p.add_argument('--names',nargs='+',default=[v[0] for v in VIEWS])
    o=p.parse_args()
    if o.file.suffix!='.blend' or o.width%64 or (o.roof and not o.out):p.error('Check path and dimensions')
    if o.make:
        if o.out or o.before or any(o.file.with_suffix(s).exists() for s in ('.blend','.gable.json','.crown.json')):
            p.error('Use new, separate output')
        generate(o)
    else:read(o)
