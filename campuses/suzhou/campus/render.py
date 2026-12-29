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


def twilight(scene):
    """Optional overcast blue hour for A12, approximate light, no HDRI."""
    rig=bpy.data.collections.get('98_road_dusk')
    if not rig:raise ValueError('Road dusk study requires the Nanyong lighting rig')
    rig.hide_render=False
    for ob in rig.objects:ob.data.color=(1.,.663,.338)
    for ob in scene.objects:
        if ob.type!='LIGHT':continue
        if ob.data.type=='SUN':ob.data.energy=0.
        if ob.name.startswith(('院落天光.','院落反射.')):ob.data.energy*=.115
        if ob.name.startswith('西南明廊.'):ob.data.energy*=.56
        if ob.name.startswith('椭圆厅外缘.'):ob.data.energy*=.68
    lamp=bpy.data.materials.get('suzhou_mat_opal_01')
    if lamp:
        surface=lamp.node_tree.nodes['Principled BSDF']
        surface.inputs['Emission Color'].default_value=(1.,.739,.458,1.)
        surface.inputs['Emission Strength'].default_value=5.76
    world=scene.world.node_tree
    n,l=world.nodes,world.links.new
    bg=n['Background']
    # Hemisphere with a lighter band toward the horizon. This world
    # also supplies the soft blue component in the window reflections.
    tc=n.new('ShaderNodeTexCoord')
    v=n.new('ShaderNodeSeparateXYZ')
    l(tc.outputs['Generated'],v.inputs[0])
    ramp=n.new('ShaderNodeValToRGB')
    a,b=ramp.color_ramp.elements
    a.position=.007;a.color=(.731,.866,1.,1.)
    b.position=.916;b.color=(.042,.211,.518,1.)
    l(v.outputs['Z'],ramp.inputs[0])
    l(ramp.outputs['Color'],bg.inputs['Color'])
    bg.inputs['Strength'].default_value=.431
    return 'road_dusk'


def main(argv):
    ap=argparse.ArgumentParser()
    ap.add_argument('blend',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('cameras',nargs='+')
    ap.add_argument('-w','--width',type=int,default=768)
    ap.add_argument('--height',type=int,help='override the 16:9 crop for architectural photo gates')
    light=ap.add_mutually_exclusive_group()
    light.add_argument('--summer-hour',type=float,help='June solstice, local apparent solar hour')
    light.add_argument('--road-dusk',action='store_true',help='Approximate twilight at the mountain road')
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
    if args.road_dusk:
        solar=twilight(sc)
        if args.exposure is None:sc.view_settings.exposure=1.14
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
