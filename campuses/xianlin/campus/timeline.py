"""Install the cut as a second, editable Blender scene.

The model library and object motion are shared with the still scene. Camera,
sun, world and night switches belong to this timeline only. No run-time
Python registration or external camera file is needed to play it back.
"""

import argparse
from pathlib import Path
import sys
import json
from math import radians, sin, cos

import bpy
from mathutils import Vector, Matrix
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film')]
import actions
import reel
import light
import display
import alignment
import hydraulics


TITLE='NJU · Xianlin / Journey'


def rotation(f):
    d=Vector(f['aim'])-Vector(f['eye'])
    return (d.to_track_quat('-Z','Y').to_matrix() @
            Matrix.Rotation(-f.get('roll_rad',0.),3,'Z')).to_quaternion()


def quaternions(rows):
    out=np.array(rows,dtype='f')
    for i in range(1,len(out)):
        if np.dot(out[i],out[i-1])<0:
            out[i]*=-1
    return out


def switch(ob,mask):
    # Only insert keys at state changes. Never mutate a still's visibility.
    for j in np.flatnonzero(np.r_[True,np.diff(np.asarray(mask,'i'))!=0]):
        ob.hide_viewport=ob.hide_render=not bool(mask[j])
        for prop in ('hide_viewport','hide_render'):
            ob.keyframe_insert(prop,frame=int(j)+1)
    for fc in ob.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation='CONSTANT'


def day_index(f):
    return float(f.get('day',reel.PRESETS[f.get('mood','day')][0]))


def lamp_track(ob,frames,spray):
    """Keep the LED phase with the jets even beyond the still scene's range.

    The original data has keys up to the short still-scene horizon. A
    journey may reach the lake much later. Give each copy its own colour
    action, evaluating the same absolute time as the trajectory cache.
    """
    visible=np.flatnonzero(spray)
    if not len(visible):
        return
    if not ob.name.startswith('xl_lake_led_'):
        raise ValueError('Unknown display light '+ob.name)
    led=int(ob.name.split('.')[0].rsplit('_',1)[1])
    outlet=list(hydraulics.emitters(alignment.OFFSET))[led]
    colours=np.array([hydraulics.colour(outlet,frames[i].get('t',i/24.)) for i in visible])
    ob.data=ob.data.copy()
    ob.data.animation_data_clear()
    actions.animate(ob.data,'XL · Water light %02d'%led,visible+1,[('color',colours)])


def sun_track(scene,group,frames,idx):
    obj=bpy.data.objects.new('XL · Solar disc',bpy.data.objects['xl_sun'].data.copy())
    group.objects.link(obj)
    obj.location=(0.,0.,258.)
    obj.rotation_mode='QUATERNION'
    angles=[]
    power=[]
    colours=[]
    solar=[]
    exposure=[]
    for f in frames:
        mood=f.get('mood','day')
        day=day_index(f)
        left=min(2,int(day))
        a,b=list(light.MOODS.values())[left:left+2]
        u=day-left
        _,az,el,ev=reel.PRESETS[mood]
        bearing=f.get('bearing',az)
        height=f.get('elevation',el)
        A,H=radians(90.-bearing),radians(height)
        angles.append(bearing)
        d=Vector((cos(H)*cos(A),cos(H)*sin(A),sin(H)))
        solar.append(list(d.to_track_quat('Z','Y')))
        power.append(a[5]*(1-u)+b[5]*u)
        colours.append(np.array(a[6])*(1-u)+np.array(b[6])*u)
        exposure.append(f.get('ev',ev))
    actions.animate(obj,'XL · Solar bearing',idx,[('rotation_quaternion',quaternions(solar))])
    actions.animate(obj.data,'XL · Incident light',idx,[('energy',np.array(power)),('color',np.array(colours))])
    actions.animate(scene,'XL · Exposure',idx,[('view_settings.exposure',np.array(exposure))])
    return np.array(angles)


def world(scene,angles,day,idx):
    sky=bpy.data.worlds.new('XL · Animated skylight')
    scene.world=sky
    sky.use_nodes=True
    tree=sky.node_tree
    tree.nodes.clear()
    def add(kind,x,y):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=x,y
        return n
    def connect(a,b):
        tree.links.new(a,b)
    def control(node,data):
        # RNA path rather than a fragile graph node name.
        return node.path_from_id('default_value'),data
    channels=[]
    g=add('TexCoord',-1300,50)
    prev=None
    for i,(name,settings) in enumerate(light.MOODS.items()):
        y=740-i*540
        filename,az,_,_,gain,_,_,_,_,_=settings
        img=bpy.data.images.get(filename+'_2k.hdr')
        if img is None:
            original=bpy.data.worlds['xl_sky_'+name]
            img=next(n.image for n in original.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
        spin=add('VectorRotate',-1020,y)
        spin.rotation_type='Z_AXIS'
        connect(g.outputs['Generated'],spin.inputs['Vector'])
        channels.append(control(spin.inputs['Angle'],np.deg2rad(90.-az+angles)))
        env=add('TexEnvironment',-775,y)
        env.image=img
        connect(spin.outputs[0],env.inputs['Vector'])
        cap=add('VectorMath',-486,y)
        cap.operation='MINIMUM'
        connect(env.outputs['Color'],cap.inputs[0])
        cap.inputs[1].default_value=(5.5,5.25,5.)
        hue=add('VectorMath',-217,y)
        hue.operation='MULTIPLY'
        hue.inputs[1].default_value=(.214,.447,.973) if name=='blue' else (1.,1.,1.)
        connect(cap.outputs[0],hue.inputs[0])
        bg=add('Background',0,y)
        bg.inputs[1].default_value=gain
        connect(hue.outputs[0],bg.inputs[0])
        if prev is None:
            prev=bg.outputs[0]
        else:
            blend=add('MixShader',i*231,420-i*300)
            connect(prev,blend.inputs[1])
            connect(bg.outputs[0],blend.inputs[2])
            channels.append(control(blend.inputs[0],np.clip(day-i+1.,0.,1.)))
            prev=blend.outputs[0]
    out=add('OutputWorld',938,50)
    connect(prev,out.inputs[0])
    actions.animate(tree,'XL · Sky blend',idx,channels)


def cinematography(scene,group,d):
    rows=d['frames']
    idx=np.arange(1,len(rows)+1)
    data=bpy.data.cameras.new('XL · Journey lens')
    camera=bpy.data.objects.new('XL · Journey camera',data)
    camera.rotation_mode='QUATERNION'
    data.sensor_width=36.
    data.sensor_fit='HORIZONTAL'
    data.clip_start,data.clip_end=.035,18100.
    group.objects.link(camera)
    scene.camera=camera
    for cut in d['cuts']:
        scene.timeline_markers.new(cut['name'],frame=int(cut['start']))
    q=quaternions([list(rotation(row)) for row in rows])
    loc=np.asarray([f['eye'] for f in rows])
    actions.animate(camera,'XL · Dolly and aim',idx,[('location',loc),('rotation_quaternion',q)])
    opt=[('lens',np.array([f['lens'] for f in rows]))]
    for k,name in enumerate(('shift_x','shift_y')):
        opt.append((name,np.array([f.get('shift',(0.,0.))[k] for f in rows])))
    focus=np.array([f.get('focus',20.) for f in rows])
    aperture=np.array([f.get('aperture',0.) for f in rows])
    data.dof.use_dof=True
    fstop=np.clip(opt[0][1]*.001/(2.*np.maximum(.00001,aperture)),.7,128.)
    opt.extend([('dof.focus_distance',focus),('dof.aperture_fstop',fstop)])
    actions.animate(data,'XL · Focal length and focus',idx,opt)
    day=np.array([day_index(f) for f in rows])
    bear=sun_track(scene,group,rows,idx)
    world(scene,bear,day,idx)


def install(source,d):
    if TITLE in bpy.data.scenes:
        raise ValueError('Journey already exists')
    frames=d['frames']
    if d['fps']!=24 or not frames or not all(int(f['frame'])==i+1 for i,f in enumerate(frames)):
        raise ValueError('Invalid camera exchange')
    if d['cuts'][-1]['end']!=len(frames):
        raise ValueError('Camera clip length mismatch')
    scene=bpy.data.scenes.new(TITLE)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='METERS'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_x,scene.render.resolution_y=1920,1080
    scene.render.resolution_percentage=100
    scene.render.fps,scene.render.fps_base=24,1.
    scene.frame_start,scene.frame_end=1,len(frames)
    scene.render.filepath='//renders/journey_'
    scene.cycles.samples=64
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    group=bpy.data.collections.new('XL · Journey rig')
    scene.collection.children.link(group)
    evening=np.asarray([day_index(f)>=1.55 for f in frames])
    spray=np.asarray([bool(f.get('fountain')) for f in frames])
    night=source.get('xl_library_dusk')
    fountain=source.get(display.KEY)
    if spray.any() and not fountain:
        raise ValueError('Requested fountain is not in scene')
    for item in source.collection.children:
        # Non-rig collections stay shared and editable. Duplicate only the
        # few objects whose hide states must be independent in the two scenes.
        if item.name==fountain:
            for ob in item.objects:
                clone=ob.copy()
                group.objects.link(clone)
                if clone.type=='LIGHT':
                    lamp_track(clone,frames,spray)
                switch(clone,spray)
            continue
        special=[o for o in item.objects if o.name in ('xl_sun',night) or o.type=='CAMERA']
        if not special:
            scene.collection.children.link(item)
            continue
        for ob in item.objects:
            if ob.name=='xl_sun' or ob.type=='CAMERA':
                continue
            if ob.name==night:
                clone=ob.copy()
                group.objects.link(clone)
                switch(clone,evening)
            else:
                group.objects.link(ob)
        for link in item.children:
            scene.collection.children.link(link)
    cinematography(scene,group,d)
    scene.frame_set(1)
    return scene


def audit(scene,d):
    bpy.context.window.scene=scene
    # A secondary scene may have no dependency graph after a background open.
    bpy.context.evaluated_depsgraph_get()
    # Check each shot boundary and the start, centre and end of the entry.
    frames=d['frames']
    samples=sorted(set(int(k) for c in d['cuts'] for k in
                       (c['start'],c['end'],(c['start']+c['end'])//2)))
    delta=[]
    for j in samples:
        f=frames[j-1]
        scene.frame_set(j)
        c=scene.camera
        q=rotation(f)
        v=np.array(q)
        dn=np.array(c.rotation_quaternion)
        diff=max(abs(c.location[i]-f['eye'][i]) for i in range(3))
        dq=min(np.linalg.norm(dn-v),np.linalg.norm(dn+v))
        dl=abs(c.data.lens-f['lens'])
        de=abs(scene.view_settings.exposure-f.get('ev',reel.PRESETS[f.get('mood','day')][3]))
        delta.append([diff,dq,dl,de])
    peak=np.max(delta,axis=0)
    if not np.isfinite(peak).all() or (peak>[.00025,.00003,.00015,.0001]).any():
        raise ValueError(f'Camera readback mismatch {peak}')
    return dict(scene=scene.name,frames=len(frames),cuts=len(d['cuts']),fps=scene.render.fps,
                test_frames=samples,max_position_component_m=peak[0],max_quaternion_delta=peak[1],
                max_lens_delta_mm=peak[2],max_exposure_delta=peak[3])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('edit',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    if args.dest.exists():
        raise FileExistsError(args.dest)
    edit=json.loads(args.edit.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.base.resolve()),load_ui=False,use_scripts=False)
    try:
        installed=install(bpy.context.scene,edit)
        bpy.context.scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.dest.resolve()),compress=True,relative_remap=True)
        bpy.ops.wm.open_mainfile(filepath=str(args.dest.resolve()),load_ui=False,use_scripts=False)
        report=audit(bpy.data.scenes[TITLE],edit)
        args.dest.with_suffix('.timeline.json').write_text(json.dumps(report,indent=2)+'\n')
        print(report)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
