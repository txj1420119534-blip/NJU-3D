"""Mineral tiles, silk-coated frames, transparent corner and lit study ceiling."""

import bpy
from kit import pigment

PALETTE = {
    'quartz': 'c5b5a5',
    'quartz2': 'c7b6a5',
    'joint': '716963',
    'cap': 'aba398',
    'mullion': '344252',
    'tie': '626c73',
    'liner': 'c0c0b4',
    'inside': 'b0a697',
    'seal': '1a2633',
    'case': 'bcc5c1',
    'balcony': '827568',
    'step': 'a39180',
    'riser': '887973',
    'riser2': '72645c',
    'riser3': '90867b',
    'granite': 'bdb8b0',
    'granite2': 'aea9a1',
    'granite3': 'c1bbb1',
    'apron': '9d9995',
    'tile': 'c1bdb5',
    'tile2': 'bcb7ac',
    'tile3': 'b2ada9',
    'feet': 'a29181',
    'bench': '94644a',
    'wire': '85837b',
    'door': '75614d',
    'board': '6b645e',
    'lamp': 'fff4d6',
    'tube': 'fff2ce',
    'shadow': '504a47',
    'roof': '7c7d7a',
    'reveal': '7f7973',
    'recess': '686762',
}


def finish(tag):
    base = pigment(PALETTE[tag])
    m = bpy.data.materials.new('xl_mat_sishan_' + tag)
    m.diffuse_color = base
    m.use_nodes = True
    tree = m.node_tree
    principal = tree.nodes['Principled BSDF']
    output = tree.nodes['Material Output']

    def node(t, x, y):
        n = tree.nodes.new('ShaderNode' + t)
        n.location = (x, y)
        return n

    def put(key, value):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, principal.inputs[key])
        else:
            principal.inputs[key].default_value = value

    put('Base Color', base)
    put('Roughness', 0.61)
    if tag == 'case':
        # The observed corner has a light tint and reflections from both
        # faces. Keep one coated face per 19 mm pane for short shadow paths.
        put('Base Color', (0.023, 0.048, 0.057, 1))
        put('Roughness', 0.064)
        put('Coat Weight', 0.89)
        put('Coat Roughness', 0.079)
        put('Metallic', 0.54)
        fresnel = node('Fresnel', -420, 510)
        fresnel.inputs[0].default_value = 1.51
        factor = node('MapRange', -220, 545)
        tree.links.new(fresnel.outputs[0], factor.inputs[0])
        factor.inputs[3].default_value = 0.168
        factor.inputs[4].default_value = 0.844
        clear = node('BsdfTransparent', 94, 668)
        clear.inputs[0].default_value = (0.908, 0.963, 0.992, 1.0)
        info = node('NewGeometry', -234, 814)
        effect = node('MixShader', 386, 435)
        outer = node('MixShader', 608, 675)
        back = node('BsdfTransparent', 382, 830)
        for start, end in [
            (factor.outputs[0], effect.inputs[0]),
            (clear.outputs[0], effect.inputs[1]),
            (principal.outputs[0], effect.inputs[2]),
            (effect.outputs[0], outer.inputs[1]),
            (info.outputs['Backfacing'], outer.inputs[0]),
            (back.outputs[0], outer.inputs[2]),
            (outer.outputs[0], output.inputs[0]),
        ]:
            tree.links.new(start, end)
        output.location = (866, 625)
    elif tag in ('lamp', 'tube'):
        put('Emission Color', base)
        put('Emission Strength', 12.1 if tag == 'lamp' else 1.88)
    elif tag in ('mullion', 'tie', 'cap', 'wire', 'seal', 'roof'):
        put('Metallic', 0.62 if tag != 'seal' else 0.06)
        put('Roughness', 0.33 if tag != 'seal' else 0.432)
        put('Coat Weight', 0.242)
    elif tag not in ('shadow', 'door', 'board', 'bench', 'liner', 'inside', 'balcony', 'recess'):
        coarse = tag.startswith('riser')
        warm = tag.startswith('quartz')
        tex = node('TexCoord', -1100, 8)

        def layer(y, scale):
            noise = node('TexNoise', -887, y)
            tree.links.new(tex.outputs['Object'], noise.inputs[0])
            noise.inputs['Scale'].default_value = scale
            noise.inputs['Detail'].default_value = 4
            noise.inputs['Roughness'].default_value = 0.651
            return noise.outputs[0]

        macro = layer(140, 4.18 if coarse else (2.75 if warm else 0.772))
        grain = layer(-232, 114.11 if coarse else 201.76)
        shade = node('MixRGB', -608, 140)
        tree.links.new(macro, shade.inputs[0])
        shift = 0.631 if coarse else (0.234 if warm else 0.315)
        for i, k in enumerate((1.0 - shift, 1.0 + shift), 1):
            shade.inputs[i].default_value = tuple(k * u for u in base[:3]) + (1.0,)
        dots = node('MixRGB', -314, 127)
        dots.blend_type = 'OVERLAY'
        dots.inputs[0].default_value = 0.63 if coarse else 0.29
        tree.links.new(shade.outputs[0], dots.inputs[1])
        tree.links.new(grain, dots.inputs[2])
        put('Base Color', dots.outputs[0])
        bump = node('Bump', -258, -230)
        tree.links.new(grain, bump.inputs['Height'])
        bump.inputs['Distance'].default_value = 0.0018 if coarse else 0.00096
        bump.inputs['Strength'].default_value = 0.471 if coarse else 0.24
        put('Normal', bump.outputs[0])
        put('Roughness', 0.736 if coarse else (0.563 if warm else 0.427))
    return m
