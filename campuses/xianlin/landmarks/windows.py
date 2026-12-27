"""Check coincident vertical glazing in each building group of a saved library.

This optional audit targets broad visible surfaces. It ignores joints, glass
edges, sloping surfaces, rounded parts and intentional room/structure contacts.
Blender supplies evaluated world transforms and the GIS environment supplies
the spatial index. No resources other than the report persist in the workspace.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np


LIMITS = dict(plane_gap_m=.00081, sine_angle=.00055, face_m2=.06, pane_m2=.15,
              width_m=.031, height_m=.03, overlap_m2=.018)


def rectangles(mesh, names):
    """Return upright rectangular quads and their material numbers in mesh space."""
    ids = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', ids)
    v = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', v.ravel())
    start, length, tag = np.empty((3, len(mesh.polygons)), np.int32)
    mesh.polygons.foreach_get('loop_start', start)
    mesh.polygons.foreach_get('loop_total', length)
    mesh.polygons.foreach_get('material_index', tag)
    mask = length == 4
    q = v[ids[start[mask, None]+np.arange(4)]]
    table = np.array([names.setdefault(x.name, len(names)) for x in mesh.materials])
    index = table[tag[mask]]
    # Batch.box stores the bottom edge first. Positive scale and yaw are the
    # only transforms used on wall meshes. Extruded lettering is excluded.
    vertical = ((np.abs(q[:, 0, 2]-q[:, 1, 2]) < .0001) &
                (np.abs(q[:, 2, 2]-q[:, 3, 2]) < .0001) &
                (np.linalg.norm(q[:, 0, :2]-q[:, 3, :2], axis=1) < .0001) &
                (np.linalg.norm(q[:, 1, :2]-q[:, 2, :2], axis=1) < .0001))
    area = np.linalg.norm(q[:, 1, :2]-q[:, 0, :2], axis=1)*np.abs(q[:, 2, 2]-q[:, 0, 2])
    select = vertical & (area > LIMITS['face_m2'])
    return q[select], index[select]


def extract(source, folder):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), load_ui=False, use_scripts=False)
    cache, names, groups = {}, {}, []
    for group in bpy.context.scene.collection.children:
        data, labels = [], []
        for i, obj in enumerate(group.objects):
            labels.append(obj.name)
            if obj.type != 'MESH' or 'label' in obj:
                continue
            if obj.data not in cache:
                cache[obj.data] = rectangles(obj.data, names)
            q, tags = cache[obj.data]
            if len(q):
                mat = np.asarray(obj.matrix_world)
                loc = q[:, :2, :] @ mat[:2, :3].T + mat[:2, 3]
                z = np.sort(q[:, [0, 2], 2]*mat[2, 2]+mat[2, 3])
                data.append(np.column_stack((loc.reshape(-1, 4), z, tags, np.full(len(tags), i))))
        if data:
            np.save(folder/f'{len(groups)}.npy', np.vstack(data).astype(np.float32))
            groups.append([group.name, labels])
    (folder/'source.json').write_text(json.dumps([list(names), groups]))


def scan(faces, tags, labels):
    import shapely as sh

    x, y, u, v, low, high, tag, obj = faces.astype(np.float64).T
    width = np.hypot(u-x, v-y)
    tx, ty = (u-x)/width, (v-y)/width
    pane = np.array(['_glass_' in k for k in tags])[tag.astype(int)] & (
        width*(high-low) > LIMITS['pane_m2'])
    windows = np.flatnonzero(pane)
    tree = sh.STRtree(sh.linestrings(faces[:, :4].reshape(-1, 2, 2)))
    conflicts = []
    eps = LIMITS['plane_gap_m']
    for j in range(0, len(windows), 1536):
        i = windows[j:j+1536]
        batch, b = tree.query(sh.box(np.minimum(x[i], u[i])-eps, np.minimum(y[i], v[i])-eps,
                                     np.maximum(x[i], u[i])+eps, np.maximum(y[i], v[i])+eps))
        a = i[batch]
        candidate = ((~pane[b] | (a < b)) &
                     (np.abs(tx[a]*ty[b]-ty[a]*tx[b]) < LIMITS['sine_angle']) &
                     (np.minimum(high[a], high[b])-np.maximum(low[a], low[b]) > LIMITS['height_m']))
        a, b = a[candidate], b[candidate]
        # In the tangent and normal frame of pane a, b must be coplanar at
        # both ends. Reversed edges and fixtures on the inside are included.
        start = (x[b]-x[a])*tx[a]+(y[b]-y[a])*ty[a]
        end = (u[b]-x[a])*tx[a]+(v[b]-y[a])*ty[a]
        span = np.minimum(np.maximum(start, end), width[a])-np.maximum(np.minimum(start, end), 0.)
        area = span*(np.minimum(high[a], high[b])-np.maximum(low[a], low[b]))
        gap1 = np.abs((x[a]-x[b])*ty[a]-(y[a]-y[b])*tx[a])
        gap2 = np.abs((x[a]-u[b])*ty[a]-(y[a]-v[b])*tx[a])
        gap = np.maximum(gap1, gap2)
        hit = (gap < eps) & (area > LIMITS['overlap_m2']) & (span > LIMITS['width_m'])
        for p, q, ar, d in zip(a[hit], b[hit], area[hit], gap[hit]):
            conflicts.append(dict(glass=labels[int(obj[p])], other=labels[int(obj[q])],
                                  start_m=[x[p], y[p], low[p]], area_m2=ar, gap_m=d))
    return dict(faces=len(faces), panes=len(windows), overlaps=conflicts)


def audit(blender, source, dst):
    if dst.exists():
        raise FileExistsError(dst)
    results = {}
    with TemporaryDirectory(dir=dst.parent, prefix='pane-') as scratch:
        folder = Path(scratch)
        subprocess.run([blender, '-I', Path(__file__).resolve(), '--extract', source, folder], check=True)
        tags, groups = json.loads((folder/'source.json').read_text())
        for i, (group, labels) in enumerate(groups):
            faces = np.load(folder/f'{i}.npy', allow_pickle=False)
            results[group] = scan(faces, tags, labels)
    summary = dict(groups=len(results), faces=sum(g['faces'] for g in results.values()),
                   panes=sum(g['panes'] for g in results.values()),
                   conflicts=sum(len(g['overlaps']) for g in results.values()))
    with dst.open('x') as stream:
        json.dump(dict(summary=summary, limits=LIMITS, groups=results), stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(summary)
    if not summary['panes'] or summary['conflicts']:
        raise ValueError('Review pane inventory and coplanar surfaces')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--extract']:
        extract(*map(Path, sys.argv[2:]))
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument('source', type=Path)
        cli.add_argument('report', type=Path)
        cli.add_argument('--blender-python', type=Path, default=Path('.venv-bpy/bin/python'))
        opt = cli.parse_args()
        audit(opt.blender_python, opt.source, opt.report)
