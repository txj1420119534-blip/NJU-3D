"""Rooftop silhouettes for the two science blocks seen in xl-5-07.

The reference resolves casings, walkways and highlights on curved metal.
Only exterior shells are depicted. Positions within the parapet, sizes and
connections hidden by other objects are schematic. Clear the open courts.
"""

from math import cos, sin, pi, tau

from kit import SWATCHES, Batch

SWATCHES.update(sci_sky_sheet='7298be', sci_zinc='918981', sci_aqua='abcccd', sci_ribbon='d9dcd1')


class Deck(Batch):
    """Keep roof parts relative to their deck, including linked modules."""

    def __init__(self, base, height):
        super().__init__(base.kit, base.geometry, (base.x, base.y), base.a)
        self.level = height

    def turn(self, x, y, a=0):
        return Deck(super().turn(x, y, a), self.level)

    def add(self, label, vertices, faces):
        points = [(x, y, z + self.level) for x, y, z in vertices]
        self.validate([z - self.level for _, _, z in points])
        super().add(label, points, faces)

    @staticmethod
    def validate(heights):
        if not heights or min(heights) < -0.025 or max(heights) > 7.0:
            raise ValueError('Roof ornament outside relative envelope')

    def repeat(self, key, fn, x=0, y=0, z=0, scale=1):
        ob = super().repeat(key, fn, x, y, z + self.level, scale)
        self.validate([z + pt[2] for pt in ob.bound_box])
        return ob


def sweep(g, x, y, z, diameter, turn):
    """Closed quarter elbow in the YZ plane with a constant circular section.

    Start +Z and finish +Y. The binormal of every ring is the X axis.
    """
    v = []
    faces = []
    n, m = 14, 7
    for j in range(m + 1):
        t = (pi / 2) * (j / m)
        for i in range(n):
            r = turn + sin(tau * i / n) * diameter * 0.5
            v.append((x + cos(tau * i / n) * diameter * 0.5, y + turn - r * cos(t), z + r * sin(t)))
    for i in range(n):
        for j in range(m):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    faces.extend((tuple(range(n)), tuple(m * n + i for i in range(n - 1, -1, -1))))
    g.add('aluminium', v, faces)


def cylinder(g, x, y, diameter, h):
    g.box('ashlar', x, y, 0.0, diameter + 0.41, diameter + 0.41, 0.23)
    g.rod('aluminium', (x, y, 0.192), (x, y, h), diameter, 18)
    for f in (0.216, 0.541, 0.811, 0.975):
        g.rod('nickel', (x, y, f * h), (x, y, f * h + 0.056), diameter + 0.074, 18)
    g.rod('steel', (x, y, h - 0.04), (x, y, h + 0.168), diameter + 0.123, 18)
    g.rod('ash', (x, y, h + 0.166), (x, y, h + 0.195), diameter, 18)
    for j in range(3):
        k = 0.73 + j * (h - 1.09) * 0.357
        g.rod('darkmetal', (x, y - 0.444 * diameter, k), (x, y - 0.541 * diameter, k), 0.288, 12)
        g.rod('steel', (x, y - 0.529 * diameter, k), (x, y - 0.572 * diameter, k), 0.221, 12)


def casing(g):
    """Repeated external shroud with short riser and standing seams."""
    cylinder(g, 0.0, 0.0, 1.66, 2.1)
    g.box('steel', -0.33, 0.06, 0.22, 0.069, 2.31, 0.072)
    for dx in (-0.447, 0.447):
        for y in (-0.888, 0.896):
            g.box('steel', dx, y, 0.18, 0.075, 0.073, 1.98)
    g.rod('aluminium', (0, 0, 2.09), (0, 0, 2.64), 0.838, 14)
    sweep(g, 0.0, 0.0, 2.64, 0.838, 0.766)
    g.rod('aluminium', (0, 0.748, 3.406), (0, 4.882, 3.406), 0.838, 14)
    for y in (0.89, 2.265, 3.48, 4.828):
        g.rod('nickel', (0, y - 0.037, 3.406), (0, y + 0.037, 3.406), 0.924, 14)
    g.rod('darkmetal', (0, 4.88, 3.406), (0, 4.917, 3.406), 0.725, 14)
    for dx in (-0.552, 0.552):
        g.box('steel', dx, 3.52, 0.014, 0.063, 0.073, 3.04)
    g.box('nickel', 0.0, 3.52, 2.922, 1.24, 0.123, 0.098)


def upright(g):
    """Weather hood and collars above the service screen."""
    g.rod('steel', (0, 0, 0.0), (0, 0, 0.269), 1.604, 14)
    g.rod('aluminium', (0, 0, 0.236), (0, 0, 3.321), 1.271, 18)
    for k in (1.05, 2.315, 3.26):
        g.rod('nickel', (0, 0, k), (0, 0, k + 0.068), 1.347, 18)
    g.rod('shadow', (0, 0, 3.297), (0, 0, 3.676), 1.09, 18)
    g.rod('aluminium', (0, 0, 3.61), (0, 0, 3.75), 1.717, 18)
    g.rod('steel', (0, 0, 3.735), (0, 0, 4.059), 1.711, 18, 0.081)


def guard(g, x, y, length, z):
    if not 0.0 <= z < 3.0:
        raise ValueError('Use parapet height relative to the roof deck')
    n = max(2, round(length / 1.97))
    for j in range(n + 1):
        u = x + j * length / n
        g.box('steel', u, y, z, 0.06, 0.06, 1.08)
    for h in (0.448, 1.022):
        g.box('nickel', x + length * 0.5, y, z + h, length + 0.067, 0.067, 0.064)


def environment(g):
    """West elevation. 13 m deep wing, backed by a courtyard in the middle."""
    # Avoid placing opaque rack walls between the camera and the stair tower.
    guard(g, 0.22, -0.288, 9.06, 1.312)
    guard(g, 19.26, -0.288, 50.95, 1.313)
    guard(g, 0.18, 10.94, 50.66, 0.0)
    south_return(g)
    for x in (3.48, 9.7, 21.02, 36.5, 39.71, 54.12, 59.64, 66.23):
        a = g.turn(x, 2.7)
        cylinder(a, 0.0, 0.0, 1.735, 4.453)
        a.rod('aluminium', (0, 0, 4.306), (0, 0, 4.553), 0.689, 14)
        sweep(a, 0.0, 0.0, 4.515, 0.689, 0.772)
        a.rod('aluminium', (0, 0.762, 5.287), (0, 3.35, 5.287), 0.689, 14)
        for y in (0.854, 2.17, 3.201):
            a.rod('nickel', (0, y, 5.287), (0, y + 0.063, 5.287), 0.75, 14)
        a.turn(0, 4.11, pi).repeat('sci_turn', lambda r: sweep(r, 0.0, 0.0, 4.519, 0.689, 0.768))
        a.rod('aluminium', (0, 4.11, 0.03), (0, 4.11, 4.54), 0.689, 14)
    for j in range(10):
        x = 4.91 + 6.716 * j
        if j not in (0, 2, 5, 8):
            g.repeat('sci_white_unit', casing, x, 6.56)
        for y in (1.024, 8.314):
            for dx in (-0.686, 0.694):
                g.box('nickel', x + dx, y, 0.0, 0.078, 0.086, 2.985)
            g.box('steel', x, y, 2.891, 1.51, 0.123, 0.089)
    for k in (1.024, 8.314):
        for dx, z, w in ((-0.316, 3.127, 0.29), (0.26, 3.225, 0.491)):
            g.rod('aluminium', (0.41, k + dx, z), (70.15, k + dx, z), w, 12)
            for i in range(31):
                a = 1.16 + 2.264 * i
                g.rod('nickel', (a, k + dx, z), (a + 0.058, k + dx, z), w + 0.056, 12)
    cabin(g, 26.0, 7.79, 5.438, 4.251, 3.086, False)


def cabin(g, x, y, w, d, height, blue):
    """Limestone stair enclosure with a shallow contrasting cap."""
    g.box('white', x, y, 0, w, d, height)
    g.box('sci_sky_sheet' if blue else 'aluminium', x, y, height - 0.043, w + 0.39, d + 0.46, 0.194)
    g.box('sci_panel', x - w * 0.5, y + 0.26, 0.108, 0.134, 1.347, 2.53)
    for i in range(11):
        g.box('steel', x - w * 0.5 - 0.078, y + 0.26, 1.39 + 0.098 * i, 0.052, 1.201, 0.045)
    for i in range(13):
        g.box('sci_brise', x + (i - 6) * w / 13, y, height + 0.147, 0.019, d + 0.44, 0.028)


def highhood(g):
    """Silhouette visible above the south return in the aerial view."""
    cylinder(g, 0, 0, 1.746, 4.805)
    g.rod('aluminium', (0, 0, 4.73), (0, 0, 5.69), 0.662, 16)
    sweep(g, 0, 0, 5.68, 0.662, 0.771)
    g.rod('aluminium', (0, 0.766, 6.451), (0, 4.565, 6.451), 0.662, 16)
    for y in (0.86, 2.46, 4.478):
        g.rod('steel', (0, y, 6.451), (0, y + 0.061, 6.451), 0.722, 16)
    end = g.turn(0, 5.326, pi)
    sweep(end, 0, 0, 5.68, 0.662, 0.771)
    end.rod('aluminium', (0, 0, 0.0), (0, 0, 5.69), 0.662, 16)


def south_return(g):
    # Above the rear parapet the projection compresses the rows almost into
    # a single line. Use the entire 23 m end bay; leave the inner court clear.
    for x, y in [(51.7, 21.8), (52.1, 33.82)]:
        cabin(g, x, y, 5.072, 5.2, 3.872, y > 30)
    for i, y in enumerate((14.37, 19.22, 24.47, 30.93, 36.038, 42.47, 48.73, 55.81, 61.48)):
        f = g.turn(66.87, y, pi * 0.5)
        if i in (0, 2, 3, 5, 6, 8):
            f.repeat('sci_high_silhouette', highhood)
        else:
            f.repeat('sci_white_unit', casing)
        f.repeat('sci_white_unit', casing, -1.873, 7.182)
        f.turn(-1.873, 14.853, pi).repeat('sci_end_drop', bend)
    for x in (56.61, 63.47, 69.33):
        for dx, h, w in ((-0.37, 3.513, 0.51), (0.4, 3.41, 0.416)):
            g.rod('aluminium', (x + dx, 10.16, h), (x + dx, 64.31, h), w, 14)
            for i in range(19):
                y = 10.97 + 2.897 * i
                g.rod('nickel', (x + dx, y, h), (x + dx, y + 0.06, h), w + 0.061, 14)
        for y in (10.35, 16.52, 25.32, 32.87, 40.05, 46.52, 53.41, 61.14, 64.26):
            for dx in (-0.678, 0.68):
                g.box('steel', x + dx, y, 0, 0.087, 0.086, 3.217)
            g.box('aluminium', x, y, 3.107, 1.514, 0.125, 0.142)
    # Walkway rail bears on the slab, not on a remote plane.
    guard(g.turn(70.2, 12.14, pi * 0.5), 0, 0, 53.19, 0.0)


def chemistry(g, wide):
    """Three service lines east of the west face, interrupted at the court."""
    if wide:
        # The inner court begins 15.5 m behind the parapet and runs from
        # x=27.5 m to x=49.1 m along this wing.
        banks = [(4.1, 8), (23.0, 4), (54.4, 4)]
        xs = (5.25, 17.38, 59.43)
        length = 65.23
    else:
        banks = [(2.48, 3), (11.07, 3), (19.75, 4)]
        xs = (4.223, 13.63, 22.94)
        length = 29.24
    guard(g, 0.16, 0.071, length - 0.38, 2.488)
    for j, (origin, count) in enumerate(banks):
        for k in range(count):
            x = origin + 2.312 * k
            for i in range(5):
                if wide and x > 25.45 and x < 50.84 and i > 0:
                    continue
                if i == 3 and (j + k) % 4 == 1:
                    continue
                f = g.turn(x, 4.934 + i * 9.14)
                f.repeat('sci_white_unit', casing)
                f.turn(0.0, 7.671, pi).repeat('sci_end_drop', bend)
    for x in xs:
        for i in range(5):
            y = 5.737 + i * 9.14
            if i % 2 == 0:
                g.repeat('sci_stack_cap', upright, x + 1.014, y + 2.983)
            f = g.turn(x - 2.91, y + 2.986, -pi * 0.5)
            f.rod('aluminium', (0.0, 0.0, 2.59), (0.0, 6.53, 2.59), 0.586, 14)
            for t in (0.17, 1.68, 3.91, 5.784):
                f.rod('steel', (0.0, t, 2.59), (0.0, t + 0.061, 2.59), 0.652, 14)
    # Sheet metal band continues round the gable, with isolated drain slots.
    g.box('sci_zinc', length - 0.162, 32.49, 0.013, 0.303, 65.07, 2.427)
    for j in range(17):
        t = 2.138 + 3.731 * j
        g.box('steel', length + 0.016, t, 0.281, 0.064, 0.24, 1.514)
    g.box('nickel', length - 0.139, 32.53, 2.439, 0.418, 65.19, 0.084)


def bend(g):
    sweep(g, 0.0, 0.0, 2.64, 0.838, 0.766)
    g.rod('aluminium', (0, 0.753, 3.406), (0, 2.793, 3.406), 0.838, 14)
    g.rod('aluminium', (0.0, 0.0, 0.005), (0.0, 0.0, 2.669), 0.838, 14)
