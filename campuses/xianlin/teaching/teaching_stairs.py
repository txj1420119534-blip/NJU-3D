"""The north approach and inter-building walkway. Camera and mesh share stair rules."""

from math import hypot, atan2, pi, cos, sin

# In metres, relative to the northern court (not the shared campus datum).
HEAD = (12.00, 30.30)
FOOT = (11.74, 53.52)
FLIGHTS = 4
TREADS = 12
RISE = 7.60
LANDING = 1.5
ANGLE = atan2(HEAD[1] - FOOT[1], HEAD[0] - FOOT[0]) - pi / 2
LENGTH = hypot(HEAD[0] - FOOT[0], HEAD[1] - FOOT[1])
RUN = (LENGTH - (FLIGHTS - 1) * LANDING) / FLIGHTS
PITCH = RUN / TREADS
STEP = RISE / (FLIGHTS * TREADS)


def height(along):
    return sum(
        RISE / FLIGHTS * max(0.0, min(1.0, (along - k * (RUN + LANDING)) / RUN)) for k in range(FLIGHTS)
    )


def slope(g, label, x, y, width, run, z, h, depth):
    from kit import CUBE

    a, b = x - width / 2, x + width / 2
    pts = [
        (a, y, z - depth),
        (b, y, z - depth),
        (b, y + run, z + h - depth),
        (a, y + run, z + h - depth),
        (a, y, z),
        (b, y, z),
        (b, y + run, z + h),
        (a, y + run, z + h),
    ]
    g.add(label, pts, CUBE)


def rise(g, y, z, width, run, h, count, guards=True):
    pace = run / count
    step = h / count
    slope(g, 'ashlar', 0.0, y, width - 0.082, run, z, h, 0.37)
    for j in range(count):
        tread_top = z + (j + 1) * step
        v = y + pace * (j + 0.5)
        g.box('course_stone', 0.0, v, tread_top - step, width, pace, step - 0.038)
        g.box('ashlar', 0.0, v, tread_top - 0.038, width + 0.016, pace, 0.038)
        for off in (0.038, 0.063):
            g.box('course_bead', 0.0, y + pace * j + off, tread_top, width - 0.416, 0.009, 0.0017)
    if guards:
        for sign in (-1, 1):
            side = sign * (width / 2 + 0.123)
            slope(g, 'course_alabaster', side, y, 0.23, run, z + 0.841, h, 1.253)
            slope(g, 'course_return', side, y, 0.277, run, z + 0.893, h, 0.052)
            g.rod('steel', (side, y, z + 1.073), (side, y + run, z + h + 1.073), 0.057, 9)
            for j in range(4):
                t = (j + 0.5) / 4
                g.box('steel', side, y + run * t, z + h * t + 0.873, 0.038, 0.053, 0.208)


def south_access(f, center):
    """Two short flights at the foot of the two-storey open portal."""
    g = f.turn(center, -0.64)
    rise(g, 0.0, 0.0, 6.14, 3.13, 1.9, 12, False)
    g.box('paver', 0.0, 3.795, 1.631, 6.14, 1.33, 0.269)
    rise(g, 4.46, 1.90, 6.14, 3.13, 1.9, 12, False)
    g.box('paver', 0.0, 8.229, 3.531, 6.14, 1.278, 0.269)
    for sign in (-1, 1):
        x = sign * 3.18
        for k in range(2):
            q = k * 4.46
            z = k * 1.9
            slope(g, 'course_alabaster', x, q, 0.21, 3.13, z + 0.82, 1.9, 1.19)
            g.box('course_alabaster', x, q + 3.795, z + 1.51, 0.21, 1.33, 1.21)
            g.rod('steel', (x, q, z + 1.0), (x, q + 3.13, z + 2.9), 0.052, 9)
            g.box('steel', x, q + 3.795, z + 2.877, 0.051, 1.331, 0.049)
    g.box('course_warm', 0.0, 2.63, 7.018, 6.44, 0.21, 0.582)
    g.box('course_warm', 0.0, 5.16, 10.926, 6.44, 0.28, 0.57)


def north_access(g):
    f = g.turn(*FOOT, ANGLE)
    # Finish the approach before the first riser. The pavement rises to
    # +/- 0 at the adopted pad. The final landing is tangent to the deck.
    width = 6.061
    f.box('ashlar', 0.0, -2.17, -0.206, width + 0.57, 4.34, 0.206)
    for j in range(1, 5):
        f.box('course_joint', 0.0, -0.849 * j, -0.006, width + 0.55, 0.012, 0.008)
    for k in range(FLIGHTS):
        y = k * (RUN + LANDING)
        z = RISE * k / FLIGHTS
        rise(f, y, z, width, RUN, RISE / FLIGHTS, TREADS)
        if k < FLIGHTS - 1:
            a = z + RISE / FLIGHTS
            v = y + RUN + LANDING / 2
            f.box('ashlar', 0.0, v, a - 0.37, width, LANDING, 0.37)
            for side in (-1, 1):
                f.box('course_warm', side * 2.66, v, -0.88, 0.67, 0.832, a + 0.51)
                x = side * (width / 2 + 0.123)
                f.box('course_alabaster', x, v, a - 0.412, 0.23, LANDING, 1.253)
                f.box('course_return', x, v, a + 0.841, 0.277, LANDING, 0.052)
                f.box('steel', x, v, a + 1.046, 0.056, LANDING, 0.054)
    # No shifting the entire building or pad to make the last tread line up.
    from kit import CUBE

    x, y = HEAD
    dx, dy = cos(ANGLE) * width / 2, sin(ANGLE) * width / 2
    trapezoid = ((x - dx, y - dy), (x + dx, y + dy), (x + dx, y - 0.15), (x - dx, y - 0.15))
    g.add('ashlar', [(a, b, z) for z in (RISE - 0.35, RISE) for a, b in trapezoid], CUBE)


def footbridge(group):
    from facade import rail

    # Mapped centreline on the north and south elevations.
    start = (-89.145735, -206.455598)
    end = (-84.599687, -233.312981)
    span = hypot(end[0] - start[0], end[1] - start[1])
    f = group.side(start, end)
    f.box('ashlar', span / 2, 0.0, 3.311, span, 4.64, 0.489)
    for sign in (-1, 1):
        y = sign * 2.263
        f.box('course_stone', span / 2, y, 3.288, span, 0.228, 0.507)
        rail(f, span / 2, y, 3.80, span, 'steel', 1.117, 5)
        for t in (0.236, 0.758):
            f.box('course_warm', span * t, sign * 1.91, -0.73, 0.707, 0.707, 4.05)
        for k in range(23):
            f.box('aluminium', (k + 0.5) * span / 23, y, 3.81, 0.038, 0.056, 1.102)
