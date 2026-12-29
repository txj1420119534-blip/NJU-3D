"""Promote distant or middle-distance trees near a still camera, without moving a root."""

from collections import Counter
import re
import bpy
import numpy as np
import foreground


def focus(scene, camera, radius):
    if not 1.0 <= radius <= 45.0:
        raise ValueError('Use a radius between 1 and 45 m')
    centre = np.array(camera.matrix_world.translation[:2])
    jobs = {}
    for cloud in scene.objects:
        match = re.fullmatch(r'xl_tree_([a-z]+)_(?:far|mid)(2?)', cloud.get('species', ''))
        if not match:
            continue
        species, variant = match.groups()
        detail = bpy.data.objects.get(f'xl_tree_{species}_mid{variant}_walk')
        if detail is None:
            continue
        data = cloud.data
        local = np.empty((len(data.vertices), 3), dtype='f')
        data.vertices.foreach_get('co', local.ravel())
        transform = np.array(cloud.matrix_world)
        xy = local @ transform[:2, :3].T + transform[:2, 3]
        keep = np.sum((xy - centre) ** 2, axis=1) <= radius**2
        if keep.any():
            jobs[cloud.name] = (cloud, keep, detail)
    if not jobs:
        raise ValueError('No nursery trees to promote at this location')

    # Evaluate both sets of instances. Check the full transform, including size
    # and tilt. Each row must keep its original or its selected prototype.
    def poses():
        tree = Counter()
        for entry in bpy.context.evaluated_depsgraph_get().object_instances:
            if not entry.is_instance or not entry.parent or entry.parent.name not in jobs:
                continue
            matrix = np.array(entry.matrix_world, dtype='f')
            tree[(entry.parent.name, matrix.tobytes(), entry.object.name)] += 1
        return tree

    target = Counter()
    for (name, values, tag), count in poses().items():
        cloud, keep, detail = jobs[name]
        stem = np.frombuffer(values, dtype='f').reshape(4, 4)[:2, 3]
        if tag != cloud['species']:
            raise ValueError('Start from the original tree stand')
        if np.sum((stem - centre) ** 2) <= radius**2:
            tag = detail.name
        target[(name, values, tag)] += count
    changes = {}
    for name, (cloud, keep, detail) in jobs.items():
        changes[name] = foreground.substitute(cloud, keep, 'xl_close_trees', detail)
    bpy.context.view_layer.update()
    actual = poses()
    if actual != target or actual.total() != sum(len(k) for _, k, _ in jobs.values()):
        raise ValueError('Tree transforms or selection changed')
    report = dict(
        radius_m=radius,
        centre=centre.tolist(),
        groups=changes,
        checked=actual.total(),
        upgraded=sum(changes.values()),
    )
    print('Close trees', report, flush=True)
    return report


def early_planting(scene, camera):
    """Photo study for the P27 approach. Preserve every root, species and rotation."""
    eye = np.array(camera.matrix_world.translation[:2])
    ahead = -np.asarray(camera.matrix_world)[:2, 2]
    ahead /= np.linalg.norm(ahead)
    changed = []
    trees = 0
    for stand in scene.objects:
        name = stand.get('species', '')
        if not name.startswith('xl_tree_'):
            continue
        prop = stand.data.attributes.get('scale_xyz')
        if prop is None or prop.domain != 'POINT' or prop.data_type != 'FLOAT_VECTOR':
            raise ValueError('Unexpected tree instancer ' + stand.name)
        xyz = np.empty((len(prop.data), 3), dtype='f')
        stand.data.vertices.foreach_get('co', xyz.ravel())
        pose = np.array(stand.matrix_world)
        offset = xyz @ pose[:2, :3].T + (pose[:2, 3] - eye)
        distance = offset @ ahead
        across = np.abs(offset @ np.array([-ahead[1], ahead[0]]))
        mask = (distance > -4) & (distance < 195) & (across < distance * 0.44 + 11)
        trees += len(mask)
        if not mask.any():
            continue
        proto = bpy.data.objects[name]
        box = np.array(proto.bound_box)
        height = np.ptp(box[:, 2])
        if height <= 0 or stand.data.library is not None or stand.data.users != 1:
            raise ValueError('Check source tree ' + name)
        scales = np.empty_like(xyz)
        prop.data.foreach_get('vector', scales.ravel())
        before = scales.copy()
        old = height * scales[mask, 2]
        # The small trees across the street subtend about a quarter of
        # the classroom height. Preserve size variation and the far hillside.
        depth = distance[mask]
        limit = 4.65 + 1.78 * np.clip((depth - 71.0) / 32.0, 0.0, 1.0)
        shrink = np.minimum(0.75, limit / (old.clip(0.01) ** 0.88 * 10.0**0.12))
        shrink += np.clip((depth - 154.0) / 41.0, 0.0, 1.0) * (1.0 - shrink)
        scales[mask, :2] *= shrink[:, None] ** 1.23
        scales[mask, 2] *= shrink
        prop.data.foreach_set('vector', scales.ravel())
        stand.data.update()
        check = np.empty_like(scales)
        stand.data.attributes['scale_xyz'].data.foreach_get('vector', check.ravel())
        after = np.empty_like(xyz)
        stand.data.vertices.foreach_get('co', after.ravel())
        if (
            not np.array_equal(check, scales)
            or not np.array_equal(scales[~mask], before[~mask])
            or not np.array_equal(xyz, after)
            or np.any(check[mask] <= 0)
        ):
            raise ValueError('Tree root, size or background changed unexpectedly')
        changed.extend(zip(old, height * scales[mask, 2]))
    if not changed:
        raise ValueError('No trees in the calibrated P27 view')
    bpy.context.view_layer.update()
    return dict(
        study='P27 2010, estimated early planting',
        checked=trees,
        modified=len(changed),
        median_upright_height_m=np.median(np.array(changed), axis=0).round(4).tolist(),
    )


def panorama_eye(scene, camera):
    """Render a wide still at the tree-safe offset specified for a named station."""
    import json
    from math import atan2, sin, cos, radians, tan
    from mathutils import Vector
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / 'film' / 'globe' / 'stops.json'
    rows = json.loads(source.read_bytes())
    tag = camera.name.removeprefix('xl_view_')
    matches = [r for v in rows.values() for r in v if r[0] == tag and len(r) == 4 and 'offset_m' in r[3]]
    if len(matches) != 1 or camera.data.sensor_fit != 'HORIZONTAL' or camera.parent:
        raise ValueError('Choose an offset exterior station with its original landscape camera')
    offset = matches[0][3]
    v = Vector(offset['offset_m'])
    fov = offset.get('fov', 80)
    if len(v) != 3 or not np.isfinite(v).all() or not 34 <= fov <= 110:
        raise ValueError('Check the panorama field of view and offset')
    eye = camera.location + v
    aim = Vector(camera['aim']) - eye
    yaw = radians(offset['yaw']) if 'yaw' in offset else atan2(aim.x, aim.y)
    pitch = radians(offset['pitch']) if 'pitch' in offset else atan2(aim.z, aim.xy.length)
    direction = Vector((sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)))
    if aim.xy.length <= 0.01 or camera.get('aspect', 0) < 1:
        raise ValueError('Use a landscape view with a horizontal bearing')
    camera.location = eye
    camera['aim'] = list(eye + aim.length * direction)
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    optics = camera.data
    optics.lens = optics.sensor_width / (2 * tan(radians(fov / 2)))
    optics.shift_x = optics.shift_y = 0
    optics.dof.focus_distance = aim.length
    bpy.context.view_layer.update()
    return dict(station=tag, offset_m=list(offset['offset_m']), fov=fov)


def classroom(scene, source, ev):
    """Use the 2010 roof equipment and cycle stand only for the P27 reconstruction."""
    from math import cos, sin, radians
    from mathutils import Vector
    import winter
    import studio

    measurement = studio.read(source / 'study.json')
    mount = scene.objects['use_xl_hero_teach2']
    if abs(mount.location.z - measurement['base']) > 2e-4 or 'xl_P27Roof' in scene.objects:
        raise ValueError('Check the ground offset and open a fresh campus')
    group = bpy.data.collections.new('XL_Classrooms_2010')
    scene.collection.children.link(group)
    triangles, bikes = studio.install_layers(source, ['P27Roof', 'P27Bicycles'], group, 'xl_P27_')
    if bikes != measurement['rack']['bikes']:
        raise ValueError('Period rack does not match the model')
    winter.sky(scene, camera_glow=4.08)
    altitude, azimuth = map(radians, (48.0, 246.0))
    sun = bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    ray = Vector((cos(altitude) * sin(azimuth), cos(altitude) * cos(azimuth), sin(altitude)))
    sun.rotation_euler = ray.to_track_quat('Z', 'Y').to_euler()
    sun.data.energy = 3.25
    sun.data.angle = radians(31.0)
    sun.data.color = (1.0, 0.971, 0.919)
    scene.view_settings.exposure = -0.41 if ev is None else ev
    scene.node_tree.nodes['AirDepth'].inputs[1].default_value = 2400.0
    scene.node_tree.nodes['Air'].inputs[2].default_value = (0.762, 0.839, 0.948, 1.0)
    return dict(reflectors=len(measurement['reflectors']), bikes=bikes, direct_triangles=triangles)
