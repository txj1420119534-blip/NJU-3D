"""Path from the northern landing via the level 3 vestibule to a seminar room.

The path is a camera in the teaching-block library coordinate system. Apply
the same **single** platform offset as xl_hero_teach2 when assembling.
"""

from math import radians, cos, sin
from teaching_stairs import HEAD, FOOT, LENGTH, height

FPS = 24
SECONDS = 53
DOOR = 4.23
AISLE = 25.42


def curve(t, rows):
    """Timed cubic Hermite interpolation with given velocities (SI)."""
    if t <= rows[0][0]:
        return rows[0][1]
    for (a, x, u), (b, y, v) in zip(rows, rows[1:]):
        if t <= b:
            h = b - a
            r = (t - a) / h
            return x + (y - x) * r * r * (3 - 2 * r) + h * r * (1 - r) * (u * (1 - r) - v * r)
    return rows[-1][1]


def path(t):
    def approach(y):
        return HEAD[0] + (FOOT[0] - HEAD[0]) * (y - HEAD[1]) / (FOOT[1] - HEAD[1]) - 1.16

    if t < 26:
        y = curve(
            t, [(0.0, 57.31, -0.68), (4.0, 53.5, -1.14), (24.0, 30.29, -1.08), (26.0, 28.13, -1.08)]
        )
        x = approach(y)
    else:
        x = curve(
            t,
            [
                (26.0, approach(28.13), -0.018),
                (32.0, 10.67, -0.055),
                (35.0, 8.59, -0.88),
                (38.0, 5.91, -0.74),
                (41.0, DOOR + 0.02, -0.09),
                (42.0, DOOR, 0.0),
                (44.0, DOOR, -0.025),
                (47.0, 3.78, -0.51),
                (50.0, 1.32, -0.73),
                (53.0, -0.27, -0.153),
            ],
        )
        y = curve(
            t,
            [
                (26.0, 28.13, -1.08),
                (32.0, 21.62, -0.975),
                (35.0, 19.54, -0.207),
                (37.0, 19.363, 0.049),
                (38.0, 19.426, 0.123),
                (41.0, 20.89, 0.717),
                (44.0, 23.18, 0.785),
                (47.0, 25.247, 0.271),
                (49.0, AISLE, 0.016),
                (53.0, AISLE, 0.0),
            ],
        )
    dx, dy = HEAD[0] - FOOT[0], HEAD[1] - FOOT[1]
    along = ((x - FOOT[0]) * dx + (y - FOOT[1]) * dy) / LENGTH
    z = (
        sum(k * height(along + a) for a, k in ((-0.35, 1), (-0.17, 3), (0.0, 5), (0.17, 3), (0.35, 1)))
        / 13.0
    )
    az = curve(
        t,
        [
            (0, 182.0, -0.15),
            (7, 180.6, 0.0),
            (24, 181.0, 0.0),
            (29.0, 184.0, 4.0),
            (33.0, 230.0, 15.0),
            (36.0, 270.0, 11.0),
            (39.0, 309.0, 17.0),
            (42.0, 355.0, 6.5),
            (44.0, 359.0, -3.0),
            (47.0, 329.0, -18.0),
            (50.0, 281.0, -9.5),
            (53.0, 268.0, -0.49),
        ],
    )
    tilt = curve(
        t,
        [
            (0, 9.15, 0.15),
            (13.0, 10.0, 0.0),
            (20.0, 7.9, -1.04),
            (25.0, -0.25, -1.5),
            (30.0, -2.72, 0.4),
            (35.0, 0.2, 0.0),
            (42.0, -0.8, -0.4),
            (48.0, -3.7, -0.4),
            (53.0, -0.2, 0.0),
        ],
    )
    lens = curve(
        t,
        [
            (0.0, 26.5, 0.0),
            (23.0, 23.45, -0.094),
            (34.0, 21.15, -0.18),
            (45.0, 20.75, 0.0),
            (53.0, 23.75, 0.0),
        ],
    )
    return x, y, z + 1.59, radians(az), radians(tilt), lens


def shots(row):
    a = row['yaw']
    u, v = row['anchor']
    for frame in range(SECONDS * FPS):
        x, y, z, az, tilt, lens = path(frame / FPS)
        eye = [u + cos(a) * x - sin(a) * y, v + sin(a) * x + cos(a) * y, z]
        aim = [
            eye[0] + 10 * sin(az - a) * cos(tilt),
            eye[1] + 10 * cos(az - a) * cos(tilt),
            z + 10 * sin(tilt),
        ]
        yield dict(eye=eye, aim=aim, lens=lens, size=[1600, 900], sensor=36)


def pack(data):
    row = data['buildings']['r2531861']
    sections = [
        (1, 'north approach'),
        (97, 'first flight'),
        (577, 'upper landing'),
        (745, 'foyer'),
        (834, 'corridor'),
        (993, 'classroom'),
        (1129, 'aisle'),
    ]
    return dict(
        segments=sections,
        attribution=data['index']['attribution'],
        collection='xl_hero_teach2',
        fps=FPS,
        seconds=SECONDS,
        frames=list(shots(row)),
    )
