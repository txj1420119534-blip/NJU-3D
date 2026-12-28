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


def sun_at(value):
    from datetime import datetime
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'film/daylight'))
    from solar import sun
    t = datetime.strptime(value, '%Y-%m-%dT%H:%M')
    row = sun(t.date().isoformat(), t.hour*60 + t.minute)
    if row['elevation'] < 3.:
        raise ValueError('Use a daytime solar elevation of at least 3 degrees')
    return dict(local=value+'+08:00', **row)


def render(args):
    if args.air_depth is not None and not 100. <= args.air_depth <= 100000.:
        raise ValueError('Use 100–100000 metres for the AirDepth composite')
    if args.december:
        if args.air_depth or args.plain or any(v.casefold() not in ('inscription','gold2','gatedec') for v in args.views):
            raise ValueError('The December study uses the full composite and gate views only')
        args.winter = True
    exhibit_note = None
    if args.art_entry is not None or args.installation is not None:
        expected = 'weststep' if args.art_entry is not None else 'xingyun2025'
        if (args.mood or args.entry_sun is not None or args.plaza_sun or args.ev is not None or
                args.winter or args.sun_time or args.terrace or args.lantern or args.court is not None or
                args.fountain or [v.casefold() for v in args.views] != [expected]):
            raise ValueError('Use --art-entry for WestStep or --installation for Xingyun2025 by itself')
    lantern_note = None
    if args.lantern:
        if (args.mood or args.entry_sun is not None or args.plaza_sun or
                args.winter or args.sun_time or args.terrace or args.court is not None or args.fountain or
                [v.casefold() for v in args.views] != ['sishan']):
            raise ValueError('Use --lantern with the Sishan camera only')
    court_note = None
    if args.court is not None:
        if (args.mood or args.ev is not None or args.entry_sun is not None or args.plaza_sun or
                args.fountain or args.winter or args.sun_time or args.plain or args.air_depth or args.terrace or
                [v.casefold() for v in args.views] != ['gymsw2025']):
            raise ValueError('Use --court alone with the GymSW2025 view')
    terrace_note = None
    if args.terrace:
        if (args.mood or args.ev is not None or args.entry_sun is not None or args.plaza_sun or
                args.fountain or args.winter or args.sun_time or args.plain or args.air_depth or
                [v.casefold() for v in args.views] != ['gym2025']):
            raise ValueError('Use --terrace alone with the Gym2025 view')
    winter_note = None
    clock = None
    if args.sun_time is not None:
        if args.plaza_sun or args.winter or args.mood or args.entry_sun is not None or args.fountain:
            raise ValueError('--sun-time sets the sky and cannot be mixed with other lighting presets')
        clock = sun_at(args.sun_time)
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
        if args.plaza_sun or clock is not None:
            mood='plaza' if clock is None else 'solar'
            if beam is None:
                beam=light.plaza(scene,args.ev,clock=clock)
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
                if args.december:
                    import december
                    winter_note=december.apply(scene)
                active='overcast'
            mood='overcast'
        elif args.court is not None:
            import venue
            mood='day'
            light.select(scene,mood)
            court_note=venue.install(scene,args.court)
            venue.sky(scene)
        elif args.terrace:
            import terrace
            mood='dusk'
            light.select(scene, mood)
            terrace_note=terrace.apply(scene)
        elif args.art_entry is not None or args.installation is not None:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'east' / 'museum' / 'court'))
            import museum_set
            light.select(scene, 'day')
            exhibit_note=museum_set.campus(scene,args.art_entry,args.installation)
            mood='sunset' if args.art_entry else 'exhibition'
            obj=scene.camera
        elif args.lantern:
            mood='dusk'
            lantern_note=light.lantern(scene,args.ev)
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
        if args.air_depth is not None:
            # Set the compositor's distance scale directly, including for the
            # first image in the batch. The ordinary mode compensates for AGL.
            node = scene.node_tree.nodes.get('AirDepth') if scene.use_nodes else None
            if not node or not scene.render.use_compositing:
                raise ValueError('--air-depth requires the campus atmosphere compositor')
            scene.world.mist_settings.depth = args.air_depth
            node.inputs[1].default_value = args.air_depth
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
        if args.air_depth is not None:
            stats['air_depth_m'] = node.inputs[1].default_value
            if abs(stats['air_depth_m']-args.air_depth) > .01:
                raise ValueError('Air depth changed by scene evaluation')
        if exhibit_note:
            stats['museum']=exhibit_note
        if lantern_note:
            stats['lantern']=lantern_note
        if court_note:
            stats['court']=court_note
        if terrace_note:
            stats['terrace']=terrace_note
        if winter_note:
            stats['december']=winter_note
        if beam is not None:
            key = 'sun_time' if clock else ('plaza_sun' if args.plaza_sun else 'entry_sun')
            stats[key]=beam
            if clock:
                light.check_direction(clock)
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
    p.add_argument('--lantern', action='store_true', help='Evening lighting on the Sishan stair')
    p.add_argument('--court', type=Path, metavar='LAYER',
                   help='2025 red hall, paving and bamboo study. For GymSW2025 alone.')
    p.add_argument('--terrace', action='store_true',
                   help='Dusk sky, doorway and paving on the east platform. For Gym2025 alone.')
    variant=p.add_mutually_exclusive_group()
    variant.add_argument('--art-entry',type=Path,help='WestStep sunset from the graded court directory')
    variant.add_argument('--installation',type=Path,help='Historical prints for the Xingyun2025 study only')
    p.add_argument('--december', action='store_true',
                   help='Winter close-up of the titled stone in a local portable edition')
    p.add_argument('--entry-sun', type=float, metavar='GRID_DEG',
                   help='Apply the observed foyer shadow profile at this grid azimuth, e.g. 135.5')
    p.add_argument('--plaza-sun', action='store_true', help='Clear afternoon from L10 east board shadow')
    p.add_argument('--air-depth', type=float, metavar='METRES',
                   help='Override the aerial perspective scale, including altitude compensation')
    p.add_argument('--sun-time', metavar='YYYY-MM-DDTHH:MM',
                   help='Set grid north solar direction from a Beijing clock reading, e.g. 2026-06-21T14:00')
    p.add_argument('--plain', action='store_true')
    render(p.parse_args())
    # Dispose persistent BVHs and the evaluated shape keys before bpy's
    # interpreter shutdown handlers. Keep this separate from the render.
    bpy.context.scene.render.use_persistent_data = False
    bpy.ops.wm.read_factory_settings(use_empty=True)
