"""Seat the teaching study in the linked campus. No edits to the original point counts."""

from math import cos, sin
import sys

import bpy
from mathutils import Vector, Matrix
import numpy as np

from cast import XL
from court_axis import ANCHOR, ANGLE, DESIGN, GRADE, GROUP, NAME

sys.path.insert(0, str(XL / 'campus'))
import studio


def ground(scene, edit):
    # Preserve the whole avenue planting. Only the low ground layer enters
    # the paved threshold. Heights follow 1 m terrain at the two margins.
    result = []
    rot = np.array([[cos(ANGLE), sin(ANGLE)], [-sin(ANGLE), cos(ANGLE)]])
    for key in ('grass_shade', 'grass_sward', 'tufts_green'):
        ob = scene.objects['xl_array_Understorey_' + key]
        if ob.library or ob.data.users != 1 or ob.matrix_world != Matrix.Identity(4):
            raise ValueError('Unexpected understorey frame')
        pts = ob.data.vertices
        values = np.empty((len(pts), 3), np.float32)
        pts.foreach_get('co', values.ravel())
        u, v = ((values[:, :2] - ANCHOR) @ rot.T).T
        ids = np.flatnonzero(
            (u > 11.03) & (u < 49.38) & (v > 73.96) & (v < 114.39) & ((v > 82.31) | (u > 37.85))
        )
        if len(ids) and not edit:
            raise ValueError('Planting still intrudes on steps')
        for i in ids:
            old = values[i].tolist()
            px = 49.703 + 0.175 * np.sin(i)
            py = v[i]
            z = np.interp(
                py,
                [74, 78, 82, 86, 93, 100, 104, 108, 110, 112, 115],
                [0.10, 0.14, 0.18, 0.23, 0.3, 0.37, 0.42, 0.46, 0.47, 0.49, 0.51],
            )
            if u[i] < 37:
                # Return a tuft at the northern edge to its neighbouring bed.
                px, py, z = u[i], 115.03 + 0.14 * np.cos(i), 0.425
            values[i, :2] = np.array((px, py)) @ rot + ANCHOR
            values[i, 2] = z - 1.422
            result.append(dict(array=ob.name, index=int(i), old=old, new=values[i].tolist()))
        if edit:
            pts.foreach_set('co', values.ravel())
            ob.data.update()
    return result


def install(scene, spec):
    station = scene.objects['use_' + GROUP]
    original = station.instance_collection
    position = station.matrix_world.translation
    if (
        not original
        or NAME not in original.objects
        or original.instance_offset.length > 1e-6
        or (position - Vector((0.0, 0.0, -1.41))).length > 0.002
        or not original.library
    ):
        raise ValueError('Verify the classroom mount')
    if (
        tuple(spec['design_m']) != DESIGN
        or spec['foundation_m'] != GRADE
        or set(spec['cameras']) != {'Sishan', 'SishanWalk'}
    ):
        raise ValueError('Check hall calibration and heights')
    group = bpy.data.collections.new('Sishan · steps and passage')
    scene.collection.children.link(group)
    poses = {}
    for name, capture in spec['cameras'].items():
        row = dict(capture)
        for key in ('eye', 'aim'):
            row[key] = list(Vector(row[key]) + position)
        if scene.objects.get('xl_view_' + name):
            raise ValueError('Existing study ' + name)
        evening = name == 'Sishan'
        cam = studio.camera(
            group,
            name,
            **row,
            label='思善堂 · 九级台阶' if evening else '思善堂 · 架空层',
            mood='dusk' if evening else 'day',
            ev=1.06 if evening else 0.50,
        )
        poses[name] = list(cam.location)
    changes = ground(scene, True)
    if len(changes) != 23:
        raise ValueError(('Check changed groundcover', len(changes)))
    ground(scene, False)
    return poses, changes
