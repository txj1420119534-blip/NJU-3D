"""Pin a long-lens oblique, a rectified elevation and close views to shared modules.

Run in GIS Python. Pixel origin is the upper left of the uncropped source. The
3D points are in the teaching blocks' local frames, elevations from their pads.
"""

from pathlib import Path
from math import cos, sin, radians
import sys
import json
import numpy as np
from scipy.optimize import least_squares


def axes(c):
    az, tilt, roll = c[4:7]
    right = np.array((cos(az), -sin(az), 0.0))
    direction = np.array((sin(az) * cos(tilt), cos(az) * cos(tilt), sin(tilt)))
    up = np.cross(right, direction)
    return np.array(
        (right * cos(roll) - up * sin(roll), -up * cos(roll) - right * sin(roll), direction)
    ).T


def matrix(c, size):
    u, v = np.array(size) * 0.5 + c[7:]
    f = c[3]
    return axes(c) @ np.array([[f, 0, 0], [0, f, 0], [u, v, 1.0]])


def uv(c, points, size):
    raw = (np.asarray(points) - c[:3]) @ matrix(c, size)
    return raw[..., :2] / raw[..., 2, None]


def backproject(c, size, u, v, axis, value):
    ray = np.array([u, v, 1.0]) @ np.linalg.inv(matrix(c, size))
    return c[:3] + ray * (value - c[axis]) / ray[axis]


def solve(size, seed, weights, marks, hold):
    seed = np.array(seed, dtype=float)

    def diff(c, values):
        pts = np.array([p[:3] for p in values])
        im = np.array([p[3:5] for p in values])
        return uv(c, pts, size) - im

    def residual(c):
        d = diff(c, marks)
        return np.r_[(d / np.array([p[5] for p in marks])[:, None]).ravel(), (c - seed) / weights]

    out = least_squares(residual, seed, x_scale='jac', loss='soft_l1', max_nfev=500)
    c = out.x
    if not out.success or any(np.dot(np.array(p[:3]) - c[:3], axes(c)[:, 2]) < 0.04 for p in marks):
        raise ValueError(out.message)

    def report(rows):
        delta = diff(c, rows)
        return dict(
            points=len(rows),
            rms=float(np.mean(np.sum(delta * delta, axis=1)) ** 0.5),
            residual=delta.round(3).tolist(),
        )

    return c, dict(ties=report(marks), held=report(hold))


def camera(row, c, size):
    a = row['yaw']
    tx, ty = row['anchor']

    def pos(p):
        x, y, z = p
        return [tx + cos(a) * x - sin(a) * y, ty + sin(a) * x + cos(a) * y, z]

    return dict(
        eye=pos(c[:3]),
        aim=pos(c[:3] + 100.0 * axes(c)[:, 2]),
        sensor=36,
        lens=float(c[3] * 36 / size[0]),
        shift=[float(-c[7] / size[0]), float(c[8] / size[0])],
        roll_rad=c[6],
        size=size,
    )


def oblique():
    # KrUDSO4, PowerShot A2000 IS. EXIF 8.803 mm and 15136.92946
    # focal-plane pixels per inch. Pixel readings rounded to the source.
    f = 8.803 * 15136.92946 / 25.4
    size = (3648, 2736)
    seed = [-89.0, 160.0, 28.0, f, radians(150), -0.125, 0.0, 0.0, 0.0]
    weights = [30.0, 30.0, 7.0, f * 0.016, 0.25, 0.099, 0.015, 9.0, 9.0]
    marks = []
    x, y = 38.505, 30.805
    for px, py, u, v in ((428, 926, x, y), (2640, 1016, -x, y), (3262, 928, -x, -y)):
        marks.append((u, v, 21.30, px, py, 4.0))
    for px, py, u, v in ((436, 1362, x, y), (2626, 1564, -x, y), (3248, 1330, -x, -y)):
        marks.append((u, v, 6.85, px, py, 4.0))
    marks.append((-36.5, 28.82, 0.0, 2562, 1808, 7.0))
    # Rows distinct from the corner and soffit observations. Grid and height
    # were chosen with this photograph, so these are internal residuals only.
    held = [
        (15.623, y, 15.08, 976.0, 1144.0, 4.0),
        (8.377, y, 15.08, 1168.0, 1152.0, 4.0),
        (12.0, y, 20.127, 1068.0, 986.0, 6.0),
        (-22.0 - 1.622, y, 18.98, 2132.0, 1066.0, 5.0),
    ]
    return size, seed, weights, marks, held


def elevation():
    # Nanjing University design institute, 86 / first panel. Verticals were
    # corrected in the published photograph. Fit vertical shift in pixels.
    size = (1500, 1208)
    seed = [-11.15, -56.78, 1.59, 605.0, 0.0, 0.0, 0.0, 0.0, 367.0]
    weights = [2.0, 2.0, 0.20, 50.0, 0.012, 0.012, 0.003, 12.0, 37.0]
    y = -30.805
    marks = [
        (-38.505, y, 21.30, 136.0, 524.0, 3.0),
        (-38.505, y, 6.85, 136.0, 848.0, 3.0),
        (-24.022, y, 15.08, 461.0, 659.0, 3.0),
        (-16.778, y, 15.08, 625.0, 659.0, 3.0),
        (-24.022, y, 6.85, 461.0, 848.0, 3.0),
        (-16.778, y, 6.85, 625.0, 848.0, 3.0),
        (-20.40, -30.94, 0.0, 532.0, 1014.0, 5.0),
    ]
    held = [
        (-32.778, y, 18.98, 267.0, 570.0, 4.0),
        (-8.022, y, 8.078, 821.0, 819.0, 4.0),
        (7.222, y, 15.08, 1165.0, 659.0, 6.0),
    ]
    return size, seed, weights, marks, held


def lantern():
    # Design institute panel 3. Constrain first on the tower; the rest of
    # the court is sensitive to errors in the map and the shift assumption.
    size = (1500, 1122)
    seed = [50.0, 119.0, 1.55, 1100.0, radians(215), 0.0, 0.0, 0.0, 310.0]
    weights = [14.0, 18.0, 0.25, 270.0, 0.13, 0.029, 0.004, 8.0, 131.0]
    marks = [
        (38.22, 81.22, 19.76, 407.0, 329.0, 4.0),
        (25.10, 81.22, 19.76, 712.0, 420.0, 4.0),
        (38.22, 60.0, 19.76, 265.0, 496.0, 4.0),
        (38.22, 81.22, 1.7, 407.0, 864.0, 4.0),
        (25.10, 81.22, 1.7, 711.0, 863.0, 4.0),
        (38.22, 60.0, 1.7, 265.0, 860.0, 5.0),
        (0.23, 56.58, 21.30, 837.0, 608.0, 8.0),
        (42.72, 30.62, 21.30, 145.0, 597.0, 8.0),
    ]
    held = [
        (39.12, 82.12, 6.04, 383.0, 735.0, 6.0),
        (39.12, 82.12, 15.98, 382.0, 443.0, 6.0),
        (28.51, 82.12, 15.98, 644.0, 503.0, 6.0),
    ]
    return size, seed, weights, marks, held


def study(row, eye, aim, lens=23.0, size=(1600, 900)):
    """Illustrative cameras, never used as survey evidence."""
    a = row['yaw']
    tx, ty = row['anchor']

    def p(q):
        x, y, z = q
        return [tx + cos(a) * x - sin(a) * y, ty + sin(a) * x + cos(a) * y, z]

    return dict(eye=p(eye), aim=p(aim), lens=lens, size=size, sensor=36)


def sites(north, south):
    def points(row, items):
        x, y = row['anchor']
        c, s = cos(row['yaw']), sin(row['yaw'])
        return {key: [x + c * u - s * v, y + s * u + c * v, h] for key, (u, v, h) in items.items()}

    north_sites = points(
        north,
        dict(
            north_foot=(11.74, 53.52, 0.0),
            north_head=(12.0, 30.30, 7.6),
            foyer=(12.0, 23.18, 7.6),
            corridor=(9.06, 19.49, 7.6),
            classroom=(4.23, 21.25, 7.6),
            lectern=(-6.412, 24.29, 7.6),
            reading=(12.0, 15.232, 7.6),
            east=(38.0, 3.2, 3.8),
            south_stair=(-20.4, -30.94, 0.0),
            students=(-11.47, -7.18, 3.833),
        ),
    )
    south_sites = points(
        south,
        dict(
            south_stair=(-28.71, -30.68, 0.0),
            corner=(38.22, 81.22, 1.70),
            lantern=(32.2, 77.378, 1.70),
            apron=(24.08, 94.23, 1.7),
            steps=(18.37, 82.76, 1.70),
            east_foot=(11.29, 90.446, 1.70),
        ),
    )
    return {'xl_hero_teach1': south_sites, 'xl_hero_teach2': north_sites}


def run(data, target):
    from teaching_route import pack

    result = dict(cameras={}, checks={}, walk=pack(data))
    north = data['buildings']['r2531861']
    south = data['buildings']['r2531860']
    result['places'] = sites(north, south)
    result['attribution'] = data['index']['attribution']
    for key, func, row in [('P27', oblique, north), ('S1', elevation, north), ('S3', lantern, south)]:
        size, seed, weights, marks, held = func()
        c, report = solve(size, seed, weights, marks, held)
        result['cameras'][key] = camera(row, c, size)

        def world(rows):
            out = []
            for point in rows:
                x, y, z, u, v, _ = point
                a = row['yaw']
                tx, ty = row['anchor']
                out.append([tx + x * cos(a) - y * sin(a), ty + y * cos(a) + x * sin(a), z, u, v])
            return out

        report.update(
            c_local=c.tolist(),
            fitted=marks,
            control=held,
            fitted_world=world(marks),
            control_world=world(held),
        )
        result['checks'][key] = report
        print(key, c.round(4).tolist(), report['ties'], report['held'])
    for key, source, p, q, lens in (
        ('booths', north, (12.0, 12.166, 9.1), (12.0, 17.5, 8.97), 20.5),
        ('lecture', north, (6.82, 24.615, 9.19), (-6.65, 25.81, 8.69), 22.50),
        ('lectern', north, (-6.927, 23.137, 9.365), (3.18, 26.396, 8.548), 23.1),
        ('middle', north, (1.576, 25.32, 8.854), (-7.47, 25.556, 9.253), 39.0),
        ('hall', north, (12.56, 23.877, 9.19), (4.62, 19.326, 9.18), 23.2),
        ('portico', north, (12.162, 48.11, 4.393), (11.86, 28.22, 11.904), 22.7),
        ('court', north, (3.718, -6.433, 5.29), (-7.66, -4.01, 7.99), 20.71),
        ('east', south, (25.76, 93.61, 3.31), (-0.3, 92.13, 9.98), 20.0),
        ('crossing', south, (-21.7, 41.1, 1.6), (-52.423, 52.86, 5.84), 21.2),
    ):
        result['cameras'][key] = study(source, p, q, lens)
    for key, c in result['cameras'].items():
        c['collection'] = 'xl_hero_teach1' if key in ('S3', 'east', 'crossing') else 'xl_hero_teach2'
    with target.open('x') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    a, b = map(Path, sys.argv[1:3])
    run(json.loads(a.read_text()), b)
