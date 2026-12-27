"""Register both cube panoramas at the west gate to the map in metres.

The earlier 16.75-unit solution supplies *ratios* only. The shared scale
comes from two long building fronts seen from both panorama centres. No
letter or background point from the 2013 photograph enters the objective.
"""

from pathlib import Path
import json
import sys
import argparse
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entry import camera
import west

HEIGHT = -4.06
FOCAL = (1280, 2112)
# vr.nju.edu.cn, demo.xml. xl-5-14 at 2560 px, xl-5-07 at 4224 px.
# Faces left/front/right share one camera centre and one orientation per station.
# Corners on the fitted masonry. Letters are reserved for verification.
BLOCKS = (
    {
        ('l', 'cap'): [(1, 2108, 418)],
        ('l', 'cornice'): [(1, 2133, 472)],
        ('l', 'beam'): [(1, 2146, 663)],
        ('l', 'foot'): [(1, 2124, 1413), (2, 2249, 1420), (12, 2363, 1399)],
        ('l', 'step'): [(1, 2129, 1219), (2, 2251, 1227), (12, 2366, 1217)],
        ('f', 'foot'): [
            (4, 93, 1444),
            (5, 260, 1444),
            (6, 785, 1412),
            (7, 820, 1426),
            (8, 924, 1427),
            (9, 1088, 1405),
            (10, 1151, 1423),
            (11, 1238, 1425),
            (13, 304, 1406),
        ],
        ('f', 'step'): [
            (4, 106, 1227),
            (5, 279, 1232),
            (6, 790, 1240),
            (7, 826, 1254),
            (8, 927, 1253),
            (9, 1089, 1239),
            (10, 1154, 1265),
            (11, 1237, 1268),
            (13, 305, 1226),
        ],
        ('f', 'cap'): [(2, 1293, 609)],
        ('f', 'cornice'): [(2, 1263, 672)],
        ('f', 'beam'): [(2, 1244, 814)],
    },
    {
        ('f', 'cap'): [(0, 3208, 3755), (1, 3214, 3818), (2, 3650, 3946), (3, 3637, 3887)],
        ('f', 'beam'): [(1, 3219, 3862), (2, 3641, 3999)],
        ('f', 'foot'): [
            (1, 3218, 4047),
            (2, 3249, 4051),
            (4, 3324, 4085),
            (5, 3352, 4096),
            (7, 3494, 4143),
            (8, 3524, 4154),
            (10, 3606, 4187),
            (11, 3647, 4200),
        ],
        ('f', 'step'): [(7, 3495, 4104), (8, 3525, 4110), (10, 3607, 4144), (11, 3641, 4152)],
    },
)
# id, exterior ring index, ground face and pixel coordinates, air face and coordinates
TIES = (
    ('r2534398', 1, 'f', 1412, 861, 'r', 78, 3087),
    ('r2534398', 2, 'f', 2175, 1034, 'r', 1331, 2695),
    ('r9602132', 10, 'l', 2008, 641, 'f', 2677, 2780),
    ('r9602132', 9, 'l', 1543, 835, 'f', 2208, 2715),
    ('r9602132', 2, 'l', 1362, 912, 'f', 1928, 2670),
    ('r9602132', 1, 'l', 1068, 1035, 'f', 1238, 2579),
)
# Further roof corners not used to fit the scale. The correspondence at
# chemistry SE is uncertain, towards the roofs of the connecting bridges.
CHECK = (
    ('r9602132', 5, 2213, 2544),
    ('r9602132', 11, 2821, 2526),
    ('r8460599', 1, 1899, 2424),
    ('r8460599', 8, 2877, 2498),
    ('r8460599', 9, 2904, 2453),
    ('r2534398', 22, 3634, 2536),
    ('r2534398', 20, 3912, 2553),
    ('r2534398', 15, 4107, 2518),
)
TOWER = {
    'nw': (1683, 603, 438, 2788),
    'ne': (1622, 641, 389, 2774),
    'sw': (1818, 656, 659, 2734),
    'gallery': (1570, 894, 352, 3001),
}
# Gate pose and ratio, two camera poses [XYZ, clockwise yaw, pitch, roll in degrees],
# tops of the two parapets. Initial poses from individual fits to the gate.
INITIAL = np.array(
    [
        -817.8852,
        384.534,
        -70.45,
        0.7528,
        -830,
        380.5,
        -2.67,
        100.53,
        0.51,
        -1.53,
        -899.314,
        365.29,
        63.065,
        44.949,
        -0.068,
        0.027,
        20.34,
        23.82,
    ]
)
SIGMA = np.array([9, 4, 5, 0.29, 13, 9, 0.5, 8, 0.45, 1.3, 18, 8, 15, 9, 0.28, 0.28, 2.01, 2.74])


def rotate(angle):
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    return np.array([[c, s], [-s, c]])


def orientation(cam):
    return camera([*cam[:3], 1.0, *np.radians(cam[3:])])[2]


def project(cam, i, face, points):
    x, y, z = orientation(cam) @ (np.asarray(points) - cam[:3]).T
    a, b, h = {'f': (x, y, z), 'l': (z, y, -x), 'r': (-z, y, x)}[face]
    return FOCAL[i] * (1 + np.stack([a / h, b / h], axis=-1))


def views(solution):
    """Include pitch-induced roll on the adjacent faces of each cube."""
    out = {}
    for key, i, face in [
        ('CubeGround', 0, 0),
        ('CubeChem', 0, -1),
        ('CubeGate', 1, 0),
        ('CubeStair', 1, 1),
    ]:
        cam = np.array(solution['camera'][i])
        right, down, front = orientation(cam)
        axis = front if not face else right * face
        r = np.cross(axis, [0.0, 0.0, 1.0])
        r /= np.linalg.norm(r)
        roll = np.arctan2(-np.dot(down, r), np.dot(np.cross(axis, r), down))
        out[key] = dict(
            eye=cam[:3].tolist(),
            aim=(cam[:3] + axis * 24.0).tolist(),
            roll_rad=roll,
            aspect=1.0,
            lens=18.0,
            mood='day',
            ev=0.942,
        )
    return out


def masonry(q):
    model = west.model(q)
    model['cap'].append([8.375, q[13] / 2, q[10]])
    for k in ('foot', 'step'):
        for j in (2, 5):
            model[k].append(np.array(model[k][j]) + [0, q[3], 0])
    groups = {}
    for i, view in enumerate(BLOCKS):
        for (face, name), items in view.items():
            pts = groups.setdefault((i, face), [])
            for j, u, v in items:
                pts.append((model[name][j], [u, v]))
    return {k: tuple(map(np.asarray, zip(*v))) for k, v in groups.items()}


def pose(x, i):
    return x[4 + 6 * i : 10 + 6 * i]


def relative(x):
    cam = pose(x, 0)
    return np.r_[
        ((cam[:2] - x[:2]) @ rotate(-x[2])) / x[3], (cam[2] - HEIGHT) / x[3], cam[3] + x[2], cam[4:]
    ]


def corners(path):
    data = json.loads(path.read_text())
    rec = {k['id']: k for k in data['items']}
    keys = {row[0] for row in (*TIES, *CHECK)}
    return {k: np.asarray(rec[k]['geometry']['coordinates'][0]) for k in keys}


def errors(x, grid, obs):
    gate = []
    for (i, face), (xyz, uv) in obs.items():
        world = np.column_stack([xyz[:, :2] @ rotate(x[2]), xyz[:, 2]]) * x[3] + [*x[:2], HEIGHT]
        gate.append((i, project(pose(x, i), i, face, world) - uv))
    roofs = []
    for k, n, f, u, v, g, a, b in TIES:
        pt = [*grid[k][n], x[16 + int(k != 'r2534398')]]
        roofs.append([project(pose(x, 0), 0, f, pt) - [u, v], project(pose(x, 1), 1, g, pt) - [a, b]])
    return gate, np.asarray(roofs)


def fit(grid, obs, skip=-1):
    def residual(x):
        gate, roofs = errors(x, grid, obs)
        terms = [(x - INITIAL) / SIGMA]
        terms.extend(delta.ravel() / (4 if i else 10) for i, delta in gate)
        terms.extend(r.ravel() / (13 if j == 1 else 9) for j, r in enumerate(roofs) if j != skip)
        return np.concatenate(terms)

    solution = least_squares(residual, INITIAL, x_scale=SIGMA, loss='soft_l1', f_scale=1.7)
    if not solution.success or not 0.4 < solution.x[3] < 1.5:
        raise ValueError('Check the map and panorama correspondences')
    return solution.x


def intersect(x, u, v, a, b):
    origin = np.array([pose(x, i)[:3] for i in range(2)])
    rays = np.array(
        [
            [u / 1280 - 1, v / 1280 - 1, 1] @ orientation(pose(x, 0)),
            [1, b / 2112 - 1, 1 - a / 2112] @ orientation(pose(x, 1)),
        ]
    )
    t = np.linalg.lstsq(rays.T * [1, -1], origin[1] - origin[0], rcond=None)[0]
    ends = origin + t[:, None] * rays
    return dict(
        xyz=ends.mean(0).round(3).tolist(), gap_m=round(float(np.linalg.norm(ends[1] - ends[0])), 3)
    )


def holdout(x, grid, q):
    # The 2013 gate pins the camera relative to the sculpture. The building
    # corner in that photograph did not supply a tie point for either fit.
    def check_old(centre, angle, scale, top):
        p = np.r_[(grid['r2534398'][1] - centre) @ rotate(-angle), top - HEIGHT] / scale
        delta = west.project(q, 1, [p])[0] - [766, 198]
        return [*delta.round(2).tolist(), round(float(np.linalg.norm(delta)), 2)]

    offsets = {}
    for k, n, u, v in CHECK:
        pt = [*grid[k][n], x[16 + int(k != 'r2534398')]]
        offsets[f'{k}/{n}'] = (project(pose(x, 1), 1, 'f', pt) - [u, v]).round(2).tolist()
    old = np.array([-823.3, 384.7]) + np.array([0.56, -5.42]) @ rotate(-69.8)
    return dict(
        roofs_px=offsets,
        median_px=round(float(np.median(np.linalg.norm(list(offsets.values()), axis=1))), 2),
        old_photo_before=check_old(old, -69.8, 1.0, -2.6 + 21.52),
        old_photo_revised=check_old(x[:2], x[2], x[3], x[16]),
    )


def report(path, detail=False):
    q = west.solve()
    grid, obs = corners(path), masonry(q)
    x = fit(grid, obs)
    gate, roof = errors(x, grid, obs)

    def rms(a):
        return round(float(np.sqrt(np.mean(np.sum(a * a, axis=-1)))), 3)

    doc = dict(
        centre_m=x[:2].tolist(),
        bearing_ccw_from_east=x[2],
        scale=x[3],
        width_m=16.75 * x[3],
        height_m=q[10] * x[3],
        parapet_z=x[16:].tolist(),
        camera=[pose(x, i).tolist() for i in (0, 1)],
        gate_rms_px=[rms(np.concatenate([d for i, d in gate if i == j])) for j in (0, 1)],
        roofs_rms_px=[rms(roof[:, i]) for i in (0, 1)],
        holdout=holdout(x, grid, q),
        stair_tower={k: intersect(x, *v) for k, v in TOWER.items()},
    )
    if detail:
        doc['leave_one_roof_out_width_m'] = [
            round(16.75 * fit(grid, obs, j)[3], 3) for j in range(len(TIES))
        ]
    return x, doc


def check_glyphs(x, triangles, panorama):
    """Independent check in the *unwarped* public ground cubemap."""
    import cv2

    b, g, r = cv2.split(cv2.imread(str(panorama)))
    if b.shape != (2560, 2560):
        raise ValueError('Expected xl-5-14 front at L3')
    out = {}
    camera = relative(x)
    with np.load(triangles, allow_pickle=False) as data:
        scale = float(data['west_scale']) if 'west_scale' in data else 1.0
        boxes = [(255, 466), (480, 525), (683, 578), (862, 632)]
        for i, (u, v) in enumerate(boxes):
            crop = np.s_[v - 85 : v + 86, u - 80 : u + 81]
            photo = (r[crop].astype('i') - b[crop] > 36) & (g[crop] > 90) & (r[crop] > 150)
            mask = np.zeros((171 * 4, 161 * 4), 'u1')
            for key in ('west_xyz', 'west_returns'):
                pts = data[key + str(i)].reshape(-1, 3) / scale
                image = project(camera, 0, 'f', pts)
                for tri in np.rint(4 * (image - [u - 80, v - 85])).astype('i').reshape(-1, 3, 2):
                    cv2.fillConvexPoly(mask, tri, 255)
            ink = cv2.resize(mask, (161, 171), interpolation=cv2.INTER_AREA) >= 128
            if not ink.any() or not photo.any():
                raise ValueError('Empty relief or reference')
            shift = np.mean(np.argwhere(ink), axis=0) - np.mean(np.argwhere(photo), axis=0)
            out['南京大學'[i]] = dict(
                iou=round(float((ink & photo).sum() / (ink | photo).sum()), 4),
                offset_uv_px=shift[::-1].round(2).tolist(),
                distance_px=round(float(np.linalg.norm(shift)), 2),
            )
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map', type=Path)
    parser.add_argument('--sensitivity', action='store_true')
    parser.add_argument('--cameras', type=Path, help='Write four square Blender views to a new file')
    parser.add_argument('--gold', nargs=2, type=Path, metavar=('GILDING_NPZ', 'GROUND_F'))
    args = parser.parse_args()
    x, doc = report(args.map, args.sensitivity)
    if args.gold:
        doc['xl-5-14'] = check_glyphs(x, *args.gold)
    if args.cameras:
        with args.cameras.open('x') as out:
            json.dump(views(doc), out, indent=1, allow_nan=False)
    print(json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False))
