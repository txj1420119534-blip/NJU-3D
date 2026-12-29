"""Replace camera and light tracks in a new portable edition with unchanged timing.

Render the reference rig twice in memory using the same Blender API as the main
assembly. Only accept existing sampled curves that are identical to the earlier
cut. Never rebind a hand-edited take or change the actor tracks.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edition
import timeline


def load(path):
    return bpy.ops.wm.open_mainfile(
        filepath=str(path.resolve(strict=True)), load_ui=False, use_scripts=False
    )


def validate(old, new):
    fields = ('fps', 'aspect', 'sensor_mm', 'cuts')
    if any(old[key] != new[key] for key in fields) or old['fps'] != 24:
        raise ValueError('Keep the exact cut list, fps, aspect and sensor size')
    allowed = {
        'lens',
        'shift',
        'ev',
        'focus',
        'aperture',
        'day',
        'bearing',
        'elevation',
        'mood',
        'aim',
        'roll_rad',
        'eye',
        'haze',
    }
    counts = Counter()
    end = 0
    for n, cut in enumerate(old['cuts']):
        if cut['start'] != end + 1 or cut['end'] < cut['start']:
            raise ValueError('Cut markers must be contiguous')
        for i in range(end, cut['end']):
            a, b = old['frames'][i], new['frames'][i]
            for f in (a, b):
                if f['frame'] != i + 1 or f['cut'] != n or not 0 <= timeline.day_index(f) <= 3:
                    raise ValueError(f'Unexpected cut or lighting at frame {i + 1}')
            if a == b:
                continue
            if (timeline.day_index(a) >= 1.55) != (timeline.day_index(b) >= 1.55):
                raise ValueError('A new dusk switch needs a full assembly')
            for key in (a.keys() | b.keys()) - allowed:
                if key not in a or key not in b or a[key] != b[key]:
                    raise ValueError(f'Non-camera change at frame {i + 1}: {key}')
            counts[cut['name']] += 1
        end = cut['end']
    if len(old['frames']) != end or len(new['frames']) != end or not counts:
        raise ValueError('Expected an amended cut of the same length')
    return dict(counts)


def channels(scene):
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if len(suns) != 1:
        raise ValueError('Expected one solar disc')
    sun = suns[0]
    owners = (scene.camera, scene.camera.data, scene, sun, sun.data, scene.world.node_tree)
    curves = {}
    for slot, owner in enumerate(owners):
        track = owner.animation_data
        if not track or not track.action or track.nla_tracks:
            raise ValueError(f'Use an unmodified sampled camera rig: {owner.name}')
        for c in track.action.fcurves:
            key = (slot, c.data_path, c.array_index)
            if key in curves or c.mute or c.modifiers:
                raise ValueError('Check curve ' + repr(key))
            curves[key] = c
    return curves


def samples(curve, frames):
    seq = curve.keyframe_points
    if len(seq) != frames:
        raise ValueError('Use one key per frame')
    points = np.empty((frames, 2), dtype=np.float32)
    seq.foreach_get('co', points.ravel())
    if not np.isfinite(points).all() or not np.array_equal(points[:, 0], np.arange(1, frames + 1)):
        raise ValueError('Invalid key times or values')
    if any(k.interpolation != 'LINEAR' for k in seq):
        raise ValueError('Unexpected interpolation')
    return points


def template(cut):
    scene = bpy.data.scenes.new('XL reference')
    timeline.cinematography(scene, scene.collection, cut)
    return {name: samples(c, len(cut['frames'])) for name, c in channels(scene).items()}


def verify(cut, reference):
    scene = bpy.data.scenes[timeline.TITLE]
    markers = sorted((m.frame, m.name) for m in scene.timeline_markers)
    if markers != [(c['start'], c['name']) for c in cut['cuts']]:
        raise ValueError('Mismatched timeline markers')
    if scene.frame_start != 1 or scene.frame_end != len(cut['frames']) or scene.render.fps != cut['fps']:
        raise ValueError('Mismatched timeline')
    source = channels(scene)
    if source.keys() != reference.keys():
        raise ValueError('Camera channels changed')
    for name, curve in source.items():
        if not np.array_equal(samples(curve, scene.frame_end), reference[name]):
            raise ValueError('Track differs from the cut ' + repr(name))
    return source


def remake(src, dest, old, new, *, recover_turf=False):
    original = edition.digest(src)
    load(src)
    before, after = template(old), template(new)
    if before.keys() != after.keys():
        raise ValueError('Unexpected camera channels')
    # Discard the two temporary scenes and their actions before saving.
    load(src)
    source = verify(old, before)
    changes = []
    for key, curve in source.items():
        changed = np.count_nonzero(before[key][:, 1] != after[key][:, 1])
        if changed:
            curve.keyframe_points.foreach_set('co', after[key].ravel())
            curve.update()
            changes.append([*key, int(changed)])
    if not changes or dest.exists():
        raise ValueError('Use a new camera move and a fresh target')
    journey = bpy.data.scenes[timeline.TITLE]
    grass = None
    if recover_turf:
        import foreground

        grass = foreground.restore_selection(bpy.context.scene)
    journey.frame_set(journey.frame_current)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()), compress=True, relative_remap=True)
    load(dest)
    verify(new, after)
    if recover_turf:
        for scene in (bpy.context.scene, bpy.data.scenes[timeline.TITLE]):
            if grass != foreground.restore_selection(scene, verify=True):
                raise ValueError('Turf selection changed after saving')
    check = timeline.audit(bpy.data.scenes[timeline.TITLE], new)
    return dict(
        source_sha256=original,
        sha256=edition.digest(dest),
        changed=changes,
        verified_tracks=len(source),
        readback=check,
        turf=grass,
    )


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'before', 'after', 'dest', 'review'):
        p.add_argument(name, type=Path)
    p.add_argument(
        '--recover-turf',
        action='store_true',
        help='Verify or recover the gate selection on an old Xingyun west-steps fork',
    )
    arg = p.parse_args(argv)
    old, new = (json.loads(path.read_bytes()) for path in (arg.before, arg.after))
    counts = validate(old, new)

    def update(src, dest):
        return remake(src, dest, old, new, recover_turf=arg.recover_turf)

    tag = edition.digest(arg.after)
    result = edition.fork(
        arg.package,
        arg.dest,
        arg.review,
        flag='take_' + tag[:12],
        replace={'Xianlin.blend'},
        update=update,
        info=dict(before=edition.digest(arg.before), after=tag, frames=counts),
    )
    print('Checked camera retakes', counts, result['Xianlin.blend']['sha256'])


if __name__ == '__main__':
    try:
        main(sys.argv[sys.argv.index('--') + 1 :])
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
