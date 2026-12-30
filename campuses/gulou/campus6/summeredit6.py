"""Create or verify a portable, editable Blender accessory for the W47 study.

Use the project bpy interpreter. Do not overwrite the original assembly or
the camera rig. The default writes a small freestanding set at world scale.
Use --assembly to apply it in a new *local copy* of the autumn stage.
"""
import argparse,json,sys,hashlib,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage


# Principled approximations for the summer insert. The renderer additionally
# accounts for the local weave, light through thin skin and ambient contact.
FABRICS={
    41:{'Roughness':.77,'Sheen Weight':.19,'Sheen Roughness':.59},
    42:{'Roughness':.53,'Subsurface Weight':.117,'Subsurface Scale':.0027},
    43:{'Roughness':.415,'Specular IOR Level':.308,'Sheen Weight':.047},
    44:{'Roughness':.585,'Sheen Weight':.085,'Sheen Roughness':.41}}


def checksum(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(262144),b''):h.update(x)
    return h.hexdigest()


def create(group,title,data=None):
    ob=bpy.data.objects.new(title,data)
    group.objects.link(ob)
    return ob


def make(group,data,meta,root_label='Summer | Metres'):
    slots=[]
    for entry in data.palette:
        m=bpy.data.materials.new(entry['label'])
        m.use_nodes=True
        m.diffuse_color=(*entry['rgb'],1.)
        k=entry['mode']
        bsdf=m.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value=m.diffuse_color
        bsdf.inputs['Roughness'].default_value=.695 if k==0 else .833
        if k==0:bsdf.inputs['Sheen Weight'].default_value=.064
        if k in FABRICS:
            m['summer_finish']=int(k)
            for name,x in FABRICS[k].items():bsdf.inputs[name].default_value=x
        slots.append(m)
    meshes=[]
    for desc,(v,t,a) in zip(data.parts,data.geo):
        mesh=bpy.data.meshes.new(desc['name'])
        mesh.from_pydata(v.tolist(),[],t.tolist())
        indices,local=np.unique(a,return_inverse=True)
        for i in indices:mesh.materials.append(slots[int(i)])
        mesh.polygons.foreach_set('material_index',np.ascontiguousarray(local,'i'))
        if desc['name'].startswith('summer_walk_'):
            mesh.polygons.foreach_set('use_smooth',np.ones(len(t),dtype='?'))
        if mesh.validate(verbose=False,clean_customdata=False):
            raise ValueError(('Degenerate face',mesh.name))
        mesh.update(calc_edges=True)
        meshes.append(mesh)
    identity=create(group,root_label)
    identity.empty_display_size=.01
    for row,m in zip(data.objects,data.instances):
        title,_,j=row
        ob=create(group,title,meshes[j])
        # The paths lean with the local grade. Store the full affine transform
        # (including shear) in parent-inverse, leaving placement keys free.
        ob.parent=identity
        ob.matrix_parent_inverse=Matrix(np.vstack([m,[0,0,0,1]]))
    return identity


def camera(group,pose):
    p=np.array(pose.split(),float)
    d=bpy.data.cameras.new('W47 estimated')
    d.sensor_width=36
    d.sensor_fit='HORIZONTAL'
    d.lens=p[5]
    d.dof.use_dof=True
    d.dof.focus_distance=p[6]
    d.dof.aperture_fstop=p[7]
    d.clip_start=.037;d.clip_end=4300
    c=create(group,'W47 · Summer',d)
    c.location=p[:3]
    c.rotation_euler=(math.radians(90.+p[4]),0.,math.radians(p[3]))
    c['purpose']='Rephotography. Five roof observations. Independent red-star check.'
    return c


def lighting(group,scene,values):
    # Azimuth is west of local +Y. This is an illustrative light hypothesis.
    for ob in scene.objects:
        if ob.type=='LIGHT' and ob.data.type=='SUN':ob.hide_render=True
    sky=bpy.data.worlds.new('Lawn · Sky')
    sky.use_nodes=True
    bg=sky.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.538,.717,1.,1.)
    bg.inputs['Strength'].default_value=values[3]*1.39
    scene.world=sky
    sun=bpy.data.lights.new('Late summer · direct','SUN')
    angle=math.radians(values[0])+.158716
    elevation=math.radians(values[1])
    sun.energy=math.pi*values[2]
    sun.color=(1.,.894,.767)
    sun.angle=math.radians(.534)
    ob=create(group,'Summer | Sun',sun)
    source=Vector((-math.sin(angle)*math.cos(elevation),math.cos(angle)*math.cos(elevation),math.sin(elevation)))
    ob.location=Vector((11.,-52.,21.))
    ob.rotation_euler=(-source).to_track_quat('-Z','Y').to_euler()


def plant_size(ob,move):
    if 'growth' not in move:return
    k=move['growth']
    before=np.array(move['before'])[:,:3]
    if (not .36<=k<=1.24 or
        np.max(abs(np.array(move['matrix'])[:,:3]-before*k))>1.e-6):
        raise ValueError('Expected uniform garden growth')
    ob['prior_size']=list(ob.scale)
    ob.scale=ob.scale*k


def audit(scene,layer,meta,assembly,location_tolerance=1.e-5):
    # Verify evaluated placement, including non-uniform slopes, after reopening.
    scene.frame_set(1)
    bpy.context.view_layer.update()
    errs=[]
    for (name,_,k),want in zip(layer.objects,layer.instances):
        obj=scene.objects[name]
        if obj.data.name!=layer.parts[k]['name']:raise ValueError(('Library name',name))
        err=np.max(np.abs(want-np.array(obj.matrix_world)[:3]))
        errs.append(float(err))
    if max(errs)>1.e-5:raise ValueError(('Affine transform',max(errs)))
    if assembly:
        for m in meta['trees']:
            ob=scene.objects[m['name']]
            delta=np.array(m['matrix'])[:,3]-np.array(m['before'])[:,3]
            if np.max(np.abs(np.array(ob['prior_location'])+delta-np.array(ob.location)))>1.e-4:
                raise ValueError('Lost a tree move')
            if ('growth' in m and
                np.max(abs(np.array(ob['prior_size'])*m['growth']-np.array(ob.scale)))>1.e-5):
                raise ValueError('Lost crown size')
    p=np.array(meta['pose'].split(),float)
    cam=scene.camera
    if (np.max(abs(np.array(cam.location)-p[:3]))>location_tolerance or
        abs(cam.data.lens-p[5])>1.e-4 or
        abs(cam.data.dof.focus_distance-p[6])>1.e-5):raise ValueError('Failed focus roundtrip')
    for i,(xyz,t,slot) in enumerate(layer.geo):
        b=bpy.data.meshes[layer.parts[i]['name']]
        buf=np.empty_like(xyz)
        b.vertices.foreach_get('co',buf.reshape(-1))
        if not np.array_equal(buf,xyz) or len(b.polygons)!=len(t):raise ValueError(b.name)
        idx=np.empty(len(t),dtype='i')
        b.polygons.foreach_get('material_index',idx)
        table={x['label']:j for j,x in enumerate(layer.palette)}
        lookup=np.array([table[x.name] for x in b.materials])
        if not np.array_equal(lookup[idx],slot):raise ValueError(('Material slots',b.name))
    record=dict(placements=len(errs),max_matrix_error=max(errs),forms=len(layer.parts),
                full_campus=bool(assembly),camera=cam.name,sha256=meta['layer'])
    if 'tailored' in meta:
        kinds={k:0 for k in FABRICS}
        for e in layer.palette:
            key=e['mode']
            if key not in kinds:continue
            m=bpy.data.materials[e['label']]
            node=m.node_tree.nodes['Principled BSDF']
            if m['summer_finish']!=key or any(
                    abs(node.inputs[a].default_value-x)>1.e-6 for a,x in FABRICS[key].items()):
                raise ValueError(('Lost a garment finish',m.name))
            kinds[key]+=1
        if not all(kinds.values()) or len(meta['tailored'])!=8:raise ValueError('Incomplete cast')
        for name,v in meta['tailored'].items():
            mesh=bpy.data.meshes[name]
            smooth=np.empty(len(mesh.polygons),dtype='?')
            mesh.polygons.foreach_get('use_smooth',smooth)
            if len(mesh.vertices)!=v['vertices'] or len(smooth)!=v['triangles'] or not smooth.all():
                raise ValueError(('Changed figure',name))
        record['cast']=meta['tailored']
        record['finishes']=kinds
    return record


def build(o):
    layer=Stage(o.layer)
    meta=json.loads((o.layer/'summer.json').read_text(encoding='utf8'))
    if (meta['layer']!=checksum(o.layer/'survey.geo') or meta['index']!=checksum(o.layer/'survey.parts.json')):
        raise ValueError('Mismatch with source')
    if o.capture:
        clip=json.loads(o.capture.read_text(encoding='utf8'))
        if clip['scene']['layer']!=meta['layer']:raise ValueError('Wrong summer version')
        light=clip['lights']
    else:light=[98.,17.5,4.72,.544,.85]
    if o.out.exists() or o.out.with_suffix('.audit.json').exists() or o.out.suffix!='.blend':
        raise FileExistsError('Choose a fresh blend name')
    if o.assembly:
        if o.assembly.name!='campus.blend':raise ValueError('Use the static Blender assembly')
        bpy.ops.wm.open_mainfile(filepath=str(o.assembly.resolve()),load_ui=False)
        scene=bpy.context.scene
        scene.frame_set(1)
        for m in meta['trees']:
            ob=scene.objects[m['name']]
            if ob.library or ob.parent or ob.animation_data:raise ValueError(m['name'])
            if np.linalg.norm(np.array(ob.location)-np.array(m['before'])[:,3])>.1:
                raise ValueError('Unexpected source location '+ob.name)
            ob['prior_location']=list(ob.location)
            ob.location+=Vector(np.array(m['matrix'])[:,3]-np.array(m['before'])[:,3])
            plant_size(ob,m)
        import bed6
        bed6.apply(scene,o.layer,meta)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    group=bpy.data.collections.new('06 | Summer · W47')
    scene.collection.children.link(group)
    make(group,layer,meta)
    scene.camera=camera(group,meta['pose'])
    lighting(group,scene,light)
    group['scope']='Independent planting, grade and original fictional figures. Keep separate from the as-built estimates.'
    group['derived_from']=meta['source']
    group['reference']='W47. Johnson0323 (Wikimedia Commons), control observations only.'
    group['move_list']=json.dumps(meta['trees'])
    scene.render.engine='CYCLES'
    scene.render.resolution_x=1920;scene.render.resolution_y=1440
    scene.render.resolution_percentage=100
    scene.render.film_transparent=not bool(o.assembly)
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.cycles.samples=24
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=True
    if not o.assembly:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.region_3d.view_perspective='CAMERA'
    o.out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(o.out.resolve()),compress=True,relative_remap=True,copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(o.out.resolve()),load_ui=False)
    scene=bpy.context.scene
    record=audit(scene,layer,meta,o.assembly)
    if o.assembly:record['underlay']=bed6.audit(scene,o.layer,meta)
    record.update(file=checksum(o.out),bytes=o.out.stat().st_size)
    if o.proof:
        if o.proof.exists():raise FileExistsError(o.proof)
        scene.render.threads_mode='FIXED'
        scene.render.threads=o.threads
        scene.render.resolution_x=o.width
        scene.render.resolution_y=3*o.width//4
        scene.cycles.samples=o.samples
        scene.cycles.use_denoising=False
        scene.render.filepath=str(o.proof.resolve())
        bpy.ops.render.render(write_still=True)
        record.update(preview=checksum(o.proof),width=o.width,samples=o.samples)
    print('Summer reopened',record)
    with o.out.with_suffix('.audit.json').open('x') as f:json.dump(record,f,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('layer','out'):p.add_argument(key,type=Path)
    for key in ('assembly','capture','proof'):p.add_argument('--'+key,type=Path)
    p.add_argument('--threads',default=1,type=int)
    p.add_argument('--width',default=768,type=int)
    p.add_argument('--samples',default=3,type=int)
    build(p.parse_args())
