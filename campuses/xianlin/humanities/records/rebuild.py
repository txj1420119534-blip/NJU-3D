"""Construct Huaian Hall in the original frame. Never modify the supplied .blend file."""

import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
CAMPUS = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(CAMPUS / 'landmarks'))
sys.path.insert(0, str(CAMPUS / 'inscription'))
from kit import Batch
from stamp import check
from bays import BASE, FOOT, ORIGIN, TURN, X0, HALF, WALL, EDGE, CEILING
from finish import Surfaces
from spring import garden
from front import jambs, porch
from structure import roof, apron, skin

GROUP = 'xl_hum_archive'
OUTER = 'xl_archive_w99814421_outer'
LOWER = 'xl_archive_sign'
UPPER = 'xl_archive_sign.001'
LANDING = 'xl_archive_archive_portal'
SLAB = 'xl_archive_w99814421_slabs'
REVIEWED = {OUTER, LOWER, UPPER, LANDING, SLAB}


def datum(scene):
    coll = scene.collection.children[GROUP]
    if set(coll.objects.keys()) != REVIEWED or any(
        x.parent or x.library or x.type != 'MESH' or x.data.users != 1 for x in coll.objects
    ):
        raise ValueError('Unexpected archive collection')
    shell = scene.objects[OUTER].matrix_world.copy()
    if any(
        (scene.objects[key].matrix_world.translation - shell.translation).length > 0.001
        for key in (SLAB, LANDING)
    ):
        raise ValueError('Expected common campus frame')
    offset = (
        Matrix.Translation((*ORIGIN, BASE)) @ Matrix.Rotation(TURN, 4, 'Z') @ Matrix.Translation((X0, 0, 0))
    )
    return shell @ offset


def lettering(ob, key, placement, surfaces):
    # Work relative to the centre of the cap. The bottom of the eaves sign
    # includes the mounting feet and must not be used for optical alignment.
    scale = HALF * 2 / 10.5
    mounted = bool(ob.get('plate_text'))
    top = key == UPPER
    expected = (5.10 if top else 5.97) if mounted else (4.73 if top else 4.74)
    verts = np.array([p.co[:] for p in ob.data.vertices])
    face = verts[verts[:, 2] >= np.max(verts[:, 2]) - 1e-6]
    low, high = np.min(face, axis=0), np.max(face, axis=0)
    mid = 0.5 * (low + high)
    mid[2] = np.max(face[:, 2]) - 0.018
    if abs(float(ob.scale.x) * (high[0] - low[0]) - expected) > 0.002:
        raise ValueError('Unexpected initial sign extent')
    old_scale = Vector(ob.scale)
    ob.scale.x *= scale
    ob.scale.y *= scale
    if top:
        z = CEILING + EDGE + (mid[1] - np.min(verts[:, 1])) * ob.scale.y
        centre = (0.032, -0.204, z)
    else:
        centre = (0.079, WALL - 0.018, 3.749)
    pose = placement @ Matrix.Translation(centre) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    ob.rotation_euler = pose.to_euler()
    ob.location = pose @ Vector(tuple(-a * b for a, b in zip(mid, ob.scale)))
    ob.data.materials[0] = surfaces.surface('nickel')
    return dict(
        centre=list(centre),
        size=[float((high[i] - low[i]) * ob.scale[i]) for i in [0, 1]],
        prior_scale=list(old_scale),
        mounted=mounted,
    )


def replace(scene):
    if scene.get('records_revision'):
        raise ValueError('Use the unmodified geometry as input')
    base = datum(scene)
    look = Surfaces()
    report = {}
    for key in (OUTER, SLAB, LANDING):
        ob = scene.objects[key]
        local = ob.matrix_world.inverted() @ base
        data = Batch(look)
        if key == OUTER:
            jambs(data)
            skin(data)
        elif key == SLAB:
            roof(data)
        else:
            porch(data)
            edge = apron(data)
            garden(data)
            report['toe'] = list(base @ Vector((0, edge, -FOOT)))
        mesh = data.mesh(key)
        mesh.transform(local)
        mesh.update()
        old = ob.data
        name = old.name
        old.name = name + '_previous'
        mesh.name = name
        ob.data = mesh
        # A temporary, unreferenced mesh is lost on file reload. Dispose
        # only of the detached in-memory copy before taking the snapshot.
        if old.users:
            raise ValueError('Shared source mesh after replacement')
        bpy.data.meshes.remove(old, do_unlink=False)
        report[key] = dict(triangles=len(mesh.loop_triangles), min_area=check(mesh))
    for key in (LOWER, UPPER):
        ob = scene.objects[key]
        report[key] = lettering(ob, key, base, look)
    scene['records_revision'] = 1
    bpy.context.view_layer.update()
    return report
