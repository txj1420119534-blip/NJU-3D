"""Fit the revised entrance into the complete portable campus.

Moving the podium without also moving the procedural tree belt would leave
three trunks in the lower stairs. All edits occur in an unused output file.
"""

from pathlib import Path

import bpy
from mathutils import Vector, Matrix
import numpy as np

from camera import station
from bays import ORIGIN, TURN, X0, BASE
from rebuild import OUTER, GROUP
from stamp import sha

# Positions are relative to the axis of the fitted entrance. Heights are
# samples of the existing one-metre graded field, minus 55 mm of root depth.
# The row is artistic planting. Do not infer individual tree locations.
MOVES = (
    ('tree_plane_high2', (-7.93, -10.14), (-23.42, -4.07, 1.769)),
    ('tree_plane_high', (-1.19, -10.25), (-16.573, -4.36, 1.766)),
    ('tree_plane_high2', (5.54, -10.48), (-41.8, -4.31, 1.677)),
)


def entry(scene):
    ob = scene.objects['use_' + GROUP]
    group = ob.instance_collection
    if not group or group.name != GROUP:
        raise ValueError('Missing reference to archive')
    offset = (
        Matrix.Translation((*ORIGIN, BASE)) @ Matrix.Rotation(TURN, 4, 'Z') @ Matrix.Translation((X0, 0, 0))
    )
    pose = (
        ob.matrix_world
        @ Matrix.Translation(-group.instance_offset)
        @ group.objects[OUTER].matrix_world
        @ offset
    )
    if (pose.translation - Vector((-45.771, 125.30, 3.629))).length > 0.02:
        raise ValueError('Check archive foundation before adjusting the approach')
    return pose


def plants(scene, origin, move):
    keys = [
        'Boulevard_tree_plane_high',
        'Boulevard_tree_plane_high2',
        'Understorey_shrub_gloss',
        'Understorey_tufts_green',
    ]
    changes = []
    for key in keys:
        ob = scene.objects['xl_array_' + key]
        if ob.library or ob.data.users != 1 or ob.matrix_world != Matrix.Identity(4):
            raise ValueError('Expected unshared point arrays in campus space')
        pts = ob.data.vertices
        coords = np.empty((len(pts), 3), np.float32)
        pts.foreach_get('co', coords.ravel())
        old = coords.copy()
        inv = origin.inverted()
        local = coords @ np.array(inv.to_3x3()).T + inv.translation[:]
        u, v = local[:, 0], local[:, 1]
        hit = (u > -11.91) & (u < 9.55) & (v >= -11.9) & (v < 0.05)
        if move:
            if 'tree_plane' in key:
                for name, (x, y), (a, b, z) in MOVES:
                    if not key.endswith('_' + name):
                        continue
                    matched = np.flatnonzero(hit & (np.hypot(u - x, v - y) < 0.025))
                    if len(matched) != 1:
                        raise ValueError('Tree row changed, review the archive steps')
                    coords[matched[0]] = origin @ Vector((a, b, z - origin.translation.z))
            else:
                # Return ground cover caught in the stairs to the two margins.
                for i in np.flatnonzero(hit):
                    x = -13.65 + 0.61 * np.sin(i) if u[i] < 0 else 10.89 + 0.51 * np.cos(i)
                    z = 1.964 + v[i] * 0.041 + (0.043 if x > 0 else -0.031)
                    coords[i] = origin @ Vector((x, v[i], z - origin.translation.z))
            for i in np.flatnonzero(hit):
                changes.append(
                    dict(array=ob.name, index=int(i), old=old[i].tolist(), new=coords[i].tolist())
                )
            pts.foreach_set('co', coords.ravel())
            ob.data.update()
        elif np.any(hit):
            raise ValueError('Obstruction in the new approach ' + key)
    return changes


TAGS = {'A': 'HuaianEntry', 'F': 'HuaianWalk'}


def cameras(scene, origin, poses):
    previous = (scene.render.resolution_x, scene.render.resolution_y)
    group = bpy.data.collections.new('Huaian · two photo studies')
    scene.collection.children.link(group)
    report = {}
    for code, tag in TAGS.items():
        name = 'xl_view_' + tag
        if scene.objects.get(name):
            raise ValueError('Duplicate camera ' + tag)
        data = bpy.data.cameras.new(name)
        eye = bpy.data.objects.new(name, data)
        group.objects.link(eye)
        row = poses[code]
        station(eye, origin, row, scene, 1000)
        w, h = row['screen'][:2]
        eye['aim'] = list(origin @ Vector((0, 0, 3.64)))
        eye['aspect'] = w / h
        eye['label'] = '淮安楼 · 档案馆' if code == 'A' else '淮安楼 · 门前台阶'
        eye['ev'] = 0.48
        eye['mood'] = 'day'
        data.clip_end = 15500
        data.clip_start = 0.04
        data.dof.focus_distance = (Vector(eye['aim']) - eye.location).length
        report[tag] = list(eye.location)
    scene.render.resolution_x, scene.render.resolution_y = previous
    return report


def markers():
    scene = bpy.data.scenes['NJU · Xianlin / Journey']
    cuts = sorted((m.frame, m.name) for m in scene.timeline_markers)
    if scene.frame_start != 1 or not cuts or cuts[0][0] != 1 or cuts[-1][0] > scene.frame_end:
        raise ValueError('Check the source edit')
    return dict(
        start=scene.frame_start,
        end=scene.frame_end,
        rate=scene.render.fps,
        cut=cuts,
        camera=scene.camera.name,
    )


def camera_frames(scene, poses):
    result = {}
    for k in poses:
        eye = scene.objects['xl_view_' + k]
        data = eye.data
        result[k] = [
            tuple(eye.location),
            tuple(eye.rotation_euler),
            data.lens,
            data.shift_x,
            data.shift_y,
            eye['aspect'],
            eye['mood'],
            eye['label'],
        ]
    return result


def timeline(src, dest, poses, *, teaching=None, museum=None, letters=False):
    before = sha(src)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    bpy.ops.wm.open_mainfile(filepath=str(src), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    mark = markers()
    origin = entry(scene)
    views = cameras(scene, origin, poses)
    edits = plants(scene, origin, True)
    plants(scene, origin, False)
    if teaching is not None:
        module, spec = teaching
        additions, moves = module.install(scene, spec)
        views.update(additions)
        edits.extend(moves)
    approach = None
    if museum is not None:
        module_court, source = museum
        approach = module_court.add(scene, source)
    reliefs = None
    if letters:
        import letter_normals

        reliefs = letter_normals.apply(scene)
        bpy.context.view_layer.update()
        letter_normals.confirm(scene, reliefs)
    framing = camera_frames(scene, views)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(dest), compress=True, copy=True, check_existing=True, relative_remap=False
    )
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False, load_ui=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    plants(scene, entry(scene), False)
    if teaching is not None:
        module.ground(scene, False)
    if museum is not None:
        checked = module_court.audit(scene, source, approach['arrays'])
        if checked != approach['rays']:
            raise ValueError('The museum path changed after reopening')
    if letters:
        letter_normals.confirm(scene, reliefs)
    if mark != markers() or before != sha(src) or framing != camera_frames(scene, views):
        raise ValueError('Check timeline and source')
    for key, xyz in views.items():
        if (scene.objects['xl_view_' + key].location - Vector(xyz)).length > 0.0001:
            raise ValueError('Camera changed ' + key)
    for row in edits:
        p = scene.objects[row['array']].data.vertices[row['index']].co
        if (p - Vector(row['new'])).length > 0.0001:
            raise ValueError('Plant did not retain its location')
    for library in bpy.data.libraries:
        path = Path(bpy.path.abspath(library.filepath)).resolve()
        if (
            not library.filepath.startswith('//')
            or library.is_missing
            or not path.is_relative_to(dest.parent)
        ):
            raise ValueError('Broken path ' + library.name)
    if len(bpy.data.libraries) != 6:
        raise ValueError('Expected six district libraries')
    return dict(
        source_sha256=before,
        sha256=sha(dest),
        cameras=views,
        plants=edits,
        markers=mark,
        museum=approach,
        gate_check=reliefs,
    )
