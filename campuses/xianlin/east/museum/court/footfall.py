"""Cast sole-height rays to the museum door and each step of the west stair."""

import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import mass
from math import cos, sin

X, Y = mass.ANCHOR
C, S = cos(mass.YAW), sin(mass.YAW)


def xy(u, v):
    return X + C * u - S * v, Y + S * u + C * v


def meshcheck(model, studio):
    ob = studio.objects['xl_XingyunApproach']
    if ob.matrix_world != Matrix.Identity(4):
        raise ValueError('The apron already uses campus coordinates')
    obj = bpy.data.objects['xl_conference_conference']
    m = studio.objects['use_xl_hero_conference']
    if (
        obj not in list(m.instance_collection.objects)
        or m.location.xy.length > 0.0001
        or abs(m.location.z - mass.PAD) > 0.0001
    ):
        raise ValueError('Check conference anchor')
    # The second tree uses absolute XY and a local 0 m datum. Both bounds
    # are checked after reopening the saved scene.
    bank = BVHTree.FromObject(ob, model)
    side = BVHTree.FromObject(obj, model)

    def hits(u, v, z):
        x, y = xy(u, v)
        values = []
        for tree, datum in [(bank, mass.PAD), (side, 0.0)]:
            q = tree.ray_cast((x, y, z + datum), (0.0, 0.0, -1.0), 4.0)
            if q[0] is not None and q[1].z > 0.9:
                values.append(q[0].z - datum)
        if not values:
            raise ValueError(('No supporting surface', u, v, z))
        return max(values)

    def strip(a, b, h, v):
        gap = (b - a) / int(np.ceil((b - a) / 0.020))
        x = np.arange(a, b + 0.1 * gap, gap)
        profile = np.array([hits(t, v, h(t)) for t in x])
        return x, profile

    report = {'approach': [], 'stairs': []}
    for v in (-25.82, -23.94, -21.58):
        x, p = strip(-112.0, -71.44, lambda t: 1.4, v)
        step = float(np.max(abs(np.diff(p))))
        med = float(np.median(p[(x >= -79) & (x <= -72)]))
        if step > 0.067 or abs(med - 0.04) > 0.012:
            raise ValueError(('Check door', v, step, med, x[np.argmax(abs(np.diff(p)))]))
        report['approach'].append(dict(v=v, rays=len(p), largest_change_m=step, threshold_m=med))
    for v in (-12.071, -2.573, 11.374, 24.751):
        x, p = strip(-111.0, -76.742, lambda u: max(0.0, (u + 99.0) / 0.51 * 0.16) + 1.6, v)
        steps = x[1:][np.diff(p) > 0.072]
        if len(steps) != 34 or np.min(np.diff(p)) < -0.08 or abs(p[-1] - mass.RISE) > 0.01:
            raise ValueError(('Check course', v, len(steps), p[-1], np.round(steps, 3).tolist()))
        report['stairs'].append(
            dict(
                v=v,
                rays=len(p),
                risers=len(steps),
                head_m=float(p[-1]),
                run_m=float(steps[-1] - steps[0]),
                first=float(steps[0]),
            )
        )
    return report


def check(scene):
    bpy.context.view_layer.update()
    return meshcheck(bpy.context.evaluated_depsgraph_get(), scene)


if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    import render_court

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    tag = 'xl_hero_conference'
    with bpy.data.libraries.load(str(Path(sys.argv[1]).resolve()), link=False) as (src, dest):
        dest.collections = [tag]
    body = bpy.data.objects.new('use_' + tag, None)
    body.instance_type = 'COLLECTION'
    body.instance_collection = dest.collections[0]
    body.location.z = mass.PAD
    scene.collection.objects.link(body)
    scene.collection.objects.link(render_court.mesh(Path(sys.argv[2])))
    print(json.dumps(check(scene), indent=2))
