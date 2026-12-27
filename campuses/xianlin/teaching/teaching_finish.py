"""Local finishes. Never alter shared landmark materials."""

from kit import SWATCHES


def stone(bs, nodes, wire, rgb, grain, depth, wood):
    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-1100, 0)
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.location = (-880, 0)
    scale.inputs[1].default_value = (1.0, 12.0, 7.5) if wood else (1.0, 1.0, 1.0)
    wire(tex.outputs['Object'], scale.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-630, 80)
    noise.inputs['Scale'].default_value = 3.7 if wood else 1.205
    noise.inputs['Roughness'].default_value = 0.67
    noise.inputs['Detail'].default_value = 4.0
    wire(scale.outputs[0], noise.inputs['Vector'])
    tones = nodes.new('ShaderNodeValToRGB')
    tones.location = (-361, 120)
    lo, hi = tones.color_ramp.elements
    lo.position = 0.26
    hi.position = 0.74
    lo.color = (*(v * (0.76 if wood else 0.82) for v in rgb[:3]), 1.0)
    hi.color = (*(min(1.0, v * (1.17 if wood else 1.16)) for v in rgb[:3]), 1.0)
    wire(noise.outputs[0], tones.inputs[0])
    wire(tones.outputs[0], bs.inputs['Base Color'])
    speck = nodes.new('ShaderNodeTexNoise')
    speck.location = (-630, -265)
    speck.inputs['Scale'].default_value = grain
    speck.inputs['Detail'].default_value = 2.0
    speck.inputs['Roughness'].default_value = 0.81
    wire(scale.outputs[0], speck.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-333, -230)
    bump.inputs['Strength'].default_value = 0.21
    bump.inputs['Distance'].default_value = depth
    wire(speck.outputs[0], bump.inputs['Height'])
    wire(bump.outputs[0], bs.inputs['Normal'])


def apply(kit):
    # Only call after all teaching modules (and their swatches) are loaded.
    if 'lamp_course' in kit.materials:
        return
    for tag in SWATCHES:
        if tag not in (
            'course_stone',
            'course_alabaster',
            'course_warm',
            'course_clay',
            'course_reveal',
            'course_red',
            'course_bronze',
            'course_return',
            'class_birch',
            'class_maple',
            'class_veneer',
            'class_oak',
            'class_tile',
            'class_steel',
            'class_rail',
            'class_screen',
            'lamp_course',
            'foyer_cement',
            'foyer_walnut',
        ):
            continue
        m = kit.surface(tag)
        nodes = m.node_tree.nodes
        bs = nodes.get('Principled BSDF')
        if tag == 'lamp_course':
            bs.inputs['Emission Strength'].default_value = 12.7
        elif tag in ('course_bronze', 'course_return', 'class_steel', 'class_rail'):
            bs.inputs['Metallic'].default_value = 0.644
            bs.inputs['Roughness'].default_value = 0.355
        elif tag == 'class_screen':
            bs.inputs['Roughness'].default_value = 0.29
            bs.inputs['Coat Weight'].default_value = 0.31
        else:
            wood = tag in ('class_birch', 'class_maple', 'class_veneer', 'class_oak', 'foyer_walnut')
            floor = tag in ('class_tile', 'foyer_cement')
            bs.inputs['Roughness'].default_value = 0.33 if floor else 0.48 if wood else 0.652
            stone(
                bs,
                nodes,
                m.node_tree.links.new,
                m.diffuse_color,
                12.0 if wood else 95.0,
                0.00055 if wood else 0.0018,
                wood,
            )
