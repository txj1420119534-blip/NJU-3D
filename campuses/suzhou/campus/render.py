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
    grid=math.radians(FIT['meridian_convergence'])
    x,y=rotate(e,n,grid-scene.get('asset_yaw_rad',0.))
    sun=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.location=(x*800,y*800,z*800)
    sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
    for node in scene.world.node_tree.nodes:
        if node.type=='TEX_SKY' and node.sky_type=='NISHITA':
            node.sun_elevation=math.asin(z)
            # Nishita azimuth is clockwise from local +Y in Cycles 4.5.
            node.sun_rotation=math.atan2(x,y)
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
        if ob.name.startswith(('南翼','端墙反射','西翼南窗','西翼侧面')):
            ob.data.color=(1.,.482,.217)
            if ob.name.startswith(('南翼','端墙反射')):ob.data.energy*=.258
        if ob.name.startswith('南檐.'):ob.data.color=(1.,.507,.176)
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


def field_sky(scene):
    """A world-space sunset for the oblique shot. No photograph or back plate."""
    twilight(scene)
    world=scene.world.node_tree
    n,l=world.nodes,world.links.new
    def node(key,x,y):
        q=n.new('ShaderNode'+key)
        q.location=(x,y)
        return q
    def ramp(source,keys,u,v):
        q=node('ValToRGB',u,v)
        q.color_ramp.interpolation='B_SPLINE'
        el=q.color_ramp.elements
        el.remove(el[1])
        for i,(t,color) in enumerate(keys):
            a=el[0] if not i else el.new(t)
            a.position=t
            a.color=(*color,1.)
        l(source,q.inputs[0])
        return q.outputs[0]
    vector=node('TexCoord',-1630,-442).outputs['Generated']
    stretch=node('VectorMath',-1420,-588)
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1.39,1.39,8.664)
    l(vector,stretch.inputs[0])
    clouds=node('TexNoise',-1188,-601)
    clouds.inputs['Scale'].default_value=3.755
    clouds.inputs['Detail'].default_value=5.366
    clouds.inputs['Roughness'].default_value=.596
    clouds.inputs['Distortion'].default_value=.489
    l(stretch.outputs[0],clouds.inputs[0])
    warp=node('Math',-957,-581);warp.operation='MULTIPLY_ADD'
    l(clouds.outputs[0],warp.inputs[0])
    warp.inputs[1].default_value=.267;warp.inputs[2].default_value=-.119
    axes=node('SeparateXYZ',-1251,-237);l(vector,axes.inputs[0])
    d=node('Math',-736,-365);d.operation='ADD'
    l(axes.outputs[2],d.inputs[0]);l(warp.outputs[0],d.inputs[1])
    sun=node('Math',-926,-115);sun.operation='MULTIPLY_ADD';sun.use_clamp=True
    l(axes.outputs[0],sun.inputs[0])
    sun.inputs[1].default_value=-1.92;sun.inputs[2].default_value=-.92
    cold=ramp(d.outputs[0],[(0.,(1.31,1.62,2.29)),(.354,(.364,.572,.904)),
                            (.881,(.044,.089,.264))],-445,-805)
    warm=ramp(d.outputs[0],[(0.,(1.493,.907,.764)),(.1,(3.738,2.212,1.667)),
                            (.19,(1.544,1.192,1.486)),(.344,(.311,.453,.811)),
                            (.94,(.044,.099,.237))],-445,-362)
    mix=node('MixRGB',-142,-504)
    for i,c in enumerate((sun.outputs[0],cold,warm)):l(c,mix.inputs[i])
    l(mix.outputs[0],n['Background'].inputs['Color'])
    return 'field_dusk'


def main(argv):
    ap=argparse.ArgumentParser()
    ap.add_argument('blend',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('cameras',nargs='+')
    ap.add_argument('-w','--width',type=int,default=768)
    ap.add_argument('--height',type=int,help='override the 16:9 crop for architectural photo gates')
    light=ap.add_mutually_exclusive_group()
    light.add_argument('--summer-hour',type=float,help='June solstice, local apparent solar hour')
    light.add_argument('--road-dusk',action='store_true',help='Approximate twilight at the mountain road')
    light.add_argument('--field-dusk',action='store_true',help='Twilight with a procedural western sky')
    ap.add_argument('-s','--samples',type=int,default=5)
    ap.add_argument('-j','--threads',type=int,default=2)
    ap.add_argument('--exposure',type=float,default=None)
    ap.add_argument('--solar-diameter',type=float,
                    help='angular diameter in degrees for a summer sun study')
    ap.add_argument('--no-denoise',action='store_true')
    args=ap.parse_args(argv)
    if args.solar_diameter is not None and (args.summer_hour is None or
                                           not .1<=args.solar_diameter<=8):
        ap.error('--solar-diameter requires --summer-hour and a value in [0.1,8]')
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
    if args.solar_diameter is not None:
        sun=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
        sun.data.angle=math.radians(args.solar_diameter)
    if args.road_dusk or args.field_dusk:
        solar=field_sky(sc) if args.field_dusk else twilight(sc)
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
                 solar_diameter=args.solar_diameter,
                 exposure=sc.view_settings.exposure,denoise=sc.cycles.use_denoising,
                 peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                 bytes=out.stat().st_size)
        with (args.out/"renders.jsonl").open('a') as log:print(json.dumps(rec),file=log)
        print("DONE",k,rec,flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    main(args)
