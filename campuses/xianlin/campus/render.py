"""Reopen one assembly and render listed calibrated cameras with native CPU Cycles."""
import argparse
import json
from pathlib import Path
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import light
import display


def render(args):
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .045 if args.samples < 24 else .025
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = not args.raw
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = args.bounces
    scene.cycles.transmission_bounces = args.bounces
    scene.cycles.diffuse_bounces = min(3, args.bounces)
    scene.cycles.glossy_bounces = min(4, args.bounces)
    scene.cycles.sample_clamp_indirect = 8.
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = args.threads
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.use_compositing = not args.plain
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    args.folder.mkdir(parents=True, exist_ok=True)
    index = {o.name[8:].casefold():o.name[8:] for o in scene.objects
             if o.type=='CAMERA' and o.name.startswith('xl_view_')}
    unknown = [tag for tag in args.views if tag.casefold() not in index]
    if unknown:
        raise ValueError(f'Unknown camera {unknown}. Choices: {sorted(index.values())}')
    if args.fountain and not scene.get(display.KEY):
        raise ValueError('Run studio.py --show to include a lake display')
    display.on(scene, args.fountain)
    if args.plaza_sun and (args.entry_sun is not None or args.winter or args.mood or args.fountain):
        raise ValueError('--plaza-sun is a separate daylight treatment')
    if args.winter:
        if args.mood or args.ev is not None or args.fountain:
            raise ValueError('The overcast check has its own exposure and lighting')
        import winter
        winter.season(scene)
    if args.entry_sun is not None and (args.winter or args.fountain or args.mood not in (None,'day')
                                      or any(not v.casefold().startswith('du_') for v in args.views)):
        raise ValueError('--entry-sun applies to daylight Du Xia views only')
    active = None
    beam = None
    for requested in args.views:
        tag = index[requested.casefold()]
        t = time.monotonic()
        obj = bpy.data.objects['xl_view_'+tag]
        scene.camera = obj
        ev = args.ev if args.ev is not None else obj.get('ev')
        mood = args.mood or obj.get('mood', 'day')
        # Re-evaluating wind drivers needlessly invalidates the BVH. For a
        # change of camera alone only the aerial perspective varies.
        if args.plaza_sun:
            mood='plaza'
            if beam is None:
                beam=light.plaza(scene,args.ev)
            depth=light.MOODS['day'][-2]+4.4*max(0.,obj.location.z)
            scene.world.mist_settings.depth=depth
            scene.node_tree.nodes['AirDepth'].inputs[1].default_value=depth
        elif args.entry_sun is not None:
            mood='day'
            if beam is None:
                light.select(scene,mood)
                beam=light.align_entrance(scene,args.entry_sun)
            scene.view_settings.exposure = .633 if args.ev is None else args.ev
        elif args.winter:
            if active is None:
                light.select(scene,'day')
                winter.sky(scene)
                active='overcast'
            mood='overcast'
        elif active != (mood,ev):
            light.select(scene, mood, ev)
            active = mood,ev
        else:
            depth = light.MOODS[mood][-2]+4.4*max(0.,obj.location.z)
            scene.world.mist_settings.depth = depth
            if 'AirDepth' in scene.node_tree.nodes:
                scene.node_tree.nodes['AirDepth'].inputs[1].default_value = depth
        if scene.frame_current!=args.frame:
            scene.frame_set(args.frame)
        aspect = args.aspect or obj.get('aspect', 16/9)
        scene.render.resolution_x = args.width
        scene.render.resolution_y = round(args.width/aspect)
        path = args.folder / (tag+'.png')
        if path.exists():
            raise FileExistsError(path)
        scene.render.filepath = str(path.resolve())
        bpy.ops.render.render(write_still=True)
        stats = dict(view=tag, eye=list(obj.location), aim=list(obj['aim']), aspect=aspect, lens=obj.data.lens,
                     width=args.width, height=scene.render.resolution_y, mood=mood, ev=scene.view_settings.exposure,
                     seconds=round(time.monotonic()-t, 3), samples=args.samples, denoise=not args.raw, frame=args.frame, fountain=args.fountain)
        if beam is not None:
            stats['plaza_sun' if args.plaza_sun else 'entry_sun']=beam
        print('SHOT', stats, flush=True)
        path.with_suffix('.json').write_text(json.dumps(stats, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('blend', type=Path)
    p.add_argument('folder', type=Path)
    p.add_argument('views', nargs='+')
    p.add_argument('-w', '--width', type=int, default=640)
    p.add_argument('-s', '--samples', type=int, default=6)
    p.add_argument('--aspect', type=float)
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--mood', choices=light.MOODS)
    p.add_argument('--ev', type=float)
    p.add_argument('--frame', type=int, default=1)
    p.add_argument('--fountain', action='store_true', help='Enable the animated evening display')
    p.add_argument('--raw', action='store_true')
    p.add_argument('--bounces', type=int, default=5)
    p.add_argument('--winter', action='store_true', help='Use overcast lighting and a late December planting study')
    p.add_argument('--entry-sun', type=float, metavar='GRID_DEG',
                   help='Apply the observed foyer shadow profile at this grid azimuth, e.g. 135.5')
    p.add_argument('--plaza-sun', action='store_true', help='Clear afternoon from L10 east board shadow')
    p.add_argument('--plain', action='store_true')
    render(p.parse_args())
    # Dispose persistent BVHs and the evaluated shape keys before bpy's
    # interpreter shutdown handlers. Keep this separate from the render.
    bpy.context.scene.render.use_persistent_data = False
    bpy.ops.wm.read_factory_settings(use_empty=True)
