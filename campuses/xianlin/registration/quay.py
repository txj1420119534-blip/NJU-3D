"""Small upper-quay and roof silhouettes, referenced to L23R and its plate.

Nanjing University 486971, 175 s. The two frames over the parapet and the
three split poles are reversible study details. Their locations along the
edges are recovered from an oblique photograph. Heights, support details,
hidden fittings and the 3D orientation of the arms are estimates.
"""

from pathlib import Path
import argparse
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boardwalk
import lake

sys.path.insert(0, str(boardwalk.CAMPUS))
from mesh import Mesh
from shoreline import AXIS

# The abscissae refer to the lake survey with the library's +(-2, 7) offset.
# The southernmost fork is close to the corner, the rest along the east side.
POLES = ((438, 604), (1067, 631), (1269, 641))
FRAMES = ((966, 321), (1144, 382))


def fitting(g, x, y, z, direction, w):
    g.tube('granite', (x, y, -0.218), (x, y, 0.117), 0.174, 0.137, 12)
    g.tube('alum', (x, y, 0.104), (x, y, 0.45), 0.094, 0.088, 14)
    g.tube('ivory', (x, y, 0.424), (x, y, z + 0.124), 0.059, 0.043, 12)
    g.tube('frame', (x, y, z - 0.291), (x, y, z + 0.03), 0.069, 0.06, 12)
    for side in (-1, 1):
        dx, dy = np.array(direction) * w * side
        pt = (x + dx, y + dy, z + 0.17)
        g.tube('ivory', (x, y, z), pt, 0.058, 0.034, 10)
        g.tube('alum', (x, y, z - 0.261), (x + dx * 0.61, y + dy * 0.61, z + 0.107), 0.019, n=8)
        g.tube('ivory', pt, (*pt[:2], z + 0.297), 0.042, n=10)
        g.box('ivory', pt[0], pt[1], z + 0.257, 0.184, 0.139, 0.144)
        g.sphere('dark', (pt[0], pt[1], z + 0.253), (0.057, 0.063, 0.081))


def roof(g, x, y, h):
    g.box('frame', x, y, 23.268, 0.35, 0.44, 0.153)
    g.tube('ivory', (x, y, 23.36), (x, y, h + 0.049), 0.063, 0.04, 10)
    g.tube('ivory', (x, y, h), (x, y + 2.23, h + 0.475), 0.05, 0.036, 10)
    g.tube('alum', (x, y, h - 0.188), (x, y + 0.81, h + 0.17), 0.017, n=8)
    g.tube('ivory', (x, y + 2.23, h + 0.475), (x, y + 2.23, h + 0.25), 0.039, n=10)
    g.box('ivory', x, y + 2.23, h + 0.173, 0.195, 0.217, 0.121)
    g.sphere('dark', (x, y + 2.23, h + 0.151), (0.104, 0.096, 0.109))


def build(path, out):
    data = json.loads(path.read_text(encoding='utf8'))
    if data['view'] != 'L23R' or data['camera']['aspect'] != 16 / 9:
        raise ValueError('Expected L23R')
    q = boardwalk.read(data['camera'])
    angle = np.deg2rad(AXIS[2])
    c, s = np.cos(angle), np.sin(angle)
    basis = np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
    local = q[:3] @ basis.T
    observed = np.array([*POLES, *FRAMES])
    uv = (observed - lake.VIEWS['L23']['principal']) / q[3]
    rays = np.column_stack([uv, np.ones(len(uv))]) @ lake.rotation(q) @ basis.T
    planes = np.array([70.0, 70.4, 70.4, 60.04, 60.04])
    hits = local + rays * ((planes - local[0]) / rays[:, 0])[:, None]
    first, second, third, a, b = hits
    if (
        np.max(abs(hits[:, 1] - [-39, 8, 40, 12, 40])) > 3.8
        or np.max(abs(hits[:, 2] - [2.9, 2.7, 2.5, 25.25, 25.15])) > 0.49
    ):
        raise ValueError('Review post and frame identity')
    g = Mesh(AXIS)
    t = 2**-0.5
    fitting(g, *first, (t, t), 2.39)
    fitting(g, *second, (0.0, 1.0), 2.39)
    fitting(g, *third, (0.0, 1.0), 2.39)
    for sample in (a, b):
        roof(g, *sample)
    # Check the terminal fittings separately from the five centre points.
    ends = np.vstack(
        (
            first + [-t * 2.39, -t * 2.39, 0.17],
            first + [t * 2.39, t * 2.39, 0.17],
            a + [0.0, 2.23, 0.475],
            b + [0.0, 2.23, 0.475],
        )
    )
    delta = boardwalk.project(q, ends @ basis) - [[370, 601], [491, 598], [982, 318], [1158, 379]]
    out.mkdir(exist_ok=False, parents=True)
    g.save(out, 'LakePosts', note='Split poles and upper brackets from NJU 486971 · estimates')
    info = dict(
        source=data['source'],
        view='L23R',
        camera=data['camera'],
        centres=(hits @ basis).tolist(),
        pixels=observed.tolist(),
        terminal_residual_px=delta.round(4).tolist(),
    )
    with (out / 'quay.json').open('x', encoding='utf8') as f:
        json.dump(info, f, ensure_ascii=False, indent=1, allow_nan=False)
    print('Local axes', hits.round(3), 'ends, px', delta.round(2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pose', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    build(args.pose, args.out)
