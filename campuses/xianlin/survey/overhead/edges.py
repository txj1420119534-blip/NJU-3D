"""Independent, double-precision check of vertical-ray misses against ground triangles."""

from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'film/miniature'))
from cache import stage, digest


def data(movie, meta, cells):
    """Find the closest projected ground triangle, without inventing a Z value.

    Distances are to the actual emitted triangle mesh, not to map source lines.
    If a pixel sits on a shared edge the distance is exactly zero. A very narrow
    opening between materials reports a positive distance; the raster stays void.
    """
    empty = dict(count=0, touching=0, over_1cm=0, rows=[])
    if not cells:
        return empty
    if movie is None:
        raise ValueError('Supply --movie for an independent check of no-hit cells')
    if digest(movie / 'scene/cache/stage.xl') != meta['inputs'][1]:
        raise ValueError('Different geometry in edge inspection')
    header, meshes = stage(movie, 1)
    if header['prototype_names'] != meta['names']:
        raise ValueError('Different mesh bindings')
    if len(cells) > 30000:
        raise ValueError('Too many voids. Check the terrain extent first.')
    v, u = np.array(cells, dtype='i').T
    xy = np.column_stack(
        (meta['bounds'][0] + (u + 0.5) / meta['ppm'], meta['bounds'][3] - (v + 0.5) / meta['ppm'])
    )
    best = np.full(len(xy), np.inf)
    near = [''] * len(xy)
    for m in meshes:
        if not m['name'].startswith('xl_Ground_') or not len(m['tx']):
            continue
        if len(m['tx']) != 1 or m['moving']:
            raise ValueError('Nonstatic ground tile')
        transform = m['tx'][0].astype('f8')
        points = (m['v'] @ transform[:2, :3].T) + transform[:2, 3]
        sel = np.flatnonzero(np.all((xy >= points.min(0) - 1) & (xy <= points.max(0) + 1), axis=1))
        if not sel.size:
            continue
        faces = points[m['f']]
        # Exclude vertical edge skirts, which have no projected footprint.
        a, b, c = faces.transpose(1, 0, 2)
        u0, v0 = (b - a).T
        u1, v1 = (c - a).T
        visible = faces[np.abs(u0 * v1 - v0 * u1) > 1.0e-14]
        if not len(visible):
            continue
        index = sh.STRtree(sh.polygons(visible))
        ids, dist = index.query_nearest(sh.points(xy[sel]), all_matches=False, return_distance=True)
        for i, r in zip(sel[ids[0]], dist):
            if r < best[i]:
                best[i] = r
                near[i] = m['name']
    data = []
    for k, (i, j) in enumerate(cells):
        data.append(
            dict(
                row=i,
                col=j,
                x_m=float(xy[k, 0]),
                y_m=float(xy[k, 1]),
                nearest_ground_mm=round(float(best[k]) * 1e3, 6) if np.isfinite(best[k]) else None,
                mesh=near[k],
            )
        )
    return dict(
        count=len(cells), touching=int(np.sum(best < 1.0e-9)), over_1cm=int(np.sum(best > 0.01)), rows=data
    )
