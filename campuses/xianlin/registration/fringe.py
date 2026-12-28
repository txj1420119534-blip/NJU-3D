"""Separate camera and crop effects in the south-gate frontal check.

Use the same authorised full-resolution panorama as entry_vr.py. No pose is fit
to gold, and no image-dependent correction is applied to the model or its score.
All images, including overlays, must stay in the private working directory.
"""

import argparse
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry_vr as vr

W, H = 286, 217
HALOS = (6, 12, 18)
NAMES = '南京大學'


def omit(k, origin):
    """Leave all front and back stone corners of one slab out together."""
    front, back = vr.coords()
    src = np.vstack([front[:8], back])
    obs = np.vstack([vr.FT, vr.BACK])
    keep = np.r_[np.repeat(np.arange(4), 2), np.arange(4)] != k

    def err(p):
        return (vr.project(p, src[keep]) - obs[keep]).ravel()

    alt = least_squares(err, origin, x_scale='jac', loss='linear')
    if not alt.success or not 0.43 < alt.x[2] < 3.5 or np.linalg.matrix_rank(alt.jac) < 6:
        raise ValueError('Insufficient masonry-only controls')
    r = vr.project(alt.x, src[~keep]) - obs[~keep]
    return alt.x, round(float(np.sqrt(np.mean(np.sum(r * r, axis=1)))), 4)


def fringe(field, original, pad):
    """Flag complete colour components which reach beyond the window.

    Require the component to meet the old rim, and extend a whole closing
    kernel beyond it. No glyph, predicted mask or camera is used to pick it.
    """
    assert field.shape[:2] == (H + 2 * pad, W + 2 * pad)
    halo = vr.isolate(field)
    core = np.s_[pad : pad + H, pad : pad + W]
    halo[core] |= original
    outside = halo.copy()
    outside[pad - 2 : pad + H + 2, pad - 2 : pad + W + 2] = False
    lab = cv.connectedComponents(halo.astype('u1'), connectivity=8)[1]
    rim = original.copy()
    rim[1:-1, 1:-1] = False
    labels = np.intersect1d(np.unique(lab[core][rim]), np.unique(lab[outside]))
    return np.isin(lab[core], labels) & original


def paint(p, xyz, x, y):
    xy = vr.project(p, xyz) - [x, y]
    maxpad = 32
    pts = np.rint(xy).astype('i').reshape(-1, 3, 2)
    grid = np.zeros((H + maxpad * 2, W + maxpad * 2), 'u1')
    if not np.all((pts >= -maxpad) & (pts < [W + maxpad, H + maxpad])):
        raise ValueError('Projection exceeds the diagnostic margin')
    # Match the baseline rasterisation. OpenCV clips before filling, so
    # cropping the padded render can give a different row at the rim.
    core = np.zeros((H, W), 'u1')
    for tri in pts:
        cv.fillConvexPoly(core, tri, 1)
        cv.fillConvexPoly(grid, tri + maxpad, 1)
    grid[maxpad : maxpad + H, maxpad : maxpad + W] = 0
    return core.astype(bool), xy, int(grid.sum())


def iou(a, b):
    return round(float(np.count_nonzero(a & b) / np.count_nonzero(a | b)), 5)


def inspect(j, cube, xyz, pose, raw):
    x = int(vr.FT[j * 2 : j * 2 + 2, 0].mean()) - 143
    y = int(vr.FT[j * 2, 1])
    field = cube[y : y + H, x : x + W]
    a = vr.isolate(field)
    m, xy, spill = paint(pose, xyz, x, y)
    if (int(a.sum()), int(m.sum()), iou(a, m)) != (raw['observed'], raw['model'], raw['iou']):
        raise ValueError('Different frontal baseline')
    tests = []
    for p in HALOS:
        neigh = cube[y - p : y + H + p, x - p : x + W + p]
        bad = fringe(neigh, a, p)
        tests.append(
            dict(
                pad=p,
                marked=int(bad.sum()),
                intersects=int((bad & m).sum()),
                iou_ignoring_marked_observations=iou(a & ~bad, m),
            )
        )
    alt, err = omit(j, pose)
    other, px, cut = paint(alt, xyz, x, y)
    r = dict(
        raw,
        projected_beyond_crop=spill,
        halo=tests,
        heldout=dict(
            omitted_corners=3,
            remaining=9,
            corner_rms_px=err,
            mean_shift_px=(px - xy).mean(0).round(4).tolist(),
            iou=iou(a, other),
            projected_beyond_crop=cut,
        ),
    )
    photo = neigh.copy()
    cv.rectangle(photo, (p, p), (p + W - 1, p + H - 1), (48, 112, 243), 1)
    cmp = np.array([[45, 32, 25], [194, 194, 60], [76, 119, 239], [183, 223, 239]], 'u1')[
        a.astype('u1') + 2 * m
    ]
    cmp[bad] = (220, 82, 233)
    box = cv.copyMakeBorder(cmp, p, p, p, p, cv.BORDER_CONSTANT, value=(45, 32, 25))
    return r, np.vstack((photo, box))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('triangles', type=Path)
    cli.add_argument('image', type=Path)
    cli.add_argument('folder', type=Path)
    arg = cli.parse_args()
    cv.setNumThreads(1)
    arg.folder.mkdir(parents=True, exist_ok=False)
    pose, stats = vr.solve()
    with np.load(arg.triangles, allow_pickle=False) as g:
        raw = vr.evaluate(pose, arg.image, g, arg.folder)
        cube = cv.imread(str(arg.image))
        rows, images = zip(
            *(inspect(j, cube, g['local' + str(j)].reshape(-1, 3), pose, raw[j]) for j in range(len(NAMES)))
        )
    if not cv.imwrite(str(arg.folder / 'rim.png'), np.hstack(images)):
        raise IOError('Overlay')
    report = dict(
        view=stats['view'],
        crop_px=[W, H],
        raw_mean=float(np.mean([r['iou'] for r in rows])),
        alternate_mean=[
            round(float(np.mean([r['halo'][i]['iou_ignoring_marked_observations'] for r in rows])), 6)
            for i in range(len(HALOS))
        ],
        label='Post-hoc sensitivity only. Keep the original score. Pixel counts are in the original window.',
        characters=rows,
    )
    (arg.folder / 'fringe.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
