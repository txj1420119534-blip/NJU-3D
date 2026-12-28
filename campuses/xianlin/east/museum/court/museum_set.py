"""Local 2022–23 set dressing and an independent camera for the winter event."""

import json
from math import radians, sin, cos
import bpy
from mathutils import Vector
import numpy as np

import studio

PIGMENTS = {
    'steel': ('9b9a8e', 0.35, 0.61),
    'dark': ('302a26', 0.71, 0.17),
    'exhibit_tube': ('e5dbd1', 0.31, 0.46),
    'exhibit_tip': ('c17245', 0.48, 0.16),
    'exhibit_foot': ('dad4c6', 0.59, 0.145),
    'exhibit_case': ('132230', 0.63, 0.12),
    'exhibit_walk': ('c82314', 0.78, 0.0),
    'exhibit_welt': ('9d2e2f', 0.78, 0.013),
}


def surface(name, textures=None):
    m = bpy.data.materials.new('xl_mat_' + name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    g = m.node_tree.nodes.new
    wire = m.node_tree.links.new
    if textures is not None:
        image = bpy.data.images.load(str((textures / (name + '.png')).resolve()), check_existing=True)
        image.pack()
        image.filepath = '//Printed/' + name + '.png'
        uv = g('ShaderNodeTexCoord')
        uv.location = (-850, 260)
        texture = g('ShaderNodeTexImage')
        texture.location = (-600, 320)
        texture.image = image
        texture.extension = 'EXTEND'
        wire(uv.outputs['UV'], texture.inputs[0])
        wire(texture.outputs[0], bs.inputs['Base Color'])
        cloth = name == 'Pennant'
        bs.inputs['Roughness'].default_value = 0.79 if cloth else 0.62
        bs.inputs['Sheen Weight'].default_value = 0.413 if cloth else 0.15
        if cloth:
            film = g('ShaderNodeBsdfTranslucent')
            film.location = (0, -410)
            wire(texture.outputs[0], film.inputs[0])
            mix = g('ShaderNodeMixShader')
            mix.location = (287, 87)
            mix.inputs[0].default_value = 0.42
            wire(bs.outputs[0], mix.inputs[1])
            wire(film.outputs[0], mix.inputs[2])
            out = m.node_tree.nodes.get('Material Output')
            out.location = (540, 88)
            wire(mix.outputs[0], out.inputs[0])
    else:
        tint, rough, metal = PIGMENTS[name]
        m.diffuse_color = tuple((int(tint[i : i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (1.0,)
        m.metallic = metal
        m.roughness = rough
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        if name == 'exhibit_walk':
            bs.inputs['Sheen Weight'].default_value = 0.087
    if textures is not None or name == 'exhibit_walk':
        coord = g('ShaderNodeTexCoord')
        coord.location = (-875, -270)
        grain = g('ShaderNodeTexNoise')
        grain.location = (-650, -282)
        grain.inputs['Scale'].default_value = 351.0
        grain.inputs['Detail'].default_value = 2
        wire(coord.outputs['Object'], grain.inputs[0])
        bump = g('ShaderNodeBump')
        bump.location = (-371, -190)
        bump.inputs['Distance'].default_value = 0.00056
        bump.inputs['Strength'].default_value = 0.31
        wire(grain.outputs[0], bump.inputs['Height'])
        wire(bump.outputs[0], bs.inputs['Normal'])
    return m


def mount(scene, source):
    data = json.loads((source / 'event.json').read_text())
    group = bpy.data.collections.new('百廿风华 · temporary installation')
    scene.collection.children.link(group)
    with np.load(source / 'Exhibition.npz', allow_pickle=False) as record:
        stage = studio.new_mesh('xl_step_Exhibition', record, surface, data['hardware'])
    group.objects.link(stage)
    sheets = json.loads((source / 'print.json').read_text())
    pages = {}
    for idx, part in enumerate(sheets):
        tag = part['print']
        name = 'xl_sheet_%02d_' % idx + tag
        if tag not in pages:
            pages[tag] = surface(tag, source)
        geo = bpy.data.meshes.new(name)
        geo.from_pydata(part['points'], [], part['faces'])
        geo.update()
        if geo.validate() or min(p.area for p in geo.polygons) < 1.0e-8:
            raise ValueError('Collapsed display ' + name)
        tex = geo.uv_layers.new(name='Print')
        uv = np.float32(part['uv'])
        for face in geo.polygons:
            face.use_smooth = tag == 'Pennant'
            for li in face.loop_indices:
                tex.data[li].uv = uv[geo.loops[li].vertex_index]
        geo.materials.append(pages[tag])
        obj = bpy.data.objects.new(name, geo)
        group.objects.link(obj)
    return studio.camera(scene.collection, 'XingyunWinter', **data['camera'])


def overhang(scene, court):
    """Two inferred camera-side planes. Solve each root on the sloped apron."""
    import hashlib
    from footfall import xy
    from mathutils.bvhtree import BVHTree

    plate = scene.objects['xl_XingyunApproach'].data
    foot = BVHTree.FromPolygons(
        [v.co[:] for v in plate.vertices], [p.vertices[:] for p in plate.polygons], all_triangles=True
    )
    files = json.loads((court / 'court.json').read_text())['summer_tree']
    for name in ('tree_plane_high.json', 'tree_plane_high.npz'):
        if files[name] != hashlib.sha256((court / name).read_bytes()).hexdigest():
            raise ValueError('Nursery prototype mismatch')
    meta = json.loads((court / 'tree_plane_high.json').read_text())
    with np.load(court / 'tree_plane_high.npz', allow_pickle=False) as data:
        leaf = studio.new_mesh('xl_summer_frame', data, studio.Surfaces(), meta)
    # Pose the nearest crowns to give the same opening onto the STEP
    # and the west screen. Stems remain outside the horizontal crop.
    # Only for the WestStep study. A row on the opposite grass verge
    # intercepts the low sun before it reaches the lower flight. Its
    # species, spacing and height remain staging assumptions.
    grade = np.array(json.loads((court / 'court.json').read_text())['grade'])

    def west(v, angle, scale):
        return (float(np.interp(v, grade[:, 0], grade[:, 1])) - 0.68, v, angle, scale)

    for tr, (u, v, r, scale) in zip(
        (leaf, *(leaf.copy() for _ in range(4))),
        (
            (-114.9214, -17.9531, 0.84472, (2.164, 1.283, 1.077)),
            (-103.6285, -26.7105, 4.21951, (1.593, 1.762, 1.262)),
            west(6.61, 1.406, (1.43, 1.392, 1.003)),
            west(18.7, 4.197, (1.308, 1.45, 0.991)),
            west(30.83, 2.372, (1.327, 1.483, 1.123)),
        ),
        strict=True,
    ):
        x, y = xy(u, v)
        p, _, _, _ = foot.ray_cast((x, y, 2.0), (0.0, 0.0, -1.0), 4.0)
        if p is None or not -1.4 < p.z < 0.10:
            raise ValueError(('West curb check', u, v, p))
        tr.location = (x, y, p.z - 0.117)
        tr['ground'] = p.z
        tr.rotation_euler.z = r
        tr.scale = scale
        scene.collection.objects.link(tr)


def mirror(scene, evening):
    """Oblique reflection of the outer laminate in the photographic study."""
    from footfall import mass, xy

    u = (mass.NORTH - mass.WALL - 2 * mass.REVEAL) / 30
    p = mass.WEST + mass.DEPTH - 0.204
    lo = mass.RISE + 2.89
    hi = mass.TOP - 1.308
    verts, quads = [], []
    for k in range(30):
        y = mass.NORTH - mass.REVEAL - k * u
        a = xy(p, y - 0.009)
        b = xy(p + 0.0018 * sin(1.82 * k), y - u + 0.009)
        i = len(verts)
        verts.extend([(*a, lo), (*b, lo), (*b, hi), (*a, hi)])
        quads.append((i, i + 1, i + 2, i + 3))
    panel = bpy.data.meshes.new('xl_ArtEntry_clearcoat')
    panel.from_pydata(verts, [], quads)
    tex = panel.uv_layers.new(name='UV0')
    for f in panel.polygons:
        for i, uv in zip(f.loop_indices, ((0.0, 0.0), (u, 0.0), (u, hi - lo), (0.0, hi - lo))):
            tex.data[i].uv = uv
    if panel.validate() or len(panel.polygons) != 30:
        raise ValueError('West break-up joints')
    m = bpy.data.materials.new('xl_art_amber_coating')
    m.use_nodes = True
    tree = m.node_tree
    base = tree.nodes['Principled BSDF']
    # The red backing and the metallic centres are already in the model.
    # Give the outer skin a broader lobe than the small bright frit.
    base.inputs['Base Color'].default_value = (
        (1.0, 0.394, 0.006, 1) if evening else (0.823, 0.721, 0.631, 1)
    )
    base.inputs['Metallic'].default_value = 1
    base.inputs['Roughness'].default_value = 0.25 if evening else 0.251
    if evening:
        base.inputs['Coat Weight'].default_value = 0.61
        base.inputs['Coat Tint'].default_value = (1.0, 0.639, 0.019, 1.0)
        base.inputs['Coat Roughness'].default_value = 0.068
    base.location = (-337, -60)
    trans = tree.nodes.new('ShaderNodeBsdfTransparent')
    trans.location = (-319, 241)
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.location = (101, 120)
    mix.inputs[0].default_value = 0.089 if evening else 0.158
    tree.links.new(trans.outputs[0], mix.inputs[1])
    tree.links.new(base.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes['Material Output'].inputs[0])
    panel.materials.append(m)
    coat = bpy.data.objects.new('xl_art_film', panel)
    scene.collection.objects.link(coat)


def approach(scene):
    candidates = [
        ob for ob in scene.objects if ob.name in ('xl_XingyunApproach', 'xl_XingyunApproach_winter')
    ]
    if len(candidates) != 1:
        raise ValueError('Expect a single museum approach')
    return candidates[0]


def balcony(scene):
    """The summer view sees the glass edge above the entrance in reflection.
    Local panel count and seam spacing follow the existing structural lines.
    """
    from footfall import mass, xy

    # West face. The glazed edge and its stone fascia are in two planes.
    right = -16.5
    specs = [
        (
            'spandrel',
            mass.WEST - 0.021,
            mass.SOUTH,
            right,
            mass.RISE - 0.844,
            mass.RISE - 0.012,
            14,
            (0.539, 0.434, 0.309, 1.0),
            0.335,
            0.38,
        ),
        (
            'guard',
            mass.WEST + 0.038,
            mass.SOUTH + 0.48,
            right - 0.48,
            mass.RISE + 0.033,
            mass.RISE + 1.133,
            11,
            (0.91, 0.87, 0.77, 1.0),
            0.261,
            0.707,
        ),
    ]
    for name, u, lo, hi, z0, z1, count, tint, roughness, factor in specs:
        verts, faces = [], []
        for j in range(count):
            a, b = lo + (hi - lo) * j / count, lo + (hi - lo) * (j + 1) / count
            left = xy(u, b - 0.012)
            side = xy(u - 0.005 * sin(2.5 * j), a + 0.012)
            k = len(verts)
            verts.extend([(*left, z0), (*side, z0), (*side, z1), (*left, z1)])
            faces.append((k, k + 1, k + 2, k + 3))
        mesh = bpy.data.meshes.new('xl_gallery_' + name)
        mesh.from_pydata(verts, [], faces)
        uv = mesh.uv_layers.new(name='UV0')
        for face in mesh.polygons:
            for i, point in zip(face.loop_indices, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
                uv.data[i].uv = point
        if mesh.validate() or len(mesh.polygons) != count:
            raise ValueError('Rail coating')
        panel = bpy.data.objects.new(mesh.name, mesh)
        scene.collection.objects.link(panel)
        mat = bpy.data.materials.new('xl_mat_film_' + name)
        mesh.materials.append(mat)
        mat.use_nodes = True
        tree = mat.node_tree
        bs = tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = tint
        bs.inputs['Metallic'].default_value = 0.92
        bs.inputs['Roughness'].default_value = roughness
        bs.location = (-386, -91)
        trans = tree.nodes.new('ShaderNodeBsdfTransparent')
        trans.location = (-350, 202)
        mix = tree.nodes.new('ShaderNodeMixShader')
        mix.location = (42, 90)
        mix.inputs[0].default_value = factor
        tree.links.new(trans.outputs[0], mix.inputs[1])
        tree.links.new(bs.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], tree.nodes['Material Output'].inputs[0])


def granite(obj):
    """Light ground aggregate. Do not tint another street using the same tile scan."""
    gains = {
        'asphalt': (3.96, 3.73, 2.25),
        'border': (1.86, 1.70, 1.21),
        'paving': (3.13, 3.03, 2.02),
        'paving_light': (3.09, 2.76, 1.89),
        'granite': (2.06, 1.86, 1.29),
    }
    for slot in obj.material_slots:
        source = slot.material
        kind = source.name.split('.')[0].removeprefix('xl_mat_')
        if kind not in gains:
            continue
        mat = source.copy()
        mat.name = 'xl_art_' + kind
        slot.link = 'OBJECT'
        slot.material = mat
        tree = mat.node_tree
        bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        base = bs.inputs['Base Color']
        gain = tree.nodes.new('ShaderNodeVectorMath')
        gain.operation = 'MULTIPLY'
        gain.location = bs.location.x - 250, bs.location.y + 140
        gain.inputs[1].default_value = gains[kind]
        if base.is_linked:
            tree.links.new(base.links[0].from_socket, gain.inputs[0])
        else:
            gain.inputs[0].default_value = base.default_value[:3]
        limit = tree.nodes.new('ShaderNodeVectorMath')
        limit.operation = 'MINIMUM'
        limit.inputs[1].default_value = (0.91, 0.91, 0.91)
        limit.location = gain.location.x + 185, gain.location.y + 198
        tree.links.new(gain.outputs[0], limit.inputs[0])
        tree.links.new(limit.outputs[0], base)


def garden(scene, solar, evening, court):
    """Sky after rain, warmer at the horizon. The disc is a real scene light."""
    # Both the installed and portable study have one local pavement
    # object. Only its own frit is inspected. Keep the underlying library.
    foot = approach(scene)
    if evening:
        granite(foot)
    plate = foot.data
    frit = next(m for m in plate.materials if m.name.startswith('xl_mat_gallery_frit'))
    if frit.library:
        raise ValueError('Expected local art gallery overlay')
    paint = frit.node_tree.nodes['Principled BSDF']
    paint.inputs['Base Color'].default_value = (0.494, 0.237, 0.019, 1.0)
    paint.inputs['Roughness'].default_value = 0.302
    paint.inputs['Metallic'].default_value = 0.596
    paint.inputs['Coat Weight'].default_value = 0.095
    mirror(scene, evening)
    if evening:
        overhang(scene, court)
        balcony(scene)
    world = bpy.data.worlds.new('West garden · sunset' if evening else 'West garden · winter')
    world.use_nodes = True
    world.mist_settings.depth = 1700.0
    world.mist_settings.start = 90.0
    scene.world = world
    t = world.node_tree

    def node(kind, x, y):
        n = t.nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n

    link = t.links.new
    vec = node('TexCoord', -1100, 36)
    z = node('SeparateXYZ', -863, 79)
    link(vec.outputs['Generated'], z.inputs[0])
    v = node('MapRange', -640, 86)
    link(z.outputs['Z'], v.inputs[0])
    v.inputs['From Min'].default_value = -0.026
    v.inputs['From Max'].default_value = 0.727
    sky = node('ValToRGB', -395, 130)
    ramp = sky.color_ramp
    colors = (
        [
            (0, (1.48, 1.22, 0.95)),
            (0.235, (0.798, 0.944, 1.251)),
            (0.658, (0.293, 0.446, 0.947)),
            (1.0, (0.104, 0.28, 0.71)),
        ]
        if evening
        else [
            (0, (1.46, 1.625, 1.72)),
            (0.238, (0.632, 1.152, 1.985)),
            (0.685, (0.233, 0.8, 1.717)),
            (1.0, (0.169, 0.42, 1.01)),
        ]
    )
    for i, (k, c) in enumerate((colors[0], colors[-1], *colors[1:-1])):
        elt = ramp.elements[i] if i < 2 else ramp.elements.new(k)
        elt.position = k
        elt.color = (*c, 1)
    link(v.outputs[0], sky.inputs['Fac'])
    bg = t.nodes.get('Background')
    if evening:
        # Preserve the blue sky beyond the stairs. Vary the radiance over the
        # hemisphere facing the sun to warm the glass and illuminated returns.
        dot = node('VectorMath', -840, -230)
        dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = solar['direction']
        link(vec.outputs['Generated'], dot.inputs[0])
        rim = node('MapRange', -597, -268)
        rim.interpolation_type = 'SMOOTHSTEP'
        rim.inputs['From Min'].default_value = 0.23
        rim.inputs['From Max'].default_value = 0.98
        link(dot.outputs['Value'], rim.inputs[0])
        warm = node('MixRGB', -127, 112)
        warm.blend_type = 'MULTIPLY'
        warm.inputs[2].default_value = (2.25, 1.17, 0.576, 1)
        link(rim.outputs[0], warm.inputs[0])
        link(sky.outputs[0], warm.inputs[1])
        link(warm.outputs[0], bg.inputs[0])
    else:
        link(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.711 if evening else 0.744
    lamp = bpy.data.lights.new('Lake light at Xingyun', 'SUN')
    sun = bpy.data.objects.new(lamp.name, lamp)
    scene.collection.objects.link(sun)
    light(scene, sun, solar, evening)
    return sun


def light(scene, sun, solar, evening):
    if evening:
        direction = solar['direction']
    else:
        az, alt = radians(254), radians(9.15)
        direction = (sin(az) * cos(alt), cos(az) * cos(alt), sin(alt))
    sun.animation_data_clear()
    sun.data.angle = 0.0108 if evening else 0.054
    sun.data.color = (1.0, 0.621, 0.057) if evening else (1.0, 0.692, 0.398)
    sun.data.energy = 1.918 if evening else 5.86
    sun.rotation_euler = Vector(direction).to_track_quat('Z', 'Y').to_euler()
    scene.view_settings.exposure = -0.103 if evening else 0.154


def campus(scene, entry, installation):
    """Photographic variant in memory only. Leave the original camera untouched."""
    west = entry is not None
    if 'xl_XingyunApproach' not in scene.objects:
        raise ValueError('Add --museum when preparing this portable edition')
    if west:
        site = json.loads((entry / 'court.json').read_text())
        if site['geometry']['triangles'] != len(scene.objects['xl_XingyunApproach'].data.polygons):
            raise ValueError('A different museum apron was fitted')
        note = dict(description='WestStep · sunlight on the screen', solar=site['solar'])
        solar = site['solar']
    else:
        event = json.loads((installation / 'event.json').read_text())
        scene.camera = mount(scene, installation)
        note = dict(description=event['date_note'], camera='XingyunWinter', rms=event['pixels'])
        solar = None
    original = bpy.data.objects['xl_sun']
    original.hide_render = True
    garden(scene, solar, west, entry)
    depth = scene.node_tree.nodes.get('AirDepth')
    if depth:
        depth.inputs[1].default_value = scene.world.mist_settings.depth
    return note
