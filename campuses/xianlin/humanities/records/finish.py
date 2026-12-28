"""Independent, UV-mapped surfaces for the archive. All colours are estimates."""

import bpy

# sRGB, roughness, metallic
VALUES = {
    'bark': ('483228', 0.82, 0),
    'bud': ('ad7879', 0.69, 0),
    'apricot': ('96914a', 0.59, 0),
    'shoot': ('7a893b', 0.57, 0),
    'ivory': ('ffefed', 0.64, 0),
    'blush': ('f2caca', 0.63, 0),
    'lobby': ('243541', 0.1, 0.28),
    'kiln': ('793d37', 0.79, 0),
    'warm': ('914c42', 0.78, 0),
    'back': ('b4b1a9', 0.69, 0),
    'nickel': ('909189', 0.273, 0.86),
    'chrome': ('cbcecb', 0.19, 0.94),
    'ink': ('242926', 0.51, 0.36),
    'iron': ('43474a', 0.29, 0.78),
    'zinc': ('828581', 0.33, 0.8),
    'reveal': ('352823', 0.85, 0),
    'riser': ('7e786e', 0.74, 0),
    'step': ('968f86', 0.66, 0),
    'marble': ('c3b9ac', 0.56, 0),
    'fog': ('484236', 0.89, 0),
    'dark': ('1e1e1d', 0.82, 0),
    'soffit': ('cbc8bd', 0.63, 0.25),
    'stock': ('7d7972', 0.89, 0),
    'render': ('c3bfb4', 0.68, 0),
    'paper': ('bcb8ab', 0.83, 0),
    'badge': ('897554', 0.42, 0.54),
    'blue': ('38546c', 0.41, 0.33),
    'card': ('81939e', 0.37, 0.04),
    'poinciana': ('315017', 0.54, 0),
    'pot': ('625035', 0.31, 0.13),
    'mud': ('312319', 0.92, 0),
    'shade': ('141c1d', 0.29, 0),
    'pane': ('334955', 0.08, 0.29),
    'frost': ('93a9b6', 0.35, 0.27),
    'pleat': ('86888a', 0.79, 0),
    'linen': ('dcdad0', 0.9, 0),
    'border': ('373a4b', 0.74, 0),
    'glow': ('e1decf', 0.35, 0.11),
    'wall': ('8b8a85', 0.77, 0),
}


def colour(rgb):
    return tuple(((v / 255 + 0.055) / 1.055) ** 2.4 for v in bytes.fromhex(rgb)) + (1.0,)


def build(key):
    text, rough, metal = VALUES[key]
    c = colour(text)
    mat = bpy.data.materials.new('xl_arc_' + key)
    mat.diffuse_color = c
    mat.use_nodes = True
    tree = mat.node_tree
    bs = tree.nodes['Principled BSDF']
    bs.location = (180, 180)
    tree.nodes['Material Output'].location = (720, 160)
    link = tree.links.new

    def add(kind, x, y):
        node = tree.nodes.new('ShaderNode' + kind)
        node.location = (x, y)
        return node

    def tint(f):
        return tuple(a * f for a in c[:3]) + (1.0,)

    def setvalue(name, v):
        bs.inputs[name].default_value = v

    def grain(scale, at, detail):
        n = add('TexNoise', -850, at)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        link(coord.outputs['Object'], n.inputs[0])
        return n.outputs[0]

    def bump(value, strength, depth, reverse=False):
        n = add('Bump', -95, 0)
        n.invert = reverse
        n.inputs['Distance'].default_value = depth
        n.inputs['Strength'].default_value = strength
        link(value, n.inputs['Height'])
        link(n.outputs[0], bs.inputs['Normal'])

    def ramp(fac, a, b, at):
        v = add('MixRGB', -482, at)
        v.inputs[1].default_value = a
        v.inputs[2].default_value = b
        link(fac, v.inputs[0])
        return v.outputs[0]

    setvalue('Base Color', c)
    setvalue('Metallic', metal)
    setvalue('Roughness', rough)
    if key in ('pane', 'lobby', 'frost'):
        # Thin glazing for deep panes. Use a straight-through ray rather than
        # thick dielectric refraction on every mullion.
        coat = add('MixShader', 457, 175)
        glass = add('BsdfTransparent', 180, 451)
        glass.inputs['Color'].default_value = (0.899, 0.961, 0.986, 1)
        f = add('Fresnel', -550, 641)
        f.inputs[0].default_value = 1.54
        w = add('Math', -260, 557)
        w.operation = 'MULTIPLY_ADD'
        w.inputs[1].default_value = 0.88
        w.inputs[2].default_value = 0.069 if key == 'pane' else 0.019 if key == 'lobby' else 0.59
        w.use_clamp = True
        link(f.outputs[0], w.inputs[0])
        # Only the outward pane carries the reflected layer. Thin panes
        # use two polygons and otherwise reflect the same ray twice.
        geom = add('NewGeometry', -556, 373)
        face = add('Math', -236, 252)
        face.operation = 'SUBTRACT'
        face.use_clamp = True
        link(w.outputs[0], face.inputs[0])
        link(geom.outputs['Backfacing'], face.inputs[1])
        link(face.outputs[0], coat.inputs[0])
        link(glass.outputs[0], coat.inputs[1])
        link(bs.outputs[0], coat.inputs[2])
        link(coat.outputs[0], tree.nodes['Material Output'].inputs[0])
        setvalue('Base Color', (0.714, 0.824, 0.897, 1.0) if key != 'frost' else (0.338, 0.436, 0.55, 1.0))
        setvalue('Metallic', 1.0 if key != 'frost' else 0.38)
        setvalue('Roughness', 0.025 if key != 'frost' else 0.39)
        setvalue('Coat Weight', 0.25)
        setvalue('Coat Roughness', 0.038)
    if key in ('ivory', 'blush', 'bud'):
        setvalue('Emission Color', c)
        setvalue('Emission Strength', 0.31)
    if key == 'glow':
        setvalue('Emission Color', (1, 0.94, 0.825, 1))
        setvalue('Emission Strength', 0.35)
    if key in (
        'warm',
        'kiln',
        'stock',
        'step',
        'riser',
        'marble',
        'soffit',
        'wall',
        'render',
        'zinc',
        'badge',
        'nickel',
        'chrome',
        'linen',
        'pleat',
        'border',
    ):
        coord = add('TexCoord', -1160, 40)
        if key in ('warm', 'kiln'):
            brick = add('TexBrick', -856, 427)
            link(coord.outputs['UV'], brick.inputs[0])
            for name, value in [
                ('Scale', 2.0),
                ('Brick Width', 0.196),
                ('Row Height', 0.05),
                ('Mortar Size', 0.003),
                ('Mortar Smooth', 0.6),
                ('Color1', tint(0.855)),
                ('Color2', tint(1.185)),
                ('Mortar', (0.124, 0.069, 0.054, 1)),
            ]:
                brick.inputs[name].default_value = value
            v = add('MixRGB', -338, 330)
            v.blend_type = 'MULTIPLY'
            v.inputs[0].default_value = 0.71
            link(brick.outputs[0], v.inputs[1])
            link(
                ramp(grain(0.56, -170, 6), (0.59, 0.62, 0.65, 1), (1.28, 1.22, 1.18, 1), -147), v.inputs[2]
            )
            link(v.outputs[0], bs.inputs['Base Color'])
            bump(brick.outputs[1], 0.67, 0.004, True)
            setvalue('Specular IOR Level', 0.285)
        elif key in ('linen', 'pleat', 'border'):
            setvalue('Sheen Weight', 0.3)
            setvalue('Emission Color', c)
            setvalue('Emission Strength', 0.29 if key == 'pleat' else 0.42)
            link(ramp(grain(3.0, 325, 3), tint(0.77), tint(1.24), 372), bs.inputs['Base Color'])
        else:
            speck = grain(25 if key == 'soffit' else 90, -123, 3)
            f = 0.46 if metal else 0.88
            patina = ramp(grain(1.1, 324, 6), tint(1 - f), tint(1 + f), 350)
            node = add('MixRGB', -239, 408)
            node.blend_type = 'OVERLAY'
            node.inputs[0].default_value = 0.26 if metal else 0.77
            link(patina, node.inputs[1])
            link(speck, node.inputs[2])
            link(node.outputs[0], bs.inputs['Base Color'])
            bump(speck, 0.07 if metal else 0.25, 0.00037 if metal else 0.0035)
    return mat


class Surfaces:
    def __init__(self):
        self.slots = {}

    def surface(self, label):
        if label not in self.slots:
            self.slots[label] = build(label)
        return self.slots[label]
