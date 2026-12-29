"""One clump and a survey mask shared by native Cycles and the short film."""

from math import sin, cos, pi
import numpy as np


def turf():
    # The scatter's XYZ scales are ~.7, .7, .33. The tip should be 2-4 cm
    # above grade and the whole ribbon about 2-5 mm across at its widest.
    rng = np.random.default_rng(1662026)
    vertices = []
    faces = []
    ids = []
    for j in range(653):
        angle = 2.39996323 * j
        r = 0.61 * rng.random() ** 0.54
        stem = np.array([cos(angle) * r, sin(angle) * r, 0.0])
        turn = angle + rng.uniform(-2.17, 2.17)
        width = rng.uniform(0.0017, 0.0039)
        along = np.array([cos(turn), sin(turn), 0.0])
        side = np.array([-sin(turn), cos(turn), 0.0]) * width
        rise = np.array([0.0, 0.0, rng.uniform(0.065, 0.119) * (1.0 - 0.24 * r)])
        lean = along * rng.uniform(0.01, 0.059)
        a = stem - [0.0, 0.0, 0.039]
        b = stem + rise * 0.53 + lean * 0.23
        bend = side * 0.78 + along * rng.uniform(-0.0019, 0.0019)
        top = stem + lean + rise
        idx = len(vertices)
        vertices.extend([a - side, a + side, b - bend, b + bend, top])
        faces.extend([(idx, idx + 1, idx + 2), (idx + 1, idx + 3, idx + 2), (idx + 2, idx + 3, idx + 4)])
        ids.extend([int(rng.choice([0, 1, 2, 3], p=[0.27, 0.23, 0.39, 0.11]))] * 3)
    tags = ['tuft_61772d', 'tuft_455720', 'tuft_7a9736', 'tuft_a2a756']
    part = dict(
        v=np.asarray(vertices, 'f'),
        f=np.asarray(faces, 'i'),
        mids=np.asarray(ids, 'i'),
        smooth=np.ones(len(faces), bool),
    )
    return part, tags


def region(xy):
    a = 9.88 * pi / 180.0
    u, v = ((xy[:, :2] - [71.03, -429.55]) @ np.array([[cos(a), -sin(a)], [sin(a), cos(a)]])).T
    keep = (abs(u) < 20.0) & (v < 0.0) & (v > -13.0)
    return keep


def selection(xy):
    keep = region(xy)
    if not 900 < keep.sum() < 2400:
        raise ValueError('Unexpected gate lawn point count')
    return keep
