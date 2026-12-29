"""Nanyong links and the facades they pierce. Local X crosses the ridge.

See E1/E2 and completion photographs A13/A15/A19/A20, V around 200 s.
The exact routing of the top-floor returns and the short garden connection
is provisional. Keep the opening schedule shared by the envelope and decks.
"""
from math import hypot
from facade import glazed, local, red_bays

# Centre y, level index (ground=0). All dimensions in metres.
EAST_CROSSING = 49.247
LINKS = ((-31., 3), (-68.5, 4), (-102.5, 3), (-138.8, 2))


def portal(m, p, q, z, high):
    """A real opening with return reveals, two jambs and a recessed header."""
    length = hypot(q[0] - p[0], q[1] - p[1])
    clear = min(3.17, high - z - .21)
    for a, b in ((0, .125), (length - .125, length)):
        m.wall('anodized', local(p, q, a), local(p, q, b), z, z + clear, .36)
    m.wall('steel', p, q, z + clear, z + clear + .105, .384)
    m.wall('graphite', p, q, z + clear + .105, high, .203)
    m.wall('light', local(p, q, .28, .091), local(p, q, length - .28, .091),
           z + clear - .026, z + clear, .07)
    m.wall('alum', p, q, z + .001, z + .012, .32)


def envelope(m, a, b, levels, stories, doors, seed=0, glass_second=False):
    """Build bays up to each jamb and stop the sill there, including at roof."""
    length = hypot(b[0] - a[0], b[1] - a[1])
    for j in range(1, stories + 1):
        z = levels[j]
        intervals = []
        for level, cx, cy, width in doors:
            if j != level:
                continue
            r = hypot(cx - a[0], cy - a[1])
            intervals.append((max(.0, r - width / 2), min(length, r + width / 2)))
        pos = 0.
        for left, right in sorted(intervals) + [(length, length)]:
            if left - pos > .001:
                p = local(a, b, pos)
                q = local(a, b, left)
                if j == stories:
                    m.wall('bluebrick', p, q, z, z + .82, .493)
                    m.wall('alum', p, q, z + .82, z + .913, .568)
                elif left - pos < 1.3:
                    m.wall('bluebrick', p, q, z, levels[j + 1], .46)
                elif glass_second and j == 1:
                    glazed(m, p, q, z, levels[j + 1] - .35, 1.68, ('vision', 'jade', 'sky'),
                           'iron', cross=1)
                    m.wall('iron', p, q, levels[j + 1] - .35, levels[j + 1], .385)
                else:
                    red_bays(m, p, q, z, 1, 2.76, levels[j + 1] - z, .69,
                             seed=seed + j * 7, cap=False, storey=j - 1, top_storey=stories - 2)
            if j < stories and right > left:
                portal(m, local(a, b, left), local(a, b, right), z, levels[j + 1])
            pos = right


def transversal(x, y, X, Y, side, levels, stories, m, seed):
    """Short ends opening onto the south elbow and the north-south link."""
    if side == 0 and abs(y + 130.2) < .01 and x == -31.25:
        envelope(m, (x, y), (X, y), levels, stories, [(2, -16.37, y, 3.6)], seed)
    elif side == 0 and x == 42 and y == -76:
        envelope(m, (x, y), (X, y), levels, stories, [(2, EAST_CROSSING, y, 3.35)], seed)
    elif side == 2 and x == 42 and Y == -94:
        envelope(m, (X, Y), (x, Y), levels, stories, [(2, EAST_CROSSING, Y, 3.35)], seed)
    else:
        return False
    return True


def ridge_sides(s, f, g, levels):
    toward_west = [(j, -13.25, y, 3.82) for y, j in LINKS[:3]]
    toward_west += [(1, -13.25, -49.66, 3.3), (2, -13.25, -68.86, 3.15)]
    envelope(f, (-13.25, -130.2), (-13.25, -4.2), levels, 5, toward_west, glass_second=True)
    for i, (y, level) in enumerate(LINKS):
        start = -22. - 36 * i
        doors = [(level, 18.2, y, 3.82)]
        if i == 1:
            doors += [(1, 18.2, -73.98, 2.95), (2, 18.2, -60.17, 3.55)]
            doors.append((2, 18.2, -73.98, 2.95))
        if i == 2:
            doors += [(1, 18.2, -96.58, 2.86), (2, 18.2, -96.58, 2.86)]
        if i == 3:
            doors += [(1, 18.2, -132.51, 3.34)]
        envelope(f, (18.2, start), (18.2, start - 18), levels, 4, doors, i)
        glazed(g, (18.2, start), (18.2, start - 18), .03, 5.14, 1.5, 'vision', 'iron')
    # Entrance to the outer east wing from each planted court.
    for station in (-49., -121.):
        for a, b in ((station + 9, station + 1.61), (station - 1.61, station - 9)):
            glazed(g, (42, a), (42, b), .03, 5.08, 1.51, 'jade', 'charcoal')
        portal(g, (42, station + 1.61), (42, station - 1.61), .0, 5.11)


def glass_corridor(m, a, b, z, width=4.25):
    """Exterior mullions, inner fall guard, light trough and visible soffit."""
    L = hypot(b[0] - a[0], b[1] - a[1])
    def point(u, v, h):
        return (*local(a, b, u, v), z + h)
    def strip(mat, lo, hi, d, offset=0):
        m.wall(mat, local(a, b, 0, offset), local(a, b, L, offset), z + lo, z + hi, d)
    strip('iron', -.46, -.086, width + .19)
    strip('walk', -.089, .022, width)
    strip('roof', 3.56, 3.924, width + .18)
    strip('pearl', 3.427, 3.56, width)
    for side in (-1, 1):
        edge = side * width / 2
        p, q = local(a, b, 0, edge), local(a, b, L, edge)
        glazed(m, p, q, .026 + z, 3.52 + z, 1.51, 'clear', 'iron', cross=0, mull=.085)
        strip('graphite', -.017, .409, .06, edge + side * .048)
        strip('vision', 2.916, 3.54, .061, edge + side * .048)
        for h in (.44, 2.93):
            strip('iron', h, h + .048, .112, edge)
        m.rail(point(.14, edge * .89, .027), point(L - .14, edge * .89, .027),
               1.07, 1.58, mat='steel')
        strip('light', 3.395, 3.431, .093, edge * .79)
        strip('grey_tile', .022, .028, .228, edge * .87)
    for i in range(1, round(L / 2)):
        r = i * L / round(L / 2)
        for h in (-.462, 3.42):
            m.beam('steel', point(r, -width / 2, h), point(r, width / 2, h), .024, .012)
    for i in range(1, round(L / 3.0)):
        r = i * L / round(L / 3.0)
        m.cylinder('light', *local(a, b, r), z + 3.38, z + 3.43, .116, 12)


def links(s, levels):
    m = s.east('nanyong_bridges', '南雍楼 | 四条跨脊连廊与过街廊')
    for i, (y, level) in enumerate(LINKS):
        x = -13.25 if i < 3 else -14.29
        glass_corridor(m, (x, y), (18.21, y), levels[level])
    glass_corridor(m, (EAST_CROSSING, -94), (EAST_CROSSING, -76), 9.52, 3.86)
    # A short glazed elbow returns the southern crossing into the west bar.
    m.slab('walk', -18.42, -141.03, -14.23, -130.14, 9.077, 9.543)
    m.slab('roof', -18.46, -141.05, -14.17, -130.17, 13.09, 13.45)
    for p, q in (((-18.32, -130.22), (-18.32, -140.94)),
                 ((-18.32, -140.94), (-14.29, -140.94)),
                 ((-14.29, -136.71), (-14.29, -130.22))):
        glazed(m, p, q, 9.55, 13.15, 1.47, 'clear', 'iron')
        m.rail((*p, 9.57), (*q, 9.57), 1.07, 1.53)
    for yy in (-132.71, -139.55):
        for xx in (-17.9, -14.78):
            m.box('bluebrick', xx, yy, 4.48, .62, .66, 9.26)
    s.meta['links'] = [[y, levels[j]] for y, j in LINKS]
