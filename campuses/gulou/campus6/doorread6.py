"""Import and light the complete museum GLB in factory-empty Blender."""
from pathlib import Path
import argparse,sys,json,math
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motionread6 import load,read,sha


def test(o):
    src=read(o.file.with_suffix('.json'))
    if src['sha256']!=sha(o.file) or src['frames']!=162:raise ValueError('Museum source')
    scene,spec=load(o.file)
    ex=spec['extras']
    counts=src['counts']
    plate=scene.objects.get('Museum | VR34')
    shapes=[ob for ob in scene.objects if ob.type=='MESH']
    if (not plate or ex['layer']!=src['layer'] or ex['cuts']!=src['clips'] or
        len(shapes)!=counts['drawable_nodes'] or len(bpy.data.cameras)!=2 or
        sum(len(k.data.polygons) for k in shapes)!=counts['triangles'] or
        len(plate.children)!=src['insert']['objects'] or
        sum(len(k.data.polygons) for k in plate.children)!=src['insert']['triangles']):
        raise ValueError('Removed or misplaced museum parts')
    path=o.take/'camera.txt'
    if sha(path)!=ex['edit']:raise ValueError('Camera listing')
    route=np.loadtxt(path)
    frame=np.array(ex['local_to_campus_ENU'])
    gaps=[];basis=[];angles=[]
    for q in ex['cuts']:
        cam=scene.objects[q['name']]
        if not cam.animation_data:raise ValueError('Camera keys')
        view=spec['nodes'][q['node']]
        angles.append(abs(spec['cameras'][view['camera']]['perspective']['yfov']-
                          2*math.atan(18.*27./(64*route[1164+q['first'],5]))))
        rows=route[1164+q['first']:1164+q['stop']]
        if not np.array_equal(rows[:,5:9],view['extras']['opticalSamples']):raise ValueError('Focus')
        for j,r in enumerate(rows,q['first']):
            scene.frame_set(j)
            m=frame@np.array(cam.matrix_world)
            a,b=np.deg2rad(r[3:5])
            front=np.array([-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
            right=np.array([np.cos(a),np.sin(a),0.])
            want=np.column_stack([right,np.cross(right,front),-front])
            basis.append(float(np.max(abs(m[:3,:3]-want))))
            gaps.append(float(np.linalg.norm(m[:3,3]-r[:3])))
    if (len(gaps)!=162 or max(gaps)>.0002 or max(basis)>.00006 or max(angles)>.000001):
        raise ValueError('Changed optical path')
    result=dict(file=o.file.name,source=src['sha256'],version=bpy.app.version_string,
                parts=len(shapes),triangles=counts['triangles'],layer=len(plate.children),
                frames=len(gaps),position_mm=max(gaps)*1000,basis=max(basis),yfov_rad=max(angles),
                renders=[])
    if 'lights' in src:
        lights=[ob for ob in scene.objects if ob.type=='LIGHT']
        if len(lights)!=src['lights']['count'] or len(lights)!=33:raise ValueError('Lost light')
        nodes={n['name']:n for n in spec['nodes'] if 'KHR_lights_punctual' in n.get('extensions',{})}
        gap=[];power=[]
        for ob in lights:
            n=nodes[ob.name]
            x,y,z=n['translation']
            gap.append(float(np.linalg.norm(np.array(ob.matrix_world.translation)-[x,-z,y])))
            power.append(abs(ob.data.energy-n['extras']['watts']))
        if max(gap)>.0001 or max(power)>.001:raise ValueError(('Light import',max(gap),max(power)))
        result['lights']=dict(count=len(lights),max_mm=max(gap)*1000,delta_watts=max(power))
    print('Imported',result,flush=True)
    if o.views:pictures(o,scene,ex,route,result)
    with (o.folder/'reopen.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)


def pictures(o,s,ex,table,report):
    sky=bpy.data.worlds.new('Museum overcast')
    sky.use_nodes=True
    sky.node_tree.nodes.get('Background').inputs['Strength'].default_value=.97
    sky.node_tree.nodes.get('Background').inputs['Color'].default_value=(.734,.836,1.,1.)
    s.world=sky
    data=bpy.data.lights.new('Morning','SUN')
    data.energy=3.2
    data.color=(1.,.883,.767)
    data.angle=math.radians(8.7)
    ob=bpy.data.objects.new(data.name,data)
    ob.rotation_euler=Vector((.614,-.438,-.775)).to_track_quat('-Z','Y').to_euler()
    s.collection.objects.link(ob)
    r=s.render
    r.engine='CYCLES'
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.use_overwrite=False
    r.resolution_x=o.width
    r.resolution_y=o.width*27//64
    r.resolution_percentage=100
    r.threads_mode='FIXED'
    r.threads=o.threads
    s.cycles.samples=o.samples
    s.cycles.max_bounces=4
    s.cycles.device='CPU'
    s.cycles.use_denoising=True
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    for i in o.views:
        local=i-1164
        which,=[j for j in ex['cuts'] if j['first']<=local<j['stop']]
        s.frame_set(local)
        s.camera=s.objects[which['name']]
        # Restore the 36 mm horizontal gate. Importers can choose a different
        # sensor fit for glTF yfov, so restore it before checking the picture.
        cam=s.camera.data
        cam.sensor_fit='HORIZONTAL'
        cam.sensor_width=36.
        cam.lens=table[i,5]
        cam.dof.use_dof=True
        cam.dof.focus_distance=table[i,6]
        cam.dof.aperture_fstop=table[i,7]
        path=o.folder/f'F{i:04d}.png'
        r.filepath=str(path.resolve())
        if bpy.ops.render.render(write_still=True)!={'FINISHED'}:raise ValueError('Cycles')
        report['renders'].append(dict(frame=i,local=local,sha256=sha(path),name=path.name,
                                      samples=o.samples,width=o.width,height=r.resolution_y))
        print('Imported view',path.name,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('file','take','folder'):p.add_argument(k,type=Path)
    p.add_argument('--views',type=int,nargs='+')
    p.add_argument('--width',type=int,default=960)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--threads',type=int,default=1)
    o=p.parse_args()
    if (o.width%64 or not 320<=o.width<=3840 or not 1<=o.samples<=256
        or o.views and not set(o.views)<=set(range(1164,1326))):raise ValueError('Exposure')
    o.folder.mkdir(parents=True,exist_ok=False)
    test(o)
