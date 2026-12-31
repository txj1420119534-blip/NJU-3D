"""Isolate the actual tower and portico from the assembled edition for Cycles.

The base is the very same building instance and paint-independent geometry.
The new meshes are a neutral bounce floor hidden from the camera, plus
optional inferred fasteners. Six views come from the fourteen-camera
record. The two close-ups are taken at measured points on the model.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import resource
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from groundedit6 import EXPECTED,sha,in_folder
from rig6 import saved_view
from reveal6 import controlled

ROOT='gulou_bld_north_02'
VIEWS=dict(sprig=1,star=2,date=11,threshold=12,corridor=13,reading=14)
DETAIL={
    'motto':('飲水思源',(1.628,-6.264,3.128),(.422,-2.662,3.72),52.,3.8),
    'latch':('南门铜把手',(1.38,-11.253,2.362),(2.417,-10.255,2.141),56.,3.05)}
SEQUENCE=[*VIEWS,*DETAIL]
GROVE=('gulou_court_tree_01_06','gulou_court_tree_02_06','gulou_court_tree_03_06',
       'gulou_court_tree_10_06','gulou_court_tree_11_06','gulou_court_tree_12_06',
       'gulou_court_tree_13_06')
ATELIER='Gulou-Atelier.blend'


def mem():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)


def flags(sc,tower,mask):
    """Localise only a light and its parent collections for an A/B exposure."""
    if not mask:return tower,{}
    edits={}
    def revise(c):
        swaps=[]
        for child in c.children:
            copy=revise(child)
            if copy!=child:swaps.append(('children',child,copy))
        for x in c.objects:
            if x.type!='LIGHT' or x.name not in mask:continue
            if x.data.type!='AREA':raise ValueError('Fill panel expected')
            copy=x.copy()
            copy.data=x.data.copy()
            edits[x.name]=dict(past=x.data.energy,size=x.data.size)
            copy.data.energy=0.
            swaps.append(('objects',x,copy))
        if not swaps:return c
        local=c.copy()
        for kind,prior,new in swaps:
            col=getattr(local,kind)
            col.unlink(prior);col.link(new)
        return local
    obj=tower.copy()
    obj.instance_collection=revise(tower.instance_collection)
    if set(edits)!=set(mask):raise ValueError(edits)
    sc.collection.objects.unlink(tower)
    sc.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj,edits


def insert(sc,cameras):
    for i,(key,(label,pos,focus,mm,fstop)) in enumerate(DETAIL.items(),len(VIEWS)+1):
        data=bpy.data.cameras.new(label)
        data.lens=mm;data.sensor_fit='HORIZONTAL';data.sensor_width=36.
        data.dof.use_dof=True;data.dof.aperture_fstop=fstop
        data.dof.aperture_blades=9
        data.clip_start=.025;data.clip_end=140.
        data.display_size=.087
        data.passepartout_alpha=1.
        d=Vector(focus)-Vector(pos)
        data.dof.focus_distance=d.length
        cam=bpy.data.objects.new('%02d | %s'%(i,label),data)
        cam.location=pos;cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
        cam['gulou_plate']=key
        cam['target_m']=focus
        sc.collection.objects.link(cam)
        cameras[key]=cam


def load(folder,control,grove=False):
    edition=folder/ATELIER
    receipt=json.loads(edition.with_suffix('.atelier.json').read_bytes())
    if sha(edition)!=receipt['sha256']:raise ValueError('Unverified edition')
    for path,size in receipt['audit']['libraries'].items():
        if (folder/path).stat().st_size!=size:raise ValueError(path)
    if control:
        campus=folder/'campus.blend'
        if sha(campus)!=EXPECTED['campus.blend']:raise ValueError('Original scene')
        with bpy.data.libraries.load(str(campus),link=True) as (a,b):
            b.objects=[ROOT]
        tower,=b.objects
    with bpy.data.libraries.load(str(edition),link=True) as (a,b):
        b.objects=[k for k in a.objects if any(k.startswith('%02d | '%i) for i in VIEWS.values())]
        if not control:b.objects=b.objects+[ROOT]
    if not control:tower=b.objects[-1]
    cameras={ob['gulou_plate']:ob for ob in b.objects if ob and ob.type=='CAMERA'}
    if set(cameras)!=set(VIEWS) or not tower or tower.instance_type!='COLLECTION':
        raise ValueError('Missing source asset')
    sc=bpy.context.scene
    for obj in [tower,*cameras.values()]:sc.collection.objects.link(obj)
    if grove:
        with bpy.data.libraries.load(str(campus if control else edition),link=True) as (a,b):
            if not set(GROVE)<=set(a.objects):raise ValueError('Missing garden instances')
            b.objects=list(GROVE)
        for tree in b.objects:sc.collection.objects.link(tree)
    for lib in bpy.data.libraries:
        path=folder/Path(lib.filepath).name
        if not (path.exists() and (in_folder(lib,path) or Path(lib.filepath).resolve()==path)):
            raise ValueError(lib.filepath)
        if not lib.parent:lib.filepath='//'+path.name
    bpy.context.view_layer.update()
    return sc,tower,cameras


def lights(sc,key,sky,angle,elevation,azimuth):
    sc.world=bpy.data.worlds.new('VI | Open sky')
    sc.world.cycles.sampling_method='MANUAL'
    sc.world.cycles.sample_map_resolution=512
    sc.world.use_nodes=True
    tree=sc.world.node_tree
    bg=tree.nodes.get('Background')
    # South facade. Positive X is east. World coordinates remain metres.
    a,h=map(math.radians,(azimuth,elevation))
    direction=Vector((math.sin(a)*math.cos(h),-math.cos(a)*math.cos(h),math.sin(h)))
    background=tree.nodes.new('ShaderNodeTexSky')
    background.sky_type='NISHITA'
    background.sun_disc=False
    background.sun_elevation=h
    background.sun_rotation=a
    background.air_density=1.10
    background.dust_density=1.42
    background.ozone_density=1.12
    background.location=(-655,232)
    tree.links.new(background.outputs[0],bg.inputs['Color'])
    bg.inputs['Strength'].default_value=sky
    lamp=bpy.data.lights.new('VI | Late sun','SUN')
    lamp.energy=key;lamp.angle=math.radians(angle)
    lamp.color=(1.,.818,.604)
    sun=bpy.data.objects.new(lamp.name,lamp)
    sun.location=direction*29
    sun.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    sc.collection.objects.link(sun)
    m=bpy.data.meshes.new('VI | Studio floor')
    m.from_pydata([(-65,-80,-.89),(65,-80,-.89),(65,45,-.89),(-65,45,-.89)],[],[(0,1,2,3)])
    m.update()
    obj=bpy.data.objects.new(m.name,m)
    obj.visible_camera=False
    mat=bpy.data.materials.new('VI | Diffuse ground')
    mat.diffuse_color=(.145,.151,.109,1.)
    obj.data.materials.append(mat)
    sc.collection.objects.link(obj)
    return list(direction)


def count(tower):
    objs=list(tower.instance_collection.all_objects)
    h=hashlib.sha256()
    meshes=faces=verts=0
    seen=set()
    for ob in sorted(objs,key=lambda k:k.name):
        if ob.type!='MESH':continue
        m=ob.data
        v=len(m.vertices)
        n=len(m.loops)-2*len(m.polygons)
        h.update(json.dumps([ob.name,v,n,[list(r) for r in ob.matrix_world]]).encode())
        verts+=v;faces+=n;meshes+=1
        for slot in ob.material_slots:
            if slot.material and slot.material.get('gulou_finish'):seen.add(slot.material)
    return dict(objects=len(objs),meshes=meshes,triangles=faces,vertices=verts,
                finishes=len(seen),inventory=h.hexdigest())


def brass_light(sc):
    lamp=bpy.data.lights.new('VI | 门铜反光板','AREA')
    lamp.shape='RECTANGLE';lamp.size=.406;lamp.size_y=1.376
    lamp.energy=13.2;lamp.color=(1.,.921,.787)
    lamp.spread=math.radians(73)
    ob=bpy.data.objects.new(lamp.name,lamp)
    sc.collection.objects.link(ob)
    ob.location=(.469,-9.379,2.648)
    ob.rotation_euler=(Vector(DETAIL['latch'][2])-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob


def setup(sc,width,samples,threads,ev):
    sc.name='VI | 北大楼 · 南檐'
    sc.render.engine='CYCLES'
    r=sc.render
    r.resolution_percentage=100
    r.resolution_x=width;r.resolution_y=width*27//64
    r.pixel_aspect_x=1.;r.pixel_aspect_y=1.
    r.threads_mode='FIXED';r.threads=threads
    r.film_transparent=False
    r.use_motion_blur=False;r.use_persistent_data=True
    r.use_overwrite=False
    r.image_settings.file_format='JPEG'
    r.image_settings.color_mode='RGB';r.image_settings.quality=98
    r.filepath='//portico/view_'
    sc.cycles.device='CPU'
    sc.cycles.samples=samples
    sc.cycles.preview_samples=6
    sc.cycles.max_bounces=5
    sc.cycles.glossy_bounces=3
    sc.cycles.transparent_max_bounces=12
    sc.cycles.transmission_bounces=4
    sc.cycles.diffuse_bounces=3
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE'
    sc.cycles.seed=9347
    sc.cycles.sample_clamp_indirect=5.
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=ev
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.


def build(o):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc,tower,cams=load(o.folder,o.original,o.grove)
    insert(sc,cams)
    tower,cut=flags(sc,tower,o.without)
    retake={}
    if o.retake:
        tower,retake=controlled(sc,tower,o.retake not in ('light','control'),o.retake!='intermediate',
                                o.retake in ('brass','study','control','colour','paint'),o.retake=='study',
                                o.retake in ('colour','paint'),o.retake=='paint')
    if o.card:brass_light(sc)
    counts=count(tower)
    if bool(counts['finishes'])==o.original:raise ValueError(('Wrong bindings',counts))
    print('Linked',counts,mem(),'MiB',flush=True)
    setup(sc,o.width,o.samples,o.threads,o.ev)
    sun=lights(sc,o.sun,o.sky,o.angle,o.elevation,o.azimuth)
    sc.frame_start=1;sc.frame_end=len(SEQUENCE)
    for i,key in enumerate(SEQUENCE,1):
        c=cams[key]
        marker=sc.timeline_markers.new(c.name,frame=i)
        marker.camera=c
    sc.camera=cams['sprig'];sc.frame_set(1)
    saved_view(sc)
    result=dict(model=counts,version=bpy.app.version_string,original=o.original,width=o.width,
         cut=cut,retake=retake,card=o.card,trees=list(GROVE) if o.grove else [],
         samples=o.samples,light=dict(key=o.sun,sky=o.sky,vector=sun,angle=o.angle,ev=o.ev),plates=[])
    return sc,tower,cams,result


def shoot(sc,cams,result,o):
    o.output.mkdir()
    for key in o.names:
        file=o.output/(key+'.jpg')
        frame=SEQUENCE.index(key)+1
        sc.frame_set(frame)
        cam=sc.camera
        if cam!=cams[key]:raise ValueError('Camera cut')
        sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        result['plates'].append(dict(key=key,lens=cam.data.lens,
            camera=[list(v) for v in cam.matrix_world],sha256=sha(file),bytes=file.stat().st_size))
        print('Portico',key,mem(),'MiB',file.stat().st_size,flush=True)
    with (o.output/'proof.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)


def proof(o):
    sc,_,cams,result=build(o)
    shoot(sc,cams,result,o)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--original',action='store_true')
    p.add_argument('--without',nargs='+',choices=['Fanlight bounce','Seminar daylight'],default=[])
    p.add_argument('--retake',choices=['light','intermediate','finish','brass','study','control','colour','paint'])
    p.add_argument('--card',action='store_true',help='Small softbox at the inside of the door')
    p.add_argument('--grove',action='store_true',help='Use the original transforms of seven lawn trees')
    p.add_argument('--names',nargs='+',choices=SEQUENCE,default=['sprig','threshold'])
    p.add_argument('--width',type=int,default=1024)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--sun',type=float,default=3.9)
    p.add_argument('--sky',type=float,default=.14)
    p.add_argument('--ev',type=float,default=.05)
    p.add_argument('--angle',type=float,default=1.25)
    p.add_argument('--elevation',type=float,default=20.)
    p.add_argument('--azimuth',type=float,default=-51.)
    o=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    o.folder=o.folder.resolve();o.output=o.output.resolve()
    if o.width%64 or len(o.names)!=len(set(o.names)):p.error('Use 64:27, one of each shot')
    if o.retake and (o.without or (o.original and o.retake not in ('light','control'))):
        p.error('Conflicting retakes')
    proof(o)
