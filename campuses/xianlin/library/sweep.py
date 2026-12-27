"""Reopen a standalone library. Recheck body sections and camera cone each frame."""
import argparse
import json
from math import sin, cos
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan import AZ

NEAR = .045  # The campus film camera uses a 45 mm near clip.
UP = Vector((0., 0., 1.))
BODY = ((-1.265, .2), (-.96, .25), (-.7, .25), (-.43, .3),
        (-.13, .28), (.03, .18), (.36, .15))


class MeshIndex:
    """One spatial tree per shared static mesh, with a world bounding box per instance."""
    def __init__(self):
        dep = bpy.context.evaluated_depsgraph_get()
        trees = {}
        boxes = []
        self.items = []
        for ob in bpy.data.collections['XL_Library'].all_objects:
            if ob.type != 'MESH' or ob.modifiers:
                raise ValueError('Check requires an evaluated static mesh: '+ob.name)
            if ob.data not in trees:
                trees[ob.data] = BVHTree.FromObject(ob, dep)
            inv = ob.matrix_world.inverted()
            self.items.append((trees[ob.data], inv, inv.to_3x3(), ob.name))
            boxes.append([ob.matrix_world @ Vector(p) for p in ob.bound_box])
        self.low = np.amin(boxes, axis=1) - .0001
        self.high = np.amax(boxes, axis=1) + .0001
        self.count = 0

    def depth(self, p, direction):
        """Return the first hit as a fraction of the directed line segment."""
        self.count += 1
        line = np.array((p, p+direction))
        inside = ((self.low <= line.max(axis=0)) & (self.high >= line.min(axis=0))).all(axis=1)
        winner = None
        scale = 1.
        for i in np.flatnonzero(inside):
            tree, inverse, linear, name = self.items[i]
            ray = linear @ direction
            distance = tree.ray_cast(inverse @ p, ray, ray.length*scale)[3]
            if distance is not None:
                scale = distance/ray.length
                winner = name
        return scale, winner


def inspect(path, index):
    track = json.loads(path.read_text())
    if track['aspect'] != [16,9] or track['sensor_mm'] != 36:
        raise ValueError('Expected 36 mm horizontal sensor and 16:9 aspect')
    count = len(track['frames'])
    if count != track['seconds'] * track['fps'] or count == 0:
        raise ValueError('Incomplete camera trajectory')
    first = index.count
    nearest, heights, conflicts = [], [], []
    for number, f in enumerate(track['frames'], 1):
        if f['frame'] != number or f['lens'] <= 0:
            raise ValueError('Invalid camera sample')
        eye = Vector(f['eye'])
        look = (Vector(f['aim'])-eye).normalized()
        right = look.cross(UP).normalized()
        up = right.cross(look)
        i = f['frame']
        for z, w in BODY:
            _, name = index.depth(eye+UP*z-right*w, right*(2*w))
            if name:
                conflicts.append((i, 'width', z, name))
        for u in (-1,0,1):
            for v in (-1,0,1):
                d = look + (right*u+up*(9/16*v)) * (18/f['lens'])
                t, name = index.depth(eye, d*3)
                if name:
                    nearest.append((3*t, i, u, v, name))
                    if 3*t < NEAR:
                        conflicts.append((i, 'clip', u, v, name))
            # The plaza before the first riser belongs to the campus assembly.
            if eye.y*cos(AZ)-eye.x*sin(AZ) >= -37.25:
                t, name = index.depth(eye+right*(u*.187), -UP*1.95)
                if not name or abs(1.95*t - 1.649) > .23:
                    conflicts.append((i, 'support', u, name))
                else:
                    heights.append((1.95*t, i, u, name))
    return dict(frames=count, rays=index.count-first,
                conflicts=conflicts, nearest_9=sorted(nearest)[:5],
                height=[min(heights), max(heights)] if heights else None)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('folder', type=Path)
    args.add_argument('report', type=Path)
    opts = args.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str((opts.folder/'library.blend').resolve()),
                             load_ui=False, use_scripts=False)
    index = MeshIndex()
    results = {k: inspect(opts.folder/(k+'.json'), index) for k in ('walk', 'service')}
    with opts.report.open('x') as f:
        json.dump(results, f, indent=2)
    if any(r['conflicts'] or not r['height'] for r in results.values()):
        raise ValueError('Check collisions in '+str(opts.report))
