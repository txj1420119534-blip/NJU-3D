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
        points = plate(ob)
        X, Y = points[:, :2].T
        x = cos(a) * (X - x0) + sin(a) * (Y - y0)
        y = cos(a) * (Y - y0) - sin(a) * (X - x0)
        # Keep the service approach open and stop before the track and field.
        remove = (x > -49.75) & (y > -51.646) & (((x < -32.56) & (y < 32.21)) | ((y < -32.5) & (x < 13.79)))
        n = int(remove.sum())
        if n == 0:
            continue
        if ob.hide_render or ob.matrix_world.is_identity is False:
            raise ValueError('Review stand transform at ' + ob.name)
        result[ob.name] = n
        if np.any(~remove):
            new = studio.node_instance(
                'court_' + ob.name, bpy.data.objects[species], points[~remove], group
            )
            if not np.array_equal(plate(new), points[~remove]):
                raise ValueError('A stand outside the study has changed')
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
    mats = studio.Surfaces(None, fast=True)

    def surface(tag):
        key = 'xl_mat_' + tag
        material = bpy.data.materials.get(key)
        return material if material and not material.library else mats(tag)

    total = instances = 0
    for stem in doc['layers']:
        meta = json.loads((source / (stem + '.json')).read_bytes())
        with np.load(source / (stem + '.npz'), allow_pickle=False) as data:
            ob = studio.new_mesh('xl_' + stem, data, surface, meta)
        if ob.data.validate() or not ob.data.uv_layers or len(ob.data.polygons) != meta['triangles']:
            raise ValueError('Inspect the detail layer ' + stem)
        group.objects.link(ob)
        total += meta['triangles']
        if meta.get('points'):
            with np.load(source / (stem + '.points.npz'), allow_pickle=False) as data:
                for tag, count in meta['points'].items():
                    asset = bpy.data.objects['xl_' + tag]
                    points = data[tag]
                    if count != len(points) or not np.all(np.isfinite(points)):
                        raise ValueError(tag)
                    studio.node_instance('xl_Gym_' + tag, asset, points, group)
                    instances += count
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
    lamp.color = (1.0, 0.929, 0.873)
    bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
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
