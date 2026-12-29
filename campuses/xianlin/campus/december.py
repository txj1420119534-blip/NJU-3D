"""Late December surface/planting study from the south gate photo pair.

Use a disposable overcast scene. Preserve the original cameras, surveyed
controls, stone and metal strokes. Only hardware() substitutes the fitted lamps.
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


def gilt(scene):
    # A selective .blend import can suffix xl_mat_leaf_gold. A different
    # object can still own the unsuffixed name. Query the mounted plaque.
    title = scene.objects.get('xl_NanjingUniversity')
    if not title or len(title.data.materials) != 1:
        raise ValueError('Expected the signed southern entrance')
    mat = title.data.materials[0]
    if not mat or mat.name.partition('.')[0] != 'xl_mat_leaf_gold' or mat.library:
        raise ValueError('Check the south gate metal')
    return mat


def apply(scene):
    if not scene.world.name.startswith('xl_sky_overcast') or scene.get('xl_december_clumps'):
        raise ValueError('Use the December lighting study once, after overcast sky setup')
    gold = gilt(scene)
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
        if m == gold:
            shader.inputs['Metallic'].default_value = 0.791
            shader.inputs['Roughness'].default_value = 0.35
            shader.inputs['Coat Weight'].default_value = 0.056
            checked.append('leaf_gold')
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


def surface(tag):
    # Use separate translucent blades and porcelain-like petal heads. Keep
    # the original summer nursery free for rendering the other seasons.
    palette = {
        'slate': ('494850', 0.34, 0.39),
        'shaft': ('989f99', 0.19, 0.44),
        'diffuser': ('dbded5', 0.12, 0.36),
        'hem': ('e4c580', 0.12, 0.452),
        'scarlet': ('c40d2e', 0.01, 0.533),
        'red_on': ('ff0b22', 0.0, 0.27),
        'red_dim': ('dc0528', 0.0, 0.29),
        'halo': ('450e21', 0.0, 0.38),
        'powder': ('22242c', 0.39, 0.31),
        'glass': ('354256', 0.8, 0.14),
        'cast': ('292837', 0.5, 0.38),
        'rib': ('17161b', 0.34, 0.35),
        'joint': ('adadab', 0.77, 0.31),
        'sticker': ('c8ced7', 0.27, 0.32),
        'wire': ('131416', 0.08, 0.52),
        'hose': ('2a875e', 0.08, 0.41),
        'wood': ('4b301d', 0.0, 0.67),
        'twig': ('5a4623', 0.0, 0.61),
        'green1': ('2c3912', 0.0, 0.45),
        'green2': ('596f28', 0.0, 0.56),
        'green3': ('6d7d30', 0.0, 0.48),
        'green4': ('839733', 0.0, 0.58),
        'stipe': ('506522', 0.0, 0.49),
        'blade': ('557636', 0.0, 0.623),
        'velvet': ('6950be', 0.0, 0.691),
        'eye': ('f5bc41', 0.0, 0.43),
    }
    colour, metal, rough = palette[tag]
    name = 'xl_solstice_' + tag
    rgb = tuple(((v / 255 + 0.055) / 1.055) ** 2.4 for v in bytes.fromhex(colour))
    if tag.startswith('green'):
        rgb = tuple(c * 1.326 for c in rgb)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1.0)
    tree = mat.node_tree
    bs = tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb, 1.0)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if tag.startswith('green') or tag in ('blade', 'velvet', 'eye'):
        lamina = tag != 'velvet'
        # Backlight virtual thin sheets. A very small ambient term on
        # inner petals avoids turning a whole clump black in deep shade.
        if not tag.startswith('green'):
            bs.inputs['Emission Color'].default_value = (*rgb, 1.0)
            bs.inputs['Emission Strength'].default_value = 0.181 if lamina else 0.161
        trans = winter.node(tree, 'BsdfTranslucent', 0, -314)
        if tag in ('blade', 'velvet'):
            colour_node = tree.nodes.new('ShaderNodeVertexColor')
            colour_node.layer_name = 'Pigment'
            colour_node.location = -490, -226
            for pin in [trans.inputs['Color'], bs.inputs['Base Color'], bs.inputs['Emission Color']]:
                tree.links.new(colour_node.outputs['Color'], pin)
            bs.inputs['Sheen Weight'].default_value = 0.012 if lamina else 0.048
            bs.inputs['Specular IOR Level'].default_value = 0.226 if lamina else 0.191
        trans.inputs['Color'].default_value = (*rgb, 1.0)
        mix = winter.node(tree, 'MixShader', 285, 43)
        mix.inputs[0].default_value = 0.282 if lamina else 0.229
        tree.links.new(bs.outputs[0], mix.inputs[1])
        tree.links.new(trans.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], tree.nodes.get('Material Output').inputs[0])
    else:
        bs.inputs['Coat Weight'].default_value = 0.291
        bs.inputs['Coat Roughness'].default_value = 0.224
    if tag in ('scarlet', 'red_on', 'red_dim', 'halo'):
        bs.inputs['Emission Color'].default_value = (*rgb, 1.0)
        if tag != 'scarlet':
            bs.inputs['Coat Weight'].default_value = 0.092
        bs.inputs['Emission Strength'].default_value = {
            'scarlet': 0.55,
            'red_on': 2.61,
            'red_dim': 1.42,
            'halo': 0.041,
        }[tag]
    return mat


def details(scene, folder):
    import json

    report = json.loads((folder / 'envelope.json').read_bytes())
    if report['frame_px'] != [3840, 2160] or len(report['local_m']) != 4:
        raise ValueError('Check the winter lamp data')
    m = {}

    def material(name):
        if name not in m:
            m[name] = surface(name)
        return m[name]

    frames = {}
    entries = ['Raking', 'Overhang', 'Standards', 'Pyramid', *(f'December{n}' for n in range(4))]
    if report.get('diodes'):
        entries.append('Board')
    for st in entries:
        meta = json.loads((folder / (st + '.json')).read_bytes())
        if meta['name'] != st or meta['prototype'] != (
            st.startswith('December') or st in ('Standards', 'Pyramid')
        ):
            raise ValueError('Rebuild the detail study')
        with np.load(folder / (st + '.npz'), allow_pickle=False) as data:
            ob = studio.new_mesh('xl_winter_' + st, data, material, meta)
        if ob.data.validate(verbose=False) or len(ob.data.loop_triangles) != meta['triangles']:
            raise ValueError('Check geometry of ' + st)
        if st.startswith('December'):
            cells = np.load(folder / ('Pigment' + st[-1] + '.npy'), allow_pickle=False)
            # The support stems and central florets have their own opaque
            # materials and do not read the attribute.
            mesh = ob.data
            rgba = np.ones((len(mesh.vertices), 4), dtype='f')
            if (
                cells.shape[1:] != (3,)
                or not np.isfinite(cells).all()
                or cells.min() < 0
                or cells.max() > 1
            ):
                raise ValueError('Unexpected flower colours')
            ids = np.array([p.material_index for p in mesh.polygons])
            mask = np.isin(ids, [meta['materials'].index(tag) for tag in ('velvet', 'blade')])
            covered = np.unique(np.array([p.vertices[:] for p in mesh.polygons])[mask])
            if not np.array_equal(covered, np.arange(len(cells))):
                raise ValueError('Check flower colour binding')
            rgba[: len(cells), :3] = cells
            attr = mesh.color_attributes.new(name='Pigment', type='FLOAT_COLOR', domain='POINT')
            attr.data.foreach_set('color', rgba.ravel())
            mesh.update()
        if not meta['prototype']:
            scene.collection.objects.link(ob)
        frames[st] = ob
    return frames, report


def vary(scene, frames, report):
    # Replace lamp prototypes only for the two arrays, so the points and
    # individual object rotations are retained. Leave canal lights as built.
    counts = {}
    for key, src, count in [('PublicRealm', 'Standards', 30), ('AxisGardens', 'Pyramid', 2)]:
        cloud = scene.objects[f'xl_array_{key}_mall_lamp']
        mod = cloud.modifiers['Point instances'].node_group
        node = next(n for n in mod.nodes if n.bl_idname == 'GeometryNodeObjectInfo')
        port = node.inputs['Object']
        if (
            mod.library
            or port.default_value != bpy.data.objects['xl_mall_lamp']
            or len(cloud.data.vertices) != count
        ):
            raise ValueError('Check mall-lamp groups before changing the display')
        port.default_value = frames[src]
        counts[key] = count
    if 'Board' in frames:
        # Derive the front plane from the reopened screen, not a ground
        # estimate. The display can be switched off without moving the case.
        screen = scene.objects['xl_Median_LED']
        mesh = screen.data
        angle = radians(9.88)
        a, b = cos(angle), sin(angle)
        basis = np.array([[a, b, 0.0], [-b, a, 0.0], [0.0, 0.0, 1.0]])
        ids = set()
        for p in mesh.polygons:
            if mesh.materials[p.material_index].name.partition('.')[0] == 'xl_mat_rub_382124':
                ids.update(p.vertices)
        if len(ids) != 8:
            raise ValueError('Expected a single screen panel')
        xyz = np.array([screen.matrix_world @ mesh.vertices[i].co for i in sorted(ids)])
        measured = xyz @ basis.T
        if max(abs(np.ptp(measured, axis=0) - [14.64, 0.057, 0.977])) > 0.0002:
            raise ValueError('LED screen size changed')
        mid = measured.mean(0)
        mid[1] = measured[:, 1].min()
        board = frames['Board']
        board.location = mid @ basis
        board.rotation_euler[2] = angle
        bpy.context.view_layer.update()
        corners = np.array([board.matrix_world @ p.co for p in board.data.vertices])
        local = corners @ basis.T - mid
        if (
            max(abs(local[:, 0])) > 7.25
            or max(abs(local[:, 2])) > 0.471
            or np.max(local[:, 1]) > -0.002
            or np.min(local[:, 1]) < -0.007
            or len(corners) != 4 * (1 + int(report['diodes']))
        ):
            raise ValueError('Display or order outside the housing')
        counts['active_cells'] = int(report['diodes'])
    return counts


def bark(tree, bs):
    # Object-space bark coordinate is continuous across the stem, including
    # the shared prototypes. Keep the existing grain and autumn roughness.
    socket = bs.inputs['Base Color']
    wire = tree.links.new
    coords = winter.node(tree, 'TexCoord', -1222, 1721)
    axis = winter.node(tree, 'SeparateXYZ', -992, 1704)
    wire(coords.outputs['Object'], axis.inputs[0])
    ripple = winter.node(tree, 'TexNoise', -973, 1442)
    wire(coords.outputs['Object'], ripple.inputs[0])
    ripple.inputs['Scale'].default_value = 9.75
    height = winter.math_node(
        tree,
        'ADD',
        0.857,
        winter.math_node(tree, 'MULTIPLY', ripple.outputs['Fac'], 0.172, -743, 1491),
        -604,
        1491,
    )
    paint = winter.math_node(tree, 'LESS_THAN', axis.outputs[2], height, -462, 1781)
    weight = winter.math_node(tree, 'MULTIPLY', paint, 0.782, -201, 1825)
    blend = winter.node(tree, 'MixRGB', 61, 1907)
    wire(weight, blend.inputs[0])
    if socket.is_linked:
        wire(socket.links[0].from_socket, blend.inputs[1])
    else:
        blend.inputs[1].default_value = socket.default_value
    blend.inputs[2].default_value = (0.739, 0.707, 0.679, 1.0)
    wire(blend.outputs[0], socket)


def hardware(scene, folder):
    # The old assembly combines its four black boxes into one object.
    # The only other contents of the bed are separate point instances.
    old = scene.objects['xl_EntranceBorders']
    if old.hide_render or len(old.data.loop_triangles) != 1136 or scene.get('xl_December_detail'):
        raise ValueError('Check the original uplights and gate edition')
    frames, report = details(scene, folder)
    gold = gilt(scene)
    fittings = vary(scene, frames, report)
    old.hide_render = True
    counts = {}
    for j, name in enumerate(('viola', 'viola_lilac')):
        for i, which in enumerate(('xl_array_South_', 'xl_December_')):
            cloud = scene.objects[which + name]
            mod = cloud.modifiers['Point instances'].node_group
            tab = next(n for n in mod.nodes if n.bl_idname == 'GeometryNodeObjectInfo')
            pin = tab.inputs['Object']
            if pin.default_value != bpy.data.objects['xl_' + name] or mod.library:
                raise ValueError('Expected a local winter bed')
            before = np.array([pt.co[:] for pt in cloud.data.vertices], dtype='f')
            pin.default_value = frames['December' + str(j + 2 * i)]
            counts[cloud.name] = len(before)
            # Avoid a fixed row of uniformly vertical flowers. Retain the same roots.
            if not i:
                tilt = cloud.data.attributes['rotation_euler'].data
                angles = np.empty_like(before)
                tilt.foreach_get('vector', angles.ravel())
                mask = before[:, 1] > -439.0
                rng = np.random.default_rng(720553 + j)
                angles[mask, :2] += rng.normal(0.0, 0.104, (mask.sum(), 2))
                tilt.foreach_set('vector', angles.ravel())
                cloud.data.update()
            after = np.empty_like(before)
            cloud.data.vertices.foreach_get('co', after.ravel())
            if not np.array_equal(before, after):
                raise ValueError('Displaced flower bed')
    # Compare in scene linear light. Preserve sun and shadows on the calligraphy.
    for mat in bpy.data.materials:
        if mat.library or not mat.name.startswith('xl_mat_') or not mat.use_nodes:
            continue
        key = mat.name[7:]
        tree = mat.node_tree
        bs = next((n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bs:
            continue
        if key in ('lawn', 'turf', 'turf_alt', 'grass', 'dry') or key.startswith('tuft_'):
            multiply_color(tree, bs, (0.897, 0.826, 0.78))
        if key in ('avenue', 'asphalt'):
            multiply_color(tree, bs, (1.49, 1.61, 1.879))
            weight = bs.inputs['Coat Weight']
            value = winter.math_node(tree, 'MULTIPLY', weight.links[0].from_socket, 0.778, 168, 1295)
            tree.links.new(value, weight)
        if key == 'trunk':
            bark(tree, bs)
        if key.startswith('leaf_') and key != 'leaf_gold':
            for n in tree.nodes:
                if (
                    n.type == 'MATH'
                    and n.operation == 'LESS_THAN'
                    and not n.inputs[1].is_linked
                    and abs(n.inputs[1].default_value - 0.728) < 0.0001
                ):
                    n.inputs[1].default_value = 0.908
        if mat == gold:
            # Calibrated under the winter light only. Keep a yellow face in
            # shade but still resolve the deeper gold along the bevel.
            multiply_color(tree, bs, (0.642, 0.684, 0.288))
            bs.inputs['Metallic'].default_value = 0.92
            bs.inputs['Roughness'].default_value = 0.368
            bs.inputs['Coat Weight'].default_value = 0.025
    import patina

    granite = patina.apply(scene)
    scene['xl_December_detail'] = True
    bpy.context.view_layer.update()
    return dict(
        photo_rms_px=report['rms_px'],
        winter_wash=granite,
        beds=counts,
        fittings=fittings,
        triangles={k: len(ob.data.loop_triangles) for k, ob in frames.items()},
    )
