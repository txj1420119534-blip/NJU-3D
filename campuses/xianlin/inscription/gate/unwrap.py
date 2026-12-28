"""A continuous chart for the South Gate hammer dressing and incised walls.

Use positive mean-value coordinates (Floater, 2003). The rectangular rim
is fixed. Preserve the metric of the uncut stone in the face plane. Include
the actual depth of the incision when building the weights on a side wall.
"""

import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transfer


def unfold(p, f):
    # Isolate the smooth front, with its four outer boundary loops. Every
    # character, including the counters, shares this chart with the stone.
    n = len(p)
    a, b = f.ravel().astype('int64'), f[:, [1, 2, 0]].ravel().astype('int64')
    pairs, counts = np.unique(np.minimum(a, b) * n + np.maximum(a, b), return_counts=True)
    rim = pairs[counts == 1]
    boundary = np.unique(np.r_[rim // n, rim % n])
    core = np.setdiff1d(np.unique(f), boundary)
    if counts.max() > 2 or len(rim) != len(boundary):
        raise ValueError('Check disk topology')
    start = p[:, [0, 2]].copy()
    points = p[f]
    normal = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    ny = -normal[:, 1] / np.linalg.norm(normal, axis=1)
    wall = np.abs(ny) < 0.001
    if not np.all(wall | (ny > 0.1)) or not wall.any():
        raise ValueError('Review the relief, slope and pocket depth')
    points[~wall, :, 1] = 0
    # Only three directed lengths per triangle. The tangent half-angle
    # form works even for an obtuse triangle at the end of a stroke.
    edges = points[:, [1, 2, 0]] - points
    prev = edges[:, [2, 0, 1]]
    length = np.linalg.norm(edges, axis=2)
    cross = np.linalg.norm(np.cross(edges, prev), axis=2)
    dot = -np.einsum('...i,...i->...', edges, prev)
    tangent = np.tan(0.5 * np.arctan2(cross, dot))
    w = (tangent / length).ravel()
    h = (tangent[:, [1, 2, 0]] / length).ravel()
    if not (w.min() > 0 and h.min() > 0):
        raise ValueError('Nonpositive weights')
    mat = coo_matrix((np.r_[w, h], (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    lap = diags(np.asarray(mat.sum(axis=1)).ravel()) - mat
    print('Chart', len(core), len(boundary), len(f), int(wall.sum()), flush=True)
    inner = lap[core]
    out = start.copy()
    out[core] = spsolve(inner[:, core].tocsc(), -inner[:, boundary] @ start[boundary])
    if not np.all(np.isfinite(out)):
        raise ValueError('Inconclusive solution')
    return out, wall


def create(folder, frames, dest):
    info = transfer.read(frames)['South']
    asset = info['parts']['FourTablets']
    data = transfer.source(folder, 'FourTablets', asset)
    p = (data['v'].astype('d') - info['anchor_m']) @ transfer.basis(info).T
    selected = data['mids'] == asset['slots'].index('bush_hammer')
    if not np.array_equal(selected, data['smooth']):
        raise ValueError('Unexpected smooth area')
    f = data['f'][selected]
    uv, wall = unfold(p, f)
    tri = uv.astype('f').astype('d')[f]
    edges = tri[:, 1:] - tri[:, :1]
    a = edges[:, 0, 0] * edges[:, 1, 1] - edges[:, 0, 1] * edges[:, 1, 0]
    shift = np.linalg.norm(uv - p[:, [0, 2]], axis=-1)
    print('Minimum signed double area', a.min(), int((a <= 0).sum()))
    print('Vertex drift of UV, mm', np.percentile(1000 * shift, [0, 25, 50, 75, 90, 99, 100]))
    if np.min(a) <= 0:
        raise ValueError('A fold or a collapse at single precision')
    with dest.open('xb') as stream:
        np.savez_compressed(stream, uv=uv, sha256=transfer.sha(frames))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ('folder', 'frames', 'dest'):
        parser.add_argument(label, type=Path)
    create(**vars(parser.parse_args()))
