"""Study the diffuse water traces on four granite slabs in an overcast light.

The narrow rows of depressions are geometry. This layer varies absorption
on the exposed stone only. No part of the lettering or recess is displaced.
"""

from math import radians, cos, sin
import numpy as np

import tablets
import winter


def wash(obj):
    m = obj.data
    points = np.empty((len(m.vertices), 3), dtype='f')
    m.vertices.foreach_get('co', points.ravel())
    parent = np.array(obj.matrix_world)
    world = points @ parent[:3, :3].T + parent[:3, 3]
    a = radians(9.88)
    u = world @ [cos(a), sin(a), 0.0]
    v = world @ [-sin(a), cos(a), 0.0]
    if abs(np.ptp(u) - 3.0 * tablets.PITCH - tablets.WIDTH) > 0.002:
        raise ValueError('Expected the entire name wall on its south grid')
    h = tablets.HIGH
    z = world[:, 2] - world[:, 2].max() + h
    if abs(z.min() - 0.043) > 0.002:
        raise ValueError(f'Mount height changed: {z.min()}')
    zero = u.min()
    offset = u - zero + 0.5 * (tablets.PITCH - tablets.WIDTH)
    index = np.floor(offset / tablets.PITCH).astype(int)
    x = offset - (index + 0.5) * tablets.PITCH
    if index.min() != 0 or index.max() != 3:
        raise ValueError('Check four separate widths')
    vfront = v - (v.max() - tablets.REAR) - tablets.FRONT - tablets.TILT * z
    # The original video has darker streaks just above the bed, and
    # irregular patches of washed feldspar along the coping. Recover
    # the typical length of a mark, not an image-space decal.
    rand = np.random.default_rng(49064152)

    def noise(k, j):
        return np.interp(k * j, np.arange(2048), rand.normal(0, 1, 2048))

    key = u - zero
    variation = rand.normal(0, 1, len(u))
    grain = noise(key, 10.0) * 0.23 + noise(key, 39.0) * 0.7
    streak = np.clip((grain + 0.14 * variation - 0.07) * 1.34, 0, 1)
    toe = np.clip((0.62 - z + 0.041 * variation) * 7.3, 0.0, 1.0)
    cloud = np.sin(1.94 * z + 2.31 * u) + 0.35 * np.sin(8.0 * v + 3.86 * u)
    dip = np.clip(0.77 * vfront / 0.012, 0.0, 0.82)
    weather = 1.057 + 0.123 * cloud + 0.118 * grain + 0.165 * variation - 0.139 * dip
    weather *= 1.0 - toe * (0.114 + 0.452 * streak)
    # Local bleached and damp segments along the top lip. Avoid repetition
    # at tablet boundaries, and leave the vertical returns to their finish.
    bleach = np.clip((grain + 0.247 * variation + cloud * 0.52 + 0.25) * 0.801, 0, 1)
    edge = np.clip((z - h + 0.13 * bleach + 0.013 * variation + 0.057) * 18.0, 0.0, 1.0)
    weather += edge * (1.29 * bleach - 0.342)
    # Runoff below two low strokes on the fourth tablet. The dark traces
    # are tone estimates and do not imply damage or structural cracks.
    for p, q, width, gain in [
        (-0.89, 0.945, 0.017, 0.351),
        (-0.76, 0.956, 0.011, 0.43),
        (-0.739, 0.944, 0.009, 0.32),
        (-0.45, 0.995, 0.021, 0.319),
        (-0.426, 0.96, 0.009, 0.288),
        (-0.175, 0.866, 0.013, 0.434),
        (0.016, 0.652, 0.018, 0.372),
        (0.314, 0.848, 0.017, 0.252),
    ]:
        centre = p + 0.032 * (z - q) + 0.014 * np.sin(z * 19.6 + p * 9.9) + 0.005 * variation
        trace = np.exp(-0.5 * ((x - centre) / width) ** 2)
        weather *= 1.0 - (index == 3) * gain * trace * np.clip((q - z) * 33.0, 0.0, 1.0)
    factor = np.clip(weather, 0.214, 1.96)
    if not np.isfinite(factor).all() or 'WinterWash' in m.attributes:
        raise ValueError('Apply stone treatment once')
    tint = np.ones((len(u), 4), 'f')
    tint[:, :3] = factor[:, None] * [1.115, 1.025, 0.946]
    layer = m.color_attributes.new(name='WinterWash', type='FLOAT_COLOR', domain='POINT')
    layer.data.foreach_set('color', tint.ravel())
    m.update()
    return dict(vertices=len(tint), base=int((toe > 0.5).sum()), coping=int((edge > 0.5).sum()))


def apply(scene):
    stone = scene.objects['xl_FourTablets']
    (mat,) = [m for m in stone.data.materials if m and m.name.partition('.')[0] == 'xl_mat_bush_hammer']
    if mat.library or sum(
        1
        for obj in scene.objects
        if obj.type == 'MESH' and obj.data != stone.data and mat.name in obj.data.materials
    ):
        raise ValueError('Need exclusive plaque material')
    result = wash(stone)
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    # Read the attribute under the original sub-millimetre silica bump.
    attr = tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'WinterWash'
    attr.location = -600, 2332
    mix = winter.node(tree, 'MixRGB', -273, 2307)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.859
    pin = bs.inputs['Base Color']
    tree.links.new(pin.links[0].from_socket, mix.inputs[1])
    tree.links.new(attr.outputs['Color'], mix.inputs[2])
    tree.links.new(mix.outputs[0], pin)
    bs.inputs['Coat Weight'].default_value = 0.104
    return result
