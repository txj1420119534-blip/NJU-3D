"""Render only the selected local scenes in the already reopened study."""
from argparse import ArgumentParser
import json
from pathlib import Path
import struct
import sys
import time

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stair_native import MAIN,EARLY,SHIFT,ORIGINAL,NAME,TRIAL,MODEL,sha,require,save

VIEWS={'Angle15':(SHIFT,ORIGINAL,None,1),'Eye':(MAIN,EARLY,'SZ08_Eye',1),
       'Over':(MAIN,EARLY,'SZ08_Over',1),
       **{f'F{69+j}':(MAIN,EARLY,None,1+24*j) for j in range(4)}}


def render(folder,out,views,samples):
    project=folder/NAME
    read=json.loads((folder/'readback.json').read_bytes())
    require((sha(project),TRIAL,MODEL)==(read['project'],read['trial'],read['base']),'edition')
    require(1<=samples<=128 and len(set(views))==len(views),'settings')
    bpy.ops.wm.open_mainfile(filepath=str(project.resolve()),load_ui=False,use_scripts=False)
    require(bpy.app.version==(4,5,16),'version')
    out.mkdir()
    report=dict(project=read['project'],samples=samples,engine='CYCLES',seed=28123,views={})
    for k in views:
        after,before,camera,frame=VIEWS[k]
        for name,prefix in [(after,'After_'),(before,'Before_')]:
            sc=bpy.data.scenes[name]
            bpy.context.window.scene=sc
            if camera:
                sc.camera=sc.objects[camera]
            else:
                sc.camera=sc.objects['SZ08_Angle15' if name in (SHIFT,ORIGINAL) else 'SZ08_F69_72']
            sc.frame_set(frame)
            bpy.context.view_layer.update()
            sc.render.threads_mode='FIXED'
            sc.render.threads=1
            sc.cycles.samples=samples
            sc.cycles.seed=report['seed']
            sc.cycles.use_adaptive_sampling=False
            dest=out/(prefix+k+'.png')
            sc.render.filepath=str(dest.resolve())
            t=time.monotonic()
            require('FINISHED' in bpy.ops.render.render(scene=name,write_still=True),'render')
            with dest.open('rb') as f:
                header=f.read(24)
            expected=tuple(read['scenes'][name]['size'])
            require(header[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',header[-8:])==expected,'size')
            entry=dict(camera=sc.camera.name,frame=frame,size=expected,sha256=sha(dest),
                       seconds=round(time.monotonic()-t,3))
            report['views'][dest.name]=entry
            save(dest.with_suffix('.json'),entry)
            print(dest.name,entry,flush=True)
    require(sha(project)==read['project'],'file modified')
    save(out/'renders.json',report)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('views',nargs='+',choices=VIEWS)
    p.add_argument('--samples',type=int,default=8)
    a=p.parse_args()
    render(a.folder,a.out,a.views,a.samples)
