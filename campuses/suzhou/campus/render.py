"""Render named cameras from a saved Blender project in a new directory."""
from pathlib import Path
import bpy
import sys
import argparse
import time
import json
import resource
import math


def summer(scene,hour):
    """June-solstice study at Suzhou. Hours are apparent solar time."""
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from geometry import FIT,rotate
    latitude,declination,H=map(math.radians,(31.355,23.44,15*(hour-12)))
    c,s=math.cos,math.sin
    e=-c(declination)*s(H)
    n=c(latitude)*s(declination)-s(latitude)*c(declination)*c(H)
    z=s(latitude)*s(declination)+c(latitude)*c(declination)*c(H)
    if not 0<hour<24 or z<=0:raise ValueError("Daylight required")
    x,y=rotate(e,n,math.radians(FIT['meridian_convergence']))
    sun=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.location=(x*800,y*800,z*800)
    sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
    for node in scene.world.node_tree.nodes:
        if node.type=='TEX_SKY' and node.sky_type=='NISHITA':
            node.sun_elevation=math.asin(z)
            node.sun_rotation=math.atan2(-x,y)
    return [round(t,6) for t in (x,y,z)]


def main(argv):
    ap=argparse.ArgumentParser()
    ap.add_argument('blend',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('cameras',nargs='+')
    ap.add_argument('-w','--width',type=int,default=768)
    ap.add_argument('--height',type=int,help='override the 16:9 crop for architectural photo gates')
    ap.add_argument('--summer-hour',type=float,help='June solstice, local apparent solar hour')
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
    sc.render.resolution_x=args.width;sc.render.resolution_y=args.height or round(args.width*9/16)
    sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
    sc.render.threads_mode='FIXED';sc.render.threads=args.threads
    if args.exposure is not None:sc.view_settings.exposure=args.exposure
    solar=summer(sc,args.summer_hour) if args.summer_hour is not None else None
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
                 height=sc.render.resolution_y,samples=args.samples,solar=solar,
                 exposure=sc.view_settings.exposure,denoise=sc.cycles.use_denoising,
                 peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                 bytes=out.stat().st_size)
        with (args.out/"renders.jsonl").open('a') as log:print(json.dumps(rec),file=log)
        print("DONE",k,rec,flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    main(args)
