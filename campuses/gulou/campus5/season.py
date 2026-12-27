"""Extend Gulou grass animation and add wind to shared tree and shrub meshes.

Call extend(scene) once after setting the full frame range. No handlers, drivers
or external cache: the resulting Blender file contains two channels per mesh.
"""
import numpy as np


def _channel(block):
    animation = block.id_data.animation_data
    path = block.path_from_id('value')
    for layer in animation.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(animation.action_slot)
            if bag:
                for curve in bag.fcurves:
                    if curve.data_path == path:
                        return curve
    raise ValueError(path)


def _append(curve, frames, values):
    """Batch insert. Preserve the inherited keys and their interpolation."""
    points = curve.keyframe_points
    first = len(points)
    if not len(frames):
        return
    if first and points[-1].co.x >= frames[0]:
        raise ValueError('Overlapping wind keyframes')
    data = np.empty((first+len(frames), 2), np.float32)
    points.foreach_get('co', data[:first].ravel())
    data[first:, 0] = frames
    data[first:, 1] = values
    points.add(len(frames))
    points.foreach_set('co', data.ravel())
    for i in range(first, len(points)):
        points[i].interpolation = 'BEZIER'
        points[i].handle_left_type = 'AUTO_CLAMPED'
        points[i].handle_right_type = 'AUTO_CLAMPED'
    curve.update()


def _grass(scene):
    keys = scene.objects['gulou_veg_grove4_turf'].data.shape_keys.key_blocks
    for j in range(2):
        curve = _channel(keys[f'Breeze {j}'])
        frames = np.arange(int(curve.keyframe_points[-1].co.x)+8, scene.frame_end+9, 8)
        t = (frames-1)/24
        # Same two quadrature signals as grove4.blades().
        values = (.67+.28*np.sin(t*1.84))*np.sin(t*2.64+j*np.pi/2)
        _append(curve, frames, values)
    return int(curve.keyframe_points[-1].co.x)


def _boughs(ob, number, frames):
    mesh = ob.data
    if mesh.shape_keys:
        raise ValueError(('Unexpected shape keys on tree', mesh.name))
    shrub = '_hedge_' in mesh.name
    base = ob.shape_key_add(name='Rest', from_mix=False)
    xyz = np.empty((len(mesh.vertices), 3), np.float32)
    base.data.foreach_get('co', xyz.ravel())
    x, y, z = xyz.T
    bend = np.clip((z-.04)/1.15 if shrub else (z-1.2)/9, 0, 1)**1.55
    # The two displacements vary continuously across branch junctions.
    phase = number*2.399963
    t = (frames-1)/24
    ease = np.tanh(t*1.28)
    energy = .64+.23*np.sin(.82*t+.11*phase)+.09*np.sin(.26*t+phase)
    for j, name in enumerate(('Canopy sway', 'Branch flex')):
        target = xyz.copy()
        direction = phase+j*1.1
        if j == 0:
            amp = bend*(.016 if shrub else .082)
            wave = .78*np.sin(1.44*t+phase)+.2*np.sin(2.27*t+.61*phase)
        else:
            amp = bend*(.009 if shrub else .033)*np.cos(1.39*x+1.15*y+.77*z+phase)
            wave = .7*np.sin(3.74*t+phase)+.26*np.sin(4.56*t-.38*phase)
        target[:, 0] += amp*np.cos(direction)
        target[:, 1] += amp*np.sin(direction)
        target[:, 2] += amp*.15*np.sin(1.4*x+.95*y)
        key = ob.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1
        key.data.foreach_set('co', target.ravel())
        key.value = 0
        key.keyframe_insert(data_path='value', frame=1)
        _append(_channel(key), frames, ease*energy*wave)


def extend(scene):
    if scene.get('season05'):
        raise ValueError('Season already installed')
    if scene.frame_start != 1 or scene.render.fps != 24 or scene.render.fps_base != 1:
        raise ValueError('Expected a 24 fps shot starting at frame 1')
    targets = {}
    for ob in scene.objects:
        if ob.type == 'MESH' and not ob.library and ob.data.name.startswith(
                ('gulou_veg_grove5_tree_', 'gulou_veg_grove5_hedge_')):
            targets.setdefault(ob.data.name, ob)
    if not targets:
        raise ValueError('No grove5 prototypes')
    frames = np.arange(9, scene.frame_end+9, 8)
    last_grass = _grass(scene)
    for number, name in enumerate(sorted(targets)):
        _boughs(targets[name], number, frames)
    scene['season05'] = True
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return dict(prototypes=len(targets), instances=sum(ob.data.users for ob in targets.values()),
                channels=2*len(targets)+2, last_grass=last_grass, last_sway=int(frames[-1]),
                step=8, fps=scene.render.fps)
