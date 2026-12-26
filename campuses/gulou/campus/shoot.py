"""Render stills and retain explicit projection records for cross-version review."""
import argparse
import json
import resource
import sys
import time
from pathlib import Path

import bpy

MATCH = {'autumn':(960,638,5),'portal':(1000,667,6), 'lobby':(1152,720,16),'stairs':(1152,720,16),
         'east':(1120,700,7),'gate':(960,600,6),'stalls':(960,600,8),'balcony':(960,600,8),'tiles':(960,600,6)}


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    for lib in bpy.data.libraries:
        if lib.is_missing:
            raise FileNotFoundError(lib.filepath)
    return scene


def pose(cam):
    bpy.context.view_layer.update()
    c = cam.data
    return dict(matrix=[list(r) for r in cam.matrix_world],lens=c.lens,shift=[c.shift_x,c.shift_y],
                sensor=[c.sensor_width,c.sensor_height],fit=c.sensor_fit,projection=c.type,scale=c.ortho_scale)


def compare(old, new, keys):
    old_scene=load(old)
    first={k:pose(old_scene.objects[k]) for k in keys}
    scene=load(new)
    for k in keys:
        current=pose(scene.objects[k])
        old_view=first[k]
        for field in current:
            if field=='matrix':
                error=max(abs(a-b) for r,q in zip(current[field],old_view[field]) for a,b in zip(r,q))
                if error>2e-6:
                    raise ValueError(f'{k} pose mismatch: {error}')
            elif current[field]!=old_view[field]:
                raise ValueError(f'{k} {field} changed: {current[field]} vs {old_view[field]}')
    return first


def render(scene,dest,key,width,samples):
    camera=scene.objects[key]
    scene.camera=camera
    if '04 Courtyard' in bpy.data.collections:
        bpy.data.collections['04 Courtyard'].hide_render=key not in ('east','court','tiles','gate')
    if 'Landscape' in bpy.data.collections:
        bpy.data.objects['Garden_Column_1'].hide_render=key=='portal'
        # The matched autumn photograph was taken beyond the proxy tree belt.
        for ob in bpy.data.collections['Landscape'].objects:
            if ob.name.startswith(('Garden_Tree_','Garden_Belt_','Garden_Border_')) and ob.location.y < -52:
                ob.hide_render=key=='autumn'
    ortho=camera.data.type=='ORTHO' and scene.get('study')!='campus'
    if "04 West garden" in bpy.data.collections:
        bpy.data.collections["04 West garden"].hide_render=ortho
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=ortho
    scene.render.image_settings.color_mode='RGBA' if ortho else 'RGB'
    path=dest/(key+'.png')
    if path.exists():
        raise FileExistsError(path)
    w,h,n=MATCH.get(key,(width,round(width/camera.get('aspect',1.6)),samples))
    if width:
        h=round(h*width/w)
        w=width
    if samples:
        n=samples
    if not w or not n:
        raise ValueError('Set --width and --samples for non-comparison views')
    scene.render.resolution_x,scene.render.resolution_y=w,h
    scene.render.resolution_percentage=100
    scene.cycles.samples=n
    scene.render.filepath=str(path)
    start=time.monotonic()
    bpy.ops.render.render(write_still=True)
    report=dict(camera=key,pose=pose(camera),pixels=[w,h],samples=n,seed=scene.cycles.seed,
                engine=scene.render.engine,seconds=round(time.monotonic()-start,3),
                peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2))
    with (dest/(key+'.json')).open('x') as f:
        json.dump(report,f,indent=2)
    print(report,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('project',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('views',nargs='+')
    p.add_argument('--width',type=int,default=0)
    p.add_argument('--samples',type=int,default=0)
    p.add_argument('--check-old',type=Path)
    p.add_argument('--seed',type=int,help='Override the saved seed for a matched re-shoot')
    p.add_argument('--check-only',action='store_true')
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    if args.check_old:
        checked=compare(args.check_old,args.project,args.views)
        with (args.out/('checked-'+args.views[0]+'.json')).open('x') as stream:
            json.dump(checked,stream,indent=2)
        print('Matched camera parameters:',args.views)
        scene=bpy.context.scene
    else:
        scene=load(args.project)
    if args.seed is not None:
        scene.cycles.seed=args.seed
    if not args.check_only:
        for view in args.views:
            render(scene,args.out.resolve(),view,args.width,args.samples)
