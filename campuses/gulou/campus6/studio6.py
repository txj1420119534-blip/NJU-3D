"""Editable portrait double in campus coordinates, 330 exposed poses.

This file is a separate, optional asset. The existing master film has the
distant rider. The inspection cameras, moving light cards and neutral
ground are studio aids, not additional campus geometry.
"""
from pathlib import Path
import argparse,json,sys,time
import numpy as np
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rig6 as rig
from rider6 import load_rig,axis


def paint():
    mat=rig.make_material('Portrait · Woven dye',(.30,.17,.099))
    nt=mat.node_tree
    node=nt.nodes.new('ShaderNodeVertexColor')
    node.layer_name='Dye'
    node.location=(-405,280)
    shader=nt.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.612
    shader.inputs['Specular IOR Level'].default_value=.245
    nt.links.new(node.outputs['Color'],shader.inputs['Base Color'])
    return mat


def motion(ob,first,rows):
    quat=[]
    for axes in rows[:,:,:3]:
        a=Matrix(axes).to_quaternion().normalized()
        if quat:a.make_compatible(quat[-1])
        quat.append(a)
    ob.rotation_mode='QUATERNION'
    rig.keys(ob,'location',first,rows[:,:,3])
    rig.keys(ob,'rotation_quaternion',first,[list(q) for q in quat])


def character(scene,ride):
    data,v,part,t,rgb,poses=ride
    grp=rig.book(scene,'01 | Zhongda Road · Portrait')
    scene['rider_sha256']=data['rider']
    scene['distant_rider_sha256']=data['coarse']
    scene['timeline_sha256']=data['track']
    material=paint()
    first=data['rollin']+1
    for k,name in enumerate(data['parts']):
        use=part[t[:,0]]==k
        verts=np.flatnonzero(part==k)
        if not np.all(np.diff(verts)==1):raise ValueError(name)
        indices=t[use].astype(int)-verts[0]
        if indices.min()<0 or indices.max()>=len(verts):raise ValueError(name)
        ob=rig.mesh_obj(grp,rig.rider_name(name),v[verts].tolist(),indices.tolist(),material)
        mesh=ob.data
        attr=mesh.color_attributes.new(name='Dye',type='FLOAT_COLOR',domain='CORNER')
        a=np.ones((len(indices),4),'f')
        a[:,:3]=rgb[use]
        attr.data.foreach_set('color',np.repeat(a,3,axis=0).ravel())
        mesh.color_attributes.active_color=attr
        mesh.polygons.foreach_set('use_smooth',np.ones(len(indices),bool))
        mesh.set_sharp_from_angle(angle=.72 if k<6 else .86)
        mesh.update()
        motion(ob,first,poses[:,k])
        rig.visibility(ob,first+1,data['stop'])
    return grp


def studio(scene,ride,route):
    data,v,part,t,rgb,poses=ride
    first=data['rollin']+1
    tr=poses[:,0].astype(float)
    path=np.array(route['grid'])
    expected=path@np.stack([axis(angle,0) for angle in route['roll']])
    if path.shape!=tr.shape or np.max(abs(expected-tr))>.0001:raise ValueError('Road coordinates')
    points=tr[:,:,3]
    side=path[:,:,1].copy()
    side[:,2]=0
    side/=np.linalg.norm(side,axis=1)[:,None]
    forward=np.cross(side,np.array([0.,0.,1.]))
    grp=rig.book(scene,'02 | Studio · Reference only')
    stage=np.vstack((points[0]-9*forward[0],points,points[-1]+9*forward[-1]))
    strip=np.vstack((side[0],side,side[-1]))
    # Keep the reference strip outside the tyres even on the crests.
    stage[:,2]-=.002
    pairs=np.stack((stage-strip*8.8,stage+strip*8.8),axis=1).reshape(-1,3)
    faces=[(2*j,2*j+2,2*j+3,2*j+1) for j in range(len(stage)-1)]
    floor=rig.make_material('Studio · Chalk',(.222,.255,.247))
    rig.mesh_obj(grp,'Studio | Grade strip',pairs.tolist(),faces,floor)
    world=scene.world=bpy.data.worlds.new('Neutral fill')
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.607,.739,.86,1.)
    bg.inputs['Strength'].default_value=.51
    def follow(ob,view,target):
        center=target if isinstance(target,np.ndarray) else points+np.einsum('ijk,k->ij',tr[:,:,:3],target)
        source=points+np.einsum('ijk,k->ij',tr[:,:,:3],view)
        rows=np.stack([np.asarray(Vector(d).to_track_quat('-Z','Y').to_matrix())
                       for d in center-source])
        motion(ob,first,np.concatenate((rows,source[:,:,None]),axis=2))
    for title,loc,power,size,color in (
        ('Window',(2.6,-2.55,4.62),521.,3.34,(1.,.815,.631)),
        ('Bounce',(.85,2.9,2.3),164.,3.06,(.75,.84,1.)),
        ('Edge',(-2.65,1.04,3.65),422.,1.42,(1.,.765,.53))):
        lamp=bpy.data.lights.new(title,'AREA')
        lamp.shape='DISK';lamp.energy=power;lamp.size=size;lamp.color=color
        ob=rig.place(grp,bpy.data.objects.new('Studio | '+title,lamp),(0,0,0))
        follow(ob,loc,(-.025,0.,1.025))
    cgrp=rig.book(scene,'03 | Inspection cameras')
    for tag,lens,eye,target in (
        ('road',59.,(3.97,-4.29,1.55),(-.008,0.,.873)),
        ('back',69.,(-5.61,3.55,1.84),(-.026,0.,.861)),
        ('face',91.,(1.79,-.85,1.7),poses[:,8,:,3]+[0.,0.,.059]),
        ('grip',85.,(1.04,.56,1.42),poses[:,14,:,3]),
        ('chain',81.,(.473,-2.28,.46),(-.165,0.,.294))):
        c=bpy.data.cameras.new(tag);c.lens=lens;c.clip_start=.029;c.clip_end=110.
        c.sensor_fit='HORIZONTAL';c.sensor_width=36.
        ob=rig.place(cgrp,bpy.data.objects.new('Inspection | '+tag,c),(0,0,0))
        follow(ob,eye,target)
        if tag=='road':scene.camera=ob


def inspect(scene,ride):
    report=rig.rider_check(scene,ride)
    data,v,part,t,rgb,poses=ride
    for k,name in enumerate(data['parts']):
        ob=scene.objects[rig.rider_name(name)]
        mesh=ob.data
        attr=mesh.color_attributes['Dye']
        idx=np.flatnonzero(part==k)
        sel=part[t[:,0]]==k
        xyz=np.empty((len(idx),3),'f')
        mesh.vertices.foreach_get('co',xyz.ravel())
        col=np.empty((len(mesh.loops),4),'f')
        attr.data.foreach_get('color',col.ravel())
        if not np.array_equal(xyz,v[idx]) or not np.array_equal(col[:,:3],np.repeat(rgb[sel],3,axis=0)):
            raise ValueError(('Roundtrip',name))
    report.update(vertices=len(v),triangles=len(t),blender=bpy.app.version_string,
                  timeline=data['track'],colors='corner / scene linear',preview={})
    return report

def build(o):
    if o.dest.exists():raise FileExistsError(o.dest)
    ride=load_rig(o.rider)
    data=ride[0]
    if not data['grips'] or not data['portrait_head'] or data['route']!=rig.sha(o.route):
        raise ValueError('Portrait and matching route are required')
    route=rig.rd(o.route)
    o.dest.mkdir(parents=True)
    base=o.dest.resolve()/'Gulou-06-Cyclist.blend'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    rig.setup(scene,dict(hash=data['track'],fps=24,frames=data['stop']))
    scene.name='Gulou VI | Bicycle detail'
    scene['lighting']='Neutral inspection stage, kept separate from the campus'
    scene.frame_start=data['rollin']+2
    scene.render.resolution_x=1280
    scene.render.resolution_y=864
    scene.render.filepath='//proof/bike_'
    character(scene,ride)
    studio(scene,ride,route)
    scene.frame_set(753)
    rig.saved_view(scene)
    scene.render.threads_mode='AUTO'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(base),compress=True,check_existing=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=True,use_scripts=False)
    scene=bpy.context.scene
    if len(bpy.data.libraries) or len(scene.objects)!=30 or len(bpy.data.cameras)!=5:
        raise ValueError('Expected 21 components, one strip, 3 lights and 5 cameras')
    report=inspect(scene,ride)
    report.update(file=base.name,bytes=base.stat().st_size,blend=rig.sha(base))
    print('Validated',report,flush=True)
    scene.render.resolution_x=o.width
    scene.render.resolution_y=round(o.width*27/40)
    scene.render.threads_mode='FIXED'
    scene.render.threads=o.threads
    scene.cycles.samples=o.samples
    scene.render.use_persistent_data=True
    for tag,f in [('chain',795),('road',753),('back',739),('face',766),('grip',760)]:
        scene.frame_set(f)
        scene.camera=scene.objects['Inspection | '+tag]
        target=o.dest.resolve()/(tag+'.png')
        scene.render.filepath=str(target)
        start=time.monotonic()
        if bpy.ops.render.render(write_still=True)!={'FINISHED'} or not target.is_file():
            raise ValueError('Failed proof')
        report['preview'][tag]=dict(frame=f,sha256=rig.sha(target),seconds=round(time.monotonic()-start,2))
    with base.with_suffix('.json').open('x',encoding='utf8') as fd:json.dump(report,fd,indent=2)
    print('Ready',report['file'],report['blend'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('rider','route','dest'):p.add_argument(key,type=Path)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--width',type=int,default=720)
    p.add_argument('--samples',type=int,default=5)
    opts=p.parse_args()
    if min(opts.width,opts.samples,opts.threads)<1:raise ValueError('Parameter range')
    build(opts)
