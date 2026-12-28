"""Resolve mounts and cameras against a reopened portable Blender scene."""

import argparse
from collections import Counter
from math import isfinite
import csv
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import xianlin_views as views


def read(path):
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(rows, path):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        table = csv.DictWriter(f, fieldnames=list(rows[0]))
        table.writeheader()
        for record in rows:
            for value in record.values():
                if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
                    # Allow numeric negative local coordinates, never formulas.
                    float(value)
            table.writerow(record)


def properties(ob):
    centre = ob.matrix_world.translation
    rotation = ob.matrix_world.to_3x3()
    right, up, back = (v.normalized() for v in rotation.col)
    forward = -back
    tilt = ob.data
    if (
        tilt.type != 'PERSP'
        or tilt.sensor_fit != 'HORIZONTAL'
        or (right.cross(up) - back).length > 0.000001
        or abs(right.dot(up)) > 0.000001
        or ob.parent
        or ob.constraints
        or (ob.location - centre).length > 0.00001
    ):
        raise ValueError(ob.name)
    a = views.aspect(ob)
    p = dict(
        lens_mm=round(tilt.lens, 8),
        sensor_mm=round(tilt.sensor_width, 8),
        clip_near_m=round(tilt.clip_start, 7),
        clip_far_m=round(tilt.clip_end, 7),
        aspect=round(a, 9),
        shift_x=round(tilt.shift_x, 9),
        shift_y=round(tilt.shift_y, 9),
        mood=ob.get('mood', ''),
    )
    for attr, vec in (('eye', centre), ('look', forward), ('right', right), ('up', up)):
        for axis, n in zip('xyz', vec):
            p[attr + '_' + axis] = round(n, 10)
    return p


def project_test(scene, table, width=4096):
    """Round-trip eye and optical axes of all fixed cameras through the CSV.
    The reference uses Blender's own projection against three depths at each
    of nine image coordinates, independently of the intrinsics formulas.
    """
    graph = bpy.context.evaluated_depsgraph_get()
    worst, count = 0.0, 0
    for row in table:
        ob = scene.objects['xl_view_' + row['key']]
        h = round(width / float(row['aspect']))
        native = ob.calc_matrix_camera(graph, x=width, y=h)
        m = ob.matrix_world

        def vec(tag):
            return [float(row[tag + '_' + a]) for a in 'xyz']

        eye, look, right, up = map(vec, ('eye', 'look', 'right', 'up'))
        fx = width * float(row['lens_mm']) / float(row['sensor_mm'])
        cx = 0.5 * width - width * float(row['shift_x'])
        cy = 0.5 * h + width * float(row['shift_y'])
        for x in (-0.8, 0.0, 0.8):
            for y in (-0.8, 0.0, 0.8):
                for d in (0.9, 15.0, 135.0):
                    v = Vector((x * d / native[0][0], y * d / native[1][1], -d, 1.0))
                    ndc = native @ v
                    u = width * 0.5 * (1 + ndc.x / ndc.w)
                    t = h * 0.5 * (1 - ndc.y / ndc.w)
                    # Use double precision to avoid catastrophic cancellation
                    # between a short ray and the kilometre-scale translation.
                    delta = [sum(m[i][j] * v[j] for j in range(4)) - eye[i] for i in range(3)]

                    def value(col):
                        return sum(a * b for a, b in zip(col, delta))

                    f = fx / value(look)
                    errors = (abs(u - (cx + f * value(right))), abs(t - (cy - f * value(up))))
                    if not all(isfinite(e) and e < 0.01 for e in errors):
                        raise ValueError(('Projection changed', row['key'], errors))
                    worst = max(worst, *errors)
                    count += 1
    print(
        'Reprojected', count, 'rays at width', width, 'max component error px', round(worst, 7), flush=True
    )


def resolve(scene, table, root):
    owners = Counter()
    candidates = {}
    for row in table:
        ob = scene.objects.get(row['mount'])
        coll = row['collection']
        if ob is None or ob.hide_render or ob.hide_viewport:
            raise ValueError(('Missing visible mount', row['ref'], row['mount']))
        src = ob.instance_collection
        if coll:
            if ob.instance_type != 'COLLECTION' or src is None or src.name != coll or not src.library:
                raise ValueError(('Collection mismatch', ob.name))
            if coll not in candidates:
                meshes = [q for q in src.all_objects if q.type == 'MESH' and not q.hide_render]
                candidates[coll] = ({q.data.name for q in meshes}, len(meshes))
            names, count = candidates[coll]
            if not count:
                raise ValueError('Empty instance ' + coll)
            lib = Path(bpy.path.abspath(src.library.filepath, library=src.library.parent)).resolve()
            relative = lib.relative_to(root).as_posix()
            if not relative.startswith('Libraries/') or not lib.is_file():
                raise ValueError(('Broken link', relative))
        elif ob.type == 'MESH' and not ob.library:
            names = {ob.data.name}
            relative = 'Xianlin.blend'
        else:
            raise ValueError(('Expected direct mesh', ob.name))
        # A revised source may have renamed the roof mesh since the orthophoto.
        # The main selection stays attached to the collection instance.
        witness = row['nadir_mesh']
        yield dict(row, source=relative, has_nadir_mesh=int(witness in names))
        owners[relative] += 1
    print('Places by file', dict(sorted(owners.items())), flush=True)


def produce(campus, table, output, verify, scouts=(), walks=()):
    root = campus.resolve(strict=True)
    if output.exists():
        raise FileExistsError(output)
    bpy.ops.wm.open_mainfile(filepath=str(root / 'Xianlin.blend'), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    if not views.primary(scene):
        raise ValueError('Open the Xianlin main scene')
    bpy.context.view_layer.update()
    locations = list(resolve(scene, read(table), root))
    print(
        'Updated since the nadir check',
        [p['ref'] for p in locations if not p['has_nadir_mesh']],
        flush=True,
    )
    album = {x['key']: x['title'] for x in read(HERE.parent / 'album.csv')}
    cameras = []
    for ob in sorted(scene.objects, key=lambda x: x.name.casefold()):
        if ob.type == 'CAMERA' and ob.name.startswith('xl_view_'):
            key = ob.name[8:]
            title = album.get(key) or ob.get('label') or key
            cameras.append(dict(key=key, title=title, area=views.area(key), **properties(ob)))
    print('Views', len(cameras), flush=True)
    output.mkdir(parents=True)
    save(locations, output / 'Places.csv')
    save(cameras, output / 'Views.csv')
    if verify or scouts or walks:
        project_test(scene, read(output / 'Views.csv'))
        views.register()
        try:
            tests(scene, output)
            if scouts:
                verify_scouts(scene, scouts)
            if walks:
                verify_walks(scene, walks)
        finally:
            views.unregister()


def verify_viewports(context, scene):
    """Use a real background View3D area. The opened test copy is never saved."""
    book = context.window_manager.nju_xianlin
    window = context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    space = area.spaces.active
    rv = space.region_3d
    with context.temp_override(window=window, area=area, region=region):
        initial = (scene.camera, scene.render.resolution_y)
        for row in book.places:
            views.aim(space, row, scene.objects[row.target])
            if rv.view_perspective != 'PERSP' or (rv.view_location - Vector(row.focus)).length > 0.001:
                raise ValueError(row.target)
        book.find = 'r2534287'
        if views.current(context).ident != 'w552943475':
            raise ValueError('Second map ID')
        book.find = '不在仙林校区的地点'
        if views.current(context) or bpy.ops.xianlin.aim.poll() or bpy.ops.xianlin.use.poll():
            raise ValueError('Hidden query still actionable')
        for key in ('杜厦', 'w881594556', 'r14737621', '南门'):
            book.find = key
            item = views.current(context)
            if not item or not views.matches(item, key):
                raise ValueError(key)
            if bpy.ops.xianlin.aim() != {'FINISHED'} or bpy.ops.xianlin.use() != {'FINISHED'}:
                raise ValueError('Place selection')
            if context.view_layer.objects.active.name != item.target:
                raise ValueError(key)
        book.find = ''
        book.mode = 'VIEW'
        for row in book.cameras:
            ob = scene.objects[row.target]
            views.aim(space, row, ob)
            if rv.view_perspective != 'CAMERA' or space.camera != ob:
                raise ValueError(row.ident)
        if (scene.camera, scene.render.resolution_y) != initial:
            raise ValueError('Preview changed output')
        for key in ('du_scroll', 'inscription', 'XL_03', 'L10'):
            book.find = key
            ob = scene.objects[views.current(context).target]
            if bpy.ops.xianlin.aim() != {'FINISHED'} or bpy.ops.xianlin.use() != {'FINISHED'}:
                raise ValueError('Camera selection')
            if (
                scene.camera != ob
                or abs(scene.render.resolution_x / views.aspect(ob) - scene.render.resolution_y) > 0.50001
            ):
                raise ValueError(key)
        for row in book.cameras:
            ob = scene.objects[row.target]
            views.frame(scene, ob)
            if scene.camera != ob or scene.render.resolution_y != round(
                scene.render.resolution_x / views.aspect(ob)
            ):
                raise ValueError(row.ident)
    for candidate in bpy.data.scenes:
        if 'Journey' in candidate.name and views.primary(candidate):
            raise ValueError('Timeline exposed for editing')


def verify_scouts(scene, files):
    """Compare miniature pinhole rays with Blender's evaluated camera.

    A camera file uses the WebGL canvas resolution. Do not reuse the fixed
    camera CSV or its sampling grid, in particular for vertical frames.
    """
    from bpy_extras.object_utils import world_to_camera_view
    from math import radians, tan, hypot
    import json

    worst = 0.0
    count = 0
    for path in files:
        previous = scene.camera
        if bpy.ops.xianlin.import_frame(filepath=str(path.resolve(strict=True))) != {'FINISHED'}:
            raise ValueError('Could not import camera')
        bpy.context.view_layer.update()
        cam = scene.camera
        if not cam or cam == previous or not cam.name.startswith('XL_Scout'):
            raise ValueError('Expected one independent camera')
        source = json.loads(path.read_text(encoding='utf-8-sig'))
        w, h = source['pixels']
        r = scene.render
        if (r.resolution_x, r.resolution_y, r.resolution_percentage) != (w, h, 100):
            raise ValueError('Camera resolution changed')
        if (
            cam['source_glb'] != source['model']
            or (Vector(cam['sun_direction']) - Vector(source['sun'])).length > 1e-5
        ):
            raise ValueError('Camera provenance changed')
        slope = tan(radians(source['fov_y_deg']) / 2)
        near, far = source['near_m'], source['far_m']
        for x in (-0.96, 0.0, 0.96):
            for y in (-0.96, 0.0, 0.96):
                for distance in (max(6.0, near * 1.15), max(120.0, near * 1.7), far * 0.89):
                    p = Vector(
                        tuple(
                            source['eye'][k]
                            + distance
                            * (
                                source['front'][k]
                                + slope * (x * w / h * source['right'][k] + y * source['up'][k])
                            )
                            for k in range(3)
                        )
                    )
                    q = world_to_camera_view(scene, cam, p)
                    error = hypot(w * (q.x - (1 + x) * 0.5), h * (q.y - (1 + y) * 0.5))
                    if not error < 0.05 or not abs(distance - q.z) < 0.01:
                        raise ValueError(('Scout projection changed', path.name, error, q.z))
                    worst = max(worst, error)
                    count += 1
    print('Checked', len(files), 'scouts,', count, 'rays, max radial error px', round(worst, 8), flush=True)


def verify_walks(scene, files):
    """Check native keyframes and evaluated endpoint poses in the open assembly."""
    import json
    import math
    import numpy as np

    fps = scene.render.fps / scene.render.fps_base
    max_d = max_spin = max_xy = max_z = 0.0
    frames = 0
    for path in files:
        previous = scene.camera
        if bpy.ops.xianlin.import_walk(filepath=str(path.resolve(strict=True)), speed=1.42) != {'FINISHED'}:
            raise ValueError('Could not import route')
        cam = scene.camera
        source = json.loads(path.read_text(encoding='utf-8-sig'))
        w, h = source['pixels']
        r = scene.render
        if (
            not cam
            or cam == previous
            or not cam.name.startswith('XL_Walk')
            or cam['source_glb'] != source['model']
        ):
            raise ValueError('Expected one independent animated camera')
        if (r.resolution_x, r.resolution_y, r.resolution_percentage) != (w, h, 100) or abs(
            18.0 / cam.data.lens - math.tan(math.radians(source['fov_y_deg'] / 2)) * w / h
        ) > 1e-5:
            raise ValueError('Walk lens or image dimensions changed')
        n = scene.frame_end
        frames += n
        pairs = {}
        for fc in cam.animation_data.action.fcurves:
            keys = fc.keyframe_points
            buf = np.empty(n * 2, dtype='f')
            keys.foreach_get('co', buf)
            if not np.array_equal(buf[::2], np.arange(1, n + 1)) or keys[0].interpolation != 'LINEAR':
                raise ValueError('Incomplete camera motion')
            pairs[fc.data_path, fc.array_index] = buf[1::2].astype(float)
        x, y, z = [pairs['location', i] for i in (0, 1, 2)]
        dx, dy = np.diff(x), np.diff(y)
        ds = np.hypot(dx, dy)
        max_d = max(max_d, ds.max() * fps)
        max_spin = max(max_spin, np.abs(np.diff(pairs['rotation_euler', 2])).max() * fps * 180 / math.pi)
        last = cam['last_moving_frame']
        src = np.array(source['floor'])
        arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(src[:, :2], axis=0), axis=1))]
        accel = min(0.68, arc[-1] / float(cam['speed_mps']))
        duration = arc[-1] / float(cam['speed_mps']) + accel
        travel = np.linspace(0, duration, last)
        climb = np.where(travel < accel, 0.5 * travel**2 / accel, travel - 0.5 * accel)
        finish = arc[-1] - 0.5 * (duration - travel) ** 2 / accel * float(cam['speed_mps'])
        query = np.where(travel > duration - accel, finish, climb * float(cam['speed_mps']))
        plan = np.column_stack([np.interp(query, arc, c) for c in src.T])
        max_xy = max(max_xy, np.hypot(plan[:, 0] - x[:last], plan[:, 1] - y[:last]).max())
        max_z = max(max_z, np.abs(plan[:, 2] + 1.64 - z[:last]).max())
        for frame, entry in ((1, src[0]), (n, src[-1])):
            scene.frame_set(frame)
            pose = cam.matrix_world
            if (pose.translation - Vector(entry) - Vector((0, 0, 1.64))).length > 0.0003:
                raise ValueError('Unexpected endpoint coordinates')
        if source['target'] is not None:
            az, tilt = map(math.radians, source['target'])
            goal = Vector((math.sin(az) * math.cos(tilt), math.cos(az) * math.cos(tilt), -math.sin(tilt)))
            if (pose.to_3x3() @ Vector((0, 0, -1)) - goal).length > 0.00001:
                raise ValueError('Unexpected final camera direction')
    values = dict(steps=frames, xy_mm=max_xy * 1000, z_m=max_z, peak_mps=max_d, peak_deg_sec=max_spin)
    print('Checked', len(files), 'walks', {k: round(float(v), 7) for k, v in values.items()}, flush=True)
    if not (max_d < 1.44 and max_spin < 95 and max_xy < 0.0003 and max_z < 0.0501):
        raise ValueError('Walk drifted from ground plan or animation limits')


def tests(scene, output):
    manager = bpy.context.window_manager
    n, m = views.populate(manager, scene, output)
    if n != 159 or m != len(
        [o for o in scene.objects if o.name.startswith('xl_view_') and o.type == 'CAMERA']
    ):
        raise ValueError((n, m))
    verify_viewports(bpy.context, scene)
    print('Verified registered sidebar', n, m, flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('campus', 'table', 'output'):
        p.add_argument(name, type=Path)
    p.add_argument('--verify', action='store_true')
    p.add_argument(
        '--scouts', type=Path, nargs='+', help='Also verify the camera JSON files saved from the miniature'
    )
    p.add_argument(
        '--walks', type=Path, nargs='+', help='Also verify native camera animations from the miniature'
    )
    produce(**vars(p.parse_args(args)))
