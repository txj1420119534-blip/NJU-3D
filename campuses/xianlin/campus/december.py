"""Late December surface/planting study from the south gate photo pair.

Runs on the disposable overcast render scene. Preserve every camera, surveyed
control point, light housing, engraved face and metal stroke.
"""

from math import cos, radians, sin, tau
import bpy
import numpy as np

import studio
import winter


def verge(scene):
    """Two uneven trailing rows of low, shared flower clumps in front of the bed."""
    rng = np.random.default_rng(490641)
    # SOUTH survey frame. Read the actual ground level from the assembled
    # clumps rather than the camera or the retaining wall. Keep a gap at each
    # floodlight. Do not change the pots in front of the camera.
    angle = radians(9.88)
    co, si = cos(angle), sin(angle)
    x0, y0 = 71.03, -429.55
    local = {}
    for key in ('viola', 'viola_lilac'):
        base = scene.objects['xl_array_South_' + key].data
        p = np.empty((len(base.vertices), 3), dtype='f')
        base.vertices.foreach_get('co', p.ravel())
        X, Y, Z = p.T
        v = -(X - x0) * si + (Y - y0) * co
        field = (v < -3.5) & (v > -4.4)
        local[key] = float(np.median(Z[field]))
        if field.sum() < 20 or np.ptp(Z[field]) > 0.02:
            raise ValueError('Changed mounting of the December border')
    baskets = {k: [] for k in local}
    lamps = np.array([-9.786, -3.262, 3.262, 9.786])
    for band in (0, 1):
        for u in np.arange(-11.05 + band * 0.073, 11.08, 0.151):
            if band and rng.random() < 0.19:
                continue
            at = u + rng.uniform(-0.036, 0.036)
            if min(abs(at - lamps)) < (0.335 if band else 0.244):
                continue
            wave = 0.043 * sin(at * 5.5) + 0.041 * sin(at * 3.04)
            v = -4.065 + wave - 0.115 * band + rng.uniform(-0.04, 0.04)
            height = (0.617 - 0.238 * band) * rng.uniform(0.77, 1.2)
            key = 'viola' if rng.random() < 0.71 else 'viola_lilac'
            spread = rng.uniform(0.761, 0.982)
            baskets[key].append(
                (
                    x0 + at * co - v * si,
                    y0 + at * si + v * co,
                    local[key],
                    rng.uniform(-0.156, 0.156),
                    rng.uniform(-0.19, 0.19),
                    rng.uniform(0.0, tau),
                    spread,
                    spread,
                    height,
                )
            )
    for key, elements in baskets.items():
        studio.node_instance(
            'xl_December_' + key, bpy.data.objects['xl_' + key], np.asarray(elements, 'f'), scene.collection
        )
    return sum(map(len, baskets.values()))


def multiply_color(tree, shader, ratio):
    winter.tint(tree, shader, ratio, 1.0, 'MULTIPLY')


def apply(scene):
    if not scene.world.name.startswith('xl_sky_overcast') or scene.get('xl_december_clumps'):
        raise ValueError('Use the December lighting study once, after overcast sky setup')
    planted = verge(scene)
    # Optical adjustments are applied before display conversion. All
    # measurements are comparisons to a graded video, not albedometer readings.
    surface = {
        'bush_hammer': (0.608, 0.547, 0.575),
        'gate_wall': (1.25, 1.23, 1.08),
        'stone_838384': (1.17, 1.13, 1.097),
        'avenue': (1.13, 1.33, 1.62),
        'asphalt': (1.13, 1.33, 1.62),
    }
    blooms = {
        m.name
        for name in ('viola', 'viola_lilac')
        for m in bpy.data.objects['xl_' + name].data.materials
        if m
    }
    checked = []
    for m in bpy.data.materials:
        if m.library or not m.use_nodes or not m.name.startswith('xl_mat_'):
            continue
        key = m.name[len('xl_mat_') :]
        tree = m.node_tree
        shader = next((n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not shader:
            continue
        if key in surface:
            multiply_color(tree, shader, surface[key])
            checked.append(key)
        if key == 'bush_hammer':
            shader.inputs['Coat Weight'].default_value = 0.12
        if key == 'leaf_gold':
            shader.inputs['Metallic'].default_value = 0.791
            shader.inputs['Roughness'].default_value = 0.35
            shader.inputs['Coat Weight'].default_value = 0.056
            checked.append(key)
        if key in ('stone_838384', 'gate_wall'):
            # Interrupt the regular vertical streaks under the coping.
            for node in tree.nodes:
                if node.type != 'MATH' or node.inputs[1].is_linked:
                    continue
                pin = node.inputs[1]
                if node.operation == 'SUBTRACT' and abs(pin.default_value - 0.433) < 0.0001:
                    pin.default_value = 0.449
                if node.operation == 'MULTIPLY' and any(
                    abs(pin.default_value - v) < 0.0001 for v in (3.12, 5.41, 9.65)
                ):
                    pin.default_value = 8.70 if key == 'stone_838384' else 7.65
        if key in ('avenue', 'asphalt'):
            coat = shader.inputs['Coat Roughness']
            value = winter.math_node(tree, 'ADD', coat.links[0].from_socket, 0.078, 159, 1138)
            tree.links.new(value, coat)
        if key in ('lawn', 'turf', 'turf_alt', 'grass', 'dry') or key.startswith('tuft_'):
            multiply_color(tree, shader, (1.45, 1.27, 1.676))
        if m.name in blooms and key.startswith('petal_') and key != 'petal_efcc60':
            # Light scattered through the small folded petals.
            multiply_color(tree, shader, (1.53, 1.27, 1.18))
            shader.inputs['Emission Color'].default_value = (0.23, 0.147, 0.55, 1.0)
            shader.inputs['Emission Strength'].default_value = 0.139
    if not {'leaf_gold', 'bush_hammer', 'gate_wall', 'stone_838384'}.issubset(checked):
        raise ValueError('Expected a portable edition containing the metal title and stone')
    # Preserve the illumination of the stone. Lower only the camera-facing
    # luminance of the sky behind it.
    world = scene.world.node_tree
    haze = [
        n
        for n in world.nodes
        if n.type == 'MATH'
        and n.operation == 'MULTIPLY'
        and not n.inputs[1].is_linked
        and abs(n.inputs[1].default_value - 1.437) < 1.0e-4
    ]
    if len(haze) != 1:
        raise ValueError('December sky settings have changed')
    haze[0].inputs[1].default_value = 0.68
    scene['xl_december_clumps'] = planted
    return dict(additional_clumps=planted, materials=sorted(checked), sky=0.68)
