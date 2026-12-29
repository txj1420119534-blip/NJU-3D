"""Reopen one assembly and render listed calibrated cameras with native CPU Cycles."""
import argparse
import json
from pathlib import Path
import re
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


def read_series(paths, folder, reader):
    """Read all cameras before loading the campus. Reuse one daylight setup and BVH."""
    series = {}
    names = set()
    if not 1 <= len(paths) <= 256:
        raise ValueError('Choose 1 to 256 camera files')
    sky = None
    for path in paths:
        name = path.stem
        if (path.suffix.lower() != '.json' or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}', name)
                or name.casefold() in names):
            raise ValueError('Choose distinct portable camera filenames')
        for ext in ('.png', '.json'):
            out = folder / (name + ext)
            if out.exists() or out.is_symlink():
                raise FileExistsError(out)
        shot = reader(path)
        state = (shot['model'], shot['month'], shot['hour'], tuple(shot['sun']))
        if sky is not None and state != sky:
            raise ValueError('A scout series needs one model and one solar setting')
        sky = state
        names.add(name.casefold())
        series[name] = shot
    return series


def render(args):
    if args.air_depth is not None and not 100. <= args.air_depth <= 100000.:
        raise ValueError('Use 100–100000 metres for the AirDepth composite')
    if args.uplights is not None:
        args.december=True
    if args.gate_frame:
        if (not args.december or args.aspect is not None or
                any(v not in ('Inscription','GateDec') for v in args.views)):
            raise ValueError('Use --gate-frame with --december or --uplights for Inscription and GateDec')
    if args.teaching_set:
        args.teaching_2010=True
    if args.december:
        if args.air_depth or args.plain or any(v.casefold() not in ('inscription','gold2','gatedec') for v in args.views):
            raise ValueError('The December study uses the full composite and gate views only')
        args.winter = True
    basin_note = None
    if args.first_square is not None:
        if (args.views != ['du_front'] or args.mood or args.entry_sun is not None or args.plaza_sun
                or args.sun_time or args.fountain or args.winter or args.tree_radius is not None
                or args.aspect is not None or args.plain or args.teaching_2010):
            raise ValueError('Use --first-square with the unshifted du_front view alone')
    lake_note = None
    if args.lake_room:
        if (args.mood or args.plaza_sun or args.winter or args.sun_time or args.entry_sun is not None
                or args.tree_radius is not None or args.fountain or args.scout or
                any(v.casefold() not in ('xxh_entry', 'xxh_lacquer', 'xxh_april', 'xxh_hall') for v in args.views)):
            raise ValueError('Use --lake-room with the lake room cameras on their own')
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
    clock = shot = scout = None
    series = {}
    if args.scout is not None or args.scout_set:
        if args.views != ['Scout'] or args.aspect is not None:
            raise ValueError('--scout uses the single view Scout at its recorded aspect')
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'edit'))
        import xianlin_views
        if args.scout_set:
            if args.station or args.tree_radius is not None:
                raise ValueError('A scout series cannot replace local trees or shift the camera')
            series = read_series(args.scout_set, args.folder, xianlin_views.read_frame)
            shot = next(iter(series.values()))
        else:
            shot = xianlin_views.read_frame(args.scout)
        # Reconstruct the miniature's incident direction in grid axes. At
        # the horizon the daylight model fails, so use the evening preset.
        if not (args.mood or args.sun_time or args.plaza_sun or args.winter or args.fountain):
            clock = shot['clock']
    if args.quay is not None and (not args.boardwalk or not args.sun_time):
        raise ValueError('Use --quay with a registered --boardwalk and a daylight --sun-time')
    if args.boardwalk is not None:
        if (args.views != ['L23R'] or args.aspect is not None or args.mood or args.winter or args.lantern
                or args.entry_sun is not None or args.fountain or args.tree_radius is not None):
            raise ValueError('Use --boardwalk with L23R alone, at its calibrated aspect')
        if not args.sun_time:
            args.plaza_sun = True
    if args.frame is None:
        args.frame = 580 if shot else 1
    if args.distant is not None or args.clouds:
        if any(v.casefold() not in ('all', 'axis', 'l5', 'l25') for v in args.views):
            raise ValueError('Use distant context or high shadows for All, Axis, L5 or L25')
        if args.clouds and (args.winter or args.fountain or args.mood not in (None, 'day')):
            raise ValueError('Use cloud shadows with daylight')
    if args.sun_time is not None:
        if args.plaza_sun or args.winter or args.mood or args.entry_sun is not None or args.fountain:
            raise ValueError('--sun-time sets the sky and cannot be mixed with other lighting presets')
        clock = sun_at(args.sun_time)
    if args.diffuse_sky and clock is None:
        raise ValueError('Use --diffuse-sky with a daylight Scout or --sun-time')
    levels = {}
    if args.exposures:
        if not series or clock is None or args.ev is not None:
            raise ValueError('Use an exposure sheet with a daylight --scout-set and no global --ev')
        levels = json.loads(args.exposures.read_text(encoding='utf8'))
        if not isinstance(levels,dict) or levels.keys()!=series.keys() or not all(
                type(v) in (int,float) and -5 <= v <= 5 for v in levels.values()):
            raise ValueError('Provide one EV from -5 through 5 for each named view')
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
    aerial = {}
    if args.distant is not None or args.clouds:
        import overlook
        if args.distant is not None:
            aerial.update(overlook.streets(scene, args.distant))
        if args.clouds:
            aerial['clouds'] = overlook.clouds(scene)
    args.folder.mkdir(parents=True, exist_ok=True)
    index = {o.name[8:].casefold():o.name[8:] for o in scene.objects
             if o.type=='CAMERA' and o.name.startswith('xl_view_')}
    cameras = {}
    if shot:
        if series:
            cameras = {key:xianlin_views.import_frame(scene, value) for key,value in series.items()}
        else:
            scout = xianlin_views.import_frame(scene, shot)
        index['scout'] = 'Scout'
    shore = None
    if args.boardwalk is not None:
        import lake_frame
        if 'l23r' in index:
            raise ValueError('Use an unmodified assembly for the rail comparison')
        shore=lake_frame.camera(scene, args.boardwalk)
        shore['plants']=lake_frame.focus(scene)
        index['l23r']='L23R'
    unknown = [tag for tag in args.views if tag.casefold() not in index]
    if unknown:
        raise ValueError(f'Unknown camera {unknown}. Choices: {sorted(index.values())}')
    depth_cameras={}
    if args.gate_frame:
        import sightline
        depth_cameras=sightline.resection(scene,args.gate_frame)
    raised=None
    if args.station:
        if (len(args.views)!=1 or args.aspect is not None or args.scout or args.winter or
                args.lantern or args.uplights or args.court or args.terrace or args.teaching_2010):
            raise ValueError('--station needs one named, leaf-on exterior view at its original aspect')
        import canopy
        raised=canopy.panorama_eye(scene, scene.objects['xl_view_'+index[args.views[0].casefold()]])
    trees=None
    if args.teaching_2010:
        if (args.views != ['Teach_P27'] or args.tree_radius is not None or args.plaza_sun
                or args.winter or args.mood or args.fountain or args.entry_sun is not None
                or args.sun_time or args.aspect is not None or args.plain):
            raise ValueError('Use --teaching-2010 with Teach_P27 at the calibrated aspect')
        import canopy
        trees=canopy.early_planting(scene, scene.objects['xl_view_Teach_P27'])
    if args.tree_radius is not None:
        if len(args.views)!=1 or args.winter or args.december:
            raise ValueError('--tree-radius needs one leaf-on view')
        import canopy
        camera=scout or scene.objects['xl_view_'+index[args.views[0].casefold()]]
        trees=canopy.focus(scene,camera,args.tree_radius)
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
    for requested in series or args.views:
        if series:
            tag = requested
            shot, scout = series[tag], cameras[tag]
        else:
            tag = index[requested.casefold()]
        t = time.monotonic()
        obj = scout or bpy.data.objects['xl_view_'+tag]
        if tag in depth_cameras:
            obj=depth_cameras[tag][0]
        scene.camera = obj
        ev = args.ev if args.ev is not None else obj.get('ev')
        mood = args.mood or obj.get('mood', 'day')
        # Re-evaluating wind drivers needlessly invalidates the BVH. For a
        # change of camera alone only the aerial perspective varies.
        if args.plaza_sun or clock is not None:
            mood='plaza' if clock is None else 'solar'
            if beam is None:
                beam=light.plaza(scene,args.ev,clock=clock,diffuse=args.diffuse_sky)
            if levels:
                scene.view_settings.exposure=levels[tag]
            if args.quay is not None:
                shore['quay']=lake_frame.quay(scene,args.quay,args.boardwalk)
            depth=light.MOODS['day'][-2]+4.4*max(0.,obj.location.z)
            scene.world.mist_settings.depth=depth
            scene.node_tree.nodes['AirDepth'].inputs[1].default_value=depth
        elif args.entry_sun is not None:
            mood='day'
            if beam is None:
                light.select(scene,mood)
                beam=light.align_entrance(scene,args.entry_sun)
            scene.view_settings.exposure = .633 if args.ev is None else args.ev
        elif args.first_square is not None:
            import early
            light.select(scene,'day')
            basin_note=early.install(scene,args.first_square,args.ev)
            mood='overcast'
        elif args.lake_room:
            if lake_note is None:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'garden'))
                import lake_lacquer
                light.select(scene,'day')
                lake_note=lake_lacquer.weather(scene)
                if args.ev is not None:
                    scene.view_settings.exposure=args.ev
            lake_lacquer.focus(obj)
            mood='overcast'
        elif args.teaching_set:
            light.select(scene,'day')
            trees['period']=canopy.classroom(scene,args.teaching_set,args.ev)
            mood='overcast'
        elif args.teaching_2010:
            import winter
            light.select(scene,'day')
            winter.sky(scene)
            mood='overcast'
            scene.view_settings.exposure=1.25 if args.ev is None else args.ev
            scene.node_tree.nodes['AirDepth'].inputs[1].default_value=1670.
        elif args.winter:
            if active is None:
                light.select(scene,'day')
                winter.sky(scene)
                if args.december:
                    import december
                    winter_note=december.apply(scene)
                    if args.uplights is not None:
                        winter_note["fittings"]=december.hardware(scene,args.uplights)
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
        if aerial:
            stats['overlook'] = aerial
        if shore is not None:
            stats['boardwalk']=shore
        if basin_note is not None:
            stats['early_square']=basin_note
        if lake_note is not None:
            stats['lake_room']=lake_note
            stats['focus_m']=obj.data.dof.focus_distance if obj.data.dof.use_dof else None
        if trees:
            stats['canopy']=trees
        if exhibit_note:
            stats['museum']=exhibit_note
        if lantern_note:
            stats['lantern']=lantern_note
        if raised:
            stats['panorama_eye']=raised
        if court_note:
            stats['court']=court_note
        if shot:
            stats['scout'] = dict(model=shot['model'], pixels=shot['pixels'], month=shot['month'],
                                  solar_hour=shot['hour'], direction=list(shot['sun']),
                                  follows_sun=clock == shot['clock'] and clock is not None)
        if terrace_note:
            stats['terrace']=terrace_note
        if tag in depth_cameras:
            stats['gate_frame']=depth_cameras[tag][1]
        if winter_note:
            stats['december']=winter_note
        if args.diffuse_sky:
            stats['sky_profile']='diffuse'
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
    p.add_argument('--diffuse-sky', action='store_true',
                   help='Keep the incident direction with a veiled key and a brighter sky.')
    p.add_argument('--exposures', type=Path, metavar='SHEET.json',
                   help='Per-file exposure in EV for a daylight scout set.')
    p.add_argument('--frame', type=int, help='Defaults to 1, or 580 for a miniature camera')
    cameras = p.add_mutually_exclusive_group()
    cameras.add_argument('--scout', type=Path, metavar='CAMERA.json',
                         help='Render the Scout view saved from the Xianlin miniature')
    cameras.add_argument('--scout-set', type=Path, nargs='+', metavar='CAMERA.json',
                         help='Render a set of Scouts with one sky. Filenames identify the views.')
    p.add_argument('--fountain', action='store_true', help='Enable the animated evening display')
    p.add_argument('--raw', action='store_true')
    p.add_argument('--bounces', type=int, default=5)
    p.add_argument('--winter', action='store_true', help='Use overcast lighting and a late December planting study')
    p.add_argument('--teaching-set', type=Path, metavar='FOLDER',
                   help='Attach the P27 study from teaching/roofline.py, including early planting')
    p.add_argument('--teaching-2010', action='store_true', help='Early planting and overcast light for Teach_P27')
    p.add_argument('--tree-radius',type=float,metavar='METRES',
                   help='Swap distant tree proxies near one outdoor camera for individual leaves')
    p.add_argument('--lantern', action='store_true', help='Evening lighting on the Sishan stair')
    p.add_argument('--court', type=Path, metavar='LAYER',
                   help='2025 red hall, paving and bamboo study. For GymSW2025 alone.')
    p.add_argument('--terrace', action='store_true',
                   help='Dusk sky, doorway and paving on the east platform. For Gym2025 alone.')
    variant=p.add_mutually_exclusive_group()
    variant.add_argument('--station',action='store_true',
                          help='Use the opening view and offset from an exterior panorama station')
    variant.add_argument('--lake-room', action='store_true', help='The lake room under overcast light')
    variant.add_argument('--first-square',type=Path,metavar='FOLDER',
                         help='Winter 2011 approach from registration/basin.py, for du_front only')
    p.add_argument('--quay',type=Path,metavar='FOLDER',
                   help='Optional seasonal quay study from registration/quay.py, for L23R only')
    variant.add_argument('--boardwalk', type=Path, metavar='POSE',
                          help='L23R composition from registration/boardwalk.py with local reed and tree study')
    variant.add_argument('--art-entry',type=Path,help='WestStep sunset from the graded court directory')
    variant.add_argument('--installation',type=Path,help='Historical prints for the Xingyun2025 study only')
    p.add_argument('--gate-frame',type=Path,metavar='DEPTH.json',
                   help='New survey cameras from registration/gate_depth.py for the December study')
    p.add_argument('--uplights',type=Path,metavar='FOLDER',
                   help='Winter gate, with the registered uplights and near planter from overhang.py')
    p.add_argument('--december', action='store_true',
                   help='Winter close-up of the titled stone in a local portable edition')
    p.add_argument('--entry-sun', type=float, metavar='GRID_DEG',
                   help='Apply the observed foyer shadow profile at this grid azimuth, e.g. 135.5')
    p.add_argument('--plaza-sun', action='store_true', help='Clear afternoon from L10 east board shadow')
    p.add_argument('--air-depth', type=float, metavar='METRES',
                   help='Override the aerial perspective scale, including altitude compensation')
    p.add_argument('--distant', type=Path, metavar='FOLDER',
                   help='Distant ground cover prepared by skyline/horizon_map.py')
    p.add_argument('--clouds', action='store_true', help='Estimate moving cloud shadows for elevated views')
    p.add_argument('--sun-time', metavar='YYYY-MM-DDTHH:MM',
                   help='Set grid north solar direction from a Beijing clock reading, e.g. 2026-06-21T14:00')
    p.add_argument('--plain', action='store_true')
    render(p.parse_args())
    # Dispose persistent BVHs and the evaluated shape keys before bpy's
    # interpreter shutdown handlers. Keep this separate from the render.
    bpy.context.scene.render.use_persistent_data = False
    bpy.ops.wm.read_factory_settings(use_empty=True)
