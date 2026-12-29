"""Southern rail study, NJU frame 486971 / 175 s. No changes saved to the campus.

Restore the near rail at a second station. The hard surfaces and all roots
remain fixed. Two tree crowns are estimated from the margin of this frame.
"""

import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio


def camera(scene, path):
    raw = json.loads(Path(path).read_text())
    soc = raw['sockets']
    obj = scene.objects['xl_Shore_w1518652372']
    if raw['view'] != 'L23R' or soc['name'] != obj.name or soc['count'] != len(obj.data.vertices):
        raise ValueError('Different shore edition')
    pts = np.array(raw['points'])
    px = np.array(raw['pixels'])
    if pts.shape != (28, 3) or px.shape != (28, 2) or np.shape(soc['ids']) != (10, 8):
        raise ValueError('Expected 18 architectural checks and 10 supports')
    for post, group in zip(pts[-10:], soc['ids']):
        actual = np.mean([obj.matrix_world @ obj.data.vertices[i].co for i in group], axis=0)
        if not np.linalg.norm(actual + [0.0, 0.0, 1.009] - post) < 0.0001:
            raise ValueError('Socket no longer matches the camera solution')
    cam = studio.camera(scene.collection, 'L23R', **raw['camera'])
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    bpy.context.view_layer.update()
    out = np.array([world_to_camera_view(scene, cam, Vector(p)) for p in pts])
    delta = out[:, :2] * [1600.0, -900.0] + [0.0, 900.0] - px
    peak = float(np.max(np.abs(delta)))
    if not (peak < 0.004 and np.all(out[:, 2] > cam.data.clip_start)):
        raise ValueError(f'Check the L23R camera and frame size ({peak} px)')
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 79.0
    cam.data.dof.aperture_blades = 9
    cam.data.dof.aperture_fstop = 7.1
    return dict(
        max_pixel_component=peak, points=28, first_x=raw['first_x'], model_check=raw['metrics']['L23R']
    )


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def sprays(positions, triangles, mids, leaf, twig):
    """Turn each coarse six-edged blade into an alternate four-leaf shoot.

    Keep the petiole, branch and root. Use real sections for a curved lamina.
    Cinch the blade toward the pointed end and arch the fold near its midrib.
    """
    rng = np.random.default_rng(486971)
    f = triangles[leaf].reshape(-1, 6, 3)
    m = mids[leaf].reshape(-1, 6)
    if not (np.all(f[:, :, 2] == f[:, :1, 2]) and np.all(m == m[:, :1])):
        raise ValueError('Expected six-triangle leaf fans from the campus nursery')
    a, b, c, d, e, g = positions[f[:, :, 0]].transpose(1, 0, 2)
    axis = unit(d - a)
    rise = unit(np.cross(axis, g - b))
    side = unit(np.cross(rise, axis))
    size = np.linalg.norm(d - a, axis=1, keepdims=True)
    # Link a narrow stalk from a to all four nodes along the original ray.
    shape = np.stack([rise, 0.866 * side - 0.5 * rise, -0.866 * side - 0.5 * rise], 1)
    rings = np.concatenate(
        [a[:, None, :] + 0.00186 * shape, (a + 0.739 * (d - a))[:, None, :] + 0.00082 * shape], axis=1
    )
    rod = np.array([[0, 1, 4], [4, 3, 0], [1, 2, 5], [5, 4, 1], [2, 0, 3], [3, 5, 2]])
    # Keep no unused coarse leaf vertices.
    used, back = np.unique(triangles[~leaf].ravel(), return_inverse=True)
    xyz = [positions[used]]
    face = [back.reshape(-1, 3)]
    col = [mids[~leaf]]

    def append(v, f, material):
        first = sum(map(len, xyz))
        xyz.append(v.reshape(-1, 3))
        face.append((f[None] + (first + np.arange(len(v))[:, None, None] * v.shape[1])).reshape(-1, 3))
        col.append(np.repeat(material, len(f)))

    append(rings, rod[:, ::-1], np.full(len(rings), twig))
    sectors = np.array(
        [[0, 1, 2], [0, 2, 3], [13, 16, 14], [14, 16, 15]]
        + [
            p
            for i in range(1, 13, 3)
            for p in (
                [i, i + 3, i + 1],
                [i + 3, i + 4, i + 1],
                [i + 1, i + 4, i + 5],
                [i + 5, i + 2, i + 1],
            )
        ]
    )
    n = len(axis)
    for j, (s, sign) in enumerate([(0.057, 1), (0.255, -1), (0.485, 1), (0.739, -1)]):
        start = a + (d - a) * s
        yaw = sign * rng.uniform(0.57, 1.36, (n, 1)) * (0.49 if j == 3 else 1.0)
        line = unit(np.cos(yaw) * axis + np.sin(yaw) * side + rise * rng.normal(-0.18, 0.31, (n, 1)))
        cross = unit(np.cross(rise, line))
        up = unit(np.cross(line, cross))
        span = size * rng.uniform(0.46, 0.699, (n, 1))
        width = rng.uniform(0.178, 0.251, (n, 1))
        bend = rng.uniform(0.09, 0.27, (n, 1))
        tip = rng.normal(0.025, 0.057, (n, 1))
        twist = rng.normal(0.0, 0.42, (n, 1))
        layers = [start]
        for t, w in [(0.104, 0.32), (0.264, 0.81), (0.513, 1.0), (0.719, 0.787), (0.863, 0.332)]:
            rib = start + span * (
                t * line + 4 * t * (1 - t) * bend * 0.38 * up + t * t * tip * cross - t * t * bend * up
            )
            lip = rib - up * (span * width * 0.25 * w)
            wing = (cross + twist * t * up) * width * w * span
            layers.extend([lip - wing, rib, lip + wing])
        layers.append(start + span * (line + tip * cross - bend * up))
        append(np.stack(layers, axis=1), sectors, m[:, 0])
    data = dict(
        v=np.asarray(np.concatenate(xyz), dtype='f'),
        f=np.asarray(np.concatenate(face), dtype='i'),
        mids=np.asarray(np.concatenate(col), dtype='i'),
    )
    data['smooth'] = np.ones(len(data['f']), bool)
    if not np.isfinite(data['v']).all():
        raise ValueError('Folded leaf')
    return data, n * 4


def focus(scene):
    source = bpy.data.objects['xl_tree_camphor_high2']
    cloud = scene.objects['xl_array_Wetlands_tree_camphor_high2']
    data = cloud.data
    stems = np.array([v.co[:] for v in data.vertices])
    # Only the two southern trees share this local geometry-nodes group.
    if stems.shape != (2, 3) or not np.allclose(
        stems[:, :2], [[114.847, -48.9], [126.644, -48.4]], rtol=0, atol=0.12
    ):
        raise ValueError('Locate the two framing trees on the south bank again')
    plant = source.data
    n = len(plant.polygons)
    v = np.empty((len(plant.vertices), 3), 'f')
    f = np.empty((n, 3), 'i')
    m = np.empty(n, 'i')
    plant.vertices.foreach_get('co', v.ravel())
    plant.loops.foreach_get('vertex_index', f.ravel())
    plant.polygons.foreach_get('material_index', m)
    names = [a.name.removeprefix('xl_mat_') for a in plant.materials]
    leaf = np.array([t.startswith('leaf_') for t in names])[m]
    detail, count = sprays(v, f, m, leaf, names.index('twig'))
    if not count:
        raise ValueError('No blades')
    new = studio.new_mesh(
        'xl_south_rail_leaves',
        detail,
        dict(zip(names, plant.materials)).get,
        dict(materials=names, note='L23R · camphor study · alternate leaves'),
    )
    studio.wind(new, 'tree_camphor_high2')
    nodes = cloud.modifiers['Point instances'].node_group.nodes
    (obj,) = [i for i in nodes if i.bl_idname == 'GeometryNodeObjectInfo']
    if obj.inputs['Object'].default_value != source:
        raise ValueError('Expected the unmodified nursery')
    obj.inputs['Object'].default_value = new
    scale = data.attributes['scale_xyz'].data
    for point, ratios in zip(scale, [(0.834, 0.834, 1.185), (0.68, 0.68, 1.12)]):
        point.vector = [a * b for a, b in zip(point.vector, ratios)]
    data.attributes['rotation_euler'].data[0].vector[2] += np.radians(30.0)
    patches = sedge(scene)
    data.update()
    bpy.context.view_layer.update()
    if not np.array_equal(stems, np.array([v.co[:] for v in data.vertices])):
        raise ValueError('Trees moved')
    return dict(roots=stems.tolist(), sedge=patches, leaves=count, triangles=len(detail['f']))


def sedge(scene):
    """Tall green spikes above a fan of arched blades at the July waterline."""
    import foreground

    cloud = scene.objects['xl_array_Wetlands_reed_sedge']
    pos = np.array([v.co[:] for v in cloud.data.vertices])
    x, y, z = pos.T
    # The 300 stands authored for the southern inlet in promenade.py.
    keep = (x > 99) & (x < 123) & (y > -44.4) & (y < -37.1) & (abs(z + 1.982) < 0.002)
    if keep.sum() < 295:
        raise ValueError('Review the extent of the southern reed bed')
    names = ['tuft_455720', 'tuft_61772d', 'tuft_7a9736', 'tuft_70842c', 'tuft_c9b55b']
    rng = np.random.default_rng(17506)
    v = []
    faces = []
    mids = []
    for i in range(96):
        az = 2.39996 * i
        r = 0.298 * rng.random() ** 0.5
        base = np.array([r * np.cos(az), r * np.sin(az), -0.217])
        tall = i % 10 == 0
        h = (rng.uniform(1.066, 1.333) if tall else rng.uniform(0.792, 1.162)) * (1.0 - 0.491 * r)
        a = az + rng.uniform(-0.74, 0.74)
        reach = h * (rng.uniform(0.096, 0.351) if tall else rng.uniform(0.27, 0.756))
        width = rng.uniform(0.014, 0.027)
        body = np.array([np.cos(a), np.sin(a), 0.0])
        side = np.array([-np.sin(a), np.cos(a), 0.0])
        bend = rng.uniform(-0.37, 0.38)
        twist = rng.uniform(-1.26, 1.26)
        shade = int(rng.choice(len(names), p=[0.24, 0.19, 0.29, 0.223, 0.057]))
        along = np.array([0.0, 0.326, 0.592, 0.803, 0.931])
        last = len(v)
        for t in along:
            spine = base + t * t * reach * (body + bend * t * side)
            spine[2] += (h - base[2]) * t * (1.0 + 0.283 * (1.0 - t))
            blade = width * (1.0 - t**2) ** 0.68 * (side * np.cos(t * twist) + body * np.sin(t * twist))
            v.extend([spine - blade, spine + 0.187 * width * body, spine + blade])
        tip = base + reach * (body + bend * side)
        tip[2] = h
        v.append(tip)
        for j in range(4):
            for k in range(2):
                off = last + j * 3 + k
                faces.extend([(off, off + 1, off + 3), (off + 1, off + 4, off + 3)])
        faces.extend([(last + 12, last + 13, last + 15), (last + 13, last + 14, last + 15)])
        mids.extend([shade] * 18)
    geometry = dict(
        v=np.array(v, 'f'),
        f=np.array(faces, 'i'),
        mids=np.array(mids, 'i'),
        smooth=np.ones(len(mids), bool),
    )
    plants = studio.new_mesh(
        'xl_rail_sedge', geometry, lambda k: bpy.data.materials['xl_mat_' + k], dict(materials=names)
    )
    studio.wind(plants, 'reed_sedge')
    return foreground.substitute(cloud, keep, 'xl_rail_green', plants)


def new_growth(scene):
    """A shorter hedge and a lighter planting season at the rail, on this take only."""
    report = {}
    hedge = 'shrub_gold'
    for tag, count in (
        (hedge, 535),
        ('lotus_green', 1556),
        ('lotus_bloom', 123),
        ('lotus_bloom2', 147),
        ('lotus_bud', 99),
    ):
        group = 'Understorey' if tag == hedge else 'Lotus'
        data = scene.objects[f'xl_array_{group}_{tag}'].data

        def read(prop, key):
            a = np.empty(3 * len(data.vertices), 'f')
            prop.foreach_get(key, a)
            return a.reshape(-1, 3)

        pos = read(data.vertices, 'co')
        if len(pos) != count:
            raise ValueError('Review the plant locations along Lizhao Lake')
        scales = data.attributes['scale_xyz'].data
        before = read(scales, 'vector')
        after = before.copy()
        if tag == hedge:
            # Without clipping, one coarse leaf less than 3 m from this
            # viewpoint covers 1,337 pixels in the 1,008-pixel-wide test.
            keep = np.linalg.norm(pos[:, :2] - [126.0, -50.0], axis=1) < 5.0
            after[keep, 2] = np.minimum(after[keep, 2], 1.05)
        else:
            keep = pos[:, 1] < 57.0
            factor = 0.181 + 0.068 * np.cos(pos[keep, 0] * 1.814) if tag == 'lotus_green' else 0.074
            after[keep] *= np.asarray(factor).reshape(-1, 1)
        scales.foreach_set('vector', after.ravel())
        data.update()
        if not (
            np.array_equal(pos, read(data.vertices, 'co')) and np.array_equal(after, read(scales, 'vector'))
        ):
            raise ValueError('Unexpected change in planting')
        report[tag] = int(np.any(before != after, axis=1).sum())
    return report


def quay(scene, folder, pose):
    """Install the camera-specific shoreline study after setting the sun."""
    report = json.loads((folder / 'quay.json').read_text(encoding='utf8'))
    raw = json.loads(pose.read_text(encoding='utf8'))
    if report['view'] != 'L23R' or raw['camera'] != report['camera']:
        raise ValueError('Rebuild the parapet and quayside details for this lens')
    points, pixels = np.array(report['centres']), np.array(report['pixels'])
    if points.shape != (5, 3) or pixels.shape != (5, 2):
        raise ValueError('Expect three fork centres and two roof positions')
    bpy.context.view_layer.update()
    uv = np.array([world_to_camera_view(scene, scene.camera, Vector(p)) for p in points])
    err = float(np.max(np.abs(uv[:, :2] * [1600.0, -900.0] + [0.0, 900.0] - pixels)))
    if not (err < 0.004 and np.all(uv[:, 2] > 0)):
        raise ValueError('Check the L23R alignment')
    group = bpy.data.collections.new('Quayside detail')
    scene.collection.children.link(group)
    triangles, instances = studio.install_layers(folder, ['LakePosts'], group, 'quay_')
    if instances or triangles != 2504:
        raise ValueError('Check the post layer')
    plants = new_growth(scene)
    plants['crowns'] = crowns(scene)
    inlay = wall_light(scene)

    # Photometric study of a single early, clear view. The shot time and
    # colour of the water were not recorded by the camera operator.
    sky = scene.world.node_tree
    bg = next(n for n in sky.nodes if n.type == 'BACKGROUND')
    bg.inputs['Strength'].default_value = 0.116
    tone = bg.inputs['Color'].links[0].from_node
    tone.inputs[1].default_value = (0.218, 0.671, 1.14)
    scene.view_settings.look = 'AgX - Medium High Contrast'
    sun = bpy.data.objects['xl_sun'].data
    sun.color = (1.0, 0.812, 0.731)
    for mat, rgb in [
        ('xl_mat_water', (0.049, 0.084, 0.015)),
        ('xianlin_mat_duxia_fin_01', (0.861, 0.655, 0.547)),
    ]:
        tree = bpy.data.materials[mat].node_tree
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if shader.inputs['Base Color'].is_linked:
            raise ValueError('Check the water and louvre shaders')
        shader.inputs['Base Color'].default_value = (*rgb, 1.0)
        if mat == 'xl_mat_water':
            shader.inputs['Transmission Weight'].default_value = 0.105
            shader.inputs['Coat Weight'].default_value = 0.194
        else:
            shader.inputs['Metallic'].default_value = 0.234
            shader.inputs['Roughness'].default_value = 0.326
    stone = bpy.data.materials['xianlin_mat_duxia_sill_01'].node_tree
    ramp = next(n.color_ramp for n in stone.nodes if n.type == 'VALTORGB')
    for element in ramp.elements:
        element.color = (*[min(1.0, value * 2.48) for value in element.color[:3]], 1.0)
    return dict(
        triangles=triangles,
        inlay=inlay,
        plants=plants,
        pose_max_px=err,
        ends_px=report['terminal_residual_px'],
    )


def wall_light(scene):
    """Isolate the five stainless characters from any other use of the campus inlay."""
    plaque = scene.objects.get('xl_DuXiaInscription')
    if plaque is None:
        return 0
    for i, src in enumerate(plaque.data.materials):
        if src.name != 'xl_mat_inlay':
            continue
        mat = src.copy()
        mat.name = 'xl_quay_brushed'
        bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for name, value in [
            ('Base Color', (0.368, 0.372, 0.376, 1.0)),
            ('Metallic', 0.656),
            ('Roughness', 0.39),
            ('Emission Strength', 0.0),
        ]:
            socket = bs.inputs[name]
            for link in list(socket.links):
                mat.node_tree.links.remove(link)
            socket.default_value = value
        plaque.data.materials[i] = mat
        return sum(int(p.material_index == i) for p in plaque.data.polygons)
    return 0


def crowns(scene):
    """Widen the lower crown row, keeping the feet in their individual tree pits."""
    count = 0
    for tag in ('camphor_high2', 'camphor_high', 'plane_high', 'maidenhair_high2'):
        data = scene.objects['xl_array_WaterGardens_tree_' + tag].data
        for v, s in zip(data.vertices, data.attributes['scale_xyz'].data, strict=True):
            x, y, z = v.co
            if not 43 < x < 87 or not -41 < y < 63 or abs(z) > 0.125:
                continue
            if y < -21:
                ratios = (1.31, 1.36, 1.087)
            elif s.vector[2] < 0.74:
                ratios = (1.17, 1.22, 1.02)
            else:
                ratios = (1.105, 1.13, 0.994)
            s.vector = [a * b for a, b in zip(s.vector, ratios)]
            count += 1
        data.update()
    return count
