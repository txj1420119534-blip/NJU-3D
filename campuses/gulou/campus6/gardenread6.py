"""Open a single-house GLB in a factory-empty Blender, check its shot and render."""
from pathlib import Path
import argparse,sys,json,math
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motionread6 import load,read,sha


def verify(o):
    scene,spec=load(o.file)
    source=read(o.file.with_suffix('.json'))
    samples=np.loadtxt(o.take/'camera.txt',skiprows=1920,max_rows=90)
    meshes=[q for q in scene.objects if q.type=='MESH']
    if (len(meshes)!=source['instances'] or sum(len(k.data.polygons) for k in meshes)!=source['drawn']
        or sha(o.file)!=source['sha256'] or len(samples)!=90 or not np.all(samples[:,-1]==19)
        or len(bpy.data.cameras)!=1):raise ValueError('Geometry count or camera route')
    offset=np.array(spec['extras']['local_origin_enu'])
    cam=scene.objects['G06_20_rabe']
    if not cam.animation_data:raise ValueError('Camera motion')
    positions=[];angles=[]
    for i,row in enumerate(samples):
        scene.frame_set(i)
        m=np.array(cam.matrix_world)
        a,b=np.radians(row[3:5])
        front=np.array([-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
        right=np.array([np.cos(a),np.sin(a),0.])
        want=np.stack([right,np.cross(right,front),-front],axis=1)
        positions.append(np.linalg.norm(m[:3,3]+offset-row[:3]))
        angles.append(np.max(abs(m[:3,:3]-want)))
    if max(positions)>.0002 or max(angles)>.00006:raise ValueError('Camera matrix')
    print('Read 90 frames',len(meshes),'draws. Max error',max(positions),max(angles),flush=True)
    report=dict(source=sha(o.file),camera_frames=90,meshes=len(meshes),
                max_position_m=float(max(positions)),angular_basis=float(max(angles)),pictures=[])
    return scene,cam,report


def pictures(o,scene,cam,report):
    if o.isolate:
        # This is a temporary visibility pass on a fresh import. The original
        # camera and garden hierarchy are checked in full before this step.
        keep={ob for ob in scene.objects if ob.type=='MESH' and ob.parent
              and ob.parent.name=='House · 51a'}
        if len(keep)!=8:raise ValueError(('House hierarchy',len(keep)))
        if 'film' in o.views:raise ValueError('Inspect an isolated house in orthographic views only')
        for ob in scene.objects:
            if ob.type=='MESH':ob.hide_render=ob not in keep
        report['house_only']=sorted(ob.name for ob in keep)
    # Preserve imported geometry and materials. Relight the asset in an
    # empty world to reveal rough edges and occlusion in the exchange.
    sky=bpy.data.worlds.new('GLB proof')
    sky.use_nodes=True
    bg=sky.node_tree.nodes.get('Background')
    bg.inputs['Strength'].default_value=.739
    bg.inputs['Color'].default_value=(.658,.773,1.,1.)
    scene.world=sky
    light=bpy.data.lights.new('Model light','SUN')
    light.energy=6.11
    light.color=(1.,.86,.728)
    light.angle=math.radians(1.86)
    sun=bpy.data.objects.new('Model light',light)
    scene.collection.objects.link(sun)
    scene.render.engine='CYCLES'
    scene.render.threads_mode='FIXED'
    scene.render.threads=o.threads
    scene.cycles.device='CPU'
    scene.cycles.samples=o.samples
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=o.width
    scene.render.resolution_y=o.width*(48 if o.isolate else 27)//64
    scene.frame_set(40)
    scene.render.use_overwrite=False
    alt=bpy.data.objects.new('Inspection',bpy.data.cameras.new('Inspection'))
    scene.collection.objects.link(alt)
    alt.data.type='ORTHO'
    phi=math.atan2(.15805,.98743)
    def xyz(p):
        x,y,h=p
        return Vector((x*math.cos(phi)-y*math.sin(phi),x*math.sin(phi)+y*math.cos(phi),h))
    for key in o.views:
        scene.camera=cam
        aim=(.54,.828,-.505)
        if key!='film':
            eye,target,width,aim={
                'south':((4.,-45.,5.68),(4.,3.,5.68),34.,(-.34,.71,-.695)),
                'rear':((22.,28.,19.),(4.,6.,5.2),46.,(-.62,-.619,-.595)),
                'roof':((-24.,-31.,22.),(2.,3.,4.3),56.,(.578,.731,-.682)),
                'east':((31.,1.,6.),(4.,1.,6.),34.,(-.78,-.16,-.694))
            }[key]
            if o.isolate:
                width={'south':22.,'east':26.5,'rear':36.,'roof':35.}[key]
                centre=Vector((3.954,8.033,6.4))
                eye=centre+Vector(eye)-Vector(target)
                target=centre
            alt.data.ortho_scale=width
            alt.location=xyz(eye)
            alt.rotation_euler=(xyz(target)-xyz(eye)).to_track_quat('-Z','Y').to_euler()
            scene.camera=alt
        else:
            # glTF specifies vertical FOV, so set the render gate before
            # applying it to the imported perspective camera sensor.
            cam.data.sensor_fit='HORIZONTAL'
            cam.data.sensor_width=36.
            cam.data.lens=float(np.loadtxt(o.take/'camera.txt',skiprows=1960,max_rows=1)[5])
        sun.rotation_euler=Vector(aim).to_track_quat('-Z','Y').to_euler()
        f=o.out/(key+'.png')
        scene.render.filepath=str(f.resolve())
        if bpy.ops.render.render(write_still=True)!={'FINISHED'}:raise ValueError(key)
        report['pictures'].append(dict(file=f.name,sha256=sha(f),samples=o.samples))
        print(key,f.stat().st_size,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['file','take','out']:p.add_argument(k,type=Path)
    p.add_argument('--views',nargs='+',choices=['film','south','rear','roof','east'])
    p.add_argument('--isolate',action='store_true')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--samples',type=int,default=6)
    p.add_argument('--width',type=int,default=960)
    o=p.parse_args()
    if o.width%64 or not 320<=o.width<=3840:raise ValueError('Use a 64 px multiple')
    o.out.mkdir(exist_ok=False,parents=True)
    scene,cam,r=verify(o)
    if o.views:pictures(o,scene,cam,r)
    with (o.out/'reopened.json').open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
