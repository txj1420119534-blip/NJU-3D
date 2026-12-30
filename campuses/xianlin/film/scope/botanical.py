"""Lens-specific lotus surfaces for the linked Cycles cut.

Read the evaluated control nets in their original coordinate system. Copy
the point arrays' object wrappers only. The point data stay linked and every
placement is inherited from the campus. The same macro.py also builds the
short film's Embree geometry.
"""

import bpy
import numpy as np

import macro


def shader(flowers):
    mat = bpy.data.materials.new('XL · Papery petals' if flowers else 'XL · Veined pads')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def node(what, x, y):
        n = tree.nodes.new('ShaderNode' + what)
        n.location = x, y
        return n

    wire = tree.links.new
    pigment = node('VertexColor', -713, 380)
    pigment.layer_name = 'Pigment'
    coords = node('UVMap', -976, -22)
    coords.uv_map = 'Ribs'
    micro = node('VectorMath', -734, -22)
    micro.operation = 'MULTIPLY'
    micro.inputs[1].default_value = (2.8, 46.0, 1.0) if flowers else (69.0, 3.4, 1.0)
    wire(coords.outputs[0], micro.inputs[0])
    starch = node('TexNoise', -524, -22)
    starch.inputs['Scale'].default_value = 1.0
    starch.inputs['Roughness'].default_value = 0.607
    starch.inputs['Detail'].default_value = 3.4
    wire(micro.outputs[0], starch.inputs['Vector'])
    tint = node('MixRGB', -225, 326)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 0.156 if flowers else 0.281
    wire(pigment.outputs[0], tint.inputs[1])
    wire(starch.outputs[0], tint.inputs[2])
    bump = node('Bump', -242, -10)
    bump.inputs['Strength'].default_value = 0.142 if flowers else 0.238
    bump.inputs['Distance'].default_value = 0.000231 if flowers else 0.000617
    wire(starch.outputs[0], bump.inputs['Height'])
    top = node('BsdfPrincipled', 19, 368)
    top.inputs['Roughness'].default_value = 0.453 if flowers else 0.469
    top.inputs['IOR'].default_value = 1.431
    thin = node('BsdfTranslucent', 28, -214)
    for face in (top, thin):
        wire(tint.outputs[0], face.inputs[0])
        wire(bump.outputs[0], face.inputs['Normal'])
    mix = node('MixShader', 336, 191)
    mix.inputs[0].default_value = 0.381 if flowers else 0.251
    wire(top.outputs[0], mix.inputs[1])
    wire(thin.outputs[0], mix.inputs[2])
    wire(mix.outputs[0], node('OutputMaterial', 581, 191).inputs[0])
    return mat


def moisture():
    """Closed glass, with a transmitted shadow to approximate the missing caustic."""
    mat = bpy.data.materials.new('XL · Dew 1.333')
    mat.use_nodes = True
    net = mat.node_tree
    net.nodes.clear()

    def put(kind, x, y):
        node = net.nodes.new('ShaderNode' + kind)
        node.location = (x, y)
        return node

    out = put('OutputMaterial', 455, 134)
    choose = put('MixShader', 207, 134)
    ray = put('LightPath', -467, 339)
    glass = put('BsdfGlass', -97, 90)
    glass.inputs['IOR'].default_value = 1.333
    glass.inputs['Roughness'].default_value = 0.012
    shadow = put('BsdfTransparent', -97, -170)
    shadow.inputs[0].default_value = (0.911, 0.936, 0.967, 1.0)
    link = net.links.new
    link(ray.outputs['Is Shadow Ray'], choose.inputs[0])
    link(glass.outputs[0], choose.inputs[1])
    link(shadow.outputs[0], choose.inputs[2])
    link(choose.outputs[0], out.inputs[0])
    return mat


def pigments(materials, slots, uv):
    """A smooth radial blush with local darker margins and lighter veins."""
    rgb = np.array([m.diffuse_color[:3] for m in materials])
    colour = rgb[slots][:, None, :]
    code = uv[:, :, 0]
    u = np.clip(code, 0, 1)[:, :, None]
    v = uv[:, :, 1, None]
    inner = np.array([1.0, 0.908, 0.866])
    tint = np.array([1.0, 0.576, 0.609])
    phase = np.clip((u - 0.16) * 1.16, 0.0, 1.0)
    phase = phase**2 * (3.0 - 2.0 * phase)
    amount = np.minimum(1.0, 0.113 * phase + 0.808 * (u**4 + 0.288 * v * v))
    root = np.clip(u * 3.8, 0.0, 1.0)
    gold = np.array([0.891, 0.653, 0.229])
    base = inner * root + gold * (1.0 - root)
    pink = (base * (1.0 - phase) + tint * phase) * (1.0 - amount) + colour * amount
    pad = np.clip(-code - 3.0, 0.0, 1.0)[:, :, None]
    radius = np.abs(v - np.round(v))
    stem = np.exp(-np.square(radius * 98.0 * (0.013 + pad)))
    fringe = np.clip((pad - 0.87) * 6.5, 0.0, 1.0)
    green = colour * np.array([0.874, 0.992, 1.329]) * (1.0 + 0.32 * fringe)
    vein = np.array([0.238, 0.429, 0.111])
    green = green * (1.0 - 0.473 * stem) + vein * (0.473 * stem)
    return np.where(code[:, :, None] >= 0, pink, green)


def read(collection, key, n, dtype):
    data = np.empty(len(collection) * n, dtype=dtype)
    collection.foreach_get(key, data)
    return data.reshape(-1, n) if n > 1 else data


def template(obj, materials):
    src = obj.data
    if obj.name not in macro.FLOWER or src.shape_keys or obj.modifiers:
        raise ValueError('Expected the original Nelumbo rest mesh')
    src.calc_loop_triangles()
    points = read(src.vertices, 'co', 3, 'f')
    triangles = read(src.loop_triangles, 'vertices', 3, 'i').astype('<u4')
    normals = read(src.vertices, 'normal', 3, 'f')
    ids = read(src.loop_triangles, 'material_index', 1, 'i').astype('<u4')
    smooth = read(src.loop_triangles, 'use_smooth', 1, '?')
    ids[smooth] |= macro.SMOOTH
    old = list(src.materials)

    def indices(prefix, names):
        allowed = {'xl_mat_' + prefix + '_' + v for v in names}
        return {i for i, m in enumerate(old) if m.name in allowed}

    tips = indices('petal', macro.TIPS)
    pinks = indices('petal', macro.PINK)
    veins = indices('leaf', ('72924a', '83a85a', '859b54', '86a859'))
    v, f, tag, _, uv = macro.sheets(
        points,
        triangles,
        normals,
        ids,
        macro.FLOWER[obj.name],
        tips,
        pinks,
        veins,
        4,
        dew=len(materials) == 3,
    )
    labels = tag & macro.ID
    colour = pigments(old, labels, uv)
    mesh = bpy.data.meshes.new('Scope · ' + obj.name)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set('co', v.ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set('vertex_index', f.astype('<i4').ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i'))
    for m in old + list(materials):
        mesh.materials.append(m)
    labels[uv[:, 0, 0] >= 0.0] = len(old)
    labels[uv[:, 0, 0] < -2.5] = len(old) + 1
    if len(materials) == 3:
        water = uv[:, 0, 0] < -10.0
        if not water.any() or not ((uv[:, :, 0] < -10.0) == water[:, None]).all():
            raise ValueError('Dew and lotus faces should have disjoint UV bands')
        labels[water] = len(old) + 2
        mesh['xl_water_faces'] = int(water.sum())
    mesh.polygons.foreach_set('material_index', labels.astype('i'))
    mesh.polygons.foreach_set('use_smooth', (tag & macro.SMOOTH) != 0)
    mesh.update(calc_edges=True)
    if mesh.validate():
        raise ValueError('Unexpected invalid geometry')
    layer = mesh.uv_layers.new(name='Ribs')
    layer.data.foreach_set('uv', uv.ravel())
    attribute = mesh.color_attributes.new(name='Pigment', type='FLOAT_COLOR', domain='CORNER')
    rgba = np.ones((len(f), 3, 4), 'f')
    rgba[:, :, :3] = np.clip(colour, 0.0, 1.0)
    attribute.data.foreach_set('color', rgba.ravel())
    mesh.update()
    detailed = bpy.data.objects.new('Scope · ' + obj.name, mesh)
    sway(detailed, v, len(src.vertices))
    return detailed


def grow(arrays, dew=False):
    source = bpy.data.collections.new('XL · Lake plants')
    close = bpy.data.collections.new('XL · Macro garden')
    models = {}
    materials = (shader(True), shader(False))
    if dew:
        materials += (moisture(),)
    for cloud in arrays:
        source.objects.link(cloud)
        local = cloud.copy()
        modifier = local.modifiers['Point instances']
        group = modifier.node_group.copy()
        modifier.node_group = group
        (node,) = [n for n in group.nodes if n.type == 'OBJECT_INFO']
        plant = node.inputs['Object']
        original = plant.default_value
        if original.name != cloud['species']:
            raise ValueError('Prototype mismatch')
        if original not in models:
            models[original] = template(original, materials)
        plant.default_value = models[original]
        close.objects.link(local)
    if {o.name for o in models} != set(macro.FLOWER):
        raise ValueError('Expected the four lotus prototypes')
    print('Garden nets', [(old.name, len(new.data.polygons)) for old, new in models.items()], flush=True)
    return source, close


def sway(obj, vertices, seed):
    """Three relative keys. Match the five (including endpoints) rest poses
    and the 5.9 s repeating clock of stage.hpp. Store linear F-curves only.
    """
    obj.shape_key_add(name='Rest')
    x, y, z = vertices.T
    gain = 0.071 * np.clip(z / 0.88, 0.0, 1.0) ** 2
    u = (seed % 17) * 1.743 + z * 0.251
    for i in range(1, 4):
        shift = np.pi * 0.5 * i
        a = np.sin(shift + u) - np.sin(u)
        b = np.cos(shift + 0.51 * u) - np.cos(0.51 * u)
        high = np.cos(shift * 2) - 1.0
        raw = np.stack(
            (
                (0.71 + 0.25 * np.sin(z * 2.67 + y * 1.7)) * a,
                0.41 * b + 0.19 * high * np.sin(2.03 * x + z),
                0.119 * a * np.cos(y * 2.23 - 3.0 * x),
            ),
            1,
        )
        key = obj.shape_key_add(name=f'Wind {i}')
        points = (vertices + raw * gain[:, None]).astype('f')
        key.data.foreach_set('co', points.ravel())
        for k in range(5):
            key.value = float(k == i)
            key.keyframe_insert('value', frame=1.0 + k * 35.4)
    for curve in obj.data.shape_keys.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'
        curve.modifiers.new('CYCLES')
