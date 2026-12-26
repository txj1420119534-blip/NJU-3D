"""Reopen a standalone study and render with or without the planting layer."""
import argparse
import json
from pathlib import Path
import resource
import time
import bpy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import viewpoints

VIEWS = ('hero','tower','south','east','lawn','overview','roof','cornerstone')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--output',type=Path,help='Keep the input run untouched')
    parser.add_argument('--width',type=int,default=1800)
    parser.add_argument('--samples',type=int,default=16)
    parser.add_argument('--views',nargs='+',choices=VIEWS+tuple(viewpoints.RIG),default=VIEWS)
    args = parser.parse_args()
    path = args.run.resolve()
    assert bpy.app.background
    bpy.ops.wm.open_mainfile(filepath=str(path/'north-study.blend'))
    if args.output:
        path = args.output.resolve()
        path.mkdir()
    viewpoints.install(inspection=True)
    scene = bpy.context.scene
    scene.cycles.samples = args.samples
    for view in args.views:
        start = time.perf_counter()
        output = path/(view+'.png')
        if output.exists():
            raise FileExistsError(output)
        scene.camera = bpy.data.objects[view]
        sheet = scene.camera.data.type == 'ORTHO'
        bpy.data.collections['Landscape'].hide_render = sheet or view in ('cornerstone','crest','roundel','wing')
        bpy.data.objects['Garden_Court'].hide_render = view in ('tower','archive')
        # The placeholder grove blocks the sight line of the documented north photo.
        for ob in bpy.data.collections['Landscape'].objects:
            if ob.name.startswith('Garden_Tree_') and ob.location.y > 10:
                ob.hide_render = view == 'reverse'
            if ob.name=='Garden_Column_1':
                ob.hide_render = view=='portal'  # leave the door joinery visible
            # The guessed tree belt beyond the lawn would enclose the photo cameras.
            if ob.name.startswith(('Garden_Tree_','Garden_Belt_','Garden_Border_')) and ob.location.y < -52:
                ob.hide_render = view in viewpoints.FIELD
        scene.render.film_transparent = sheet
        factor = {'south':1.35,'roof':1.35,'tower':.8,'east':.75,'cornerstone':.65,'axis':.66}.get(view,1.)
        w = 2*round(args.width*factor/2)
        h = round(w/scene.camera['aspect'])
        scene.render.resolution_x,scene.render.resolution_y = w,h
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        cam = scene.camera
        report = dict(camera=view, pose=[list(r) for r in cam.matrix_world],
                      lens_mm=cam.data.lens, shift_y=cam.data.shift_y, seed=scene.cycles.seed,
                       pixels=[w,h], samples=args.samples,
                      seconds=round(time.perf_counter()-start,3),
                      process_hwm_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))
        with (path/'render.jsonl').open('a') as fp:
            print(json.dumps(report), file=fp)
        print(report,flush=True)


if __name__ == '__main__':
    main()
