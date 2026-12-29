"""Install the optional 2025 GymSW2025 study on a disposable campus scene.

All earlier instances are kept. For a stand crossing the new pavement,
retain its first point cloud as a hidden object and use a filtered copy.
"""

import json
from math import cos, sin, radians
import bpy
from mathutils import Vector
import numpy as np

import studio


def plate(obj):
    mesh = obj.data
    p = np.empty((3, len(mesh.vertices), 3), dtype='f')
    mesh.vertices.foreach_get('co', p[0].ravel())
    for i, name in enumerate(('rotation_euler', 'scale_xyz')):
        mesh.attributes[name].data.foreach_get('vector', p[i + 1].ravel())
    return np.concatenate(p, axis=1)


def retained(ob, mask, group, prefix):
    """Keep custom point selections such as close_grass on the surviving rows."""
    points = plate(ob)[mask]
    if ob.library or not len(points) or not ob.matrix_world.is_identity or ob.parent:
        raise ValueError('Expected local, unparented campus scatter')
    new = studio.node_instance(prefix + ob.name, bpy.data.objects[ob['species']], points, group)
    if not np.array_equal(plate(new), points):
        raise ValueError('A stand outside the study has changed')
    selection = False
    for attr in ob.data.attributes:
        if attr.name in ('position', 'rotation_euler', 'scale_xyz') or attr.name.startswith('.'):
            continue
        if attr.domain != 'POINT' or attr.data_type != 'BOOLEAN':
            raise ValueError('Review new scatter attribute ' + attr.name)
        selection = True
        before = np.empty(len(mask), dtype=bool)
        attr.data.foreach_get('value', before)
        dest = new.data.attributes.new(attr.name, 'BOOLEAN', 'POINT')
        dest.data.foreach_set('value', before[mask])
        after = np.empty(len(points), dtype=bool)
        dest.data.foreach_get('value', after)
        if not np.array_equal(before[mask], after):
            raise ValueError('Point selection changed')
    # Keep the artist's geometry graph including its second, close-range
    # prototype. The new graph made by node_instance has a single output.
    if not selection:
        return new
    mod = new.modifiers['Point instances']
    unused = mod.node_group
    mod.node_group = ob.modifiers['Point instances'].node_group
    if not unused.users:
        bpy.data.node_groups.remove(unused)
    new.data.update()
    return new


def active(scene, original):
    """Use the published west-approach subset where the old stand was parked."""
    other = scene.objects.get('steps_' + original.name)
    if other is None:
        return original
    if (
        'xl_XingyunApproach' not in scene.objects
        or not original.hide_render
        or not original.hide_viewport
        or other.hide_render
        or other.hide_viewport
        or other.get('species') != original.get('species')
        or not 0 < len(other.data.vertices) < len(original.data.vertices)
    ):
        raise ValueError('Review the two versions of ' + original.name)
    return other


def clearance(scene, group, frame):
    x0, y0, a = frame
    a = radians(a)
    result = {}
    for ob in list(scene.objects):
        if ob.type != 'MESH' or not ob.name.startswith('xl_array_'):
            continue
        species = ob.get('species', '')
        if not species.startswith(('xl_tree_', 'xl_shrub', 'xl_tufts_green')):
            continue
        ob = active(scene, ob)
        points = plate(ob)
        X, Y = points[:, :2].T
        x = cos(a) * (X - x0) + sin(a) * (Y - y0)
        y = cos(a) * (Y - y0) - sin(a) * (X - x0)
        # Keep the service approach open and stop before the track and field.
        remove = (x > -49.75) & (y > -51.646) & (((x < -32.56) & (y < 32.21)) | ((y < -32.5) & (x < 13.79)))
        n = int(remove.sum())
        if n == 0:
            continue
        if ob.hide_render or ob.hide_viewport or not ob.matrix_world.is_identity:
            raise ValueError('Review stand transform at ' + ob.name)
        result[ob.name] = n
        if np.any(~remove):
            retained(ob, ~remove, group, 'court_')
        ob.hide_viewport = ob.hide_render = True
    return result


def install(scene, source):
    doc = json.loads((source / 'court.json').read_bytes())
    mount = scene.objects['use_xl_hero_gym']
    if 'xl_GymApron' in scene.objects or abs(mount.location.z - doc['level']) > 0.0002:
        raise ValueError('Verify the unmodified gym mount')
    group = bpy.data.collections.new('XL_Gym_Court')
    scene.collection.children.link(group)
    skin = facade(scene, source)
    removed = clearance(scene, group, doc['frame'])
    total, instances = studio.install_layers(source, doc['layers'], group, 'xl_Gym_')
    return dict(
        skin=skin,
        instances=instances,
        triangles=total,
        retired=removed,
        clumps=doc['clumps'],
        tiles=doc['tiles'],
    )


def sky(scene):
    # A broad, high light reduces the opaque tree shadow across the full
    # facade. The skies and the camera's EV are independent of the survey.
    sun = bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    # Match the diffuse, nearly axial illumination of both red facades.
    az, h = radians(189.4), radians(45.2)
    sun.rotation_euler = (
        Vector((cos(h) * sin(az), cos(h) * cos(az), sin(h))).to_track_quat('Z', 'Y').to_euler()
    )
    lamp = sun.data
    lamp.energy = 1.69
    lamp.angle = 0.577
    lamp.color = (1.0, 0.909, 0.785)
    # The diffuse upper sky in the reference is much paler than the
    # summer environment map. Add high cloud to the visible sky and its
    # reflections, retaining the clipped source for indirect illumination.
    scene.world = scene.world.copy()
    tree = scene.world.node_tree
    bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    sky = bg.inputs['Color'].links[0].from_socket
    ray = tree.nodes.new('ShaderNodeLightPath')
    ray.location = (110, -620)
    through = tree.nodes.new('ShaderNodeMath')
    through.operation = 'MAXIMUM'
    through.location = (380, -541)
    for i, key in enumerate(('Is Camera Ray', 'Is Glossy Ray')):
        tree.links.new(ray.outputs[key], through.inputs[i])
    haze = tree.nodes.new('ShaderNodeMixRGB')
    haze.location = (424, -270)
    haze.inputs[0].default_value = 0.395
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.location = (-938, -661)
    noise.inputs['Scale'].default_value = 4.65
    noise.inputs['Detail'].default_value = 7.0
    noise.inputs['Roughness'].default_value = 0.546
    noise.inputs['Distortion'].default_value = 0.259
    location = next(n for n in tree.nodes if n.type == 'TEX_COORD')
    tree.links.new(location.outputs['Generated'], noise.inputs['Vector'])
    cloud = tree.nodes.new('ShaderNodeValToRGB')
    cloud.location = (-530, -644)
    cloud.color_ramp.elements[0].position = 0.369
    cloud.color_ramp.elements[0].color = (0.157, 0.397, 1.263, 1.0)
    cloud.color_ramp.elements[1].position = 0.694
    cloud.color_ramp.elements[1].color = (1.044, 1.209, 1.783, 1.0)
    cloud.color_ramp.interpolation = 'EASE'
    tree.links.new(noise.outputs['Fac'], cloud.inputs['Fac'])
    tree.links.new(cloud.outputs[0], haze.inputs[2])
    tree.links.new(sky, haze.inputs[1])
    mix = tree.nodes.new('ShaderNodeMixRGB')
    mix.location = (668, -225)
    tree.links.new(through.outputs[0], mix.inputs[0])
    tree.links.new(sky, mix.inputs[1])
    tree.links.new(haze.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], bg.inputs['Color'])
    bg.location = (897, -145)
    next(n for n in tree.nodes if n.type == 'OUTPUT_WORLD').location = (1113, -103)
    bg.inputs['Strength'].default_value = 1.078
    scene.view_settings.exposure = 0.626
    scene.view_settings.look = 'AgX - Medium High Contrast'


def facade(scene, source):
    """Replace just one mesh in a separate collection. Preserve all wall signs."""
    mount = scene.objects['use_xl_hero_gym']
    base = mount.instance_collection
    if base.name != 'xl_hero_gym' or len(base.children):
        raise ValueError('Use the surveyed linked hall before applying this study')
    key = 'xl_hero_mesh_gym_court'
    with bpy.data.libraries.load(str((source / 'GymSkin.blend').resolve()), link=False) as (
        available,
        target,
    ):
        if key not in available.meshes:
            raise ValueError('Build the gym mesh alongside the court')
        target.meshes = [key]
    replacement = target.meshes[0]
    variant = bpy.data.collections.new('xl_Gym_Photo10')
    variant.instance_offset = base.instance_offset
    body = base.objects['xl_gym_gym']
    before = len(body.data.polygons)
    if before == len(replacement.polygons) or not replacement.uv_layers:
        raise ValueError('Validate the two gym meshes')
    # The west photograph shows a matte oxide coating. Preserve each rib.
    ramp = next(mat for mat in replacement.materials if mat.name.startswith('xl_mat_hero_gymred_01'))
    p = next(n for n in ramp.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = 0.497
    p.inputs['Metallic'].default_value = 0.12
    colours = next(n for n in ramp.node_tree.nodes if n.type == 'VALTORGB').color_ramp
    colours.elements[0].color = (0.355, 0.057, 0.048, 1.0)
    colours.elements[1].color = (0.479, 0.087, 0.074, 1.0)
    # In photo 10 the arena floodlights do not shine through the dark gaps
    # above door 4. Only adjust the mesh appended for this daytime study.
    for mat in replacement.materials:
        if mat.name.startswith('xl_mat_hero_lamp_hid_'):
            fixture = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            fixture.inputs['Emission Strength'].default_value = 0.18
    for obj in base.objects:
        clone = obj.copy()
        if obj == body:
            clone.data = replacement
        variant.objects.link(clone)
    if len(variant.objects) != len(base.objects):
        raise ValueError('Incomplete gym layer')
    mount.instance_collection = variant
    return dict(previous=before, new_faces=len(replacement.polygons), originals=len(base.objects) - 1)
