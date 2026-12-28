"""Add the west approach to both Blender scenes in the optional portable fork."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'campus')]
import footfall
import render_court
from studio import node_instance
from venue import plate


def stamp(values):
    return hashlib.sha256(values.tobytes()).hexdigest()


def index(pts, grade):
    X, Y = pts[:, :2].T.astype(float)
    u = footfall.C * (X - footfall.X) + footfall.S * (Y - footfall.Y)
    v = footfall.C * (Y - footfall.Y) - footfall.S * (X - footfall.X)
    y, lo, east, _, _ = np.asarray(grade).T
    return (
        (v > y[0])
        & (v < y[-1])
        & (u > np.interp(v, y, lo) - 0.21)
        & (
            (u < np.interp(v, y, east) + 0.63)
            | ((v > -30.51) & (v < 37.04) & (u < -98.88))
            | ((v > -30.51) & (v < -16.2) & (u < -71.14))
        )
    )


def audit(scene, source, report):
    doc = json.loads((source / 'court.json').read_text())
    if len(doc['grade']) != 397:
        raise ValueError('Check layout')
    for test in (scene, bpy.data.scenes['NJU · Xianlin / Journey']):
        obj = test.objects['xl_XingyunApproach']
        if obj.hide_render or obj.hide_viewport or len(obj.data.polygons) != doc['geometry']['triangles']:
            raise ValueError('Approach missing')
        for tag, row in report.items():
            old = test.objects[tag]
            pts = plate(old)
            keep = ~index(pts, doc['grade'])
            if row['prior'] != stamp(pts) or not (old.hide_render and old.hide_viewport):
                raise ValueError('First array changed ' + tag)
            if row['copy']:
                new = test.objects[row['copy']]
                if (
                    new.hide_render
                    or new.hide_viewport
                    or not np.array_equal(pts[keep], plate(new))
                    or new['species'] != old['species']
                ):
                    raise ValueError('Unexpected change outside the approach ' + tag)
    return footfall.check(scene)


def add(scene, folder):
    if 'xl_XingyunApproach' in scene.objects:
        raise ValueError('Already installed')
    grade = json.loads((folder / 'court.json').read_text())['grade']
    layer = bpy.data.collections.new('Xingyun · the west steps and art museum')
    scene.collection.children.link(layer)
    bpy.data.scenes['NJU · Xianlin / Journey'].collection.children.link(layer)
    layer.objects.link(render_court.mesh(folder))
    arrays = {}
    for ob in list(scene.objects):
        if ob.type != 'MESH' or not ob.name.startswith('xl_array_'):
            continue
        tag = ob.get('species', '')
        if not tag.startswith(('xl_tree_', 'xl_shrub', 'xl_tufts', 'xl_avenue_lamp')):
            continue
        pts = plate(ob)
        hit = index(pts, grade)
        if not np.any(hit):
            continue
        if ob.hide_render or ob.hide_viewport or ob.matrix_world != Matrix.Identity(4) or ob.library:
            raise ValueError('Check stand ownership ' + ob.name)
        item = None
        if not np.all(hit):
            n = node_instance('steps_' + ob.name, bpy.data.objects[tag], pts[~hit], layer)
            item = n.name
        arrays[ob.name] = dict(prior=stamp(pts), copy=item, excluded=int(hit.sum()), species=tag)
        ob.hide_render = True
        ob.hide_viewport = True
    trees = sum(t['excluded'] for t in arrays.values() if t['species'].startswith('xl_tree_'))
    if not 8 <= trees <= 19:
        raise ValueError(('Unexpected tree row', trees))
    rays = audit(scene, folder, arrays)
    return dict(arrays=arrays, tree_count=trees, rays=rays)
