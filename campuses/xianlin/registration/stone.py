"""Private examination of the four gate stones, using the reopened Blender mesh.

Pass two authorised winter frames and the full frontal cube face, in the same
order as lettercheck.py and entry_vr.py. Never store the HTML in public Git.
"""

import argparse
import base64
import json
from pathlib import Path
import sys
import tempfile
import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'campus')]
import entry_vr
import lettercheck
import tablets as stone

LETTERS = '南京大學'
# Orthographic study view in local vertical and horizontal metres.
# Use the same envelope as the rectified images in lettercheck.py.
XMIN, XMAX = -1.24, 1.24
ZMIN, ZMAX = 0.12, 2.385


def encode(buf):
    return base64.b64encode(buf).decode('ascii')


def surface(geo, n):
    tri = np.array(geo[f'local{n}'], dtype=float, copy=True)
    tri[:, :, 0] -= (n - 1.5) * stone.PITCH
    x, y, z = tri.T
    # Perpendicular (positive into the stone), not vertical displacement.
    depth = (y - stone.FRONT - z * stone.TILT) / np.hypot(1.0, stone.TILT)
    # Coordinates in millimetres. At most 0.025 mm error in X/Z,
    # 0.0005 mm error in the signed distance to the stone plane.
    grid = np.stack(((x - XMIN) * 20000, (ZMAX - z) * 20000, depth * 1e6 + 24000)).T
    if not (np.all(np.isfinite(grid)) and grid.min() >= 0 and grid.max() <= 65535):
        raise ValueError('Out of range surface coordinates')
    packed = np.rint(grid).astype('<u2')
    delta = (packed.astype(float) - grid) / [20.0, 20.0, 1000.0]
    if np.any(np.abs(delta) > [0.025001, 0.025001, 0.000501]):
        raise ValueError('Quantisation')
    if (
        ZMIN > z.min()
        or ZMAX < z.max()
        or XMIN > x.min()
        or XMAX < x.max()
        or depth.min() >= 0
        or depth.max() <= 0
    ):
        raise ValueError('Changed inscription geometry')
    ab, ac = (tri[:, i, :] - tri[:, 0, :] for i in (1, 2))
    area = np.linalg.norm(np.cross(ab, ac), axis=1).sum() * 0.5
    return dict(
        name=LETTERS[n],
        triangles=len(tri),
        surface=encode(packed.tobytes()),
        width=round(float(np.ptp(x)) * 1000, 1),
        height=round(float(np.ptp(z)) * 1000, 1),
        low=round(float(depth.min()) * 1000, 2),
        high=round(float(depth.max()) * 1000, 2),
        area=round(float(area), 4),
    )


def evidence(img, w, h, scores):
    if img is None or img.shape != (h * 2, w * 4, 3):
        raise ValueError('Both photographic and mask bands are required')
    data = []
    for i in range(4):
        photo = img[:h, i * w : (i + 1) * w]
        mask = img[h:, i * w : (i + 1) * w]
        palette = np.array([[45, 32, 25], [194, 194, 60], [76, 119, 239], [183, 223, 239]], 'u1')
        counts = [int(np.count_nonzero(np.all(mask == c, axis=2))) for c in palette]
        if (
            sum(counts) != h * w
            or min(counts[1:]) <= 0
            or abs(counts[3] / sum(counts[1:]) - scores[i]) > 5.1e-6
        ):
            raise ValueError('Mismatched mask and score')
        ok, jpg = cv.imencode('.jpg', photo, [cv.IMWRITE_JPEG_QUALITY, 94])
        flag, png = cv.imencode('.png', mask, [cv.IMWRITE_PNG_COMPRESSION, 8])
        if not (ok and flag):
            raise ValueError('Image encoding')
        data.append(dict(iou=scores[i], counts=counts, photo=encode(jpg), mask=encode(png)))
    return data


def make(geo, frames, cube, folder):
    a = folder / 'angled'
    b = folder / 'frontal'
    b.mkdir()
    lettercheck.compare(a, geo, frames)
    angles = json.loads((a / 'comparison.json').read_text())['frames']
    pose, _ = entry_vr.solve()
    front = entry_vr.evaluate(pose, cube, geo, b)
    if ''.join(row['character'] for row in front) != LETTERS:
        raise ValueError('Changed ordering')
    views = [
        evidence(cv.imread(str(a / f'frame{j}.png')), 821, 750, scores) for j, scores in enumerate(angles)
    ]
    views.append(evidence(cv.imread(str(b / 'masks.png')), 286, 217, [v['iou'] for v in front]))
    return dict(
        views=views,
        glyphs=[surface(geo, i) for i in range(4)],
        pitch=stone.PITCH,
        tablet=stone.WIDTH,
        incline=round(float(np.degrees(np.arctan(stone.TILT))), 2),
        xmin=XMIN,
        xmax=XMAX,
        zmin=ZMIN,
        zmax=ZMAX,
    )


def main(a):
    if a.dest.exists():
        raise FileExistsError(a.dest)
    cv.setNumThreads(1)
    with (
        tempfile.TemporaryDirectory(dir=a.dest.parent) as folder,
        np.load(a.triangles, allow_pickle=False) as geo,
    ):
        data = make(geo, a.frames, a.cube, Path(folder))
    template = (HERE / 'stone.html').read_text()
    marker = '/*STONES*/null'
    if template.count(marker) != 1:
        raise ValueError('Template changed')
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace(
        '<', '\\u003c'
    )
    with a.dest.open('x', encoding='utf8') as fp:
        fp.write(template.replace(marker, payload))
    print([{k: v for k, v in row.items() if k != 'surface'} for row in data['glyphs']])
    print(a.dest, a.dest.stat().st_size)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('triangles', type=Path)
    p.add_argument('dest', type=Path)
    p.add_argument('frames', nargs=2, type=Path)
    p.add_argument('cube', type=Path)
    main(p.parse_args())
