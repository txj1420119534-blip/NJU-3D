"""Ephemeral 2011 library approach for the fixed du_front view."""

from math import cos, radians, sin
import bpy
import numpy as np

import studio
import winter


def finish(tag, frame):
    """Calcite streaks following gravity on the mineral face, polished top and dark water."""
    mat = bpy.data.materials.new('xl_2011_' + tag)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    node = winter.node
    wire = tree.links.new
    surface = node(tree, 'BsdfPrincipled', 755, 50)
    destination = node(tree, 'OutputMaterial', 1085, 50)
    wire(surface.outputs[0], destination.inputs[0])
    props = surface.inputs
    pos = node(tree, 'NewGeometry', -1440, 120)
    rotate = node(tree, 'VectorRotate', -1195, 125)
    rotate.rotation_type = 'Z_AXIS'
    rotate.inputs['Angle'].default_value = -radians(frame[2])
    wire(pos.outputs['Position'], rotate.inputs['Vector'])
    rotate.inputs['Center'].default_value = (*frame[:2], 0.0)

    def noise(factor, n, y):
        mul = node(tree, 'VectorMath', -956, y)
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = factor
        wire(rotate.outputs['Vector'], mul.inputs[0])
        grain = node(tree, 'TexNoise', -731, y)
        wire(mul.outputs[0], grain.inputs[0])
        grain.inputs['Detail'].default_value = n
        grain.inputs['Roughness'].default_value = 0.584
        grain.inputs['Scale'].default_value = 1.0
        return grain.outputs['Fac']

    def bump(field, strength, scale):
        b = node(tree, 'Bump', 421, -250)
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = scale
        wire(field, b.inputs['Height'])
        wire(b.outputs['Normal'], props['Normal'])

    if tag == 'mirror':
        props['Base Color'].default_value = (0.045, 0.041, 0.038, 1.0)
        props['Roughness'].default_value = 0.046
        props['IOR'].default_value = 1.333
        bump(noise((6.4, 31.0, 4.0), 2.17, 0), 0.104, 0.0017)
    else:
        # A few broad dry runs mixed with finer streaks, in metric space.
        stain = noise((5.15, 2.35, 0.29), 3.8, 371)
        fine = noise((51.0, 3.751, 1.47), 4.19, -3)
        detail = noise((383.0, 357.0, 243.0), 3.54, -449)
        wm = winter.math_node
        coarse = wm(tree, 'MULTIPLY', stain, 0.656, -523, 369)
        slim = wm(tree, 'MULTIPLY', fine, 0.344, -523, 135)
        blend = wm(tree, 'ADD', coarse, slim, -331, 246)
        chalk = node(tree, 'ValToRGB', -105, 260)
        wire(blend, chalk.inputs['Fac'])
        colors = chalk.color_ramp
        colors.elements[0].color = (0.019, 0.017, 0.022, 1.0)
        colors.elements[0].position = 0.352
        colors.elements[1].color = (0.515, 0.461, 0.403, 1.0)
        colors.elements[1].position = 0.643
        colors.elements.new(0.538).color = (0.045, 0.036, 0.039, 1.0)
        colors.elements.new(0.577).color = (0.259, 0.21, 0.169, 1.0)
        smear = node(tree, 'MixRGB', 398, 211)
        smear.inputs[0].default_value = 0.915 if tag == 'black' else 0.19
        smear.inputs[1].default_value = (0.019, 0.016, 0.016, 1.0)
        wire(chalk.outputs[0], smear.inputs[2])
        wire(smear.outputs[0], props['Base Color'])
        dry = node(tree, 'MapRange', 33, -40)
        wire(blend, dry.inputs[0])
        for socket, value in zip(dry.inputs[1:5], [0.555, 0.66, 0.277, 0.58]):
            socket.default_value = value
        wire(dry.outputs[0], props['Roughness'])
        bump(detail, 0.278, 0.0011)
    return mat


def lighting(scene, ev):
    winter.sky(scene, camera_glow=0.281)
    scene.view_settings.exposure = -0.32 if ev is None else ev
    sky = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    sky.inputs[0].default_value = (0.966, 0.871, 0.997, 1.0)
    scene.node_tree.nodes['AirDepth'].inputs[1].default_value = 738.0
    scene.node_tree.nodes['Air'].inputs[2].default_value = (0.721, 0.603, 0.634, 1.0)
    sun = bpy.data.objects['xl_sun'].data
    scene.objects['use_XL_Library_Lamps'].hide_render = True
    # A winter afternoon. Reduce the permanent strip-light proxy and
    # increase the area reflected by the east glazing on this temporary
    # shot. Do not write the linked library or either source assembly.
    library = scene.objects['use_XL_Library_Lamps'].instance_collection.library
    for key in ('strip', 'light', 'window'):
        mat = next(
            m
            for m in bpy.data.materials
            if m.library == library and m.name == 'xianlin_mat_duxia_' + key + '_01'
        )
        graph = mat.node_tree.nodes
        surf = next(n for n in graph if n.type == 'BSDF_PRINCIPLED')
        if key == 'window':
            next(n for n in graph if n.type == 'MIX_SHADER').inputs[0].default_value = 0.34
            surf.inputs['Roughness'].default_value = 0.154
        else:
            surf.inputs['Emission Strength'].default_value = 0.182
    sun.energy = 0.57
    sun.angle = 0.559
    sun.color = (1.0, 0.872, 0.811)


def original(scene, group, p):
    """Hide the more recent square only on this shot. Keep original arrays intact."""
    from venue import plate, retained

    for name in ('xl_Eryuan_Square', 'xl_Flag_Platform', 'xl_Banner', 'xl_Notice_421661'):
        item = scene.objects.get(name)
        if item is None and name == 'xl_Notice_421661':
            continue
        if item is None or item.library or item.hide_render:
            raise ValueError('Check the original court and its flag')
        item.hide_render = True
    a = radians(p['frame'][2])
    xform = np.array([[cos(a), -sin(a)], [sin(a), cos(a)]])
    hidden = 0
    for ob in list(scene.objects):
        if not ob.get('species') or ob.hide_render:
            continue
        pts = plate(ob)
        u, v = ((pts[:, :2] - p['frame'][:2]) @ xform).T
        # The rear of the dark basin predates the stones, bronze and flag.
        # Only filter scatter within the comparison view and forecourt.
        hide = (abs(u) < 17.8) & (v > -12.0) & (v < 34.72)
        if not hide.any():
            continue
        if not ob.matrix_world.is_identity or ob.library:
            raise ValueError('Check stand transformation ' + ob.name)
        if not hide.all():
            retained(ob, ~hide, group, 'xl_2011_rest_')
        ob.hide_render = ob.hide_viewport = True
        hidden += int(hide.sum())
    if hidden < 200:
        raise ValueError('Review the plaza model and plantings')
    return hidden


def registration(camera, mesh, p):
    """Check actual imported vertices, including allowances for the modelled joints."""
    world = np.empty((len(mesh.vertices), 3), dtype='f')
    mesh.vertices.foreach_get('co', world.ravel())
    x, y, a = p['frame']
    u, v = cos(radians(a)), sin(radians(a))

    def nearest(i, j, h):
        pt = [x + i * u - j * v, y + i * v + j * u, p['paving_z'] + h]
        dist = np.linalg.norm(world - pt, axis=1)
        if dist.min() > 0.01:
            raise ValueError('Basin corner over 1 cm from the original estimate')
        return world[dist.argmin()]

    points = [nearest(0.5 * p['width'], 0, h) for h in (0.0, p['lip'])]
    for k, station in enumerate(('start', 'end')):
        for side in (-1, 1):
            points.append(nearest(side * p['span'] * 0.5, p[station], p['crown'] + k * p['rise']))
    inv = np.array(camera.matrix_world.inverted())
    rays = np.asarray(points) @ inv[:3, :3].T + inv[:3, 3]
    uv = rays[:, :2] / -rays[:, 2:] * [1, -1] * (camera.data.lens * 1600 / 36) + [800, 600]
    residual = uv - np.array(p['fit']['image_px'])
    error = np.linalg.norm(residual - p['fit']['residual_px'], axis=1)
    if error.max() > 0.9 or not np.isfinite(error).all():
        raise ValueError('Check the restored coping and camera reprojection')
    return dict(
        max_vs_fit_px=float(error.max()), max_vs_photo_px=float(np.linalg.norm(residual, axis=1).max())
    )


def install(scene, source, ev, *, standalone=False):
    p = studio.read(source / 'model.json')
    camera = scene.camera
    if camera.name != 'xl_view_du_front' or 'xl_OldBasin' in scene.objects:
        raise ValueError('Use a fresh scene and the calibrated library camera')
    from mathutils import Vector, Matrix

    c = p['camera']
    pose = (Vector(c['aim']) - Vector(c['eye'])).to_track_quat('-Z', 'Y').to_matrix()
    pose = pose @ Matrix.Rotation(-c['roll_rad'], 3, 'Z')
    if (
        np.linalg.norm(np.asarray(camera.matrix_world.to_3x3()) - pose) > 1.0e-5
        or np.linalg.norm(np.asarray(camera.matrix_world.translation) - c['eye']) > 0.00006
        or abs(camera.data.lens - c['lens']) > 1.0e-5
        or camera.data.shift_x
        or camera.data.shift_y
        or camera.data.sensor_width != 36
        or abs(camera['aspect'] - 4 / 3) > 1.0e-6
    ):
        raise ValueError('Do not move the library camera')
    group = bpy.data.collections.new('XL_Du_2011')
    scene.collection.children.link(group)
    hidden = 0 if standalone else original(scene, group, p)
    count, shrubs = studio.install_layers(source, ['OldBasin', 'OldPavers'], group, 'xl_2011_')
    stone = scene.objects['xl_OldBasin']
    for slot, tag in enumerate(studio.read(source / 'OldBasin.json')['materials']):
        if tag in ('black', 'dark', 'mirror'):
            stone.data.materials[slot] = finish(tag, p['frame'])
    mod = stone.modifiers.new('Waterline', 'BEVEL')
    mod.width = 0.0026
    mod.segments = 2
    mod.limit_method = 'ANGLE'
    mod.angle_limit = 0.6
    mod.harden_normals = True
    terrace = scene.objects['xl_OldPavers']
    for slot, tag in enumerate(studio.read(source / 'OldPavers.json')['materials']):
        if tag in ('paving', 'paving_light', 'paving_dark', 'granite', 'stone_path'):
            material = terrace.data.materials[slot].copy()
            terrace.data.materials[slot] = material
            tree = material.node_tree
            bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
            winter.tint(
                tree,
                bsdf,
                (0.393, 0.295, 0.261) if tag.startswith('paving') else (0.123, 0.108, 0.101),
                0.438,
            )
    lighting(scene, ev)
    return dict(
        period='2011 winter, estimated paving and water',
        assumed_pitch_m=p['assumed_pitch'],
        registration=registration(camera, stone.data, p),
        pool_m=p['width'],
        triangles=count,
        shrubs=shrubs,
        hidden_points=hidden,
        fit_px=p['fit']['rms_px'],
        original_gap_check_px=p['review']['rms_px'],
    )
