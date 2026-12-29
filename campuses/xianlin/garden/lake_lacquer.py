"""Close-range varnish, incised timber, blue lacquer and thin glazing on the lake room.

A still-photo preset. Object-specific material copies keep every other use of
these shared paint and masonry slots (and the source files) unchanged.
"""

from math import radians

from surfaces import shader_nodes, rgb
import winter

# Low and high tones in sRGB, roughness and clear-coat strength.
PALETTE = {
    'tint_452629': ('231720', '462a2e', 0.475, 0.228),
    'tint_724340': ('392330', '674048', 0.458, 0.195),
    'paint_633833': ('2f1c2b', '72404a', 0.465, 0.208),
    'tint_1c2748': ('0e1631', '233569', 0.27, 0.38),
    'ivory': ('f3dfa9', 'fffbec', 0.322, 0.23),
    'leaf_gold': ('ba6d0d', 'f5b436', 0.266, 0.24),
    'brass_old': ('4f291a', 'd89b52', 0.34, 0.17),
    'bronze': ('4a311e', '876138', 0.353, 0.21),
    'grit_cfc7b7': ('c38a32', 'ffe3ac', 0.388, 0.14),
    'grit_282933': ('12131b', '383a45', 0.387, 0.222),
    'grit_393940': ('101519', '393e47', 0.294, 0.264),
    'grit_55545a': ('202329', '646370', 0.259, 0.24),
    'grit_8f8777': ('313137', '867973', 0.317, 0.14),
    'glass_green': ('19322f', '39534e', 0.043, 0.52),
}


def finish(tag, material):
    timber = tag in ('tint_452629', 'tint_724340', 'paint_633833')
    metal = tag in ('brass_old', 'bronze', 'leaf_gold')
    glass = tag == 'glass_green'
    low, high, rough, coat = PALETTE[tag]
    mat = material.copy()
    mat.name = 'xl_close_lake_' + tag
    put, wire, op, tint = shader_nodes(mat)
    s = put('BsdfPrincipled', 641, 315)
    result = put('OutputMaterial', 999, 315)
    wire(s.outputs[0], result.inputs['Surface'])
    coords = put('NewGeometry', -1631, 183)
    axes = put('VectorRotate', -1391, 183, rotation_type='Z_AXIS')
    axes.inputs['Angle'].default_value = radians(-17.7)
    wire(coords.outputs['Position'], axes.inputs[0])
    scale = put('VectorMath', -1175, 175, operation='MULTIPLY')
    wire(axes.outputs[0], scale.inputs[0])
    scale.inputs[1].default_value = (
        (5.6, 2.1, 0.563) if timber else ((0.62, 0.57, 1.05) if glass else (1.0, 1.0, 0.88))
    )

    def grain(unit, detail, distortion, y):
        n = put('TexNoise', -927, y)
        n.inputs['Scale'].default_value = unit
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = 0.643
        n.inputs['Distortion'].default_value = distortion
        wire(scale.outputs[0], n.inputs['Vector'])
        return n.outputs[0]

    streak = grain(2.992 if not glass else 2.23, 3.5, 0.34, 590)
    scar = grain(32 if not metal else 276, 3.8, 0.284, 193)
    speck = grain(86 if timber else 263, 1.2, 0.184, -211)
    # Reduction of gloss in the weathered finish follows the exposed pigment.
    a = op('MULTIPLY', streak, 0.64, -672, 544)
    b = op('MULTIPLY', scar, 0.36, -672, 367)
    v = op('ADD', a, b, -497, 443)
    gain = 2.45 if timber else 1.87
    tex = op('MULTIPLY', v, gain, -301, 507)
    opacity = op('SUBTRACT', tex, gain * 0.5 - 0.52, -109, 508)
    opacity.node.use_clamp = True
    dye = tint((*rgb(low), 1), (*rgb(high), 1), 117, 511, 'MIX', opacity)
    wire(dye, s.inputs['Base Color'])
    r = op('MULTIPLY', opacity, 0.063 if glass else 0.165, -73, 112)
    wire(op('ADD', r, rough - 0.029 if glass else rough - 0.097, 311, 126), s.inputs['Roughness'])
    s.inputs['Coat Weight'].default_value = coat
    s.inputs['Coat Roughness'].default_value = 0.05 if glass else 0.164
    if metal:
        s.inputs['Metallic'].default_value = 0.773 if tag == 'leaf_gold' else 0.626
    if glass:
        s.inputs['Transmission Weight'].default_value = 0.255
        s.inputs['Metallic'].default_value = 0.255
        s.inputs['IOR'].default_value = 1.523
    if tag in ('leaf_gold', 'grit_cfc7b7'):
        wire(dye, s.inputs['Emission Color'])
        s.inputs['Emission Strength'].default_value = 0.313 if metal else 0.186
    bump = put('Bump', 260, -329)
    bump.inputs['Strength'].default_value = 0.256 if not glass else 0.214
    bump.inputs['Distance'].default_value = 0.0009 if timber else (0.0131 if glass else 0.000464)
    wire(streak if glass else speck, bump.inputs['Height'])
    if timber or metal:
        bevel = put('Bevel', -217, -390, samples=2)
        bevel.inputs['Radius'].default_value = 0.00139 if timber else 0.00059
        wire(bevel.outputs[0], bump.inputs['Normal'])
    wire(bump.outputs[0], s.inputs['Normal'])
    wire(bump.outputs[0], s.inputs['Coat Normal'])
    return mat


def weather(scene):
    obj = scene.objects['xl_Xiangxuehai_lake_room']
    tags = []
    for slot in obj.material_slots:
        mat = slot.material
        tag = mat.name.removeprefix('xl_mat_')
        if tag in PALETTE:
            slot.link = 'OBJECT'
            slot.material = finish(tag, mat)
            tags.append(tag)
    if not {'tint_1c2748', 'paint_633833', 'glass_green'}.issubset(tags):
        raise ValueError('Missing doors and inscription board')
    import needles

    pines = needles.grow(scene)
    winter.sky(scene)
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 1.298
    return dict(object=obj.name, finish=tags, faces=len(obj.data.polygons), pines=pines)


def focus(obj):
    settings = {
        'xl_view_XXH_Lacquer': (30.2, 5.0),
        'xl_view_XXH_Entry': (11.32, 6.3),
    }
    if obj.name in settings:
        dof = obj.data.dof
        dof.use_dof = True
        dof.focus_distance, dof.aperture_fstop = settings[obj.name]
        dof.aperture_blades = 9
