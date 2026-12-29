"""2011 winter photograph, looking north across the former dark pools.

Single-view estimate. Keep the library and its fitted camera fixed. Derive
a rough scale *only* by assuming a paving module in a foreground course.
Inputs are marked in the full frame scaled to 1600x1200. See README.md
for the photograph by zhanyoun and for which dimensions are conjectural.
"""

import argparse
import json
from math import cos, sin
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'campus'))
import alignment
from mesh import Mesh, vector, xy

# Joint intersections on the first stone course near the photographer.
STEPS = [
    [244, 1156],
    [365, 1158],
    [484, 1158],
    [603, 1159],
    [725, 1161],
    [846, 1164],
    [966, 1165],
    [1086, 1166],
    [1206, 1167],
    [1327, 1167],
]
# Lower and upper right corners, ends of front edge, ends of each bank.
CORNERS = [[1550, 1020], [1549, 923], [402, 824], [1182, 835], [623, 768], [961, 770]]
# Reserve the vertical edges and central gap for a second reading.
CHECK = [[403, 856], [1182, 867], [763, 832], [825, 833], [770, 768], [819, 769]]


class Lens:
    def __init__(self, data):
        self.camera = alignment.camera(data['cameras']['front'])
        c = self.camera
        if c['sensor'] != 36 or c['size'] != [960, 720]:
            raise ValueError('Remeasure the unshifted 4:3 study')
        self.eye = np.array(c['eye'])
        self.f = c['lens'] * 1600 / 36
        direction = vector(np.array(c['aim']) - self.eye)
        right = vector(np.cross(direction, [0, 0, 1]))
        up = np.cross(right, direction)
        a = -c['roll_rad']
        self.axes = np.stack([cos(a) * right + sin(a) * up, sin(a) * right - cos(a) * up, direction])

    def pixels(self, world):
        uvw = (np.asarray(world) - self.eye) @ self.axes.T
        if np.any(uvw[..., 2] <= 0):
            raise ValueError('Behind the camera')
        return uvw[..., :2] * self.f / uvw[..., 2:] + [800, 600]

    def drop(self, points, alt):
        rays = np.column_stack([np.array(points) - [800, 600], np.full(len(points), self.f)]) @ self.axes
        return self.eye + rays * ((alt - self.eye[2]) / rays[:, 2:])

    def level(self, pitch):
        marks = self.drop(STEPS, self.eye[2] - 1)
        delta = np.linalg.norm(marks[-1] - marks[0])
        return self.eye[2] - pitch * (len(STEPS) - 1) / delta


def estimate(camera, pitch):
    z = camera.level(pitch)
    aim = alignment.YAW
    s = pitch / 0.60

    # Constrain yaw weakly to the library axis. Keep its camera fixed.
    def frame(a):
        return a[0], a[1], a[-1]

    def landmarks(a):
        _, _, w, h, setback, r, d, t, b, yaw = a
        front = 0.5 * w
        outer = 0.5 * r
        pts = [
            (front, 0, 0),
            (front, 0, h),
            (-outer, setback, t),
            (outer, setback, t),
            (-outer, d, b),
            (outer, d, b),
        ]
        pts.extend(
            [
                (-outer, setback, t - 0.311 * s),
                (outer, setback, t - 0.311 * s),
                (-0.306 * s, setback, t),
                (0.306 * s, setback, t),
                (-0.306 * s, d, b),
                (0.306 * s, d, b),
            ]
        )
        return camera.pixels([(*xy(frame(a), x, y), u + z) for x, y, u in pts])

    def residual(a):
        _, _, w, h, setback, r, d, t, b, yaw = a
        p = landmarks(a)[: len(CORNERS)]
        # End of the wall is cropped. Also constrain the two visible
        # intersections of the near wall with the left image boundary.
        u = camera.pixels([(*xy(frame(a), -w / 2, 0), i + z) for i in [0, h]])
        intercept = p[:2, 1] + p[:2, 0] * (u[:, 1] - p[:2, 1]) / (p[:2, 0] - u[:, 0])
        priors = np.array(
            [(setback / s - 3.44) / 0.82, (b - t) / (0.115 * s), (r / s - 7.88) / 0.47, (yaw - aim) / 1.15]
        )
        return np.r_[((p - CORNERS) / 3.3).ravel(), (intercept - [1002, 905]) / 4.0, priors]

    init = (*camera.drop([[787, 1012]], z)[0, :2], 12.0, 0.72, 3.44, 7.88, 21.0, 1.063, 1.063, aim)
    result = least_squares(residual, init, x_scale='jac')
    if not result.success:
        raise ValueError(result.message)
    a = result.x
    _, _, w, h, setback, r, d, t, b, yaw = a
    if not (
        8 < w < 17
        and h > 0.35
        and d > setback > 1
        and w > r > 4
        and t - 0.311 * s > h
        and b - 0.311 * s > h
    ):
        raise ValueError('Block or water level conflicts with the coping')

    def report(est, ref):
        diff = est - ref
        err = np.linalg.norm(diff, axis=1)
        return dict(
            marks=len(est),
            image_px=ref,
            rms_px=float(np.sqrt((err**2).mean())),
            max_px=float(err.max()),
            residual_px=diff.round(3).tolist(),
        )

    img = landmarks(a)
    return dict(
        frame=frame(a),
        paving_z=z,
        assumed_pitch=pitch,
        width=w,
        lip=h,
        start=setback,
        span=r,
        end=d,
        crown=t,
        rise=b - t,
        fit=report(img[:6], CORNERS),
        review=report(img[6:], CHECK),
    )


def split(model, camera):
    from scipy.optimize import minimize_scalar

    z = model['paving_z'] + model['crown'] + model['rise']

    def error(gap):
        world = [(*xy(model['frame'], side * gap / 2, model['end']), z) for side in (-1, 1)]
        return camera.pixels(world) - CHECK[-2:]

    result = minimize_scalar(lambda u: np.square(error(u)).sum(), bounds=(0.6, 1.6), method='bounded')
    if not result.success:
        raise ValueError('Check the terminal slot in the upper deck')
    return dict(opening_m=float(result.x), adapted_px=error(result.x).round(3).tolist())


def paving(m, params, rng):
    """Paving returns and setts, visible between the plinths."""
    w = params['width']
    m.box('joint', 0, 8.8, -0.52, 27.08, 35.0, 0.485)
    # Three courses of large slabs, set back from the first riser.
    for j in range(3):
        for i in range(-18, 19):
            u = i * 0.6 + 0.073
            m.box(
                rng.choice(['paving', 'paving_light', 'paving']),
                u,
                -3.103 + j * 0.60,
                -0.047,
                0.593,
                0.593,
                0.047 + rng.uniform(-0.002, 0.002),
            )
    for j in range(21):
        y = -3.476 - j * 0.108 if j < 10 else -1.544 + (j - 10) * 0.108
        for i in range(-59, 60):
            u = (i + 0.496 * (j % 2)) * 0.108
            if abs(u) < 4.25 and j < 10 or j >= 10:
                m.box(
                    rng.choice(['paving_dark', 'granite', 'granite', 'stone_path']),
                    u + rng.normal(0.0, 0.002),
                    y,
                    -0.046,
                    0.1,
                    0.10,
                    rng.uniform(0.039, 0.056),
                    angle=rng.uniform(-3, 3),
                    taper=(0.95, 0.95),
                )
    for i in range(-13, 14):
        m.box('paving_light', i * 0.51, -0.153, -0.054, 0.504, 0.293, 0.056)
    # Two plinths flanking the path. The central bronze is absent here.
    for side in (-1, 1):
        x = side * 4.64
        for j in range(3):
            m.box(
                'granite' if j < 2 else 'stone',
                x,
                -4.69,
                j * 0.282,
                3.30 - 0.484 * j,
                2.27 - 0.478 * j,
                0.279,
            )
        m.box('concrete', x, -4.69, 0.825, 1.59, 1.21, 0.581)
        length = params['end'] + 3.824
        for k in range(2):
            m.box(
                'paving' if k else 'concrete',
                side * (w * 0.5 + 1.53),
                length / 2,
                -0.35 + 0.323 * k,
                3.04,
                length - 0.01,
                0.321 if k == 0 else 0.03,
            )
        # Small stone coping on the green beds.
        for j in range(17):
            m.box('stone', side * 8.87, j * 1.5 + 0.752, -0.046, 0.49, 1.49, 0.424)
            m.box('granite', side * 8.87, j * 1.5 + 0.752, 0.378, 0.582, 1.496, 0.156)
        m.box('soil', side * 11.02, 12.0, -0.175, 3.73, 25.0, 0.527)
        m.box('stone', side * 5.65, length - 0.67, -0.038, 6.43, 0.52, 0.491)
        m.box('granite', side * 5.65, length - 0.67, 0.441, 6.46, 0.59, 0.132)
        for px, py in [(8.84, 24.21), (2.487, 24.22)]:
            m.box('stone', side * px, py, 0.434, 0.684, 0.694, 0.161)
            for i in [-1, 1]:
                m.box('stone', side * px + 0.21 * i, py, 0.574, 0.205, 0.544, 0.321)
            m.box('paving_light', side * px, py, 0.881, 0.791, 0.792, 0.426)
        m.box('soil', side * 7.49, 26.14, -0.209, 11.66, 2.63, 0.526)
        for j in range(9):
            m.box('paving_dark', side * 1.147, 23.25 + j * 0.42, -0.241, 2.285, 0.412, 0.614 + j * 0.045)
        for v in np.arange(0.1, 24.5, 0.623):
            for u in [9.655, 10.28]:
                m.instance(
                    'hedge_copper',
                    side * u,
                    v,
                    0.317,
                    rng.random() * 6.283,
                    (0.974, 0.995, rng.uniform(0.88, 1.03)),
                )
        for v in np.arange(25.44, 27.0, 0.641):
            for u in np.arange(2.31, 13.14, 0.553):
                m.instance(
                    'hedge_ruby',
                    side * u,
                    v,
                    0.331,
                    rng.random() * 6.283,
                    (1.069, 1.128, rng.uniform(1.34, 1.565)),
                )


def bare(m, x, y, rng):
    """Young, staked trees in the 2011 photograph, silhouette only."""
    root = np.array([x, y, 0.33])
    for v in [0.0, 1.75, 3.14, 4.88]:
        bottom = root + [1.11 * cos(v), 1.11 * sin(v), 0.02]
        m.tube('wood', bottom, root + [0.052 * cos(v), 0.052 * sin(v), 1.946], 0.036, 0.024, 8)
    m.tube('trunk', root, root + [0, 0, 2.1], 0.102, 0.079, 11)
    m.tube('oak', root + [0, 0, 1.695], root + [0, 0, 2.051], 0.125, n=11)

    def grow(a, d, n, r):
        p = a
        for i in range(8):
            end = p + d
            w = r * (1 - i * 0.116)
            m.tube('twig' if r < 0.022 else 'bark', p, end, w, w - 0.114 * r, n=6, caps=False)
            if n and i > 0:
                rot = rng.random() * 6.283
                e = vector(np.array([cos(rot), sin(rot), rng.uniform(0.09, 1.24)]) + vector(d) * 0.28)
                grow(end, e * np.linalg.norm(d) * rng.uniform(0.34, 0.601), n - 1, w * 0.52)
            p = end
            d = vector(vector(d) + rng.normal(0.0, 0.106, 3) + [0, 0, 0.13]) * np.linalg.norm(d)

    grow(root + [0.0, 0.0, 2.08], np.array([0.0, 0.0, 0.632 if x > 0 else 0.492]), 3, 0.094)


def water(m, p):
    """Dark-stone facings and two slotted stone benches over a shallow pool."""
    w, h, d, setback, d2, t = (p[k] for k in ['width', 'lip', 'end', 'start', 'span', 'crown'])
    length = d + 1.627
    m.box('joint', 0.0, length * 0.5, -0.042, w - 0.122, length - 0.178, h - 0.086)
    for side in [-1, 1]:
        for i in range(10):
            m.box(
                'black',
                (i - 4.5) * w / 10.0,
                length * 0.5 + side * (length - 0.133) * 0.5,
                -0.004,
                w / 10.0 - 0.003,
                0.133,
                h - 0.066,
            )
            m.box(
                'dark',
                (i - 4.5) * w / 10.0,
                length * 0.5 + side * (length - 0.247) * 0.5,
                h - 0.07,
                w / 10.0 - 0.002,
                0.246,
                0.07,
            )
        for j in range(21):
            n = (length - 0.496) / 21
            m.box(
                'dark', side * (w - 0.245) * 0.5, 0.247 + (j + 0.5) * n, -0.006, 0.244, n - 0.004, h + 0.006
            )
    m.box('mirror', 0.0, length * 0.5, h - 0.053, w - 0.489, length - 0.489, 0.012)
    # Short solid nose, deep shadow rebate under both banks, shallow slot.
    m.box('charcoal', 0.0, (d + setback) * 0.5 + 0.212, h - 0.079, d2 - 0.754, d - setback - 0.494, 0.145)
    m.box('slate', 0.0, (d + setback) * 0.5 - 0.014, h - 0.019, 0.979, d - setback - 0.042, 0.223)
    faces = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    for side in [-1, 1]:

        def width_at(f, y):
            half = 0.306 + (p['split']['opening_m'] / 2 - 0.306) * (y - setback) / (d - setback)
            return side * (half + f * (d2 * 0.5 - half))

        for i in range(3):
            for j in range(16):
                coords = []
                for k in range(2):
                    for u, v in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                        y = setback + (j + v) * (d - setback) / 16.0 + (0.002 if v == 0 else -0.002)
                        frac = (i + (u if side == 1 else 1 - u)) / 3
                        x = width_at(frac, y) + 0.00165 * (1 - 2 * u)
                        z = t - 0.311 * (1 - k) + p['rise'] * (y - setback) / (d - setback)
                        coords.append((x, y, z))
                m.poly('black', coords, faces)


def build(source, dest):
    camera = Lens(json.loads(source.read_bytes()))
    p = estimate(camera, 0.6)
    if p['fit']['max_px'] > 4 or p['review']['max_px'] > 16:
        raise ValueError('Check the library pose and the calibration photograph')
    p['split'] = split(p, camera)
    p['bracket'] = [estimate(camera, v) for v in [0.57, 0.63]]
    p['camera'] = camera.camera
    m = Mesh(p['frame'], p['paving_z'])
    water(m, p)
    g = Mesh(p['frame'], p['paving_z'])
    rng = np.random.default_rng(21012011)
    paving(g, p, rng)
    for x, y in [(-10.37, 8.913), (10.43, 9.04)]:
        bare(g, x, y, rng)
    dest.mkdir(parents=True)
    for name, geom in [('OldBasin', m), ('OldPavers', g)]:
        meta = geom.save(
            dest, name, 'DuFront', note='Geometry estimated from the winter 2011 library photograph'
        )
        print(name, meta['triangles'], meta.get('points', {}))
    (dest / 'model.json').write_text(json.dumps(p, indent=2, allow_nan=False) + '\n')
    print('width, paving Z, far gap', p['width'], p['paving_z'], p['split'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library', type=Path, help='library.json before the campus offset')
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    build(args.library, args.dest)
