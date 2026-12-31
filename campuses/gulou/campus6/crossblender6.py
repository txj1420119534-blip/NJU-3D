"""Reopen the standalone Hankou gate. Make a portable Blender inspection
scene and compare the corrected paint with the old placement in Cycles.
The translated comparison is never written back over the project.
"""
from pathlib import Path
import argparse,json,hashlib,math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def survey(scene):
    meshes={a.get('draw'):a for a in scene.objects if a.type=='MESH'}
    if set(meshes)!={*range(3514,3527),3528,9721}:raise ValueError('Gate, lettering and paint')
    gate,paint=meshes[3526],meshes[9721]
    if (gate.parent!=paint.parent or not gate.parent or len(paint.data.polygons)!=84
        or len(paint.data.vertices)!=252 or len(gate.data.materials)!=18
        or len(paint.data.materials)!=1 or gate.parent.location.y>-342.8):
        raise ValueError('Unregistered exchange')
    vertices=[gate.matrix_world@v.co for v in gate.data.vertices]
    tree=BVHTree.FromPolygons(vertices,[p.vertices[:] for p in gate.data.polygons],all_triangles=True)
    values=[]
    for face in paint.data.polygons:
        p=paint.matrix_world@face.center
        _,_,i,d=tree.ray_cast(p,Vector((0,0,-1)),.06)
        if i is None:raise ValueError('Missing gate paving')
        m=gate.data.materials[gate.data.polygons[i].material_index]
        if m.get('slot')!=943:raise ValueError('Unexpected road support')
        values.append(1000*d)
    root=gate.parent
    if any(a.parent!=root for a in meshes.values()):raise ValueError('Shared pivot')
    letters=''.join(meshes[j].get('object','')[-1:] for j in range(3514,3526))
    if letters!='严肃活泼团结紧张南京大学':raise ValueError(letters)
    stripes=[]
    for face in gate.data.polygons:
        if (gate.data.materials[face.material_index].get('slot')!=939
            or abs(abs(face.center.x)-4)>.061):continue
        p=gate.matrix_world@face.center
        p.z-=.0004
        _,_,i,d=tree.ray_cast(p,Vector((0,0,-1)),.008)
        if i is None or gate.data.materials[gate.data.polygons[i].material_index].get('slot')!=943:
            raise ValueError('Yellow stroke off the ground')
        stripes.append(1000*d+.4)
    if len(stripes)!=72 or min(stripes)<1.37 or max(stripes)>2.57:
        raise ValueError('Yellow paint')
    if (np.max(abs(np.array(root.matrix_world.translation)-[-30.3599,-342.85849,-9.3022]))>.0001
        or min(values)<.9 or max(values)>3.75):
        raise ValueError(('Clearance',root.location,min(values),max(values)))
    return dict(centroids=len(values),min_mm=min(values),max_mm=max(values),letters=letters,
        parts=len(meshes),yellow=dict(faces=len(stripes),min_mm=min(stripes),max_mm=max(stripes)),
        gate_triangles=len(gate.data.polygons),origin=list(root.matrix_world.translation),
        paint_world=list(paint.matrix_world.translation),vertices=len(vertices)),paint


def camera(sc,name,pos,target,lens):
    data=bpy.data.cameras.new(name)
    data.lens=lens
    data.clip_start=.01
    data.clip_end=500
    obj=bpy.data.objects.new(name,data)
    obj.location=pos
    obj.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    sc.collection.objects.link(obj)
    return obj


def setup(o,prepare=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    proof=json.loads(o.glb.with_suffix('.validator.json').read_text())
    if proof['issues']['numErrors'] or proof['issues']['numWarnings']:raise ValueError('Validate the GLB first')
    bpy.ops.import_scene.gltf(filepath=str(o.glb),merge_vertices=False,import_pack_images=bool(prepare))
    sc=bpy.context.scene
    sc.name='Gulou VI | Hankou Road'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1
    sc['gulou_source_sha256']=sha(o.glb)
    sc['placement']='Gulou campus ENU, metres. Replace draws 3514..3526, 3528 and 9721 as a group.'
    sc['marking']='White paint Z -30 mm, ochre Z -13 mm. Placement inferred.'
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=48
    sc.cycles.use_denoising=False
    sc.cycles.max_bounces=3
    sc.render.threads_mode='FIXED'
    sc.render.threads=o.threads
    sc.render.resolution_x=1920
    sc.render.resolution_y=1080
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//views/Hankou_'
    sc.render.use_file_extension=True
    sc.world=bpy.data.worlds.new('Cool studio')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.259,.339,.464,1)
    bg.inputs['Strength'].default_value=.47
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    light=bpy.data.lights.new('Low sun','SUN')
    light.energy=3.04
    light.color=(1.,.872,.696)
    light.angle=math.radians(.61)
    sun=bpy.data.objects.new('Hankou | Low sun',light)
    sun.location=(-36.,-354.,7.)
    sun.rotation_euler=Vector((.852,.464,-.298)).to_track_quat('-Z','Y').to_euler()
    sc.collection.objects.link(sun)
    sc.camera=camera(sc,'Gate | Study',(-20.021,-368.6,-7.411),(-30.46,-343.,-5.384),30.)
    camera(sc,'Paint | Inspection',(-30.81,-352.92,-9.096),(-31.484,-349.9,-9.298),49.)
    camera(sc,'Stripe | Inspection',(-32.765,-353.55,-9.134),(-33.778,-349.03,-9.299),55.)
    bpy.context.view_layer.update()
    values,_=survey(sc)
    sc['paint_centres']=values['centroids']
    if prepare:prepare(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(o.out),compress=True)
    return values


def inspect(o):
    bpy.ops.wm.open_mainfile(filepath=str(o.out),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if sc['gulou_source_sha256']!=sha(o.glb) or bpy.data.libraries or len(bpy.data.cameras)!=3:
        raise ValueError('Unexpected sources')
    values,obj=survey(sc)
    if o.rush:
        o.rush.mkdir(parents=True)
        sc.render.resolution_x=o.width
        sc.render.resolution_y=o.width*9//16
        sc.cycles.samples=o.samples
        sc.render.threads=o.threads
        for k,camera_name in [('gate','Gate | Study'),('paint','Paint | Inspection'),
                              ('edge','Stripe | Inspection'),('previous','Paint | Inspection'),
                              ('high','Stripe | Inspection')]:
            sc.camera=sc.objects[camera_name]
            if k=='previous':
                obj.location.z+=.03
                gate=next(a for a in sc.objects if a.get('draw')==3526)
                ids={i for face in gate.data.polygons
                     if gate.data.materials[face.material_index].get('slot')==939
                     and abs(abs(face.center.x)-4)<.061 for i in face.vertices}
                if len(ids)!=144:raise ValueError('Comparison lines')
                for i in ids:gate.data.vertices[i].co.z+=.013
                gate.data.update()
            sc.render.filepath=str(o.rush/(k+'.png'))
            bpy.ops.render.render(write_still=True)
    return values


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('glb',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--rush',type=Path)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--reopen',action='store_true')
    o=p.parse_args()
    o.glb=o.glb.resolve()
    o.out=o.out.resolve()
    if o.rush:o.rush=o.rush.resolve()
    if o.out.suffix!='.blend':raise ValueError('Blender project name')
    if o.reopen:
        print('Inspect',inspect(o))
    else:
        if o.out.exists():raise FileExistsError(o.out)
        start=setup(o)
        if inspect(o)!=start:raise ValueError('Geometry changed on reopen')
        start.update(blend=sha(o.out),source=sha(o.glb),version=bpy.app.version_string)
        with o.out.with_suffix('.json').open('x') as f:json.dump(start,f,indent=2,allow_nan=False)
        print(start)
