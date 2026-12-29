"""Local rectification of the north classroom lettering and the east 'Siyuan' return.

Source frames are never downloaded by this module. Keep the working tiles,
engraving guides, photographs and reconstructed outlines in the study directory.
"""

from pathlib import Path
import hashlib
import json
import sys

import numpy as np
import cv2
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fit


FINGERPRINTS = {
    'p27.jpg': '46c1ff6d2c0bc776b342675b2c426f135f591abb74d8009534cd51a4ac8f030a',
    '3-05_l3_r_2_3.jpg': '78ebef41e1b76207ae001c208437f721982c994791bba66df789a25beb083af6',
    '3-05_l3_r_2_4.jpg': 'd2e6f4c12f2d0668e9a75f68586d38cf445a8cea2e910c6f10b051667234cc16',
}
SIDE = (2560, 2560)
NORTH = (3648, 2736)
# Working crops are orthophoto *estimates*, 1.6 m square, relative to the
# original local X origin of each object. The sign plane is the metal front.
PPM = 250.0
PIXELS = 400
NAMES = '教学楼思源楼'
CENTRES = ((-3.3, 20.30), (-0.08, 20.30), (3.07, 20.30), (1.0, 19.5), (1.0, 18.07), (1.0, 16.66))


def source(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != FINGERPRINTS[path.name]:
        raise ValueError('Unrecognised photographic input ' + path.name)
    return cv2.imread(str(path), cv2.IMREAD_COLOR)


def east():
    # East face along the +X axis of a temporary vertical workplane.
    # Four corners of each opening at their masonry reveals. Measure
    # in the 1000 px copy of the 1587 x 1267 crop, starting at (230,166).
    # Keep the passage reveal and NE corner out of the window fit.
    ties = np.array(
        [
            [29.878, 15.0804, 80, 365],
            [33.122, 15.0804, 217, 390],
            [33.878, 15.0804, 243, 399],
            [37.122, 15.0804, 360, 421],
            [29.878, 11.978, 73, 479],
            [33.122, 11.978, 211, 499],
            [33.878, 11.978, 237, 502],
            [37.122, 11.978, 350, 518],
            [33.878, 18.9804, 250, 270],
            [37.122, 18.9804, 366, 301],
            [33.878, 15.878, 246, 373],
            [37.122, 15.878, 360, 395],
            [29.878, 18.9804, 87, 226],
            [29.878, 15.878, 81, 339],
            [37.878, 18.9804, 388, 308],
            [37.878, 15.878, 383, 402],
            [41.878, 18.9804, 507, 341],
            [45.122, 18.9804, 595, 365],
            [45.878, 18.9804, 610, 370],
            [45.878, 15.878, 607, 456],
        ]
    )
    check = np.array([[61.105, 21.30, 850, 391], [29.5, 11.1804, 69, 505], [37.5, 11.1804, 354, 541]])

    def camera(p):
        return np.r_[p[:3], 1280.0, p[3:], 0.0, 0.0]

    def measured(t):
        return t[:, 2:] * 1.587 + [230, 166]

    def deviations(p, t):
        xyz = np.column_stack([t[:, 0], np.zeros(len(t)), t[:, 1]])
        return fit.uv(camera(p), xyz, SIDE) - measured(t)

    result = least_squares(
        lambda p: np.r_[deviations(p, ties).ravel(), p[4:] * 127],
        [25, -35, 3, 0.63, 0, 0],
        loss='soft_l1',
        f_scale=3.174,
        x_scale='jac',
    )
    pose = camera(result.x)
    rms = np.sqrt(np.mean(np.sum(deviations(result.x, ties) ** 2, axis=1)))
    if not result.success or rms > 10 or result.x[1] > -10:
        raise ValueError('Check the eastern window grid')
    # The NE corner reveals a disagreement in the blank return. Use that
    # return locally as the datum for its three wall letters. Never stretch
    # the wing to force a common fit or present this as a second survey.
    corner = fit.backproject(pose, SIDE, *measured(check)[0], 1, 0.0)
    delta = corner[[0, 2]] - check[0, :2]
    return (
        pose,
        delta,
        dict(
            ties=len(ties),
            rms_px=float(rms),
            return_m=delta.tolist(),
            pre_correction_px=deviations(result.x, check).tolist(),
        ),
    )


def plates(p27, vr, out):
    cv2.setNumThreads(1)
    a = source(p27)
    b = np.hstack([source(vr / ('3-05_l3_r_2_%s.jpg' % n)) for n in (3, 4)])
    cam, report = fit.solve(*fit.oblique())
    pose, delta, side = east()
    out.mkdir(parents=True, exist_ok=False)
    j, i = np.indices((PIXELS, PIXELS), dtype=float)
    u = (i.ravel() - PIXELS / 2) / PPM
    z = (PIXELS / 2 - j.ravel()) / PPM
    for n, (x, h) in enumerate(CENTRES):
        if n < 3:
            xyz = np.column_stack([12 - x - u, np.full(u.shape, 30.853), h + z])
            frame = a
            q = fit.uv(cam, xyz, NORTH)
        else:
            xyz = np.column_stack([58.77 + x + u + delta[0], np.full(u.shape, -0.045), h + z + delta[1]])
            frame = b
            q = fit.uv(pose, xyz, SIDE) - [1024, 512]
        raw = (q - 0.5).reshape(PIXELS, PIXELS, 2).astype('f')
        if np.any(raw < 1) or np.any(raw >= np.array(frame.shape[1::-1]) - 2):
            raise ValueError('Crop crosses an unresolved tile')
        img = cv2.remap(frame, raw, None, cv2.INTER_CUBIC)
        if not cv2.imwrite(str(out / f'{n}.png'), img):
            raise IOError('Could not write plate')
    data = dict(input_sha256=FINGERPRINTS, north=report, east=side)
    (out / 'alignment.json').write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')
    print('Window fit', side)


if __name__ == '__main__':
    plates(*map(Path, sys.argv[1:]))
