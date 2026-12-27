"""Envelope and floor openings of the two teaching blocks, in metres."""

from dataclasses import dataclass
from math import pi
from teaching_windows import TOP, FLOORS, upper, lower
from facade import rail, glazing


@dataclass(frozen=True)
class Court:
    first: bool
    hx: float
    hy: float
    well: tuple

    def walls(self, g):
        x, y = self.hx, self.hy
        return (
            (g.turn(-x, -y), 2 * x),
            (g.turn(x, -y, pi / 2), 2 * y),
            (g.turn(x, y, pi), 2 * x),
            (g.turn(-x, y, -pi / 2), 2 * y),
        )

    def returns(self, g):
        u, v, w, t = self.well
        return (
            (g.turn(w, v, pi), w - u),
            (g.turn(w, t, -pi / 2), t - v),
            (g.turn(u, t), w - u),
            (g.turn(u, v, pi / 2), t - v),
        )


SOUTH = Court(True, 42.20, 30.04, (-28.35, -10.03, 28.75, 13.72))
NORTH = Court(False, 38.0, 30.30, (-24.12, -14.27, 25.0, 10.10))


def plate(g, label, z, depth, rect, voids):
    """Keep stair shafts clear by intersecting scanline slabs with rectangle holes."""
    x0, y0, x1, y1 = rect
    breaks = {y0, y1}
    for _, v, _, t in voids:
        if y0 < v < y1:
            breaks.add(v)
        if y0 < t < y1:
            breaks.add(t)
    lines = sorted(breaks)
    for a, b in zip(lines, lines[1:]):
        head = x0
        for u, v, w, t in sorted(voids):
            if v >= b or t <= a or w <= head or u >= x1:
                continue
            if u > head:
                g.box(label, (head + u) / 2, (a + b) / 2, z - depth, u - head, b - a, depth)
            head = max(head, w)
        if head < x1:
            g.box(label, (head + x1) / 2, (a + b) / 2, z - depth, x1 - head, b - a, depth)


def slabs(g, block):
    x, y = block.hx, block.hy
    rect = (-x + 0.06, -y + 0.15, x - 0.06, y - 0.15)
    for k, z in enumerate(FLOORS):
        holes = [block.well]
        if k == 1:
            # Stair and half-landings rising from the south colonnade.
            center = -28.71 if block.first else -20.4
            holes.append((center - 3.41, -y - 0.21, center + 3.41, -y + 8.23))
        if k == 2 and not block.first:
            holes.append((x - 7.0, -0.45, x + 0.11, 6.86))
        if k == 3:
            center = -28.71 if block.first else -20.4
            holes.append((center - 3.37, -y - 0.21, center + 3.37, -y + 6.60))
            if not block.first:
                holes.append((8.34, y - 10.0, 15.66, y + 0.1))
        depth = 0.21 if k else 2.12
        plate(g, 'deck' if k == 5 else 'paver', z, depth, rect, holes)


def header(f, left, right, z0, z1):
    mid = (left + right) / 2
    width = right - left
    f.box('course_stone', mid, 0.06, z0, width, 1.13, z1 - z0)
    if z1 - z0 > 0.78:
        n = max(1, round(width / 1.24))
        for j in range(1, n):
            f.box(
                'course_joint', left + j * width / n, -0.508, z0 + 0.008, 0.011, 0.01, z1 - z0 - 0.016
            )


def opening_row(f, width, block, side, k):
    """Widths follow the iterated frame; blank ends take up map differences."""
    first = block.first
    ends = side in (1, 3)
    count = 11 if ends else 20 if first else 18
    pitch = 4.0
    x0 = (width - (count - 1) * pitch) / 2
    if side == 0:
        x0 = 3.49 if first else 3.60
    if side == 2:
        x0 = 4.0
    if side == 1 and not first:
        x0 = 3.5
        count = 12
    z = FLOORS[k]
    left = x0 - 2.0
    right = x0 + (count - 0.5) * pitch
    header(f, 0, left, z - 0.319583333, z + 3.580416667)
    header(f, right, width, z - 0.319583333, z + 3.580416667)
    for n in range(count):
        x = x0 + n * pitch
        if k < 4 and side == 0 and n in ((2, 3) if first else (3, 4)):
            continue
        if not first and side == 2:
            if n in (5, 6) and k < 4:
                continue
            if n == 15:
                continue
        if not first and side == 1 and n in (7, 8) and k == 2:
            continue
        if first and side == 2 and n == 17:
            continue
        variant = 'wide'
        if side == 2 and not first:
            # P27, reduced openings alternate jambs between rows.
            narrow = ((2, 7, 11, 13), (2, 9, 11, 13), (2, 7, 11, 13))[k - 2]
            if n in narrow:
                variant = 'left' if n != 9 else 'right'
        elif side == 0 and not first:
            if n in ((2, 7, 11, 13) if k == 4 else (8, 11, 14)):
                variant = 'left'
        elif n % 5 == 2 and k == 4:
            variant = 'left'
        elif n % 5 == 3 and k < 4:
            variant = 'right'
        live = not first and side == 2 and k == 2 and 7 <= n <= 10
        seed = (n + 2 * k + side) % 4
        tag = 'teach_u_%s_%d_%d' % (variant, seed, live)
        ob = f.repeat(tag, lambda target: upper(target, variant, seed, live), x, 0.0, z, pitch / 3.6)
        ob.scale.z = 3.9 / 3.6


def piers(f, width, block, side):
    first = block.first
    span = 2.0
    n = int((width - 3.98) / span)
    margin = (width - n * span) / 2
    for a in (0, width - margin):
        f.box('course_alabaster', a + margin * 0.5, 1.79, 0, margin, 0.614, 6.85)
    for j in range(n):
        x = margin + (j + 0.5) * span
        stair = 13.49 if first else 17.60
        if side == 0 and abs(x - stair) < 3.42:
            continue
        if side == 2 and not first and abs(x - 26.0) < 3.96:
            continue
        if side == 1 and not first and abs(x - 33.50) < 3.93:
            continue
        bridge = width - 12.0 if first and side == 2 else 46.32 if not first and side == 0 else None
        setback = 5.26
        high_pass = (side == 3 and j > n - 5) or (
            side == 0 and (x < stair - 3.5 or (not first and 45.0 < x < 57.0))
        )
        low_pass = high_pass or (not first and side == 0 and 21.0 < x < 38.0)
        for k, z in enumerate((0.0, 3.8)):
            if not k and side == 1 and not first and abs(x - 16.52) < 2.01:
                continue
            if low_pass if k == 0 else high_pass:
                if j % 4 == 1 or (x < stair and j == 0):
                    f.box('course_warm', x, 1.93, z, 0.85, 1.21, 3.05 if k else 3.8)
                passage = not k and side == 0 and not first and 21.0 < x < 38.0
                if not passage and not (bridge and abs(bridge - x) < 3.0):
                    glazing(f, x, setback, z + 0.04, span, 2.982 if k else 3.718, 'glass_sage', 2)
                continue
            if bridge and abs(bridge - x) < 2.5:
                glazing(f, x, 1.04, z + 0.07, span, 2.94 if k else 3.642, 'glass_shadow', 2)
                continue
            seed = (j + 2 * k) % 4
            ob = f.repeat(
                'teach_l_%d_%d' % (k, seed),
                lambda target: lower(target, seed, k),
                x,
                1.474,
                z,
                span / 1.8,
            )
            ob.scale.z = 3.05 / 3.0 if k else 3.8 / 3.6
    if side == 0 and not first:
        # Keep the lower arcade behind the two car-width openings clear.
        for cx in (22.0, 30.0, 38.0):
            for y in (5.343, 11.663):
                f.box('course_warm', cx, y, 0.0, 0.746, 0.795, 3.71)
        for cx in (26.0, 34.0):
            for y in (5.343, 11.663):
                f.box('course_alabaster', cx, y, 3.22, 7.288, 0.541, 0.383)
    if side == 0:
        center = 13.49 if first else 17.60
        for sign in (-1, 1):
            f.box('course_alabaster', center + sign * 3.62, 4.04, 0.0, 0.46, 8.04, 6.85)
    if side == 2 and not first:
        f.box('course_warm', 26.0, 1.63, 0.0, 8.0, 0.31, 6.85)


def envelope(g, block):
    for side, (f, w) in enumerate(block.walls(g)):
        for k in range(2, 5):
            opening_row(f, w, block, side, k)
        a = 13.49 if block.first else 17.60
        breaks = [(0.0, a - 3.63), (a + 3.63, w)] if side == 0 else [(0.0, w)]
        if side == 1 and not block.first:
            breaks = [(0.0, 29.87), (37.13, w)]
            for j, glyph in enumerate('思源楼'):
                f.letters(glyph, w - 1.83, -0.532, 19.31 - j * 1.471, 1.19, 'aluminium')
        for left, right in breaks:
            header(f, left, right, 6.85, 7.280416667)
        header(f, 0.0, w, 18.980416667, TOP - 0.077)
        f.box('pewter', w / 2, 0.053, TOP - 0.077, w, 1.163, 0.077)
        piers(f, w, block, side)
        if side == 2 and not block.first:
            f.letters('教学楼', 26.0, -0.535, 20.127, 1.132, 'aluminium', spacing=2.778)
    for i in range(4):
        f, w = block.walls(g)[i]
        f.box('course_stone', -0.2525, -0.2525, 6.85, 0.505, 0.505, TOP - 6.927)
        f.box('pewter', -0.26425, -0.26425, TOP - 0.077, 0.5285, 0.5285, 0.077)


def courtyard(g, block):
    for i, (f, width) in enumerate(block.returns(g)):
        n = round(width / 4.13)
        bay = width / n
        live = i == 2 and not block.first
        for k, z in enumerate(FLOORS[:-1]):
            for j in range(n):
                x = (j + 0.5) * bay
                f.box('course_alabaster', x - bay / 2 + 0.17, 0.286, z, 0.34, 0.47, FLOORS[k + 1] - z)
                opening = i == 0 and not block.first and not k and 5 <= j <= 9
                if not opening and not (live and k == 2):
                    glazing(f, x, 1.827, z + 0.074, bay, 3.097, 'glass_silver', 3)
            if k > 0:
                f.box('course_warm', width / 2, 0.05, z - 0.213, width, 0.28, 0.621)
                f.box('course_alabaster', width / 2, 0.124, z + 0.408, width, 0.286, 0.528)
                f.box('course_return', width / 2, 0.121, z + 0.936, width, 0.307, 0.049)
                rail(f, width / 2, 0.125, z + 0.985, width, 'steel', 0.248, 1)
        f.box('course_warm', width / 2, 0.132, 19.30, width, 0.36, 1.08)
        f.box('pewter', width / 2, 0.132, 20.38, width, 0.44, 0.085)
