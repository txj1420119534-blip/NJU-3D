"""Reopen a Gulou cut of Scene strips and actually render at its marked frames.

Numbers on the command line are Blender one-based frames. --pairs makes
an independent Cycles exposure from the source scene at the same instant.
Output is a fresh directory; originals are never overwritten or resaved.
"""
from pathlib import Path
import argparse,sys,json
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from live6 import MASTER,rd,sha,check_libraries


def run(o):
    path=o.file.resolve()
    report=rd(path.with_suffix('.audit.json'))
    if report['sha256']!=sha(path) or report['file']!=path.name:raise ValueError('Changed file')
    if (not 1<=o.samples<=512 or not 256<=o.width<=4096 or o.width%64 or o.threads<1
        or not set(o.frames)<=set(range(1,report['frames']+1)) or len(set(o.frames))!=len(o.frames)):
        raise ValueError('Exposure parameters')
    resp=dict(file=path.name,source=report['sha256'],width=o.width,height=o.width*27//64,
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
        data=dict(shot=strip['shot'],world=strip['scene'],camera=strip['camera'],local=local,
                  sequence=expose(master,i,f'Q{i:04}.png'))
        if o.pairs:
            data['single']=expose(source,local,f'S{i:04}.png')
            if source.camera.name!=strip['camera']:raise ValueError((i,'camera changed'))
        resp['frames'].append(data)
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
    run(p.parse_args())
