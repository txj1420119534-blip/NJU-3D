"""Joint study of the granite quay, column lights and Du Xia in the early dusk photograph.

Work in the library's unrotated setting-out axes. This solution is only for the
photographic study. It must not displace the site, the 2026 walk or the campus water.
"""

import argparse
import json
from pathlib import Path
import sys
from math import sin, cos, tan

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from calibrate import SOURCES
from plan import xyz

SHOT = SOURCES['dusk']
W, H = SHOT['size']
CONTROL = np.array(SHOT['controls'])
RESERVE = np.array(list(SHOT['check'].values()))
# x, top, estimated base. The first column is on the short south leg.
# Two more west of this group are intentionally not part of the fit.
LIGHTS = np.array(
    [
        [576, 560, 666],
        [966, 526, 674],
        [1204, 583, 680],
        [1327, 613, 681],
        [1399, 630, 683],
        [1450, 640, 684],
        [1484, 645, 685],
    ]
)
STONE = np.array([[952, 674], [464, 666], [952, 738], [464, 709]])
# X,Y,Z,yaw,pitch,roll,lens,shiftX,shiftY. The starting point matches
# the accessible camera in library/calibrate.py but allows a different bank.
EYE = np.array([83.7, -61.15, 1.3, -0.754, 0.031, -0.0038, 22.64, -0.078, 0.084])
# East wall plane, south wall plane, liquid level, cap, beacon height,
# spacing, first distance, south lamp station, return station.
PLAN = np.array([73.29, -46.1, -1.95, 0.066, 3.135, 15.7, 1.2, 60.0, 51.44])


def axes(q):
    yaw, pitch, roll, lens, sx, sy = q[3:9]
    right = np.array([cos(yaw), -sin(yaw), 0.0])
    forward = np.array([sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)])
    up = np.cross(right, forward)
    frame = np.stack((cos(roll) * right - sin(roll) * up, -sin(roll) * right - cos(roll) * up, forward))
    return frame, np.array([W * 0.5 - sx * W, H * 0.5 + sy * W]), lens * W / 36


def project(q, xyz):
    basis, principal, f = axes(q)
    v = (np.asarray(xyz) - q[:3]) @ basis.T
    if np.min(v[:, 2]) <= 0:
        raise ValueError('Points behind camera')
    return v[:, :2] / v[:, 2:] * f + principal


def lamp_locations(q):
    x, y, pool, cap, h, gap, d, short, end = q[9:]
    corners = [[x, y, cap], [end, y, cap], [x, y, pool], [end, y, pool]]
    poles = [[short, y + 1.15]] + [[x - 0.588, y + d + i * gap] for i in range(6)]
    endpoints = [[a, b, z] for a, b in poles for z in (h + cap, cap)]
    return corners, endpoints


def errors(q):
    corners, points = lamp_locations(q)
    lamps = project(q, points).reshape((-1, 2, 2))[:, [0, 0, 1], [0, 1, 1]] - LIGHTS
    edge = project(q, corners) - STONE
    building = project(q, CONTROL[:, :3]) - CONTROL[:, 3:]
    separate = project(q, RESERVE[:, :3]) - RESERVE[:, 3:]
    return building, separate, lamps, edge


def residual(q, water_sigma):
    cp, _, lp, mp = errors(q)
    prior = (q[9:] - PLAN) / [0.35, 0.55, water_sigma, 0.055, 0.46, 1.8, 0.775, 2.0, 1.3]
    camera = (q[:9] - EYE) / [6.0, 6.0, 1.2, 0.08, 0.063, 0.02, 2.5, 0.07, 0.07]
    return np.r_[(cp / 7).ravel(), (lp / [3.0, 3.0, 4.0]).ravel(), (mp / [6.0, 4.0]).ravel(), prior, camera]


def solve(water_sigma):
    lower = [79, -81, -1.1, -1.1, -0.13, -0.13, 18, -0.4, -0.26, 70, -50, -2.9, -0.27, 2.1, 11, 0.2, 54, 49]
    upper = [95, -55, 4.0, -0.46, 0.24, 0.14, 34, 0.4, 0.3, 76, -41, -0.91, 0.35, 4.5, 23, 3.0, 63, 55.0]
    fit = least_squares(
        residual, np.r_[EYE, PLAN], args=(water_sigma,), bounds=(lower, upper), loss='soft_l1'
    )
    if not fit.success or not np.isfinite(fit.x).all():
        raise ValueError('Camera fit failed')
    return fit.x


def rms(delta):
    return float(np.sqrt(np.mean(np.sum(delta * delta, axis=1))))


def report(q):
    building, check, lights, wall = errors(q)
    return dict(
        building_rms_px=rms(building),
        light_top_rms_px=rms(lights[:, :2]),
        light_base_rms_px=rms(lights[:, 2:]),
        wall_rms_px=rms(wall),
        withheld_px=dict(zip(SHOT['check'], check.tolist())),
    )


def document():
    q = solve(0.52)
    locked = solve(0.001)
    deviations = report(q)
    if (
        deviations['building_rms_px'] > 6.0
        or deviations['light_top_rms_px'] > 4.0
        or deviations['wall_rms_px'] > 5.5
        or not 1.2 < q[2] - q[11] < 1.8
    ):
        raise ValueError('Review joints and water level')
    # The two foreground lights are on another return. Intersect their
    # observed tops with a plane at the fitted height of the other seven.
    frame, principal, f = axes(q)
    pixel = np.array([[32, 586], [192, 558]])
    direction = np.column_stack(((pixel - principal) / f, np.ones(2))) @ frame
    west = q[:3] + direction * ((q[12] + q[13] - q[2]) / direction[:, 2:])
    corners, endpoints = lamp_locations(q)
    x, y, z, yaw, pitch, roll, lens, sx, sy = q[:9]
    aim = xyz(x + 100 * sin(yaw), y + 100 * cos(yaw), z + 100 * tan(pitch))
    camera = dict(eye=xyz(x, y, z), aim=aim, shift=[sx, sy], roll_rad=roll, lens=lens, size=[W, H])
    points = np.array(endpoints[::2] + corners)
    return dict(
        source=SHOT['url'],
        camera=camera,
        parameters=q.tolist(),
        lights=west[:, :2].tolist() + points[:7, :2].tolist(),
        residual=deviations,
        controls=dict(world=[xyz(*p) for p in points], screen=project(q, points).tolist()),
        fixed_water=dict(level=locked[11], residual=report(locked)),
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dest', type=Path)
    args = cli.parse_args()
    data = document()
    with args.dest.open('x') as stream:
        json.dump(data, stream, allow_nan=False, indent=2)
    print(data['residual'], data['fixed_water'])
