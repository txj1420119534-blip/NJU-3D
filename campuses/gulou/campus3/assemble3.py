"""Campus 03 assembly. Reuse the immutable 02 placement and regression checks."""
import argparse
import json
from math import radians, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus2')]
import world,entrance,grove

def put(folder,key,data):
    with (folder/(key+'.json')).open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')

def channels(obj):
    # The object and Camera can share one Action. Legacy action.fcurves sees
    # only the first slot, so it returns the object curves for the lens too.
    ad=obj.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(ad.action_slot)
            if bag:yield from bag.fcurves

def animate(scene,shot):
    data=bpy.data.cameras.new('Hankou to North')
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36.
    data.clip_start=.024
    data.clip_end=1800.
    ob=bpy.data.objects.new('Gulou_03_Travel',data)
    bpy.context.collection.objects.link(ob)
    scene.camera=ob
    scene.frame_start=1
    scene.frame_end=len(shot['poses'])
    scene.render.fps=shot['fps']
    scene.render.resolution_x=1280
    scene.render.resolution_y=720
    for j,(x,y,z,yaw,pitch,lens) in enumerate(shot['poses'],1):
        ob.location=x,y,z
        ob.rotation_euler=(pi/2+radians(pitch),0,radians(yaw))
        data.lens=lens
        ob.keyframe_insert('location',frame=j)
        ob.keyframe_insert('rotation_euler',frame=j)
        data.keyframe_insert('lens',frame=j)
    for obj in (ob,data):
        for fc in channels(obj):
            for point in fc.keyframe_points:
                point.interpolation='LINEAR'
    for sec,tag in [(0,'01 汉口路  |  Hankou Road'),(3.25,'02 校门  |  Entrance'),
                    (9,'03 林冠  |  Canopy'),(17,'04 庭院  |  Quad'),(26.8,'05 台阶  |  Steps'),
                    (28.35,'06 门厅  |  Vestibule'),(33,'07 回眸  |  Looking south')]:
        scene.timeline_markers.new(tag,frame=1+round(sec*shot['fps']))
    scene.frame_set(1)

def run(out,verify=False,cache=None):
    raw=json.loads((out/'metric.json').read_text())
    shot=json.loads((out/'shot.json').read_text())
    trace=[list(map(float,row.split())) for row in (out/'poses.txt').read_text().splitlines()]
    if trace!=shot['poses'] or len(trace)!=912 or shot['fps']!=24:
        raise ValueError('Keyframes, frame count and the preview path must agree')
    path=out/'campus.blend'
    if not verify:
        if path.exists():raise FileExistsError(path)
        grove.prepare(raw)
        print("Completed grove.prepare(raw)",flush=True)
        world.build(raw,out,False)
        print("Completed world.build(raw,out,False)",flush=True)
        world.group('05 | Hankou Road')
        gate=entrance.build(raw)
        print("Completed gate=entrance.build(raw)",flush=True)
        world.group('06 | Canopy')
        trees=grove.enhance(raw)
        print("Completed trees=grove.enhance(raw)",flush=True)
        world.group('07 | Crossing')
        x,y,z=gate['x'],gate['y'],gate['z']
        world.cameras({'hankou':((x+9.1,y-18,z+1.72),(x,y,z+3.78),28,1.625,False),
                       'grass':((7.28,-56.6,1.65),(0,0,12.65),33,1.6,False),
                       'across':((28,-89,20),(-3,-40,5),33,1.77,False),
                       'doorway':((2.5,-15.67,2.04),(0,0,3.55),24,1.6,False)})
        scene=bpy.context.scene
        scene.name='Gulou | Campus 03'
        scene['edition']='campus-03'
        scene['z']='North outdoor zero. Smoothed SRTM, building pads, no survey datum.'
        scene['planting']='grove.json records adjustments to the nominal metric.json planting list.'
        animate(scene,shot)
        print("Completed animate(scene,shot)",flush=True)
        put(out,'grove',trees)
        put(out,'gate',gate)
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    report=world.confirm(out,raw)
    scene=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    floor=scene.objects['gulou_bld_north_02'].matrix_world
    steps=[]
    for j in range(-60,9):
        p=floor@Vector((0,j/4,2.69))
        hit,q,_,_,ob,_=scene.ray_cast(dg,p,(0,0,-1),distance=3)
        if not hit or not -.01<q.z<1.08:
            raise ValueError(('floor',j,q,ob))
        steps.append(round(q.z,4))
    if abs(steps[-1]-1.065)>.002 or len({v for v in steps if v>.10})<7:
        raise ValueError('Threshold and steps')
    rows=shot['poses']
    if scene.frame_end!=len(rows) or scene.render.fps!=shot['fps'] or scene.camera.name!='Gulou_03_Travel':
        raise ValueError('Timeline')
    # Check all scalar keys without evaluating the whole campus 912 times.
    cam=scene.camera
    curves=[*channels(cam),*channels(cam.data)]
    def entry(row):
        x,y,z,yaw,pitch,lens=row
        return {'location':(x,y,z),'rotation_euler':(pi/2+radians(pitch),0,radians(yaw)),'lens':(lens,)}
    expected=[entry(row) for row in rows]
    expected_keys={(name,i) for name,values in expected[0].items() for i in range(len(values))}
    if {(fc.data_path,fc.array_index) for fc in curves}!=expected_keys or len(curves)!=7:
        raise ValueError('Incomplete or duplicate camera curves')
    for fc in curves:
        if len(fc.keyframe_points)!=len(expected):
            raise ValueError('Missing camera keys')
        for idx,p in enumerate(fc.keyframe_points,1):
            target=expected[idx-1][fc.data_path][fc.array_index]
            if (fc.data_path!='lens' and p.interpolation!='LINEAR') or p.co.x!=idx or abs(p.co.y-target)>2e-5:
                raise ValueError(('Key drift',idx,fc.data_path,fc.array_index))
    print('Verified',len(curves)*len(rows),'camera key values',flush=True)
    for i in (0,78,208,417,639,681,742,834,len(rows)-1):
        scene.frame_set(i+1)
        x,y,z,r,p,l=rows[i]
        ob=scene.camera
        if ((ob.location-Vector((x,y,z))).length>2e-5 or abs(ob.data.lens-l)>2e-5 or
            abs(ob.rotation_euler.z-radians(r))>1e-5 or abs(ob.rotation_euler.x-radians(p)-pi/2)>1e-5):
            raise ValueError(('Animation drift',i+1))
    scene.frame_set(1)
    report.update(floor_axis_m=steps,frames=len(rows),fps=shot['fps'],edition='campus-03')
    for key,obj in report['linked'].items():
        c=scene.objects['gulou_bld_'+key+'_02'].instance_collection
        if not any('fittings_03' in ob.name for ob in c.all_objects):raise ValueError(('Unlinked fittings',key))
    if not verify:put(out,'campus',report)
    print('Verified',len(report['linked']),'assets /',len(steps),'floor probes /',len(rows),'camera poses',flush=True)
    if cache:
        import trace_export
        trace_export.export(cache)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--verify-only',action='store_true')
    p.add_argument('--geometry',type=Path)
    a=p.parse_args()
    run(a.out.resolve(),a.verify_only,a.geometry)
