"""Local camera and material overrides for showers in the Cycles edits.

The ray tracer uses its own screen-space integral and obstruction tests.
Here each free-falling trajectory sweeps out a tapered quad in object space.
Animate the whole field with a fixed seed to retain parallax during a pan.
"""

import bpy
import numpy as np

import practicals

NAME = 'XL · Sun shower'
POND = 'xl_Water_w608727939'
WATER = 'xl_mat_water'
SHOTS = {'Sign', 'Curb', 'Pavilion', 'Rainwater', 'Amber'}
LEAVES = {'Amber', 'Rainwater'}
GROUND = ('xl_Ground_-0170_-0700', 'xl_Ground_-0170_-0400')
WIND = np.array([0.124, -0.052, -1.0])
SPEED = 5.18
SPACING = 0.172
PERIOD = 0.313
REACH = 14.0


def hashed(x):
    x = np.array(x, dtype=np.uint32)
    x ^= x >> 16
    x *= 0x7FEB352D
    x ^= x >> 15
    x *= 0x846CA68B
    return x ^ (x >> 16)


def uniform(x):
    return (hashed(x) >> 8) / 16777216.0


def frame(row):
    eye = np.asarray(row['eye'])
    gaze = np.asarray(row['aim']) - eye
    gaze /= np.linalg.norm(gaze)
    right = np.cross(gaze, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    return eye, np.array([right, np.cross(right, gaze), gaze])


def trajectories(rows):
    """Bound the volume in the wind-sheared coordinates of rain.hpp."""
    view, frusta = [], []
    for i, row in enumerate(rows):
        if i % 2 and i != len(rows) - 1:
            continue
        eye, basis = frame(row)
        half = 18.0 / row['lens']
        span = np.array([half, half * 858.0 / 2048.0])
        view.append((eye, basis, span, row['t']))
        local = np.array([[x * span[0], y * span[1], 1.0] for x in (-1, 1) for y in (-1, 1)])
        frusta.append(np.vstack((eye, eye + local @ basis * REACH)))
    zone = np.vstack(frusta)
    tiles = (zone[:, :2] + zone[:, 2:] * WIND[:2]) / SPACING
    lo = np.floor(tiles.min(axis=0)).astype(int) - 1
    hi = np.ceil(tiles.max(axis=0)).astype(int) + 1
    begin = int(np.floor((rows[0]['t'] + zone[:, 2].min() / SPEED) / PERIOD)) - 1
    end = int(np.ceil((rows[-1]['t'] + zone[:, 2].max() / SPEED) / PERIOD)) + 1
    cells = np.prod(hi - lo) * (end - begin)
    if not 0 < cells <= 600000:
        raise ValueError('Invalid rain volume')
    i, j = np.mgrid[lo[0] : hi[0], lo[1] : hi[1]].reshape(2, -1)
    center = rows[len(rows) // 2]
    paths, weights = [], []
    velocity = WIND * SPEED
    # Cull only trajectories outside the entire take. The half frame at
    # each end of the shutter is included in the vertical margin.
    for k in range(begin, end):
        s = hashed(i * 839429 + j * 591231 + k * 34932817)
        q = SPACING * np.column_stack((i + uniform(s), j + uniform(s + 177), np.zeros(len(i))))
        crossing = PERIOD * (k + uniform(s + 3779))
        pos = q + (center['t'] - crossing[:, None]) * velocity
        mask = np.zeros(len(i), bool)
        for eye, basis, span, t in view:
            xyz = (pos - eye + velocity * (t - center['t'])) @ basis.T
            z = xyz[:, 2]
            valid = (z > 0.47) & (z < REACH + 0.32)
            mask |= (
                valid & (np.abs(xyz[:, 0]) < span[0] * z + 0.29) & (np.abs(xyz[:, 1]) < span[1] * z + 0.42)
            )
        paths.append(pos[mask])
        weights.append(0.38 + 0.62 * uniform(s[mask] + 29239) ** 2)
    return np.vstack(paths), np.concatenate(weights)


class Graph:
    def __init__(self, mat):
        self.tree = mat.node_tree

    def wire(self, src, dst):
        if isinstance(src, bpy.types.NodeSocket):
            self.tree.links.new(src, dst)
        else:
            dst.default_value = src

    def add(self, kind, loc):
        node = self.tree.nodes.new('ShaderNode' + kind)
        node.location = loc
        return node

    def op(self, loc, operation, *sockets):
        n = self.add('Math', loc)
        n.operation = operation
        for i, source in enumerate(sockets):
            self.wire(source, n.inputs[i])
        return n.outputs[0]

    def remap(self, loc, source, low, high, a, b):
        n = self.add('MapRange', loc)
        n.clamp = True
        for i, source in enumerate((source, low, high, a, b)):
            self.wire(source, n.inputs[i])
        return n.outputs[0]


def scatter(key):
    mat = bpy.data.materials.new('XL · Rain / ' + key)
    mat.use_nodes = True
    # Narrow forward scattering, integrated over the shutter width.
    # This is a camera approximation, kept out of shadows and indirect light.
    mat.cycles.emission_sampling = 'NONE'
    mat.node_tree.nodes.clear()
    g = Graph(mat)
    cam = g.add('CameraData', (-970, 100))
    z = cam.outputs['View Distance']
    near = g.remap((-780, 165), z, 0.74, 1.87, 0.0, 1.0)
    far = g.remap((-780, -145), z, REACH - 4, REACH, 1.0, 0.0)
    mask = g.op((-540, 120), 'MULTIPLY', near, far)
    attr = g.add('Attribute', (-516, -102))
    attr.attribute_name = 'Light'
    factor = g.op((-308, 87), 'MULTIPLY', mask, attr.outputs['Fac'])
    transparent = g.add('BsdfTransparent', (-44, -148))
    glow = g.add('Emission', (-44, -293))
    glow.inputs['Color'].default_value = (1.0, 0.88, 0.749, 1.0)
    glow.inputs['Strength'].default_value = dict(
        Sign=2.4, Curb=1.45, Pavilion=1.92, Rainwater=1.33, Amber=2.27
    )[key]
    mix = g.add('MixShader', (203, 28))
    g.wire(factor, mix.inputs[0])
    g.wire(transparent.outputs[0], mix.inputs[1])
    g.wire(glow.outputs[0], mix.inputs[2])
    g.wire(mix.outputs[0], g.add('OutputMaterial', (449, 28)).inputs[0])
    return mat


def shower(key, rows, group):
    if key not in SHOTS or not all(r.get('rain') for r in rows):
        raise ValueError('Use a sun shower camera')
    points, w = trajectories(rows)
    count = len(points)
    center = rows[len(rows) // 2]
    eye, _ = frame(center)
    side = np.cross(WIND, points - eye)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    radius = 0.00194 + 0.00102 * w
    trail = WIND * SPEED / 96.0
    width = side * radius[:, None]
    verts = np.stack((points - trail, points + width, points + trail, points - width), axis=1)
    me = bpy.data.meshes.new('XL · Swept drops / ' + key)
    me.vertices.add(count * 4)
    me.vertices.foreach_set('co', (verts - eye).astype('f').ravel())
    me.loops.add(count * 4)
    me.loops.foreach_set('vertex_index', np.arange(count * 4, dtype='i'))
    me.polygons.add(count)
    me.polygons.foreach_set('loop_start', np.arange(0, count * 4, 4, dtype='i'))
    me.update(calc_edges=True)
    if me.validate() or not count:
        raise ValueError('Empty or degenerate drop field')
    gain = me.attributes.new(name='Light', type='FLOAT', domain='FACE')
    density = np.pi * (0.00045 + 0.000842 * w) ** 2 / (radius * 2 * np.linalg.norm(trail))
    gain.data.foreach_set('value', (density * (0.92 + 1.36 * w)).astype('f'))
    me.materials.append(scatter(key))
    obj = bpy.data.objects.new('XL · Rain / ' + key, me)
    group.objects.link(obj)
    obj['xl_rain'] = key
    obj['xl_count'] = count
    obj.display_type = 'BOUNDS'
    obj.cycles.use_motion_blur = False
    for attr in ('shadow', 'glossy', 'diffuse', 'transmission', 'volume_scatter'):
        setattr(obj, 'visible_' + attr, False)
    for row in (rows[0], rows[-1]):
        obj.location = eye + WIND * SPEED * (row['t'] - center['t'])
        obj.keyframe_insert(data_path='location', frame=row['source'])
    for c in obj.animation_data.action.fcurves:
        for p in c.keyframe_points:
            p.interpolation = 'LINEAR'
    print(key, count, 'shutter paths')


def rings(g, position, water):
    # Use two independent fields of very small circular wave trains.
    # Phase is attached to the lake, in Journey frames, not camera frames.
    layers = []
    for k, scale in enumerate((4.18, 3.85)):
        y = -1220 - 784 * k
        node = g.add('TexVoronoi', (-2270, y))
        node.voronoi_dimensions = '2D'
        node.feature = 'F1'
        g.wire(position, node.inputs['Vector'])
        node.inputs['Scale'].default_value = scale
        clock = g.add('Value', (-2250, y - 480))
        clock.label = 'Journey · ripples'
        # Linear keyframes are usable even with auto-execution disabled.
        for frame in (1, 10752):
            clock.outputs[0].default_value = (frame - 1) / (24 * (0.364 + 0.017 * k))
            clock.outputs[0].keyframe_insert('default_value', frame=frame)
        seed = g.add('SeparateColor', (-2040, y - 280))
        g.wire(node.outputs['Color'], seed.inputs['Color'])
        phase = g.op((-1800, y - 241), 'ADD', clock.outputs[0], seed.outputs['Red'])
        age = g.op((-1620, y - 240), 'FRACT', phase)
        envelope = g.remap((-1390, y - 465), age, 0.045, 0.84, 1.0, 0.0)
        init = g.remap((-1390, y - 145), age, 0.0, 0.083, 0.0, 1.0)
        amp = g.op((-1170, y - 337), 'MULTIPLY', init, envelope)
        distance = g.op((-1850, y + 92), 'DIVIDE', node.outputs['Distance'], scale)
        radius = g.op((-1380, y + 60), 'MULTIPLY_ADD', age, -0.142, distance)
        diff = g.op((-1170, y + 60), 'ABSOLUTE', radius)
        rim = g.remap((-969, y + 60), diff, 0.002, 0.036, 1.0, 0.0)
        frequency = g.op((-968, y - 249), 'MULTIPLY', radius, 254.0)
        wave = g.op((-774, y - 250), 'SINE', frequency)
        atten = g.op((-775, y + 16), 'MULTIPLY', rim, amp)
        layers.append(g.op((-558, y + 16), 'MULTIPLY', atten, wave))
    for curve in g.tree.animation_data.action.fcurves:
        if curve.data_path.startswith('nodes["Value'):
            for point in curve.keyframe_points:
                point.interpolation = 'LINEAR'
    value = g.op((-376, -1337), 'ADD', *layers)
    relief = g.add('Bump', (-160, -1337))
    relief.inputs['Strength'].default_value = 0.60 if water else 0.38
    relief.inputs['Distance'].default_value = 0.00142 if water else 0.00042
    g.wire(value, relief.inputs['Height'])
    return relief


def finish(source):
    mat = source.copy()
    mat.name = 'Rain · ' + source.name
    mat['xl_wet'] = source.name
    g = Graph(mat)
    geo = g.add('NewGeometry', (-2732, -1341))
    p = geo.outputs['Position']
    (target,) = [n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED']
    water = source.name == WATER
    layer = rings(g, p, water)
    if water:
        normal = target.inputs['Normal'].links[0].from_socket
        g.wire(normal, layer.inputs['Normal'])
        g.wire(layer.outputs[0], target.inputs['Normal'])
    else:
        # The base still carries its own mapped normal and roughness.
        # A patchy dielectric film collects in the shallow depressions.
        mottled = g.add('TexNoise', (-1210, -705))
        g.wire(p, mottled.inputs['Vector'])
        mottled.inputs['Scale'].default_value = 0.69
        mottled.inputs['Detail'].default_value = 4.8
        mottled.inputs['Roughness'].default_value = 0.57
        level = g.remap((-906, -633), mottled.outputs['Fac'], 0.302, 0.547, 0.32, 1.0)
        blur = g.remap((-656, -612), level, 0.32, 1.0, 0.197, 0.028)
        g.wire(level, target.inputs['Coat Weight'])
        g.wire(blur, target.inputs['Coat Roughness'])
        g.wire(1.333, target.inputs['Coat IOR'])
        g.wire(0.18, target.inputs['Specular IOR Level'])
    g.wire(layer.outputs[0], target.inputs['Coat Normal'])
    return mat


def slots(obj):
    for i, slot in enumerate(obj.material_slots):
        mat = slot.material
        if obj.name == POND and mat.name == WATER:
            yield i, mat
        if obj.name in GROUND and mat.get('role') in {
            'asphalt',
            'avenue',
            'path',
            'paving_dark',
            'paving',
            'stone_path',
        }:
            yield i, mat


def prepare(root):
    swaps = {}
    materials = {}
    for name in (*GROUND, POND):
        src = root.all_objects[name]
        dst = swaps[src] = practicals.copy_of(src)
        for i, mat in slots(src):
            if mat not in materials:
                materials[mat] = finish(mat)
            slot = dst.material_slots[i]
            slot.link = 'OBJECT'
            slot.material = materials[mat]
    group = practicals.override(root, swaps)
    group.name = NAME
    return group


def verify(root, group):
    wanted = [root.all_objects[key] for key in (*GROUND, POND)]
    copies = practicals.changes(root, group, wanted)
    count = 0
    for original, variant in copies:
        if original.data != variant.data:
            raise ValueError('Wet surfaces must share the original geometry')
        targets = dict(slots(original))
        if not targets:
            raise ValueError('No pavement or lake finish')
        for j, slot in enumerate(variant.material_slots):
            src = original.material_slots[j].material
            if j not in targets:
                if slot.material != src:
                    raise ValueError('Changed an unrelated finish')
                continue
            count += 1
            mat = slot.material
            if slot.link != 'OBJECT' or mat.library or mat.get('xl_wet') != src.name:
                raise ValueError('Missing local wet surface')
            (shader,) = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if not shader.inputs['Coat Normal'].is_linked or not mat.node_tree.animation_data.action:
                raise ValueError('Missing ripple layer')
    return count


def inspect(objects, rows):
    (rain,) = [v for v in objects if 'xl_rain' in v]
    mesh = rain.data
    count = rain['xl_count']
    if (
        count < 1
        or len(mesh.vertices) != 4 * count
        or len(mesh.polygons) != count
        or 'Light' not in mesh.attributes
        or rain.cycles.use_motion_blur
        or not rain.visible_camera
        or rain.visible_shadow
        or rain.visible_glossy
        or len(mesh.materials) != 1
        or rain.hide_render
    ):
        raise ValueError('Missing or doubled rain streaks')
    curves = rain.animation_data.action.fcurves
    center = rows[len(rows) // 2]
    if len(curves) != 3:
        raise ValueError('Rain must move in three axes')
    for row in rows:
        target = np.array(center['eye']) + WIND * SPEED * (row['t'] - center['t'])
        pos = np.array([curves.find('location', index=j).evaluate(row['source']) for j in range(3)])
        if not np.allclose(target, pos, atol=0.00016, rtol=0):
            raise ValueError('Incorrect rain velocity or source time')
    return count


def require(doc, *, glint=False):
    cuts = doc['cuts']
    keys = {c['name'] for c in cuts}
    if glint:
        exact = [('Sign', 60), ('Shelves', 60), ('Crane', 60), ('Canal', 60), ('Magic', 192)]
        durations = [(c['name'], c['end'] - c['start'] + 1) for c in cuts]
        if doc.get('series') != '光落仙林' or durations != exact or len(doc['frames']) != 432:
            raise ValueError('Use --glint with the complete Glint edit')
    else:
        if (
            doc.get('series') != '雨过仙林'
            or len(cuts) != 31
            or len(keys) != 31
            or len(doc['frames']) != 2160
        ):
            raise ValueError('Use --rainbreak with the complete cut.json from feature.py prepare')
        if not {'Magic', 'Crane', 'Song', 'Shelves', 'Canal', *SHOTS} <= keys:
            raise ValueError('Incomplete rainbreak camera list')
    for c in cuts:
        rainy = c['name'] in SHOTS
        for row in doc['frames'][c['start'] - 1 : c['end']]:
            if bool(row.get('rain')) != rainy:
                raise ValueError('Inconsistent shower cues')


def assign(pavilion, wet, crane):
    if pavilion is None:
        return {'Sign': wet, 'Crane': crane}
    return {key: (pavilion if key == 'Pavilion' else wet) for key in sorted(SHOTS)} | {'Crane': crane}
