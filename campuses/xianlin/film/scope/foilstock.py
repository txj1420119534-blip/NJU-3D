"""Editable Cycles bindings. The same curved nets as the film, in library metres.

Pack one small linear map with masks for gold, slips and relief. Give the
two halves separate slip states. Each volume keeps its own fade and the
rows share four prototypes. Coordinates are for the individual spine.
"""

import bpy
import numpy as np

import bindery
from botanical import read


def tooling():
    w, h = 256, 2048
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) * 2 / h)
    v, slip = v % 1, v > 1
    middle = np.abs(u - 0.5)

    def smooth(x):
        x = np.clip(x, 0, 1)
        return x * x * (3 - 2 * x)

    margin = 1 - smooth((middle - 0.352) * 12.38)
    border = abs(v - 0.098)
    band = 1 - smooth((border - 0.027) * 250)
    frame = 1 - smooth((abs(border - 0.041) - 0.002) * 480)
    diamond = abs((u * 3) % 1 - 0.5) + border * 13
    band *= 0.54 + 0.46 * smooth((abs(diamond - 0.346) - 0.102) * 9.48)
    height = abs(v - 0.839)
    radius = abs(((v - 0.839) * 15 + 0.5) % 1 - 0.5)
    stamp = 1 - smooth((radius + middle * 2.47 - 0.297) * 6.8)
    line = 1 - smooth((abs(middle - 0.217) - 0.024) * 26)
    die = (1 - smooth((height - 0.084) * 101)) * np.maximum(stamp, line * 0.63)
    gold = margin * np.maximum(0.77 * frame, band) + die
    card = slip * margin * (1 - smooth((abs(v - 0.211) - 0.024) * 161))
    fold = smooth((0.065 - abs(middle - 0.342)) * 15.26) ** 2
    collar = smooth((0.021 - abs(v - 0.182)) * 46) ** 2
    rib = smooth((0.019 - abs(v - 0.85)) * 52) ** 2
    depth = 0.52 - 0.26 * fold - 0.29 * collar - 0.23 * rib - 0.124 * gold + 0.26 * card
    rgba = np.stack((gold, card, depth, np.ones_like(v)), axis=2)
    image = bpy.data.images.new('XL · Tooling RGB', w, h, alpha=False, is_data=True)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(np.clip(rgba, 0, 1).astype('f').ravel())
    image.update()
    image.pack()
    return image


def material(image):
    mat = bpy.data.materials.new('XL · Silk and foil')
    mat.use_nodes = True
    net = mat.node_tree
    net.nodes.clear()
    wire = net.links.new

    def put(kind, x, y):
        n = net.nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n

    uv = put('UVMap', -1440, 207)
    uv.uv_map = 'Spine'
    mask = put('TexImage', -1210, 594)
    mask.image = image
    mask.extension = 'EXTEND'
    wire(uv.outputs[0], mask.inputs[0])
    cuts = put('SeparateColor', -891, 630)
    wire(mask.outputs[0], cuts.inputs[0])
    foil, slip, indent = cuts.outputs[:3]
    dye = put('VertexColor', -1210, 3)
    dye.layer_name = 'Dye'
    row = put('ObjectInfo', -1228, -218)
    bleach = put('MixRGB', -885, 68)
    bleach.blend_type = 'MULTIPLY'
    bleach.inputs[2].default_value = (0.504, 0.207, 0.895, 1)
    wire(row.outputs['Random'], bleach.inputs[0])
    wire(dye.outputs[0], bleach.inputs[1])
    scale = put('VectorMath', -1204, -468)
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (38, 614, 1)
    wire(uv.outputs[0], scale.inputs[0])
    weave = put('TexNoise', -883, -433)
    weave.inputs['Scale'].default_value = 1.0
    weave.inputs['Detail'].default_value = 2.3
    weave.inputs['Roughness'].default_value = 0.581
    wire(scale.outputs[0], weave.inputs[0])

    def mix(start, t, colour, x, y):
        node = put('MixRGB', x, y)
        wire(start, node.inputs[1])
        wire(t, node.inputs[0])
        node.inputs[2].default_value = (*colour, 1.0)
        return node.outputs[0]

    gold = mix(bleach.outputs[0], foil, (0.869, 0.486, 0.113), -615, 311)
    card = mix(gold, slip, (0.887, 0.744, 0.507), -390, 310)
    rough = put('Math', -406, -2)
    rough.operation = 'MULTIPLY_ADD'
    rough.inputs[1].default_value = -0.289
    rough.inputs[2].default_value = 0.569
    wire(foil, rough.inputs[0])
    metal = put('Math', -386, 546)
    metal.operation = 'MULTIPLY'
    metal.inputs[1].default_value = 0.745
    wire(foil, metal.inputs[0])
    substrate = put('Bump', -626, -257)
    substrate.inputs['Strength'].default_value = 0.41
    substrate.inputs['Distance'].default_value = 0.000172
    wire(weave.outputs[0], substrate.inputs['Height'])
    relief = put('Bump', -330, -207)
    relief.inputs['Strength'].default_value = 0.616
    relief.inputs['Distance'].default_value = 0.000914
    wire(indent, relief.inputs['Height'])
    wire(substrate.outputs[0], relief.inputs['Normal'])
    top = put('BsdfPrincipled', -43, 323)
    wire(card, top.inputs['Base Color'])
    wire(rough.outputs[0], top.inputs['Roughness'])
    wire(metal.outputs[0], top.inputs['Metallic'])
    wire(relief.outputs[0], top.inputs['Normal'])
    top.inputs['Sheen Weight'].default_value = 0.079
    wire(top.outputs[0], put('OutputMaterial', 275, 325).inputs[0])
    return mat


def row(index, original, stock):
    src = original.data
    src.calc_loop_triangles()
    boxes = read(src.vertices, 'co', 3, 'f').reshape(-1, 8, 3)
    faces = read(src.loop_triangles, 'vertices', 3, 'i').reshape(-1, 12, 3)
    slots = read(src.loop_triangles, 'material_index', 1, 'i').reshape(-1, 12)
    if src.shape_keys or original.modifiers or len(src.materials) != 4:
        raise ValueError('Check the four Duxia special collection shelves')
    v, f, tag, norms, uv = bindery.bindings(boxes, faces, slots)
    me = bpy.data.meshes.new('XL · Cloth ' + str(index))
    me.from_pydata(v.tolist(), [], f.tolist())
    me.materials.append(stock)
    me.materials.append(src.materials[1])
    labels = (tag & (bindery.SOFT - 1)).astype('i')
    if set(labels) != {0, 1}:
        raise ValueError('Check paper and board material slots')
    me.polygons.foreach_set('material_index', labels)
    soft = (tag & bindery.SOFT) != 0
    me.polygons.foreach_set('use_smooth', soft)
    me.update()
    if me.validate():
        raise ValueError('Invalid curved book geometry')
    me.normals_split_custom_set_from_vertices((norms / 32766).tolist())
    rng = np.random.default_rng(781 + index)
    ink = np.array(
        [(0.61, 0.171, 0.089), (0.497, 0.113, 0.091), (0.048, 0.152, 0.122), (0.054, 0.113, 0.137)]
    )[index]
    dyes = ink * rng.uniform(0.76, 1.15, (len(v) // 84, 1))
    rgba = np.ones((len(f), 3, 4), 'f')
    rgba[:, :, :3] = dyes[(f // 84).astype(int)]
    dye = me.color_attributes.new(name='Dye', type='FLOAT_COLOR', domain='CORNER')
    dye.data.foreach_set('color', rgba.ravel())
    u = (uv[:, :, 0] % 1 - 0.01) / 0.98
    w = uv[:, :, 1]
    coords = np.stack((u, np.where(w > 1.5, w - 1, w) * 0.5), axis=-1)
    coords[~soft] = 0.001
    me.uv_layers.new(name='Spine').data.foreach_set('uv', coords.astype('f').ravel())
    me.update()
    return me
