"""Append editable camera tracks to a new copy of the static scene.

At 24 fps the 8 Hz pedestrian controls have one key every third frame.
Markers bind the camera on the first frame of each shot. A separate open
checks every curve and the actual evaluated cameras at cuts and midpoints.
"""
import argparse
import hashlib
import json
from math import degrees
from pathlib import Path
import sys

import bpy
from mathutils import Vector

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/"survey"))
from frame import grid, load

FPS=24


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tracks(paths):
    start=1
    for path in paths:
        d=load(path)
        assert FPS%d["fps"]==0
        step=FPS//d["fps"]
        if d.get("obstacleCheck"):raise ValueError("Resolve camera conflicts first")
        for cut in d["shots"]:
            first=cut["first"]
            rows=d["frames"][first:first+cut["count"]]
            if len(rows)!=cut["count"]:raise ValueError(cut["key"])
            name="pk_tour_"+cut["key"]
            yield name,cut["title"],rows,start,step
            start+=step*len(rows)


def pose(row):
    x,y,z,u,v,w,lens=row
    eye=Vector((*grid(x,y),z))
    aim=Vector((*grid(u-x,v-y),w-z)).normalized()
    return eye,aim,lens


def channels(owner):
    # Blender 4.5 commonly shares one Action between an Object and its
    # Camera. The legacy action.fcurves sees only the first slot, not lens.
    data=owner.animation_data
    for layer in data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                if bag.slot==data.action_slot:
                    return bag.fcurves
    raise KeyError(owner.name)


def curves(owner,prop,values,start,step):
    setattr(owner,prop,values[0][0] if len(values[0])==1 else values[0])
    # Create the channels using Blender's own assignment for this datablock.
    owner.keyframe_insert(prop,frame=start)
    action=owner.animation_data.action
    action.name="Camera · "+owner.name
    for channel in channels(owner):
        if channel.data_path!=prop:continue
        points=channel.keyframe_points
        points.add(len(values)-1)
        index=channel.array_index
        coordinates=[n for k,value in enumerate(values) for n in (start+step*k,value[index])]
        points.foreach_set("co",coordinates)
        for p in points:p.interpolation="LINEAR"
        channel.update()


def insert(scene,camera_set,name,title,rows,start,step):
    cam=bpy.data.cameras.new(name)
    cam.sensor_width=36;cam.sensor_fit="HORIZONTAL";cam.clip_start=.046;cam.clip_end=11700
    obj=bpy.data.objects.new(name,cam)
    camera_set.objects.link(obj)
    obj.rotation_mode="QUATERNION"
    obj["label"]=title;obj["control_interval"]=step;obj["controls"]=len(rows)
    locations=[];quaternions=[];lenses=[]
    for row in rows:
        eye,aim,lens=pose(row)
        q=aim.to_track_quat("-Z","Y")
        if quaternions and q.dot(quaternions[-1])<0:q.negate()
        locations.append(eye);quaternions.append(q);lenses.append([lens])
    curves(obj,"location",locations,start,step)
    curves(obj,"rotation_quaternion",quaternions,start,step)
    curves(cam,"lens",lenses,start,step)
    marker=scene.timeline_markers.new(title,frame=start);marker.camera=obj
    return obj


def compose(args):
    if args.output.exists():raise FileExistsError(args.output)
    scene=bpy.context.scene
    scene.render.fps=FPS;scene.render.fps_base=1.
    scene.render.resolution_x=1280;scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    scene.frame_start=1
    bank=bpy.data.collections.new("09 · Camera tracks")
    scene.collection.children.link(bank)
    first=None;notes=[]
    for index,(name,title,rows,start,step) in enumerate(tracks(args.tracks),1):
        obj=insert(scene,bank,name,title,rows,start,step)
        if first is None:first=obj
        end=start+len(rows)*step-1
        notes.append(f"{index:02}   {start:5} – {end:5}    {title}    {name}")
    scene.frame_end=end
    scene.camera=first;scene.frame_set(1)
    scene["track_source_sha256"]=" ".join(map(digest,args.tracks))
    bpy.data.texts.new("导览与摄影机.txt").write(
        "浦口校区 · 24 帧/秒，轨道与步行摄影机\n"
        "切换至摄影机视图，按时间标记跳转。15 个电影镜头后接六段步行和一段变速长镜头。\n"
        "步行每三帧一个控制点，中间使用线性插值。人物和车辆是静态物件。\n"
        "科学会堂内部为推估，非导航或测量工具。版权和底图署名见 NOTICE.txt。\n\n"+"\n".join(notes))
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()),compress=True,check_existing=True)


def get_values(owner,prop,arity,index):
    pool=channels(owner)
    return [next(q for q in pool if q.data_path==prop and q.array_index==k).keyframe_points[index].co.y for k in range(arity)]


def inspect(args):
    if args.output.exists():raise FileExistsError(args.output)
    from mathutils import Quaternion
    s=bpy.context.scene
    assert s["track_source_sha256"]==" ".join(map(digest,args.tracks))
    assert s.render.fps==FPS
    result=dict(file=args.scene.name,sha256=digest(args.scene),fps=FPS,frames=s.frame_end,
                markers=len(s.timeline_markers),controls=0,cameras=[],samples=[])
    largest=angle=lens_gap=0
    ray=Vector((0,0,-1))
    for name,title,rows,start,step in tracks(args.tracks):
        cam=bpy.data.objects[name]
        end=start+len(rows)*step-1
        intervals=[]
        for owner in (cam,cam.data):
            for channel in channels(owner):
                points=channel.keyframe_points
                assert len(points)==len(rows)
                assert all(p.co.x==start+k*step and p.interpolation=="LINEAR" for k,p in enumerate(points))
                intervals.append((points[0].co.x,points[-1].co.x))
        assert len(intervals)==8
        result["cameras"].append(dict(name=name,title=title,first=start,last=end,
                                      controls=len(rows),frames_per_key=step))
        result["controls"]+=len(rows)
        for k,row in enumerate(rows):
            eye,aim,lens=pose(row)
            loc=Vector(get_values(cam,"location",3,k))
            rotation=Quaternion(get_values(cam,"rotation_quaternion",4,k)).normalized()
            actual=get_values(cam.data,"lens",1,k)[0]
            largest=max(largest,(loc-eye).length)
            angle=max(angle,degrees((rotation@ray).angle(aim)))
            lens_gap=max(lens_gap,abs(actual-lens))
        for k in (0,len(rows)//2,len(rows)-1):
            frame=start+k*step
            s.frame_set(frame)
            eye,aim,lens=pose(rows[k])
            assert s.camera==cam,(frame,s.camera.name,name)
            matrix=cam.matrix_world
            px=(matrix.translation-eye).length
            da=degrees((matrix.to_quaternion()@ray).angle(aim))
            assert px<.001 and da<.075 and abs(cam.data.lens-lens)<.001
            result["samples"].append(dict(camera=name,frame=frame,position_m=px,angle_deg=da))
    assert end==s.frame_end
    assert result["markers"]==len(result["cameras"])
    assert largest<.001 and angle<.075 and lens_gap<.001
    result.update(max_position_m=largest,max_axis_error_deg=angle,max_lens_mm=lens_gap)
    with args.output.open("x") as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print("Evaluated",len(result["samples"]),"checked",result["controls"],"controls",s.frame_end,"frames")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["build","verify"])
    p.add_argument("scene",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("tracks",type=Path,nargs="+")
    args=p.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(args.scene.resolve()),load_ui=False,use_scripts=False)
    (compose if args.command=="build" else inspect)(args)
