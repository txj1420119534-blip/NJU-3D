"""Render named cameras from a saved Blender project in a new directory."""
from pathlib import Path
import bpy
import sys
import argparse
import time
import json
import resource


def main(argv):
    ap=argparse.ArgumentParser()
    ap.add_argument('blend',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('cameras',nargs='+')
    ap.add_argument('-w','--width',type=int,default=768)
    ap.add_argument('-s','--samples',type=int,default=5)
    ap.add_argument('-j','--threads',type=int,default=2)
    ap.add_argument('--exposure',type=float,default=None)
    ap.add_argument('--no-denoise',action='store_true')
    args=ap.parse_args(argv)
    args.out.mkdir(exist_ok=False,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=args.samples
    sc.cycles.use_denoising=not args.no_denoise
    sc.render.resolution_x=args.width;sc.render.resolution_y=round(args.width*9/16)
    sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
    sc.render.threads_mode='FIXED';sc.render.threads=args.threads
    if args.exposure is not None:sc.view_settings.exposure=args.exposure
    for k in args.cameras:
        cam=sc.objects["Suzhou_Walk" if k.isdigit() else k]
        if k.isdigit():sc.frame_set(int(k))
        out=args.out/(k+".png")
        if out.exists():raise FileExistsError(out)
        sc.camera=cam
        sc.render.filepath=str(out.resolve())
        start=time.monotonic()
        result=bpy.ops.render.render(write_still=True)
        if "FINISHED" not in result or out.stat().st_size<500:raise RuntimeError(k)
        rec=dict(view=k,seconds=round(time.monotonic()-start,3),width=args.width,
                 samples=args.samples,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                 bytes=out.stat().st_size)
        with (args.out/"renders.jsonl").open('a') as log:print(json.dumps(rec),file=log)
        print("DONE",k,rec,flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    main(args)
