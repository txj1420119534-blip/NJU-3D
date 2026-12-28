"""Morning/afternoon discriminator for the L10 view of the Du Xia forecourt.

Approximate image coordinates from the east end of the east noticeboard, at
1920 x 980, https://www.nju.edu.cn/info/4031/421661.htm (photo 10).
The masonry under the board and its shadow are assumed to be on one plane.
A second board is partly hidden by a bollard. Its shadow tip is extrapolated
and retained as a check rather than a second constraint.
"""

import json
from math import atan2, cos, degrees, sin
from itertools import product
from pathlib import Path
import numpy as np

SOURCE = Path(__file__).resolve().parent.parent / 'campus' / 'views.json'
EAST = ((1412, 744), (1413, 631), (1464, 723))
WEST = ((893, 743), (894, 628), (948, 722))


def camera(b):
    if b['shift'] != [0.0, 0.0] or abs(b['aspect'] - 1920 / 980) > 1e-6:
        raise ValueError('L10 framing changed')
    eye = np.array(b['eye'])
    view = np.array(b['aim']) - eye
    view /= np.linalg.norm(view)
    rt = np.cross(view, [0, 0, 1])
    rt /= np.linalg.norm(rt)
    up = np.cross(rt, view)
    a = b['roll_rad']
    u = cos(a) * rt - sin(a) * up
    v = cos(a) * up + sin(a) * rt
    f = b['lens'] * 1920 / 36

    def ray(px, py):
        return view + u * ((px - 960) / f) + v * ((490 - py) / f)

    return eye, ray


def solar(view, points, z=0.0):
    eye, ray = view
    foot, tip, shade = [ray(*p) for p in points]
    # The horizontal shadow and the vertical edge share a base. Solve
    # the top ray by least squares in XY, constraining it above the base.
    base = eye + foot * ((z - eye[2]) / foot[2])
    end = eye + shade * ((z - eye[2]) / shade[2])
    top = eye + tip * (tip[:2] @ (base - eye)[:2]) / (tip[:2] @ tip[:2])
    d = base - end
    if min(top[2] - z, np.linalg.norm(d[:2]), eye[2] - z) <= 0:
        raise ValueError('Inconsistent vertical edge')
    return np.array([degrees(atan2(d[0], d[1])) % 360, degrees(atan2(top[2] - z, np.linalg.norm(d[:2])))])


def solve():
    view = camera(json.loads(SOURCE.read_text())['L10'])
    bearing = solar(view, EAST)
    # Absolute heights depend on the assumed base. Angles do not.
    if not np.allclose(bearing, solar(view, EAST, -1.2), atol=1e-8, rtol=0):
        raise ValueError('The flat-plane scale cancellation failed')

    def perturb(row):
        return np.array(
            [
                solar(view, np.array(row) + np.array(change).reshape(3, 2))
                for change in product((-2, 2), repeat=6)
            ]
        )

    corners = perturb(EAST)
    return dict(
        grid_azimuth_deg=bearing[0],
        elevation_deg=bearing[1],
        angle_extrema_at_two_pixel_corners_deg=[
            corners.min(axis=0).tolist(),
            corners.max(axis=0).tolist(),
        ],
        west_extrapolated_deg=solar(view, WEST).tolist(),
    )


if __name__ == '__main__':
    print(json.dumps(solve(), indent=2, allow_nan=False))
