"""Editable metric finishes for Blender 4.5. Pack a single copy of each scan.

The old material connects *into* a node group. Surface colour, micro relief,
roughness, metal and the UV reference can all be inspected independently.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recipes import MANIFEST, SCANS
from metric import METRES


@dataclass(frozen=True)
class Finish:
    # Colour variation, tangent slope, roughness modulation, height in mm,
    # nominal roughness, physical repeat multiplier, dielectric coat.
    tile: int
    pigment: float
    relief: float
    response: float
    height: float
    rough: float
    repeat: float = 1.0
    varnish: float = 0.0


RECIPES = {
    'Tablet': Finish(3, 1.19, 0.63, 0.84, 0.81, 0.74),
    'Gate': Finish(3, 1.18, 0.36, 0.71, 0.52, 0.62),
    'Stone': Finish(3, 0.64, 0.33, 0.64, 0.31, 0.64),
    'Lime': Finish(6, 0.67, 0.41, 0.84, 0.43, 0.79),
    'Plinth': Finish(10, 0.65, 0.48, 0.66, 0.52, 0.73),
    'Terracotta': Finish(3, 0.84, 0.41, 0.78, 0.34, 0.63),
    'Wood': Finish(2, 1.52, 1.62, 0.95, 0.52, 0.39, 1.0, 0.18),
    'Lacquer': Finish(2, 0.71, 0.86, 0.85, 0.33, 0.34, 1.0, 0.37),
    'Fabric': Finish(0, 1.53, 0.97, 0.77, 0.23, 0.73, 1.23),
    'Hide': Finish(1, 0.82, 0.58, 0.83, 0.31, 0.47),
    'Paper': Finish(0, 0.29, 0.37, 0.21, 0.094, 0.73, 0.46),
    'Covers': Finish(0, 1.56, 0.85, 0.78, 0.18, 0.59, 1.16),
    'Brushed': Finish(4, 0.169, 0.086, 0.416, 0.029, 0.29, 0.61),
    'Gold': Finish(7, 0.128, 0.24, 0.449, 0.039, 0.31, 0.37, 0.25),
    'Bronze': Finish(7, 0.61, 0.769, 0.743, 0.213, 0.391, 0.29, 0.12),
    'Ground': Finish(9, 0.414, 0.284, 0.77, 0.38, 0.61),
    'Terrazzo': Finish(12, 0.511, 0.059, 0.35, 0.081, 0.231, 0.839, 0.152),
    'Bitumen': Finish(11, 0.904, 0.74, 0.887, 0.51, 0.724),
    'Brickwork': Finish(8, 0.92, 0.87, 0.86, 1.12, 0.713),
    'Linoleum': Finish(6, 0.274, 0.061, 0.82, 0.083, 0.36, 1.31, 0.14),
    'Facade': Finish(3, 0.659, 0.219, 0.86, 0.37, 0.54),
    'Louvres': Finish(4, 0.146, 0.074, 0.358, 0.021, 0.274, 0.74),
}
SCANS_PREFIX = 'XL · CC0 · '
CREDIT = 'Xianlin · Surfaces.txt'


def credits():
    lines = [
        '仙林校区  /  表面材质',
        '',
        'Poly Haven · CC0 1.0   https://polyhaven.com/license',
        '参考材质来自不同地点。它们用于近似仙林表面，未在现场测量反射率。',
        '',
    ]
    for key, row in MANIFEST.items():
        lines.append(f'{key}    {row["width_m"]} × {row["height_m"]} m')
        lines.append(', '.join(row['creators']) + '   ' + row['source'])
    return '\n'.join(lines) + '\n'


class Graph:
    def __init__(self, tree):
        self.tree = tree
        self.link = tree.links.new

    def add(self, name, x, y, label=''):
        n = self.tree.nodes.new('ShaderNode' + name if not name.startswith('Node') else name)
        n.location = x, y
        if label:
            n.label = label
        elif name in {'VectorMath', 'Math'}:
            n.hide = True
        return n

    def put(self, a, b):
        if isinstance(a, bpy.types.NodeSocket):
            self.link(a, b)
        else:
            b.default_value = a

    def math(self, x, y, op, *values, vector=False, clamp=False, label=''):
        n = self.add('VectorMath' if vector else 'Math', x, y, label)
        n.operation = op
        if clamp:
            n.use_clamp = True
        for i, item in enumerate(values):
            self.put(item, n.inputs[3 if op == 'SCALE' and i == 1 else i])
        return n.outputs[0]

    def mix(self, x, y, amount, a, b, mode='MIX', label=''):
        n = self.add('MixRGB', x, y, label)
        n.blend_type = mode
        for i, item in enumerate((amount, a, b)):
            self.put(item, n.inputs[i])
        return n.outputs[0]

    def noise(self, x, y, uv, freq, detail=3.0):
        n = self.add('TexNoise', x, y)
        self.link(uv, n.inputs[0])
        n.inputs['Scale'].default_value = freq
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = 0.572
        return n.outputs['Fac']

    def repeat_noise(self, x, y, uv, scale_u, scale_v):
        # Map each UV direction to a circle. Both value and derivative of
        # the scuff pattern agree across the edges of a complete bake.
        tau = 6.283185307179586
        angle = self.math(x - 944, y, 'SCALE', uv, tau, vector=True, label='One repeat')
        radius = (scale_u / tau, scale_v / tau, 0)
        split = []
        for i, op in enumerate(('SINE', 'COSINE')):
            level = y - i * 173
            pos = self.math(x - 753, level, op, angle, vector=True)
            arc = self.math(x - 570, level, 'MULTIPLY', pos, radius, vector=True)
            comp = self.add('SeparateXYZ', x - 385, level)
            self.link(arc, comp.inputs[0])
            split.append(comp.outputs)
        xyz = self.add('CombineXYZ', x - 196, y)
        for i, v in enumerate((split[0][0], split[1][0], split[0][1])):
            self.link(v, xyz.inputs[i])
        node = self.add('TexNoise', x, y, 'Seamless grain')
        node.noise_dimensions = '4D'
        self.link(xyz.outputs[0], node.inputs['Vector'])
        self.link(split[1][1], node.inputs['W'])
        node.inputs['Scale'].default_value = 1.0
        node.inputs['Detail'].default_value = 3.0
        node.inputs['Roughness'].default_value = 0.572
        return node.outputs['Fac']

    def bump(self, x, y, height, normal, distance, strength):
        b = self.add('Bump', x, y)
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = distance
        self.link(height, b.inputs['Height'])
        self.link(normal, b.inputs['Normal'])
        return b.outputs['Normal']


def io(g, params):
    for key, kind, default in params:
        socket = g.tree.interface.new_socket(name=key, in_out='INPUT', socket_type='NodeSocket' + kind)
        if default is not None:
            socket.default_value = default
        if kind == 'Float':
            socket.min_value = 0.0
            socket.max_value = 3.0 if key in ('Relief', 'Variation') else 1.0
    for key, kind in (
        ('Base Color', 'Color'),
        ('Roughness', 'Float'),
        ('Normal', 'Vector'),
        ('Metallic', 'Float'),
    ):
        g.tree.interface.new_socket(name=key, in_out='OUTPUT', socket_type='NodeSocket' + kind)
    start = g.add('NodeGroupInput', -1900, 1017)
    end = g.add('NodeGroupOutput', 1830, 610)
    return start.outputs, end.inputs


def load(folder):
    images = {}
    for key, metadata in MANIFEST.items():
        for name, entry in metadata['files'].items():
            p = folder / name
            if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest() != entry['sha256']:
                raise ValueError('Supply the verified image for ' + name)
            image = bpy.data.images.load(str(p.resolve()), check_existing=False)
            image.name = SCANS_PREFIX + name.replace('_2k.jpg', '')
            image.colorspace_settings.name = 'sRGB' if entry['channel'] == 'colour' else 'Non-Color'
            # Some edits may not have every surface in shot. Retain the
            # complete, integrity-checked palette for editing the package.
            image.use_fake_user = True
            image.pack()
            image.filepath_raw = '//Surfaces/' + name
            for packed in image.packed_files:
                if not packed.is_property_readonly('filepath'):
                    packed.filepath = image.filepath_raw
            if hashlib.sha256(image.packed_file.data).hexdigest() != entry['sha256']:
                raise ValueError('Packed bytes changed for ' + name)
            images[key, entry['channel']] = image
    if CREDIT in bpy.data.texts:
        raise ValueError('Already finished')
    credit = bpy.data.texts.new(CREDIT)
    credit.write(credits())
    credit.use_fake_user = True
    return images


def check(*, linked=False):
    records = {fname: entry for data in MANIFEST.values() for fname, entry in data['files'].items()}
    found = set()
    for image in bpy.data.images:
        if not image.name.startswith(SCANS_PREFIX):
            continue
        name = Path(image.filepath).name
        item = records[name]
        space = 'sRGB' if item['channel'] == 'colour' else 'Non-Color'
        if (
            not image.packed_file
            or not image.filepath.startswith('//Surfaces/')
            or image.colorspace_settings.name != space
            or name in found
            or hashlib.sha256(image.packed_file.data).hexdigest() != item['sha256']
        ):
            raise ValueError('Check the packed surface ' + name)
        found.add(name)
    if not found or not linked and (found != records.keys() or CREDIT not in bpy.data.texts):
        raise ValueError('Missing maps or credits')
    return len(found)


def texture(g, images, scan, uv, channel, y):
    node = g.add('TexImage', -1080, y, channel)
    node.image = images[scan, channel]
    node.width = 230
    node.interpolation = 'Linear'
    node.extension = 'REPEAT'
    g.link(uv, node.inputs['Vector'])
    return node.outputs[0]


def finish_group(role, images):
    spec = RECIPES[role]
    key = SCANS[spec.tile]
    meta = MANIFEST[key]
    profile = meta['mean']
    tree = bpy.data.node_groups.new('XL · ' + role, 'ShaderNodeTree')
    tree['xl_scan'] = key
    tree['xl_repeat_m'] = [meta[k] * spec.repeat for k in ('width_m', 'height_m')]
    g = Graph(tree)
    params = [
        ('Base Color', 'Color', None),
        ('Roughness', 'Float', spec.rough),
        ('Normal', 'Vector', None),
        ('Metallic', 'Float', 0.0),
        ('Variation', 'Float', spec.pigment),
        ('Relief', 'Float', spec.relief),
    ]
    start, end = io(g, params)
    metric = g.add('UVMap', -1710, -45, 'Local metres')
    metric.uv_map = METRES
    scale = (*[1.0 / m for m in tree['xl_repeat_m']], 1.0)
    uv = g.math(-1450, -48, 'MULTIPLY', metric.outputs[0], scale, vector=True, label='Physical repeat')
    satin = role in {'Brushed', 'Louvres'}
    sampling = uv
    if satin:
        # Retain the scuffs, but sample the unbroken area between the
        # source plate's two vertical welds. Extrusions have their own edges.
        angle = g.math(-1650, -622, 'MULTIPLY', uv, (6.283185, 0, 0), vector=True)
        phase = g.math(-1650, -798, 'SINE', angle, vector=True)
        stripe = g.math(-1458, -812, 'MULTIPLY_ADD', phase, (0.159, 0, 0), (0.526, 0, 0), vector=True)
        y = g.math(-1442, -414, 'MULTIPLY', uv, (0, 1, 0), vector=True)
        sampling = g.math(-1256, -592, 'ADD', stripe, y, vector=True, label='Centre of sheet')
    fields = {
        ch: texture(g, images, key, sampling, ch, 740 - j * 385)
        for j, ch in enumerate(('colour', 'cavity', 'roughness', 'normal', 'height'))
    }
    neutral = g.math(
        -727, 729, 'DIVIDE', fields['colour'], profile['colour'], vector=True, label='Remove source tint'
    )
    grey = g.add('RGBToBW', -498, 672)
    g.link(neutral, grey.inputs[0])
    amount = 0.0 if role in {'Bronze', 'Gold', 'Brushed', 'Louvres'} else 0.19
    ink = g.mix(-241, 751, amount, grey.outputs[0], neutral, label='Relative reflectance')
    # A Mix factor clamps above one. Allow stronger contrast for low
    # relief veneers without clamping the linear colour of the substrate.
    white = (1, 1, 1)
    energy = g.math(-67, 1032, 'SUBTRACT', ink, white, vector=True)
    if satin:
        energy = g.math(113, 1028, 'MAXIMUM', energy, (-0.42,) * 3, vector=True)
        energy = g.math(292, 1028, 'MINIMUM', energy, (0.43,) * 3, vector=True)
    gain = g.math(495, 1028, 'SCALE', energy, start['Variation'], vector=True)
    ratio = g.math(689, 1027, 'ADD', gain, white, vector=True)
    ratio = g.math(878, 1029, 'MAXIMUM', ratio, (0.153,) * 3, vector=True)
    colour = g.math(874, 718, 'MULTIPLY', start['Base Color'], ratio, vector=True, label='Base dye')
    cavity = g.math(-672, 317, 'SUBTRACT', fields['cavity'], profile['cavity'])
    wash = g.math(-433, 321, 'MULTIPLY_ADD', cavity, 0.263, 1.0, label='Local occlusion')
    colour = g.mix(1119, 713, 1.0, colour, wash, 'MULTIPLY')
    if role == 'Brickwork':
        # The low areas in this particular height scan are the bed and
        # head joints. Keep their value variation while rejecting the
        # red body colour. The original recesses still shade the joint.
        trough = g.math(
            319, 317, 'MULTIPLY_ADD', fields['height'], -4.42, 1.83, clamp=True, label='Recessed joints'
        )
        grey_joint = g.add('RGBToBW', 1148, 433)
        g.link(colour, grey_joint.inputs[0])
        cement = g.math(1353, 419, 'MULTIPLY', grey_joint.outputs[0], (1.188, 1.139, 1.084), vector=True)
        colour = g.mix(1557, 691, trough, colour, cement, label='Mortar')
    base = g.math(-473, 43, 'MULTIPLY_ADD', start['Roughness'], 0.562, 0.438 * spec.rough)
    rough = g.math(-724, -128, 'SUBTRACT', fields['roughness'], profile['roughness'])
    rough = g.math(-216, 24, 'MULTIPLY_ADD', rough, spec.response, base)
    rough = g.math(27, 62, 'MULTIPLY_ADD', cavity, -0.186, rough)
    metal = start['Metallic']
    if role == 'Bronze':
        weather = g.repeat_noise(-419, 1580, uv, 7.54, 7.54)
        dark = g.math(-141, 1291, 'MULTIPLY_ADD', grey.outputs[0], -0.276, weather)
        oxide = g.math(123, 1357, 'MULTIPLY_ADD', dark, 4.66, -1.464, clamp=True, label='Patina')
        amount = g.math(361, 1338, 'MULTIPLY', oxide, 0.78)
        colour = g.mix(1484, 774, amount, colour, (0.042, 0.115, 0.089, 1.0), label='Copper salts')
        rough = g.math(531, 188, 'MULTIPLY_ADD', oxide, 0.221, rough)
        metal = g.math(798, 173, 'MULTIPLY_ADD', oxide, -0.67, metal, clamp=True)
    if role in {'Brushed', 'Louvres'}:
        marks = g.repeat_noise(-442, -1257, uv, 4.69, 534.66)
        tooth = g.math(-61, -1003, 'SUBTRACT', marks, 0.5)
        rough = g.math(216, -31, 'MULTIPLY_ADD', tooth, 0.32, rough)
        colour = g.mix(1442, 767, 0.134, colour, marks, 'MULTIPLY')
    if role in {'Covers', 'Fabric'}:
        # Short fibres change the apparent dye at viewing distances
        # where individual 0.3 mm threads are already below a pixel.
        variation = g.repeat_noise(-423, -1257, uv, 51.28, 10.7688)
        nap = g.math(-199, -1044, 'MULTIPLY_ADD', variation, 0.64, 0.68)
        colour = g.mix(1338, 785, 1.0, colour, nap, 'MULTIPLY', 'Woven dye')
        rough = g.math(31, 344, 'MULTIPLY_ADD', variation, 0.14, rough)
    if role == 'Covers':
        # The stamped ribbon's metallic mask is upstream of this finish.
        foil = g.math(1132, 286, 'MULTIPLY', metal, 1.153, clamp=True, label='Stamped mask')
        colour = g.mix(1560, 772, foil, colour, start['Base Color'], label='Preserve foil')
        rough = g.math(343, 81, 'MULTIPLY_ADD', metal, -0.169, rough)
    rough = g.math(809, -65, 'MINIMUM', rough, 0.94)
    g.link(g.math(1375, 74, 'MAXIMUM', rough, 0.087), end['Roughness'])
    g.link(colour, end['Base Color'])
    g.link(metal, end['Metallic'])
    # GL tangent map, de-biased before the normal transform. Add its change
    # to the source normal, preserving the original bump and engraved tooling.
    bias = (0.5 - profile['normal'][0], 0.5 - profile['normal'][1], 0.0)
    slope = g.math(-715, -492, 'ADD', fields['normal'], bias, vector=True, label='Centre tangent slopes')
    normals = g.add('NormalMap', -417, -429)
    normals.space = 'TANGENT'
    normals.uv_map = METRES
    g.link(slope, normals.inputs['Color'])
    g.link(start['Relief'], normals.inputs['Strength'])
    geo = g.add('NewGeometry', -443, -720)
    offset = g.math(-103, -451, 'SUBTRACT', normals.outputs[0], geo.outputs['Normal'], vector=True)
    n = g.math(121, -461, 'ADD', offset, start['Normal'], vector=True)
    n = g.math(393, -451, 'NORMALIZE', n, vector=True)
    n = g.bump(627, -468, fields['height'], n, spec.height * 0.001, 0.328)
    if role in {'Brushed', 'Louvres'}:
        n = g.bump(1050, -513, marks, n, 0.000092, 0.349)
    g.link(n, end['Normal'])
    return tree


def film_group(role):
    """Surface treatments without scans. Preserve the existing thin-sheet
    transmission and wet coat inputs, including animated lake displacement."""
    tree = bpy.data.node_groups.new('XL · ' + role, 'ShaderNodeTree')
    g = Graph(tree)
    start, end = io(
        g,
        [
            ('Base Color', 'Color', None),
            ('Roughness', 'Float', 0.3),
            ('Normal', 'Vector', None),
            ('Metallic', 'Float', 0.0),
        ],
    )
    colour, rough, normal = start['Base Color'], start['Roughness'], start['Normal']
    coord = g.add('TexCoord', -1638, -75).outputs['Object']
    if role in {'Pad', 'Petal'}:
        source = g.add('UVMap', -1495, 164)
        source.uv_map = 'Ribs'
        leaf = role == 'Pad'
        coord = g.math(
            -1184,
            157,
            'MULTIPLY',
            source.outputs[0],
            (23.8, 4.4, 1.0) if leaf else (3.2, 41.0, 1.0),
            vector=True,
        )
        tissue = g.noise(-886, 177, coord, 1.38)
        pore = g.noise(-883, -310, coord, 4.8)
        gain = g.math(-407, 302, 'MULTIPLY_ADD', tissue, 0.38, 0.797)
        colour = g.mix(-144, 513, 1.0, colour, gain, 'MULTIPLY')
        hue = (0.671, 0.892, 1.394, 1.0) if leaf else (1.007, 0.942, 0.968, 1.0)
        colour = g.mix(237, 514, 1.0, colour, hue, 'MULTIPLY')
        rough = g.math(274, 136, 'MULTIPLY_ADD', tissue, 0.213, 0.333 if leaf else 0.472)
        normal = g.bump(142, -314, pore, normal, 0.000206 if leaf else 0.000097, 0.237)
    elif role == 'Leaves':
        # Instance-to-instance colour differences stay fixed in wind.
        seed = g.add('ObjectInfo', -1119, 6).outputs['Random']
        shade = g.mix(-682, 113, seed, (0.711, 0.808, 0.875, 1.0), (0.948, 0.97, 1.146, 1.0))
        colour = g.mix(0, 414, 1.0, colour, shade, 'MULTIPLY')
        rough = g.math(34, 106, 'MULTIPLY_ADD', seed, 0.136, 0.486)
    elif role in {'Glass', 'Pane'}:
        bow = g.noise(-1028, 39, coord, 0.791, 2.0)
        film = g.noise(-1030, -453, coord, 4.73, 3.4)
        n = g.bump(-557, 88, bow, normal, 0.0064, 0.621)
        normal = g.bump(-237, -108, film, n, 0.000173, 0.293)
        # Frosted panels retain their high roughness, transparent panes
        # retain the original color and transmission closure.
        film = g.math(-456, -476, 'MULTIPLY_ADD', film, 0.054, -0.012)
        rough = g.math(118, 205, 'ADD', rough, film, clamp=True)
    elif role == 'Lake':
        # The capillary amplitude stays tied to the animated normal.
        colour = g.mix(-247, 539, 1.0, colour, (0.847, 0.876, 0.958, 1.0), 'MULTIPLY')
        rough = g.math(-17, 219, 'MULTIPLY', rough, 0.872)
    else:
        raise ValueError(role)
    for key, value in (
        ('Base Color', colour),
        ('Roughness', rough),
        ('Normal', normal),
        ('Metallic', start['Metallic']),
    ):
        g.link(value, end[key])
    return tree


def role_for(mat):
    # The film exporter recognises linked libraries with or without a
    # legacy numeric suffix. Preserve the three UV-specific close materials.
    from recipes import classify, KINDS

    local = {'XL · Papery petals': 'Petal', 'XL · Veined pads': 'Pad', 'XL · Silk and foil': 'Covers'}
    if mat.name in local:
        return local[mat.name]
    if mat.name.startswith('XXH · '):
        return 'Stone' if 'grit_' in mat.name else 'Bronze'
    if mat.name.startswith('xl_close_lake_'):
        key = mat.name.removeprefix('xl_close_lake_')
        if key.startswith(('tint_', 'paint_')):
            return 'Lacquer'
        if key.startswith('glass'):
            return 'Glass'
        if key == 'leaf_gold':
            return 'Gold'
        return classify(key, 'Matte')
    if not (
        mat.name.lower().startswith(('xianlin_mat_', 'xl_mat_', 'sishan_', 'xl_arc_', 'rain · '))
        or 'role' in mat
    ):
        return 'Keep'
    if str(HERE.parent / 'film') not in sys.path:
        sys.path.insert(0, str(HERE.parent / 'film'))
    from export import appearance

    values, name = appearance(mat)
    return classify(name.removeprefix('rain · '), KINDS[values[8]])


def connect(mat, role, group):
    if mat.library or mat.get('xl_finish') or not mat.node_tree:
        raise ValueError('Expected editable, original material ' + mat.name)
    graph = Graph(mat.node_tree)
    shaders = [n for n in graph.tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if len(shaders) != 1:
        raise ValueError('Expected one Principled closure in ' + mat.name)
    bs = shaders[0]
    x, y = bs.location
    for n in list(graph.tree.nodes):
        if not n.parent and n.location.x >= x - 3:
            n.location.x += 415
    node = graph.add('Group', x + 16, y, '仙林 · ' + role)
    node.node_tree = group
    node.width = 248
    node.use_custom_color = True
    node.color = (0.118, 0.292, 0.268)
    if role == 'Lime' and mat.name.lower().startswith('xianlin_mat_duxia_'):
        # Painted interior gypsum. No garden wall erosion in the atrium.
        node.inputs['Variation'].default_value = 0.169
        node.inputs['Relief'].default_value = 0.109
    for name in ('Base Color', 'Roughness', 'Normal', 'Metallic'):
        slot = bs.inputs[name]
        target = node.inputs[name]
        if slot.is_linked:
            graph.link(slot.links[0].from_socket, target)
        elif name == 'Normal':
            geo = graph.add('NewGeometry', x - 302, y - 680)
            geo.hide = True
            graph.link(geo.outputs['Normal'], target)
        else:
            target.default_value = slot.default_value
        graph.link(node.outputs[name], slot)

    def set_if_free(key, value):
        if not bs.inputs[key].is_linked:
            bs.inputs[key].default_value = value

    if role in {'Bronze', 'Gold', 'Wood', 'Lacquer', 'Linoleum', 'Terrazzo'}:
        set_if_free('Coat Weight', RECIPES[role].varnish)
        set_if_free('Coat Roughness', 0.247 if role in ('Wood', 'Bronze') else 0.177)
        set_if_free('Coat IOR', 1.47)
    if role in {'Brushed', 'Louvres'}:
        set_if_free('Anisotropic', 0.623)
        tangent = graph.add('Tangent', x + 72, y - 608)
        tangent.direction_type = 'UV_MAP'
        tangent.uv_map = METRES
        graph.link(tangent.outputs[0], bs.inputs['Tangent'])
    if role in {'Pad', 'Petal', 'Leaves'}:
        set_if_free('Sheen Weight', 0.018 if role == 'Leaves' else 0.049)
        if role == 'Pad':
            set_if_free('Coat Weight', 0.181)
            set_if_free('Coat Roughness', 0.399)
            set_if_free('Coat IOR', 1.417)
        for n in list(graph.tree.nodes):
            if n.type == 'BSDF_TRANSLUCENT' and role in {'Pad', 'Petal'}:
                graph.link(node.outputs['Base Color'], n.inputs[0])
                graph.link(node.outputs['Normal'], n.inputs['Normal'])
    if role in {'Fabric', 'Covers', 'Hide'}:
        set_if_free('Sheen Weight', 0.107 if role != 'Hide' else 0.056)
        set_if_free('Sheen Roughness', 0.556)
    mat['xl_finish'] = role


def apply(roles, images):
    """Return actual node groups, shared across all compatible material slots."""
    groups = {}
    for mat, role in roles.items():
        if role == 'Keep':
            continue
        if role not in groups:
            groups[role] = finish_group(role, images) if role in RECIPES else film_group(role)
        connect(mat, role, groups[role])
    return groups
