"""Calibrated-scale UVs, rough stone, glazing, botanical and water shaders."""
from __future__ import annotations

import json
from pathlib import Path

import bpy
import numpy as np

from cache import MANIFEST
import tablets


PALETTE = {
    # Architectural coatings and joinery, display-encoded swatches.
    'leaf_gold': 'ffdf25', 'bush_hammer': '636570', 'gilt': 'f4b849', 'satin': 'f0daa4', 'inlay': 'e4dcc5', 'brass': 'b99050', 'brass_old': '997141',
    'bronze': '685d43', 'verdigris': '5e6850',
    'gate_wall': '838380', 'granite': '989894', 'reveal': '5e5b59', 'joint': '4e5051',
    'stone': 'b9b3a8', 'lip': 'b2afa9', 'ivory': 'd6d2c6', 'slate': '57585b',
    'concrete': 'afa799', 'cement': '88847e', 'flint': '6b6b67', 'charcoal': '343837',
    'steel': '5c6467', 'alum': 'adb3b4', 'dark': '292b2e', 'frame': '333e40', 'post': 'dededb',
    'glass': '38515c', 'glass_dark': '263637', 'glass_soft': '607375', 'glass_green': '456064',
    'ice': '9bb5bb', 'screen': '88a8b1', 'crystal': '8fa8b3', 'aquamarine': '32656c',
    'sky': '416ea2', 'bulb': 'ffe7b7', 'signal': '8dde7f', 'paint': 'e5e1d5', 'rubber': '292b2d',
    'ochre': 'd98f29', 'ruby': 'a62129', 'navy': '243654', 'caution': 'dcaf40', 'pine': '214743',
    'paper': 'ede6d9', 'plaster': 'c7bbae', 'panel': 'ceccc2', 'silt': 'a5907e', 'clay': '9d5640',
    'vermillion': '8b3b31', 'terracotta': '804334', 'shale': '745952', 'maroon': '592d2a',
    'oak': '735342', 'bleached': '997f63', 'wood': '835937', 'room': '25292a', 'cool': '7b827f',
    'room_light': 'b59162', 'blind': 'aeac9e', 'black': '171a1d', 'white': 'efece5',
    # Ground, urban furniture and running surfaces.
    'asphalt': '494a4b', 'avenue': '454646', 'path': 'b2aca1', 'treads': 'b1aca1',
    'paving': 'b6ada2', 'paving_dark': '868480', 'paving_light': 'c9bfb3', 'border': 'afaaa1',
    'plaza': 'b5b0a5', 'stone_path': '9f8c79', 'cobbles': '938572', 'gravel': '706956', 'pebble': '7e765b',
    'teak': '94704a', 'teak_cool': '866f5e', 'teak_old': '706454', 'rock_moss': '6c6b54',
    'court': '477661', 'court_dark': '436357', 'court_blue': '547e8d', 'court_red': 'ae604f',
    'track': '9e4a3d', 'track_dark': '8c473b', 'turf': '54704a', 'turf_alt': '4e6843',
    'chalk': 'e7e4d6', 'yellow': 'd4ab51', 'sand': 'c6ad8c', 'mesh': '2e5d52',
    'channel': '616963', 'stairs': 'a9a399', 'crossing': 'cecac0', 'cycle': '835245',
    'soil': '654f3a', 'wet': '42463a', 'mud': '5b513c',
    'rock': '817f6d', 'rock_brown': '86775e', 'rock_cool': '686b61', 'quay': '817e74',
    'rural': '60694a', 'field': '788049', 'hills': '4b5841', 'woods': '394026',
    'grass': '687638', 'lawn': '657e3b', 'dry': '918252', 'cover': '586332',
    'water': '244b46', 'canal': '31483b', 'mirror': '243832', 'foam': 'd1e0d2',
    # Light is transmitted through a mixture of leaf blades and paper-thin petals.
    'trunk': '665340', 'bark': '6e6147', 'willow_bark': '594839', 'twig': '4d3f2f',
    'spray': 'dbe8e4', 'resin': '4b3f32', 'distant': '939593', 'distant_glass': '656e72',
    'distant_roof': '818685', 'mint': '9fb4a7', 'redtan': '9a5140',
}

# File roles, approximate reflectance correction and normal amplitude.
TILES = {
    'teak': ('oak_veneer_02', (.54, .41, .32), .29),
    'teak_cool': ('rough_wood', (.62, .72, .79), .34),
    'teak_old': ('rough_wood', (.43, .52, .61), .51),
    'rock_moss': ('rock_pitted_mossy', (.87, .84, .67), .71),
    'rock': ('rock_08', (.95, .91, .83), .39),
    'rock_brown': ('rock_08', (.86, .64, .39), .57),
    'rock_cool': ('rock_08', (.71, .74, .86), .61),
    'pebble': ('river_small_rocks', (.86, .90, .77), .48),
    'gravel': ('gravel_ground_01', (.82, .78, .71), .58),
    'asphalt': ('clean_asphalt', (1.11, 1.13, 1.15), .42),
    'avenue': ('clean_asphalt', (.99, 1.01, 1.025), .26),
    'path': ('rectangular_paving', (1.13, 1.36, 1.50), .65),
    'stone_path': ('rectangular_paving', (.92, 1.01, 1.06), .82),
    'cobbles': ('rectangular_paving', (.96, 1.08, 1.07), .92),
    'paving': ('concrete_pavement_02', (1.34, 1.50, 1.60), .48),
    'paving_light': ('concrete_pavement_02', (1.61, 1.81, 1.92), .48),
    'paving_dark': ('concrete_pavement_02', (.75, .86, 1.), .53),
    'plaza': ('granite_tile_03', (1.57, 1.81, 1.98), .41),
    'grass': ('grass_ground', (.72, 1.36, .51), .88),
    'lawn': ('grass_ground', (.57, 1.41, .47), .83),
    'dry': ('grass_ground', (1.09, 1.21, .76), .86),
    'cover': ('grass_ground', (.48, .84, .35), .8),
    'woods': ('leaves_forest_ground', (.20, .36, .16), .71),
    'trunk': ('bark_platanus', (1.05, 1.09, 1.), .87),
    'bark': ('bark_platanus', (1.14, 1.19, 1.01), .81),
    'willow_bark': ('bark_willow_02', (.41, .4, .39), .95),
}

GLASS = {'glass', 'glass_dark', 'glass_soft', 'glass_green', 'ice', 'screen', 'aquamarine', 'crystal'}
HARD = {'steel', 'alum', 'frame', 'brass', 'post', 'brass_old', 'gilt', 'satin', 'leaf_gold', 'inlay', 'dark'}
MASONRY = {'granite', 'gate_wall', 'stone', 'concrete', 'quay', 'rock', 'rock_brown',
           'flint', 'slate', 'border', 'treads', 'stairs', 'ivory', 'rock_cool', 'cement',
           'clay', 'terracotta', 'plaster', 'shale', 'panel', 'lip', 'silt', 'maroon'}
WATER = {'canal', 'water', 'mirror'}
EMIT = {'inlay': .20, 'bulb': 3.6, 'signal': 1.1, 'room_light': .3}


def rgb(text):
    d = [c/255 for c in bytes.fromhex(text)]
    return tuple(c/12.92 if c < .04045 else ((c+.055)/1.055)**2.4 for c in d)


def swatch(tag):
    if tag not in PALETTE and tag.startswith(("leaf_", "petal_", 'tuft_', 'tint_', 'stone_', 'cloth_', 'paint_', 'rub_', 'grit_')):
        return rgb(tag.split('_')[-1])
    if tag not in PALETTE:
        raise KeyError(f'Material {tag} has no swatch')
    return rgb(PALETTE[tag])


def uv_projection(mesh, v, faces, mats, mids):
    """One metric, per-face, dominant-plane set. It can tile but is not a lightmap."""
    pts = v[faces]
    normals = np.cross(pts[:, 1]-pts[:, 0], pts[:, 2]-pts[:, 0])
    axis = np.argmax(abs(normals), axis=1)
    uv = pts[:, :, :2].copy()
    i = axis == 0
    uv[i] = pts[i, :, 1:3]
    j = axis == 1
    uv[j, :, 1] = pts[j, :, 2]
    sign = np.where(i, normals[:, 0], np.where(j, -normals[:, 1], normals[:, 2]))
    uv[sign < 0, :, 0] *= -1
    floor = (axis == 2)
    # Follow the on-site north-south grid of Du Xia rather than geographic north.
    paving = np.array([m in ('paving', 'paving_light', 'paving_dark', 'plaza', 'path') for m in mats])
    pavement = floor & paving[mids]
    a = np.radians(9.88)
    uv[pavement] = uv[pavement] @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    widths = np.array([MANIFEST[TILES[m][0]]['width_m'] if m in TILES else 1. for m in mats], dtype='f')
    uv /= widths[mids, None, None]
    if 'hills' in mats or 'rural' in mats:
        regional = np.array([m in ('rural', 'hills') for m in mats])[mids]
        uv[regional] = pts[regional, :, :2]/16000.+.5
    layer = mesh.uv_layers.new(name='Surface')
    layer.data.foreach_set('uv', np.ascontiguousarray(uv.ravel(), dtype='f'))


def shader_nodes(owner):
    t = owner.node_tree
    t.nodes.clear()

    def wire(value, port):
        if isinstance(value, bpy.types.NodeSocket):
            t.links.new(value, port)
        else:
            port.default_value = value

    def put(kind, x, y, **props):
        n = t.nodes.new('ShaderNode'+kind)
        n.location = x, y
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def op(kind, a, b, x, y):
        n = put('Math', x, y, operation=kind)
        wire(a, n.inputs[0])
        wire(b, n.inputs[1])
        return n.outputs[0]

    def tint(a, b, x, y, mode='MULTIPLY', fac=1.):
        n = put('MixRGB', x, y, blend_type=mode)
        wire(fac, n.inputs[0])
        wire(a, n.inputs[1])
        wire(b, n.inputs[2])
        return n.outputs[0]

    return put, wire, op, tint


class Surfaces:
    def __init__(self, directory=None, fast=False):
        self.directory = directory
        self.fast = fast
        self.images = {}
        self.materials = {}

    def image(self, name, raw=False):
        if name not in self.images:
            if name == 'cover.png':
                path = Path(__file__).resolve().parent.parent/'survey/context'/name
            else:
                path = self.directory/name
            im = bpy.data.images.load(str(path.resolve()), check_existing=True)
            if raw:
                im.colorspace_settings.name = 'Non-Color'
            im.pack()
            im.filepath = '//media/'+name
            self.images[name] = im
        return self.images[name]

    def __call__(self, tag):
        if tag in self.materials:
            return self.materials[tag]
        col = swatch(tag)
        mat = bpy.data.materials.new('xl_mat_'+tag)
        self.materials[tag] = mat
        mat.diffuse_color = (*col, 1.)
        mat['role'] = tag
        mat.use_nodes = True
        put, wire, op, tint = shader_nodes(mat)
        output = put('OutputMaterial', 1060, 30)
        bsdf = put('BsdfPrincipled', 570, 40)
        values = bsdf.inputs
        light, finish, metal, rough = bsdf.outputs[0], (*col, 1.), .0, .73
        is_leaf = tag.startswith(('leaf_', 'tuft_', 'petal_'))
        coord = put('TexCoord', -1280, 340)
        space = coord.outputs['Object']

        def noise(frequency, depth=3., x=-980, y=-20, coords=None):
            n = put('TexNoise', x, y)
            wire(space if coords is None else coords, n.inputs['Vector'])
            n.inputs['Scale'].default_value = frequency
            n.inputs['Detail'].default_value = depth
            n.inputs['Roughness'].default_value = .64
            return n.outputs['Fac']

        def bump(height, strength, distance):
            n = put('Bump', 320, -260)
            wire(height, n.inputs['Height'])
            n.inputs['Strength'].default_value = strength
            n.inputs['Distance'].default_value = distance
            wire(n.outputs[0], values['Normal'])

        def variation(src, factor, width, x=-40, y=180):
            minmax = put('MapRange', x-240, y)
            wire(factor, minmax.inputs[0])
            minmax.inputs[1].default_value = .225
            minmax.inputs[2].default_value = .775
            minmax.inputs[3].default_value = 1-width
            minmax.inputs[4].default_value = 1+width
            return tint(src, minmax.outputs[0], x, y)

        if tag in TILES and self.directory and not self.fast:
            tile, scale, amplitude = TILES[tag]
            mat['pbr'] = tile

            def mapped(role, y):
                name = next(f for f in MANIFEST[tile]['files'] if '_'+role+'_' in f)
                n = put('TexImage', -910, y)
                n.image = self.image(name, role != 'diff')
                wire(coord.outputs['UV'], n.inputs['Vector'])
                return n.outputs['Color']

            colour = tint(mapped('diff', 610), (*scale, 1.), -543, 655)
            asphalt = tag in ('avenue', 'asphalt')
            spread = .27 if tag in ('grass', 'dry', 'lawn', 'cover', 'woods') else .15
            finish = variation(colour, noise(.106 if asphalt else .23, 4.8, -918, 235), spread, 155, 482)
            rough = mapped('rough', -78)
            normal = put('NormalMap', 158, -349)
            wire(mapped('nor_gl', -442), normal.inputs['Color'])
            normal.inputs['Strength'].default_value = amplitude
            wire(normal.outputs[0], values['Normal'])
        elif tag in WATER:
            # Two independent capillary fields, animated in seconds, plus actual
            # modelled wave fronts and banks. Preserve Fresnel in all shot angles.
            rough = .098 if tag == 'water' else .134
            values['IOR'].default_value = 1.333
            values['Transmission Weight'].default_value = .22
            values['Coat Weight'].default_value = .34
            values['Coat Roughness'].default_value = .082
            values['Coat IOR'].default_value = 1.333
            v = put('VectorMath', -1040, 347, operation='MULTIPLY')
            wire(space, v.inputs[0])
            v.inputs[1].default_value = (1., 3.95, .68)
            a = put('VectorMath', -833, 437, operation='ADD')
            wire(v.outputs[0], a.inputs[0])
            for k, velocity in enumerate((.0031, -.011)):
                a.inputs[1].driver_add('default_value', k).driver.expression = f'frame*({velocity})'
            broad = noise(1.6, 2.8, -602, 346, a.outputs[0])
            short = put('TexNoise', -886, -76, noise_dimensions='4D')
            wire(v.outputs[0], short.inputs['Vector'])
            short.inputs['Scale'].default_value = 7.7
            short.inputs['Detail'].default_value = 2.4
            short.inputs['W'].driver_add('default_value').driver.expression = 'frame/510'
            combined = op('ADD', broad, op('MULTIPLY', short.outputs[0], .146, -514, -151), -232, -212)
            bump(combined, .205 if tag != 'mirror' else .042, .055)
            wire(values['Normal'].links[0].from_socket, values['Coat Normal'])
        elif tag in GLASS:
            rough = .087 if tag not in ('ice', 'screen') else .241
            metal = .29
            values['IOR'].default_value = 1.51
            values['Coat Weight'].default_value = .55
            values['Coat Roughness'].default_value = .10
            if tag == 'crystal':
                # Thin glazing often has only one surface (a sloping curtain
                # or a balustrade). Trace straight through for indirect and
                # shadow rays. A Fresnel lobe catches low-angle reflections
                # without treating the entire room as a volume of glass.
                metal, rough, finish = 1., .038, (.864, .897, .917, 1.)
                clear = put('BsdfTransparent', 516, -462)
                clear.inputs[0].default_value = (.919, .957, .949, 1.)
                fresnel = put('LayerWeight', 105, -493)
                fresnel.inputs[0].default_value = .48
                mix = put('MixShader', 851, -105)
                wire(fresnel.outputs['Fresnel'], mix.inputs[0])
                wire(clear.outputs[0], mix.inputs[1])
                wire(light, mix.inputs[2])
                light = mix.outputs[0]
            else:
                values['Transmission Weight'].default_value = dict(ice=.2, glass_green=.27, glass_soft=.18).get(tag, .13)
                bump(noise(.21, 2.), .115, .021)
        elif tag in ('bronze','verdigris'):
            metal = .816 if tag == 'bronze' else .553
            rough = .405
            patina = noise(5.4,4.,-823,130)
            finish = tint(finish,(.031,.082,.066,1.),-362,224,'MIX',patina)
            finish = variation(finish,noise(97.,4.6,-928,-107),.36,105,233)
            bump(noise(144.,3.,-955,-467),.27,.0017)
        elif tag in HARD:
            gold = tag in ('leaf_gold','gilt', 'satin', 'brass', 'brass_old')
            metal = .89 if gold else .55
            rough = .25 if gold else .43
            if gold:
                rough = op('ADD', .158, op('MULTIPLY', noise(8.5), .24, -590, 66), -260, 55)
                values['Coat Weight'].default_value = .32
                values['Coat Roughness'].default_value = .161
                bump(noise(114, 2., y=-413), .132, .00086)
                if tag=='leaf_gold':
                    # Warm gold leaf with microscopic brushing. Can take a
                    # highlight while the sloping stone is in shade.
                    metal = .642
                    rough = .391
                    values['Coat Weight'].default_value = .105
        elif tag.startswith('paint_'):
            metal, rough = .26, .26
            values['Coat Weight'].default_value = .55
            values['Coat Roughness'].default_value = .14
        elif tag=='bush_hammer':
            finish = variation(finish,noise(.67,3.,-1080,331),.291,-190,381)
            finish = variation(finish,noise(283.,2.,-820,18),.891,81,175)
            # Silica inclusions are finer than the physical hammer marks.
            bump(noise(471.,1.67,-821,-414),.57,.0034)
            rough = .723
        elif tag in MASONRY or tag.startswith('stone_'):
            granite = tag in ('granite', 'gate_wall', 'quay', 'stone_78746e', 'stone_706d66', 'stone_858582')
            grain = noise(179 if granite else 36., 2.6, -891, -16)
            finish = variation(finish, grain, .55 if granite else .22, -297, 145)
            finish = variation(finish, noise(.91, 5., -895, 418), .17, 245, 339)
            bump(grain, .31, .0028 if granite else .009)
            rough = .56 if granite else .78
            if tag in ('gate_wall', 'stone_838384'):
                stretch = put('VectorMath',-1070,659)
                stretch.operation = 'MULTIPLY'
                wire(space,stretch.inputs[0])
                wire((4.31,4.11,.231),stretch.inputs[1])
                drip = noise(1.036,5.,-822,715,stretch.outputs[0])
                finish = variation(finish,drip,.255,355,733)
                # Rain leaves an uneven dark band and narrow runs immediately
                # below each coping. The wall and tablet are authored in ENU.
                z = put('SeparateXYZ',-1114,944)
                wire(space,z.inputs[0])
                cap = -4.43+(tablets.CAP if tag=='gate_wall' else tablets.HIGH)
                below = op('SUBTRACT',cap,z.outputs['Z'],-884,915)
                # Uneven, fragmented rivulets with a smooth falloff. Clip the
                # response on parapets ABOVE the measured coping as well.
                hair = noise(4.79,4.,-876,1290,stretch.outputs[0])
                tone = noise(19.7,4.4,-876,1632)
                profile = op('ADD',op('MULTIPLY',drip,.615,-610,981),
                             op('MULTIPLY',hair,.385,-612,1157),-402,1013)
                grime = op('SUBTRACT',profile,.433,-210,1040)
                fade = op('MULTIPLY',op('ABSOLUTE',below,0.,-556,753),.174,-281,836)
                mask = op('SUBTRACT',grime,fade,17,896)
                ring = op('MINIMUM',.969,op('MAXIMUM',.0,
                          op('MULTIPLY',mask,9.65,211,1025),412,1156),612,966)
                weight = op('MULTIPLY',ring,op('ADD',tone,.521,-126,1518),811,915)
                finish = tint(finish,(.096,.098,.093,1.),1042,636,fac=weight)
                rough = op('SUBTRACT',.61,op('MULTIPLY',weight,.242,895,1198),1270,558)
        elif is_leaf:
            rough = .69
            # Instanced crowns vary in exposure and pigment, preserving mass colour.
            rnd = put('ObjectInfo', -655, 265)
            finish = variation(finish, rnd.outputs['Random'], .21, -88, 295)
            back = put('BsdfTranslucent', 579, -631)
            wire(tint(finish, (1.12, 1.06, .74, 1.), 275, -433), back.inputs[0])
            mix = put('MixShader', 844, 44)
            wire(.245, mix.inputs[0])
            wire(light, mix.inputs[1])
            wire(back.outputs[0], mix.inputs[2])
            light = mix.outputs[0]
        elif tag in ('hills','rural'):
            atlas = put('TexImage', -975, 507, interpolation='Cubic', extension='EXTEND')
            atlas.image = self.image('cover.png')
            mat['pbr'] = 'cover'
            wire(coord.outputs['UV'], atlas.inputs['Vector'])
            finish = variation(atlas.outputs['Color'], noise(.063, 5.), .58, 17, 229)
            finish = variation(finish, noise(.018, 2.84, y=-355), .36, 266, 16)
            bump(noise(.47, 2., -391,-621), .63, .81)
            rough = .895
        elif tag in ('court', 'track', 'court_dark', 'court_blue', 'court_red', 'track_dark', 'sand') or tag.startswith(('rub_', 'grit_')):
            aggregate = noise(195., 2.2, -713, -226)
            finish = variation(finish, aggregate, .21, 0, 284)
            finish = variation(finish, noise(.285, 4.), .137, 217, 126)
            bump(aggregate, .38, .0023)
            rough = .83
        elif tag in ('field', 'turf', 'turf_alt', 'dry', 'grass', 'lawn'):
            finish = variation(finish, noise(.25, 5.), .37)
            rough = .88
        if tag in EMIT:
            wire((*col, 1.), values['Emission Color'])
            wire(EMIT[tag], values['Emission Strength'])
        mat.roughness = rough if isinstance(rough, float) else .42
        mat.metallic = metal
        wire(finish, values['Base Color'])
        wire(rough, values['Roughness'])
        wire(metal, values['Metallic'])
        wire(light, output.inputs[0])
        if not space.is_linked and not coord.outputs['UV'].is_linked:
            mat.node_tree.nodes.remove(coord)
        return mat
