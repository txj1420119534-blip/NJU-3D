"""Read the portable Journey rig with scripts disabled and check late water cues."""
import argparse
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import alignment
import hydraulics as flow
import timeline


def run(a):
    edit=json.loads(a.edit.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.data.scenes[timeline.TITLE]
    bpy.context.window.scene=scene
    bpy.context.evaluated_depsgraph_get()
    frames=edit['frames']
    if scene.frame_end!=len(frames) or edit['fps']!=scene.render.fps:
        raise ValueError('Unexpected frame range')
    active=[j+1 for j,row in enumerate(frames) if row.get('fountain')]
    if len(active)!=round(flow.PERIOD*edit['fps']) or np.max(np.diff(active))>1:
        raise ValueError('Check the water-show duration')
    lamps={int(m.group(1)):obj for obj in scene.objects if
           (m:=re.match(r'xl_lake_led_([0-9]+)',obj.name))}
    streams=[ob for ob in scene.objects if ob.get('xl_dynamic')=='ballistic_spray']
    jets=list(flow.emitters(alignment.OFFSET))
    if len(lamps)!=len(jets)//3 or len(streams)!=2:
        raise ValueError('Missing lamps, spray or jets')
    shots=[]
    for f in (1,active[0]-1,*active[::61],active[-1],active[-1]+1,len(frames)):
        scene.frame_set(f)
        row=frames[f-1]
        show=bool(row.get('fountain'))
        objs=[*lamps.values(),*streams]
        if any(ob.hide_render==show or ob.hide_viewport==show for ob in objs):
            raise ValueError('Incorrect display switch at '+str(f))
        delta=[]
        if show:
            for index,obj in lamps.items():
                want=flow.colour(jets[index],row['t'])
                delta.append(np.abs(np.array(obj.data.color)-want).max())
        times=[ob.data.shape_keys.eval_time for ob in streams]
        shots.append(dict(frame=f,visible=show,energy=scene.objects['XL · Solar disc'].data.energy,
                          max_colour_error=max(delta,default=None),keys=times))
    if len({i['keys'][0] for i in shots if i['visible']})<7:
        raise ValueError('The water trajectory does not animate on the second scene')
    peak=max(s['max_colour_error'] for s in shots if s['visible'])
    report=dict(lamps=len(lamps),water=shots,show=[active[0],active[-1]],
                max_colour_error=peak)
    with a.report.open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print(report['show'],len(lamps),peak,flush=True)
    if peak>.0003:
        raise ValueError('The light colours do not follow the water show')
    if a.image:
        if a.image.exists() or a.image.suffix!='.png':
            raise ValueError('Choose an unused PNG')
        scene.frame_set(a.frame)
        scene.render.resolution_x=a.width
        scene.render.resolution_y=round(a.width*9/16)
        scene.render.resolution_percentage=100
        scene.render.threads_mode='FIXED'
        scene.render.threads=a.threads
        scene.cycles.samples=a.samples
        scene.cycles.use_denoising=True
        scene.render.filepath=str(a.image.resolve())
        bpy.ops.render.render(write_still=True,scene=scene.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('blend','edit','report'):
        p.add_argument(k,type=Path)
    p.add_argument('--image',type=Path)
    p.add_argument('--frame',type=int,default=10325)
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--samples',type=int,default=7)
    try:
        run(p.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
