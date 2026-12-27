"""Bidirectional check of the Xianlin west gate using the older front and back views.

All observations use geometric image coordinates. The solver's 16.75-unit
span is a gauge. Apply the precinct scale for metric dimensions and world cameras.
"""

import numpy as np
from scipy.optimize import least_squares
import sys
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from entry import camera

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus'))
import portico

# Corners at foot and cap of each plinth: rear left, near left, near right.
# Front photo coordinates at 50% width minus the contact-sheet left inset.
data = [
    {
        'foot': [
            [285, 1751],
            [359, 1795],
            [544, 1781],
            [822, 1717],
            [954, 1739],
            [1099, 1728],
            [1460, 1660],
            [1638, 1665],
            [1737, 1656],
            [1790, 1624],
            [1978, 1626],
            [2062, 1614],
        ],
        'step': [
            [294, 1436],
            [370, 1436],
            [546, 1434],
            [822, 1424],
            [951, 1423],
            [1092, 1421],
            [1453, 1408],
            [1624, 1406],
            [1726, 1403],
            [1784, 1396],
            [1968, 1393],
            [2054, 1391],
        ],
        'cap': [[274, 306], [369, 125], [2049, 514]],
        'cornice': [[301, 381], [385, 234], [2025, 576]],
        'beam': [[331, 600], [401, 524], [2002, 765]],
        'shaft': [
            [402, 559],
            [545, 575],
            [947, 636],
            [1069, 649],
            [1594, 728],
            [1683, 741],
            [1927, 778],
            [1998, 789],
        ],
        'edge': [[332, 646], [839, 705], [1450, 785], [1771, 826]],
        'names': [[1014, 489], [1152, 518], [1290, 537], [1422, 566], [1540, 581], [1638, 604]],
    },
    {
        'foot': [
            [902, 731],
            [1051, 741],
            [1093, 737],
            [1053, 709],
            [1184, 719],
            [1214, 716],
            [1218, 690],
            [1326, 695],
            [1347, 691],
            [1310, 681],
            [1397, 682],
            [1414, 678],
        ],
        'step': [
            [896, 591],
            [1040, 582],
            [1080, 581],
            [1049, 588],
            [1172, 579],
            [1200, 578],
            [1214, 582],
            [1316, 578],
            [1337, 577],
            [1308, 579],
            [1387, 575],
            [1403, 575],
        ],
        'cap': [[827, 38], None, [1387, 192]],
        'cornice': [[847, 76], [1006, 19], [1380, 218]],
        'beam': [[876, 195], [1009, 161], [1372, 301]],
        'shaft': [
            [1011, 174],
            [1045, 186],
            [1139, 226],
            [1167, 237],
            [1284, 281],
            [1303, 288],
            [1357, 307],
            [1374, 314],
        ],
        'edge': [[879, 210], [1065, 253], [1211, 301], [1298, 329]],
        'names': [[1160, 165], [1205, 185], [1244, 207], [1286, 224]],
    },
]
# occluded foot corners and less reliable edges
for unit in ('step', 'foot'):
    for k in (3, 6, 9):
        data[1][unit][k] = None
for k in (1, 2, 3):
    data[1]['edge'][k] = None
centre = np.array([[1288, 966], [816, 459]])
q0 = np.array(
    [
        7.05,
        2.7,
        1.26,
        2.49,
        2.18,
        1.09,
        0.998,
        7.78,
        7.94,
        9.84,
        10.36,
        15.8,
        2.4,
        3.0,
        -10.0,
        -17.0,
        1.60,
        2420.0,
        0.47,
        0.18,
        0.00,
        -20.0,
        -10.0,
        1.68,
        1440.0,
        0.79,
        0.16,
        0.0,
    ]
)
sigma = np.array(
    [
        0.39,
        0.47,
        0.18,
        0.58,
        0.35,
        0.21,
        0.195,
        0.8,
        0.8,
        1.1,
        1.1,
        0.55,
        0.54,
        0.51,
        6,
        7,
        0.37,
        220.0,
        0.35,
        0.07,
        0.035,
        7.0,
        5.0,
        0.48,
        320.0,
        0.42,
        0.11,
        0.055,
    ]
)


def model(q):
    outer, inner, w, d, h, shaft, depth, piers, low, high, top, beam, bd, cd = q[:14]
    xs = [-outer, -inner, inner, outer]

    def base(z):
        return [[x + i * w / 2, j * d / 2, z] for x in xs for i, j in [(-1, 1), (-1, -1), (1, -1)]]

    def bar(w, d, z):
        return [[-w / 2, d / 2, z], [-w / 2, -d / 2, z], [w / 2, -d / 2, z]]

    return dict(
        foot=base(0.0),
        step=base(h),
        cap=bar(16.75, cd, top),
        cornice=bar(beam + 0.37, bd + 0.32, high),
        beam=bar(beam, bd, low),
        shaft=[[x + i * shaft / 2, -(d + w * -0.15) / 2, piers] for x in xs for i in (-1, 1)],
        edge=[[x - shaft / 2, (d - w * 0.15) / 2, piers] for x in xs],
    )


def project(q, i, xyz):
    eye, f, r = camera(q[14 + i * 7 : 21 + i * 7])
    v = (np.array(xyz) - eye) @ r.T
    return centre[i] + f * v[:, :2] / v[:, 2:]


# Reserve transverse edges, shaft cap corners and the two middle plinths
# at ground level. The names are also excluded from the resection.
def observations(q):
    for i in (0, 1):
        for key, xyz in model(q).items():
            pixels = project(q, i, xyz)
            for j, (p, obs) in enumerate(zip(pixels, data[i][key])):
                if obs is None:
                    continue
                check = key in {'edge', 'shaft'} or (key == 'foot' and (j in (3, 4, 5, 6, 7, 8) or j == 0))
                yield i, key, j, p - np.array(obs), check


def residual(q):
    err = []
    for i, key, j, delta, check in observations(q):
        if check:
            continue
        sd = dict(foot=6.0, step=4.0, cap=2.5, cornice=3.9, beam=4.0)[key]
        err.extend(delta / sd * (1.85 if i else 1.0))
    outer, inner, w, d, h, shaft, depth, piers, low, high, top, beam, bd, cd = q[:14]
    err.extend(
        [
            (bd - d + 0.12) / 0.17,
            (shaft - w + 0.19) / 0.09,
            (piers - low + 0.194) / 0.05,
            (depth - shaft * 0.94) / 0.13,
            (top - high - 0.525) / 0.17,
            (cd - bd - 0.67) / 0.17,
            ((beam * 0.5 - outer) - w / 2 - 0.115) / 0.19,
        ]
    )
    err.extend((q - q0) / sigma)
    return np.array(err)


def solve():
    return least_squares(residual, q0, x_scale=sigma, loss='soft_l1', f_scale=1.6).x


def summary(q):
    summary = []
    checks = list(observations(q))
    for i in (0, 1):
        report = {}
        for check, k in ((False, 'fit'), (True, 'check')):
            values = np.array([np.linalg.norm(a) for j, t, n, a, c in checks if j == i and c == check])
            report[k] = dict(
                n=len(values),
                rms=float(np.mean(values**2) ** 0.5),
                median=float(np.median(values)),
                max=float(values.max()),
            )
        summary.append(report)
    return summary


def anchors(q, i):
    eye, f, r = camera(q[14 + i * 7 : 21 + i * 7])
    obs = np.array(data[i]['names'])
    dirs = np.column_stack(((obs - centre[i]) / f, np.ones(len(obs)))) @ r
    return (eye + dirs * ((-q[12] / 2 - 0.06 - eye[1]) / dirs[:, 1:2]))[:, [0, 2]]


def views(q):
    from math import cos, sin, radians

    a = radians(portico.SITE[2])
    centre3d = np.array([*portico.SITE[:2], -4.06])
    out = {}
    for i, tag in enumerate(['West2011', 'West2013']):
        t = a + (np.pi if i == 0 else 0)
        c, s = cos(t), sin(t)
        basis = np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
        pos, f, r = camera(q[14 + 7 * i : 21 + 7 * i])
        pos *= portico.SCALE
        eye = pos @ basis + centre3d
        aim = eye + np.linalg.norm(pos) * r[2] @ basis
        out[tag] = dict(
            eye=eye.tolist(),
            aim=aim.tolist(),
            lens=f * 36 / (2 * centre[i, 0]),
            aspect=centre[i, 0] / centre[i, 1],
            roll_rad=q[20 + 7 * i],
            mood='day',
            ev=0.83,
        )
    return out


def transform(q):
    import cv2

    plane = np.float32([[-8.0, 8.0], [8.0, 8.0], [8.0, 11.0], [-8.0, 11.0]])
    image = project(q, 0, np.insert(plane, 1, -1.351, axis=1))
    return cv2.getPerspectiveTransform(image.astype('f'), plane)


def check_relief(q, i, image, triangles):
    """Compare the actual exported faces to gold pixels within hand-picked boxes.

    This is an in-sample image check. The old picture provided the outlines
    of the rear inscription. The later photo constrains the layout only.
    """
    import cv2
    import hashlib

    pins = (
        '883a2f745d3521d2a4fcb776bd6e123884a62aeabda37b81aa2d4f4c7b14a0f1',
        '9c6f5356e40ce62ccc0e73e6cfbe5cbf9ed5d06f838495e007dfcf1a770ae40a',
    )
    if hashlib.sha256(image.read_bytes()).hexdigest() != pins[i]:
        raise ValueError('Wrong or resampled western gate reference')
    crops = ([960, 1105, 1231, 1375, 1489, 1597, 1686], [2266, 2370, 2450, 2532, 2620])[i]
    labels = ('學大央中立國', '南京大學')[i]
    prefix = ('central_xyz', 'west_xyz')[i]
    rgb = cv2.imread(str(image))
    t, b = ((420, 651), (199, 531))[i]
    rows = []
    for index, (left, r, char) in enumerate(zip(crops, crops[1:], labels)):
        scale = float(triangles['west_scale']) if 'west_scale' in triangles else 1.0
        xyz = triangles[prefix + str(index)] / scale
        pixels = project(q, i, xyz.reshape(-1, 3)) * (1 + i)
        mesh = np.zeros(((b - t) * 4, (r - left) * 4), 'u1')
        for tri in np.rint((pixels - [left, t]) * 4).astype('i').reshape(-1, 3, 2):
            cv2.fillConvexPoly(mesh, tri, 255)
        face = cv2.resize(mesh, (r - left, b - t), interpolation=cv2.INTER_AREA) >= 128
        if i:
            # Only the outward-facing inscription uses a separate vector source.
            # The rear contours already include foreshortened edges in the photo.
            sides = triangles['west_returns' + str(index)] / scale
            returns = project(q, i, sides.reshape(-1, 3)) * (1 + i)
            for tri in np.rint((returns - [left, t]) * 4).astype('i').reshape(-1, 3, 2):
                cv2.fillConvexPoly(mesh, tri, 255)
        mask = cv2.resize(mesh, (r - left, b - t), interpolation=cv2.INTER_AREA) >= 128
        blue, green, red = cv2.split(rgb[t:b, left:r].astype('i'))
        scores = []
        for threshold in ((37, 45, 53), (34, 42, 50))[i]:
            gold = (red - blue > threshold) & (green > 67) & (red > 95)
            union = np.count_nonzero(gold | mask)
            if not mask.any() or not gold.any():
                raise ValueError('Missing face or no visible reference for ' + char)
            scores.append(round(float(np.count_nonzero(gold & mask) / union), 5))
        gold = (red - blue > (45, 42)[i]) & (green > 67) & (red > 95)
        face_score = np.count_nonzero(gold & face) / np.count_nonzero(gold | face)
        delta = np.argwhere(mask).mean(0) - np.argwhere(gold).mean(0)
        rows.append(
            dict(
                letter=char,
                triangles=len(xyz),
                iou=scores[1],
                threshold_tests=scores,
                face_iou=round(float(face_score), 5),
                centre_error_px=round(float(np.linalg.norm(delta)), 4),
            )
        )
    return dict(mean_iou=round(float(np.mean([o['iou'] for o in rows])), 5), characters=rows)


if __name__ == '__main__':
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument('directory', type=Path)
    p.add_argument('--relief', nargs=3, type=Path, metavar=('TRIANGLES', 'INNER_2011', 'OUTER_2013'))
    a = p.parse_args()
    q = solve()
    report = dict(
        dimensions=q[:14].tolist(),
        camera=q[14:].tolist(),
        fits=summary(q),
        name_centre_estimates_xz=[anchors(q, i).tolist() for i in range(2)],
        old_face_inverse_homography=transform(q).tolist(),
        reference_size=[[2576, 1932], [1632, 918]],
        gauge=16.75,
        metres_per_unit=portico.SCALE,
        span_m=16.75 * portico.SCALE,
        dimensions_m=(q[:14] * portico.SCALE).tolist(),
    )
    if a.relief:
        geometry, *photos = a.relief
        with np.load(geometry, allow_pickle=False) as triangles:
            report['in_sample'] = [check_relief(q, i, f, triangles) for i, f in enumerate(photos)]
    a.directory.mkdir(exist_ok=False, parents=True)
    for name, doc in [('report', report), ('cameras', views(q))]:
        (a.directory / (name + '.json')).write_text(json.dumps(doc, indent=2, allow_nan=False) + '\n')
    print(json.dumps(report['fits']))
