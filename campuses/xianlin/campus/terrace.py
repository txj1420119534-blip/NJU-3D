"""East platform of Fang Zhaozhou Gymnasium, evening material study.

Only the disposable camera scene is changed. Retain the surveyed podium,
glass corner, fascia, glyphs and lens. The level, anchor and joint angle come
from landmarks/gym_survey.py. The light and weather are interpretations.
"""

from math import sin, cos
import bpy

ORIGIN = (-384.3778107973202, -156.1914141759093)
ANGLE = 0.6138284754962262 + 0.463


def put(tree, socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    else:
        socket.default_value = value


def node(tree, kind, x, y):
    n = tree.nodes.new('ShaderNode' + kind)
    n.location = x, y
    return n


def math(tree, mode, a, b, x, y):
    n = node(tree, 'Math', x, y)
    n.operation = mode
    put(tree, n.inputs[0], a)
    put(tree, n.inputs[1], b)
    return n.outputs[0]


def field(tree, source, low, high, a, b, x, y):
    n = node(tree, 'MapRange', x, y)
    n.clamp = True
    for s, v in zip(n.inputs, (source, low, high, a, b)):
        put(tree, s, v)
    return n.outputs[0]


def mix(tree, mode, scale, a, b, x, y):
    n = node(tree, 'MixRGB', x, y)
    n.blend_type = mode
    for s, v in zip(n.inputs, (scale, a, b)):
        put(tree, s, v)
    return n.outputs[0]


def noise(tree, source, frequency, detail, x, y):
    cloud = node(tree, 'TexNoise', x, y)
    put(tree, cloud.inputs['Vector'], source)
    cloud.inputs['Scale'].default_value = frequency
    cloud.inputs['Detail'].default_value = detail
    cloud.inputs['Roughness'].default_value = 0.651
    return cloud.outputs['Fac']


def slab(tree, bs):
    """Individually coloured small stones within the existing 1.24 m bays."""
    pos = node(tree, 'NewGeometry', -3100, 0).outputs['Position']
    move = node(tree, 'VectorMath', -2900, 0)
    move.operation = 'SUBTRACT'
    put(tree, move.inputs[0], pos)
    move.inputs[1].default_value = (*ORIGIN, 0.0)
    rot = node(tree, 'VectorRotate', -2700, 0)
    rot.rotation_type = 'Z_AXIS'
    rot.inputs['Angle'].default_value = -ANGLE
    put(tree, rot.inputs[0], move.outputs[0])
    grid = node(tree, 'VectorMath', -2480, 100)
    grid.operation = 'MULTIPLY'
    put(tree, grid.inputs[0], rot.outputs[0])
    grid.inputs[1].default_value = (3 / 1.24, 3 / 1.24, 0.0)
    idx = node(tree, 'VectorMath', -2210, 477)
    idx.operation = 'FLOOR'
    put(tree, idx.inputs[0], grid.outputs[0])
    seed = node(tree, 'TexWhiteNoise', -1970, 510)
    put(tree, seed.inputs[0], idx.outputs[0])
    xy = node(tree, 'SeparateXYZ', -2140, -130)
    put(tree, xy.inputs[0], grid.outputs[0])
    u = math(tree, 'PINGPONG', xy.outputs[0], 0.5, -1940, -66)
    v = math(tree, 'PINGPONG', xy.outputs[1], 0.5, -1940, -239)
    edge = math(tree, 'MINIMUM', u, v, -1720, -145)
    reveal = field(tree, edge, 0.001, 0.018, 0, 1, -1505, -136)
    salt = noise(tree, pos, 37.0, 3.2, -1940, -632)
    mottling = noise(tree, pos, 3.9, 5.7, -1940, 991)
    tone = math(tree, 'MULTIPLY_ADD', mottling, 0.89, -1514, 939)
    tone.node.inputs[2].default_value = -0.244
    tint = math(tree, 'MULTIPLY_ADD', seed.outputs[0], 0.50, -1490, 492)
    put(tree, tint.node.inputs[2], tone)
    mineral = mix(tree, 'MIX', tint, (0.161, 0.138, 0.124, 1.0), (0.516, 0.438, 0.368, 1.0), -1180, 624)
    face = mix(tree, 'MIX', reveal, (0.097, 0.089, 0.083, 1.0), mineral, -856, 511)
    put(tree, bs.inputs['Base Color'], face)
    bump = node(tree, 'Bump', -437, -561)
    bump.inputs['Strength'].default_value = 0.315
    bump.inputs['Distance'].default_value = 0.0038
    pits = math(tree, 'MULTIPLY_ADD', salt, 0.13, -1107, -431)
    put(tree, pits.node.inputs[2], reveal)
    put(tree, bump.inputs['Height'], pits)
    put(tree, bs.inputs['Normal'], bump.outputs[0])
    gloss = field(tree, mottling, 0.32, 0.7, 0.585, 0.315, -940, 892)
    put(tree, bs.inputs['Roughness'], gloss)


def glass(tree, bs):
    # Keep the existing Fresnel response of paired panes. Over the lower part
    # of each pane, preserve a view into the vestibule and through the doors.
    bs.inputs['Base Color'].default_value = (0.143, 0.231, 0.329, 1)
    bs.inputs['Roughness'].default_value = 0.077
    bs.inputs['Metallic'].default_value = 0.545
    bs.inputs['Coat Weight'].default_value = 0.748
    bs.inputs['Coat Roughness'].default_value = 0.062
    band = next(n for n in tree.nodes if n.type == 'MAP_RANGE')
    band.inputs['To Min'].default_value = 1.615
    clear = next(n for n in tree.nodes if n.type == 'BSDF_TRANSPARENT')
    clear.inputs[0].default_value = (0.944, 0.975, 0.977, 1.0)
    coords = node(tree, 'NewGeometry', -1279, -271)
    split = node(tree, 'SeparateXYZ', -986, 268)
    put(tree, split.inputs[0], coords.outputs['Position'])
    sky_band = field(tree, split.outputs[2], 2.866, 4.48, 1.69, 0.909, -759, 544)
    put(tree, band.inputs['To Min'], sky_band)
    strain = noise(tree, coords.outputs['Position'], 0.86, 2.2, -988, -388)
    bump = node(tree, 'Bump', -606, -312)
    bump.inputs['Strength'].default_value = 0.32
    bump.inputs['Distance'].default_value = 0.004
    put(tree, bump.inputs['Height'], strain)
    put(tree, bs.inputs['Normal'], bump.outputs[0])
    put(tree, bs.inputs['Coat Normal'], bump.outputs[0])


def change(mat, key):
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if key == 'paver':
        slab(tree, bs)
    elif key == 'glass_gym':
        glass(tree, bs)
    elif key == 'gym_mint':
        bs.inputs['Base Color'].default_value = (0.289, 0.524, 0.139, 1.0)
        bs.inputs['Roughness'].default_value = 0.371
    elif key == 'gymred':
        ramp = next(n for n in tree.nodes if n.type == 'VALTORGB')
        a, b = ramp.color_ramp.elements
        a.color = (0.184, 0.023, 0.056, 1.0)
        b.color = (0.32, 0.033, 0.089, 1.0)
        bs.inputs['Roughness'].default_value = 0.323
    elif key == 'limestone':
        # Reflective lettering is much brighter than the deep-red metal fins.
        bs.inputs['Emission Color'].default_value = (0.91, 0.951, 1.0, 1.0)
        bs.inputs['Emission Strength'].default_value = 0.187
    elif key == 'mortar':
        bs.inputs['Base Color'].default_value = (0.095, 0.099, 0.106, 1)
        ramp = next(n for n in tree.nodes if n.type == 'VALTORGB')
        a, b = ramp.color_ramp.elements
        a.color = (0.075, 0.08, 0.086, 1)
        b.color = (0.127, 0.131, 0.131, 1)


def localize(scene):
    """Isolate material slots per object without editing linked geometry."""
    handle = scene.objects['use_xl_hero_gym']
    library = handle.instance_collection
    if (
        library.name not in ('xl_hero_gym', 'xl_Gym_Photo10')
        or len(library.children)
        or abs(handle.location.z + 3.6) > 0.0002
    ):
        raise ValueError('Verify the gym platform mounting before relighting')
    edition = bpy.data.collections.new('xl_terrace_evening')
    edition.instance_offset = library.instance_offset
    changed = {}
    targets = {'paver', 'glass_gym', 'gym_mint', 'gymred', 'limestone', 'mortar'}
    for source in library.objects:
        if source.parent:
            raise ValueError('Review new hierarchy before remapping the platform')
        obj = source.copy()
        edition.objects.link(obj)
        for slot in obj.material_slots:
            if not slot.material:
                continue
            key = slot.material.name.split('.', 1)[0].removeprefix('xl_mat_hero_').removesuffix('_01')
            if key not in targets:
                continue
            if key not in changed:
                material = slot.material.copy()
                material.name = 'xl_terrace_' + key
                changed[key] = material
                change(material, key)
            slot.link = 'OBJECT'
            slot.material = changed[key]
    if targets != changed.keys() or len(edition.objects) != len(library.objects):
        raise ValueError('Expected the surveyed gym and the glass entrance')
    handle.instance_collection = edition
    return sorted(changed)


def ribs(scene):
    """Raised, dark strips measured on the east podium in the 2025 photograph."""
    verts = []
    faces = []
    c, s = cos(ANGLE), sin(ANGLE)

    def edge(u, v, h):
        return ORIGIN[0] + c * u - s * v, ORIGIN[1] + s * u + c * v, 0.99 + h

    # Silhouette anchors (766,575) and (790,502) on the 1,024 x 576 reference.
    # Extend only a little past the visible line. Rib count and relief inferred.
    for row in range(6):
        for j in range(16):
            first = len(verts)
            for v in [-48.2 + 0.598 * j, -47.608 + 0.598 * j]:
                u = 33.5 - 0.03325 * (v + 46.92) + (row - 2.5) * 0.047
                for i, h in [
                    (-0.015, 0.001),
                    (0.015, 0.001),
                    (0.015, 0.007),
                    (0.011, 0.011),
                    (-0.011, 0.011),
                    (-0.015, 0.007),
                ]:
                    verts.append(edge(u + i, v, h))
            faces.append(tuple(first + i for i in range(6)))
            faces.append(tuple(first + 6 + i for i in reversed(range(6))))
            for a in range(6):
                b = (a + 1) % 6
                faces.append((first + a, first + 6 + a, first + 6 + b, first + b))
    mat = bpy.data.materials.new('xl_terrace_slat')
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (0.04, 0.045, 0.048, 1.0)
    bs.inputs['Roughness'].default_value = 0.415
    bs.inputs['Metallic'].default_value = 0.26
    mesh = bpy.data.meshes.new('xl_terrace_ribs')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    if mesh.validate() or len(mesh.polygons) != 768:
        raise ValueError('Invalid strip topology')
    scene.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    return len(verts) // 12


def lamps(scene):
    # Lights behind the east-facing section of glass. The two window bays
    # in the photo do not determine the actual number of interior fittings.
    ct, st = cos(0.6138284754962262), sin(0.6138284754962262)
    for i, (u, v, w, rgb) in enumerate(
        [(37.18, -30.5, 164.0, (1.0, 0.754, 0.506)), (33.9, -22.5, 67.0, (0.81, 0.899, 1.0))]
    ):
        data = bpy.data.lights.new('xl_terrace_lamp_%d' % i, 'AREA')
        data.energy = w
        data.color = rgb
        data.shape = 'RECTANGLE'
        data.size = 2.95
        data.size_y = 1.213
        ob = bpy.data.objects.new(data.name, data)
        ob.rotation_euler.z = ANGLE
        ob.location = (ORIGIN[0] + u * ct - v * st, ORIGIN[1] + u * st + v * ct, 5.431)
        scene.collection.objects.link(ob)


def apply(scene):
    if scene.get('xl_mood') != 'dusk' or 'xl_terrace_ribs' in scene.objects:
        raise ValueError('Use an unmodified dusk setup')
    mats = localize(scene)
    count = ribs(scene)
    details = entry(scene)
    lamps(scene)
    cirrus(scene)
    scene.view_settings.exposure = 1.318
    return dict(stones=mats, ribs=count, lamps=2, details=details)


def cirrus(scene):
    """Tint the existing HDR dome. Project high wisps along the sunset wind."""
    t = scene.world.node_tree
    bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
    original = bg.inputs['Color'].links[0].from_socket
    g = next(n for n in t.nodes if n.type == 'TEX_COORD').outputs['Generated']
    direction = node(t, 'SeparateXYZ', -2100, 1067)
    put(t, direction.inputs[0], g)
    alt = direction.outputs[2]
    south = field(t, direction.outputs[1], -0.417, 0.231, 1.0, 0.0, -1876, 1145)
    high = field(t, alt, 0.29, 0.674, 0.0, 1.0, -1804, 1376)
    cold = math(t, 'MULTIPLY', south, high, -1485, 1224)
    azure = mix(t, 'MIX', cold, (0.91, 0.936, 1.0, 1.0), (0.003, 0.489, 0.682, 1.0), -1210, 1436)
    # The bright cloud bank sits high over the setting sun to the north-west.
    dot = node(t, 'VectorMath', -2100, 567)
    dot.operation = 'DOT_PRODUCT'
    put(t, dot.inputs[0], g)
    dot.inputs[1].default_value = (-0.817, 0.503, 0.283)
    horizon = field(t, dot.outputs['Value'], 0.746, 0.988, 0.0, 1.0, -1780, 540)
    # Use a horizontal layer with a finite distance limit at the horizon.
    h = math(t, 'MAXIMUM', alt, 0.076, -2100, 56)
    d = math(t, 'DIVIDE', 1.0, h, -1856, 45)
    p = node(t, 'VectorMath', -1598, 57)
    p.operation = 'SCALE'
    put(t, p.inputs[0], g)
    put(t, p.inputs['Scale'], d)
    turn = node(t, 'VectorRotate', -1380, 42)
    turn.rotation_type = 'Z_AXIS'
    put(t, turn.inputs[0], p.outputs[0])
    turn.inputs['Angle'].default_value = 0.509
    wind = node(t, 'VectorMath', -1169, -23)
    wind.operation = 'MULTIPLY'
    put(t, wind.inputs[0], turn.outputs[0])
    wind.inputs[1].default_value = (0.413, 1.685, 1.0)
    puffs = noise(t, wind.outputs[0], 3.12, 4.145, -932, 154)
    puffs.node.inputs['Distortion'].default_value = 0.242
    density = field(t, puffs, 0.298, 0.714, 0.11, 0.96, -725, 154)
    amber = math(t, 'MULTIPLY', horizon, density, -432, 532)
    grade = mix(t, 'MIX', amber, azure, (2.07, 0.505, 0.301, 1.0), -88, 1231)
    relief = field(t, puffs, 0.318, 0.682, 0.756, 1.177, -176, 638)
    tint = mix(t, 'MULTIPLY', 1.0, grade, relief, 162, 1154)
    diff = mix(t, 'MULTIPLY', 0.998, original, tint, 383, 770)
    bg.location = (635, 580)
    put(t, bg.inputs['Color'], diff)
    bg.inputs['Strength'].default_value = 0.282
    next(n for n in t.nodes if n.type == 'OUTPUT_WORLD').location = (875, 553)


def entry(scene):
    """Recessed doors and ceiling behind the transparent entrance bays.

    Centres of the lit screen and the inner door are inferred from the east
    view. Keep all returns inside the glass footprint and clear of red ribs.
    """
    ct, st = cos(0.6138284754962262), sin(0.6138284754962262)

    def point(x, y, z):
        u = 41.27 - 0.42978226 * x - 0.90293256 * y
        v = -35.34 + 0.90293256 * x - 0.42978226 * y
        return ORIGIN[0] + u * ct - v * st, ORIGIN[1] + u * st + v * ct, z - 3.6

    palette = [
        ('recess', (0.014, 0.025, 0.029), 0.0, 0.08),
        ('ash', (0.404, 0.449, 0.423), 0.046, 0.13),
        ('brushed', (0.48, 0.558, 0.622), 0.19, 0.72),
        ('ceiling', (0.683, 0.689, 0.638), 0.088, 0),
        ('warm', (0.985, 0.51, 0.087), 2.35, 0),
        ('pilot', (0.01, 0.893, 0.294), 1.49, 0),
        ('slate', (0.086, 0.115, 0.126), 0.029, 0),
    ]
    vertices, faces, indices = [], [], []

    def block(index, x, y, z, w, d, h):
        first = len(vertices)
        for t in [z, z + h]:
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                vertices.append(point(x + a * w * 0.5, y + b * d * 0.5, t))
        for poly in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            faces.append(tuple(first + i for i in poly))
            indices.append(index)

    # A soffit returns into the lobby. Two door leaves, a lit central panel
    # and the opposite opening can be read through the outer blue surround.
    block(3, 7.72, 3.59, 7.519, 8.92, 2.63, 0.146)
    block(1, 7.72, 3.55, 6.967, 8.92, 0.132, 0.552)
    for x in (3.4, 5.31, 7.16, 9.24, 11.032):
        block(1, x, 3.62, 4.644, 0.241, 0.36, 2.323)
    block(6, 8.232, 4.73, 4.646, 7.691, 0.135, 2.843)
    block(1, 7.84, 3.65, 4.647, 0.824, 0.165, 2.315)
    block(4, 8.654, 4.592, 6.322, 0.893, 0.057, 0.63)
    block(0, 6.19, 3.463, 6.745, 0.532, 0.08, 0.164)
    block(5, 6.19, 3.415, 6.797, 0.333, 0.02, 0.044)
    for x in (4.358, 6.237, 10.14):
        block(0, x, 4.597, 4.647, 1.548, 0.056, 2.196)
        for i in (-1, 1):
            block(2, x + i * 0.79, 3.41, 4.649, 0.031, 0.08, 2.207)
            block(2, x + i * 0.059, 3.25, 5.47, 0.029, 0.037, 0.613)
            block(2, x + i * 0.394, 3.322, 5.728, 0.75, 0.019, 0.052)
            block(2, x + i * 0.394, 3.322, 4.646, 0.75, 0.059, 0.092)
        block(2, x, 3.41, 6.856, 1.617, 0.08, 0.074)
    for x in (3.101, 4.377, 5.951, 7.628, 9.67, 10.352):
        block(3, x, 2.783, 7.493, 0.342, 0.51, 0.022)
    # Repeat the translucent door-band rhythm across thin, visible metal
    # patches only. No new institutional symbol is drawn on these panes.
    for k in (0, 1, 6, 7, 8, 9, 10, 11, 12, 13, 14):
        for i in range(6):
            block(2, (k + (i + 0.5) / 6) * 20.522019881 / 15, 0.033, 5.79, 0.057, 0.008, 0.042)
    mesh = bpy.data.meshes.new('xl_terrace_screen')
    mesh.from_pydata(vertices, [], faces)
    for name, rgb, energy, metal in palette:
        mat = bpy.data.materials.new('xl_terrace_' + name)
        mat.use_nodes = True
        bs = mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*rgb, 1)
        bs.inputs['Metallic'].default_value = metal
        bs.inputs['Roughness'].default_value = 0.261 if metal > 0.5 else 0.516
        bs.inputs['Emission Color'].default_value = (*rgb, 1)
        bs.inputs['Emission Strength'].default_value = energy
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', indices)
    if mesh.validate() or len(indices) != len(mesh.polygons):
        raise ValueError('Review entry geometry')
    scene.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    return len(vertices) // 8
