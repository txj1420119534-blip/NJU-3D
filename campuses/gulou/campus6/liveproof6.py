"""Reopen a Gulou cut of Scene strips and actually render at its marked frames.

Numbers on the command line are Blender one-based frames. --pairs makes
an independent Cycles exposure from the source scene at the same instant.
Output is a fresh directory; originals are never overwritten or resaved.
"""
from pathlib import Path
import argparse,sys,json
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from live6 import MASTER,MAIN,rd,sha,check_libraries


def surround(scene,frame,keep,far):
    """Discard only entire out-of-frustum sets for a constrained proof.

    Keep a sphere of shadow casters and a margin around the photographed
    gate. A whole building remains if a single instance can reach the gate.
    No edit is saved. Full renders and both independent rooms skip this.
    """
    import numpy as np
    win=bpy.context.window
    win.scene=scene
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    cam=scene.camera.evaluated_get(deps)
    m=np.array(cam.matrix_world.inverted())
    projection=np.array(cam.calc_matrix_camera(deps,x=scene.render.resolution_x,
                                                    y=scene.render.resolution_y))
    proj=projection@m
    if cam.data.type!='PERSP' or m.shape!=(4,4):raise ValueError('Expected perspective camera')
    centre=np.array(cam.matrix_world.translation)
    objects={o.name:o for o in scene.objects}
    corners=[]
    names=[]
    for item in deps.object_instances:
        obj=item.object
        if obj.type!='MESH' or not item.show_self or obj.hide_render:continue
        top=item.parent.original if item.parent else obj.original
        # Preserve unrecognised and nested references.
        if objects.get(top.name)!=top:continue
        box=np.array(obj.bound_box)
        if box.shape!=(8,3) or np.all(box==-1):continue
        local=np.array(item.matrix_world)
        corners.append(box@local[:3,:3].T+local[:3,3])
        names.append(top.name)
    corners=np.array(corners)
    xyz=corners@proj[:3,:3].T+proj[:3,3]
    w=corners@proj[3,:3]+proj[3,3]
    # By default preserve the distant skyline through windows.
    # Allow 25% extra field and 2 m on all four sides.
    away=(w.max(axis=1)<-2.)
    for axis in (0,1):
        for sign in (-1,1):
            away|=(sign*xyz[:,:,axis]>1.25*w+2.).all(axis=1)
    # Axis-aligned enclosure is conservative even for a rotated mesh.
    delta=np.maximum(0.,np.maximum(corners.min(axis=1)-centre,centre-corners.max(axis=1)))
    d2=(delta**2).sum(axis=1)
    away&=d2>keep**2
    if far:away|=d2>far**2
    selected=set(names)-{k for k,b in zip(names,away) if not b}
    hidden=[]
    for name in sorted(selected):
        obj=objects[name]
        if obj.hide_render or obj.type not in ('MESH','EMPTY'):continue
        obj.hide_render=True
        hidden.append(obj)
    print('Proof surround',frame,len(names),'mesh occurrences;',len(hidden),'distant sets omitted',flush=True)
    return hidden


def run(o):
    path=o.file.resolve()
    report=rd(path.with_suffix('.audit.json'))
    if report['sha256']!=sha(path) or report['file']!=path.name:raise ValueError('Changed file')
    if (not 1<=o.samples<=512 or not 256<=o.width<=4096 or o.width%64 or o.threads<1
        or not set(o.frames)<=set(range(1,report['frames']+1)) or len(set(o.frames))!=len(o.frames)):
        raise ValueError('Exposure parameters')
    if o.surround is not None and not (8.<=o.surround<=1000.):raise ValueError('Surround in metres')
    if o.horizon is not None and not (o.surround and o.surround<o.horizon<=3000.):raise ValueError('Proof horizon')
    resp=dict(file=path.name,source=report['sha256'],width=o.width,height=o.width*27//64,
              surround=o.surround,horizon=o.horizon,
              samples=o.samples,frames=[],version=bpy.app.version_string)
    folder=o.folder.resolve()
    folder.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
    win=bpy.context.window
    master=bpy.context.scene
    if master.name!=MASTER or check_libraries(path.parent)!=report['libraries']:raise ValueError('Libraries')
    for s in bpy.data.scenes:
        r=s.render
        r.threads_mode='FIXED'
        r.threads=o.threads
        r.resolution_x=o.width
        r.resolution_y=resp['height']
        r.resolution_percentage=100
        r.image_settings.file_format='PNG'
        r.image_settings.color_mode='RGB'
        r.image_settings.color_depth='8'
        r.image_settings.compression=16
        r.use_overwrite=False
        r.use_persistent_data=False
        s.cycles.samples=o.samples
        s.cycles.use_adaptive_sampling=False
        s.cycles.use_animated_seed=False
        s.cycles.seed=61071
    def expose(s,frame,name):
        win.scene=s
        s.frame_set(frame)
        shot=folder/name
        s.render.filepath=str(shot)
        if shot.exists():raise FileExistsError(shot)
        if bpy.ops.render.render(write_still=True)!={'FINISHED'}:raise ValueError('Render')
        if shot.stat().st_size<1100:raise ValueError('Unexpected PNG')
        return dict(file=name,frame=frame,sha256=sha(shot),space=s.view_settings.view_transform,
                    gain=s.view_settings.exposure)
    for i in o.frames:
        strip,=[t for t in report['live'] if t['first']<=i<=t['last']]
        source=bpy.data.scenes[strip['scene']]
        local=strip['local']+i-strip['first']
        print('Rendering',i,'shot',strip['shot'],source.name,'local',local,flush=True)
        hidden=surround(source,local,o.surround,o.horizon) if o.surround and source.name==MAIN else []
        data=dict(shot=strip['shot'],world=strip['scene'],camera=strip['camera'],local=local,omitted=len(hidden),
                  sequence=expose(master,i,f'Q{i:04}.png'))
        if o.pairs:
            data['single']=expose(source,local,f'S{i:04}.png')
            if source.camera.name!=strip['camera']:raise ValueError((i,'camera changed'))
        resp['frames'].append(data)
        for ob in hidden:ob.hide_render=False
        print('Ready',data,flush=True)
    with (folder/'report.json').open('x',encoding='utf8') as f:
        json.dump(resp,f,ensure_ascii=False,indent=1,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['file','folder']:p.add_argument(k,type=Path)
    p.add_argument('frames',type=int,nargs='+')
    p.add_argument('--width',type=int,default=512)
    p.add_argument('--samples',type=int,default=3)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--pairs',action='store_true')
    p.add_argument('--surround',type=float,help='proof only, keep near out-of-view casters within this distance in metres')
    p.add_argument('--horizon',type=float,help='proof only, omit sets beyond this distance, even in the field of view')
    run(p.parse_args())
