"""Vertical circulation for Nanyong, in the architectural frame.

E1/E2 constrain the position of service bands, not as-built stair pitches,
lifts, locks or accessible routes. All core dimensions below are provisional.
The same open shafts, landings and door leaves are used for all exports.
"""
from math import pi
from geometry import wing, AXIS
from facade import glazed


# x, y of first riser, direction of the first flight, highest served level.
# The east north stair has a small headhouse to receive the high link.
STAIRS = {
    'wn': (-28.16, -42.47, -1, 5),
    'ws': (-28.16, -85.08, -1, 5),
    'en': (27.92, -66.52, 1, 5),
    'es': (27.92, -104.98, -1, 4),
}
# x, y, level labels. All doors face local +X. Use the browser to call a car.
LIFTS = {
    'west': (-23.55, -46.12, ('1', '2', '3', '4', '5')),
    'north': (20.57, -64.11, ('1', '2', '3', '4', '5')),
    'south': (20.57, -109.24, ('1', '2', '3', '4')),
    'well': (8.22, -86.22, ('B1', '1')),
}
RUN = 4.64
DEPTH = RUN + 1.92
NAMES = {'wn': '西北', 'ws': '西南', 'en': '东北', 'es': '东南',
         'west': '西廊', 'north': '东侧北翼', 'south': '东侧南翼', 'well': '下沉庭院'}


def holes(level):
    for key, (x, y, d, top) in STAIRS.items():
        if 1 < level <= top:
            end = y + DEPTH * d
            yield x - 2.02, min(y, end), x + 2.02, max(y, end)
    for key, (x, y, stops) in LIFTS.items():
        if key != 'well' and level <= len(stops):
            yield x - 1.18, y - 1.34, x + 1.18, y + 1.34


def floor(p, material, x, y, X, Y, level, z):
    """Partition along the edges of contained openings. No overlapping caps."""
    tiles = [(x, y, X, Y)]
    for i, j, I, J in holes(level):
        if not (i < X and j < Y and I > x and J > y):
            continue
        assert x <= i < I <= X and y <= j < J <= Y, (x, y, X, Y, i, j, I, J)
        rest = []
        for a, b, A, B in tiles:
            if i >= A or j >= B or I <= a or J <= b:
                rest.append((a, b, A, B))
            else:
                u, v = max(i, a), max(j, b)
                U, V = min(I, A), min(J, B)
                rest.extend(((a, b, u, B), (U, b, A, B), (u, b, U, v), (u, V, U, B)))
        tiles = [(a, b, A, B) for a, b, A, B in rest if A - a > .0001 and B - b > .0001]
    for a, b, A, B in tiles:
        p.slab(material, a, b, A, B, z - .31, z)


def numeral(m, x, y, z, digit, size=.44, material='white'):
    # Original seven-segment floor indicator on a vertical, east-facing face.
    parts = {'1': 'bc', '2': 'abged', '3': 'abcdg', '4': 'fgbc',
             '5': 'afgcd', '6': 'afgecd', '7': 'abc', '8': 'abcdefg', 'B': 'fgcde'}
    for ch in parts[digit]:
        if ch in 'agd':
            dz = .46 * (1 - 'agd'.index(ch))
            m.box(material, x, y, z + dz * size, .015, .455 * size, .075 * size)
        else:
            dy = .196 if ch in 'bc' else -.196
            dz = .226 if ch in 'bf' else -.226
            m.box(material, x, y + dy * size, z + dz * size, .015, .074 * size, .407 * size)


def dogleg(scene, key, floors):
    x, y, d, top = STAIRS[key]
    part = scene.east('stair_' + key, '南雍楼 | ' + NAMES[key] + ' · 双跑楼梯')
    end = y + d * RUN
    back = y + d * DEPTH
    part.box('ivory', x, back, floors[top - 1] / 2 + 1.74, 4.22, .16, floors[top - 1] + 3.48)
    for i in range(top - 1):
        z, Z = floors[i:i + 2]
        mid = (z + Z) / 2
        n = 16 if i == 0 else 13
        part.slab('step', x - 2.015, end, x + 2.015, back, mid - .24, mid)
        part.box('light', x, back - d * .48, mid + 2.06, 2.45, .089, .057)
        part.box('rouge', x, back - d * .096, mid + 1.32, 3.88, .064, .26)
        for side, start, sign, low in ((-1, y, d, z), (1, end, -d, mid)):
            high = low + (Z - z) / 2
            finish = start + sign * RUN
            xc = x + side
            part.stair('step', xc, start, low, RUN, 1.89, high - low, n,
                       sign * pi / 2, 'steel', .23)
            part.beam('ivory', (xc, start, low - .126), (xc, finish, high - .126), 1.88, .20)
            for a in (-.889, .889):
                part.rail((xc + a, start, low + .076), (xc + a, finish, high + .076),
                          .935, 1.24, 'iron')
                part.tube('oak', (xc + a, start, low + 1.039),
                          (xc + a, finish, high + 1.039), .034, n=8)
        # Railing returns above each cut. Corridor-facing ends stay clear.
        for u in (x - 2.04, x + 2.04):
            part.rail((u, y, Z), (u, back, Z), 1.13, 1.45, glass=True)
        for side in (-1, 1):
            part.box('steel', x + side * 1.965, (end + back) / 2, mid - .21,
                     .104, DEPTH - RUN, .27)
    # Guard the unused half of the opening at the uppermost landing.
    part.rail((x - 2.03, y, floors[top - 1]), (x, y, floors[top - 1]), 1.13, glass=True)
    scene.meta.setdefault('stairs', {})[key] = dict(
        local=[x, y], sign=d, floors=floors[:top], run=RUN, width=1.89,
        rises=[32] + [26] * (top - 2), half_landing_m=DEPTH - RUN)


def lift(scene, key, floors):
    x, y, labels = LIFTS[key]
    levels = tuple(-4.91 if name == 'B1' else floors[int(name) - 1] for name in labels)
    install_lift(scene, scene.east, key, NAMES[key], '南雍楼', x, y, levels,
                 labels, wing(x, y), AXIS)


def install_lift(scene, make, key, label, building, x, y, levels, labels, xy, angle):
    """A physical, east-facing cabin in the supplied building frame."""
    assert len(levels) == len(labels) and len(set(labels)) == len(levels)
    assert all(b-a > 2.71 for a,b in zip(levels, levels[1:]))
    prefix = 'lift_' + key
    name = building + ' | ' + label + ' · '
    shell = make(prefix + '_shaft', name + '电梯井与层站')
    bottom, top = levels[0], levels[-1] + 3.04
    shell.box('slate', x, y, bottom - .52, 2.6, 2.94, .23)
    shell.box('steel', x, y, top, 2.6, 2.94, .21)
    for sign in (-1, 1):
        shell.box('lightbrick', x, y + sign * 1.389, (top + bottom) / 2,
                  2.64, .14, top - bottom)
        shell.box('iron', x - 1.14, y + sign * .97, (top + bottom) / 2,
                  .083, .106, top - bottom)
    shell.box('coalbrick', x - 1.25, y, (top + bottom) / 2, .14, 2.79, top - bottom)
    car = make(prefix + '_car', name + '轿厢')
    car.box('steel', x + .02, y, bottom - .091, 2.26, 2.53, .182)
    car.box('terrazzo', x + .03, y, bottom + .006, 2.181, 2.37, .012)
    car.box('alum', x, y, bottom + 2.52, 2.219, 2.53, .11)
    car.box('light', x - .06, y, bottom + 2.454, 1.6, 1.87, .035)
    car.box('steel', x - 1.045, y, bottom + 1.24, .094, 2.492, 2.48)
    car.box('bronze', x - .982, y, bottom + 1.628, .055, 1.946, 1.117)
    car.tube('alum', (x - .909, y - 1.04, bottom + .91),
             (x - .909, y + 1.04, bottom + .91), .034)
    leaves = []
    for side in (-1, 1):
        car.box('pearl', x, y + 1.198 * side, bottom + 1.24, 2.15, .074, 2.48)
        car.box('anodized', x + 1.046, y + side * .904, bottom + 1.24, .048, .557, 2.48)
        car.tube('alum', (x - .876, y + side * 1.09, bottom + .91),
                 (x + .797, y + side * 1.09, bottom + .91), .031)
        leaf = make(prefix + ('_inner_l' if side < 0 else '_inner_r'), name + '轿门')
        leaf.box('steel', x + 1.097, y + side * .945, bottom + 1.189, .042, .618, 2.342)
        leaf.box('iron', x + 1.073, y + side * .945, bottom + 1.118, .009, .615, .023)
        leaves.append(leaf.key)
    car.box('steel', x + .44, y + 1.138, bottom + 1.19, .35, .05, .54)
    for i in range(len(levels)):
        car.box('light', x + .44, y + 1.101, bottom + 1.04 + i * .078, .067, .02, .035)
    doors = []
    for index, z in enumerate(levels):
        stop = labels[index]
        high = levels[index + 1] if index + 1 < len(levels) else top
        shell.slab('ivory', x + 1.16, y - 1.35, x + 1.34, y + 1.35, z + 2.353, high)
        shell.box('iron', x + 1.275, y, z + 2.431, .215, 1.531, .152)
        shell.box('steel', x + 1.238, y, z + .008, .18, 1.373, .016)
        shell.box('charcoal', x + 1.37, y, z + 2.591, .092, .438, .189)
        numeral(shell, x + 1.42, y, z + 2.59, stop[-1], .136, 'light')
        panels = []
        for side in (-1, 1):
            shell.box('ivory', x + 1.273, y + side * 1.016, z + 1.18, .138, .715, 2.36)
            shell.box('alum', x + 1.282, y + side * .671, z + 1.173, .21, .092, 2.36)
            door_id = prefix + '_' + stop.lower() + ('_l' if side < 0 else '_r')
            panel = make(door_id, name + stop + ' 层门 ' + ('左' if side < 0 else '右'))
            offset = .635 if index == 0 else 0.
            cy = y + side * (.31 + offset)
            panel.box('alloy', x + 1.157, cy, z + 1.183, .066, .618, 2.335)
            panel.box('steel', x + 1.194, cy, z + 1.175, .011, .607, .046)
            panels.append(door_id)
        shell.box('rouge', x + 1.37, y - 1.016, z + 1.639, .092, .584, .743)
        numeral(shell, x + 1.42, y - .934, z + 1.632, stop[-1])
        if stop == 'B1':
            numeral(shell, x + 1.42, y - 1.17, z + 1.631, 'B', .315)
        shell.box('iron', x + 1.369, y + 1.023, z + 1.077, .071, .165, .367)
        for h in (1.004, 1.139):
            shell.box('light', x + 1.408, y + 1.023, z + h, .022, .067, .061)
        # Tactile warning tiles are an inferred aid, not a compliance assertion.
        for row in range(3):
            for col in range(12):
                shell.box('brass', x + 1.664 + row * .104, y + (col - 5.5) * .112,
                          z + .005, .049, .049, .01)
        doors.append(panels)
    scene.meta.setdefault('lifts', []).append(dict(
        key=key, label=label, xy=xy, angle=angle, levels=levels, labels=labels,
        car=car.key, leaves=leaves, doors=doors, travel=.635, front=1.157, clear_width=1.24))


def build(s, levels):
    for key in STAIRS:
        dogleg(s, key, levels)
    for key in LIFTS:
        lift(s, key, levels)
    # Upper landing above the southern end of the sunken garden. Protected
    # edges terminate at the lift wall and leave a full-width southern approach.
    part = s.east('well_landing', '南雍楼 | 下沉庭院电梯平台')
    part.slab('walk', 9.43, -88.02, 14.91, -84.47, -.244, .002)
    part.slab('walk', 7.04, -88.02, 9.58, -87.58, -.244, .002)
    part.rail((14.91, -88, 0), (14.91, -84.47, 0), glass=True)
    part.rail((14.91, -84.47, 0), (9.44, -84.47, 0), glass=True)
    # Enclose the high-level landing. All other rooms of the east wings
    # stay at four storeys. A small clear strip looks across the roof.
    house = s.east('link_headhouse', '南雍楼 | 高位连桥的屋面梯厅')
    house.slab('roof', 18.09, -71.44, 31.07, -58.79, 21.49, 21.86)
    for a, b in (((18.23, -71.25), (30.89, -71.25)),
                 ((30.89, -71.25), (30.89, -58.95)),
                 ((30.89, -58.95), (18.23, -58.95)),
                 ((18.23, -58.95), (18.23, -66.48)),
                 ((18.23, -70.52), (18.23, -71.25))):
        house.wall('slate', a, b, 18.06, 18.82, .23)
        glazed(house, a, b, 18.81, 21.51, 1.45, 'vision', 'iron')


def finishes(s, levels):
    """Glazed lift lobbies, structural bays, tactile strips and landing lights."""
    hall = s.east('core_finishes', '南雍楼 | 西廊、等候区与结构柱')
    for col in (-19.7, -13.92):
        for d in (6.52, 15.52, 24.52, 36.12, 41.45, 54.55, 63.52,
                  72.52, 81.52, 90.52, 99.52, 108.52, 117.52, 126.52):
            hall.box('cloud', col, -d, 11.0, .51, .47, 22.21)
    for j, (z, high) in enumerate(zip(levels, levels[1:])):
        # Use a thin suspended ceiling only above the circulation bands.
        bottom = high - .61
        hall.slab('cloud', -20.13, -130.02, -13.63, -4.45, bottom, bottom + .106)
        for x in (-19.22, -14.41):
            hall.box('light', x, -67.21, bottom - .017, .059, 125.24, .04)
        for d in range(7, 130, 3):
            hall.box('steel', -16.88, -d, bottom - .007, 6.25, .018, .015)
            hall.cylinder('opal', -16.82, -d + 1.66, bottom - .032, bottom + .013, .116, 10)
        for x in (-18.97, -14.62):
            hall.box('sand', x, -67.27, z + .003, .128, 125.24, .006)
        # Waiting bench and an oak baffle outside the travel and turning strips.
        hall.box('slate', -21.53, -50.88, z + .23, 3.91, .408, .46)
        hall.box('oak', -21.53, -50.84, z + .473, 3.98, .64, .093)
        hall.box('paper', -21.53, -51.29, z + 1.44, 4.25, .227, 2.87)
        for i in range(26):
            hall.box('cedar', -23.51 + .158 * i, -51.08, z + 1.62, .064, .184, 2.49)
        hall.box('light', -21.53, -50.98, z + 2.84, 4.18, .186, .061)
        for key, (x, y, stops) in LIFTS.items():
            if key == 'well' or j >= len(stops):
                continue
            h = high - .78
            hall.box('cloud', x + 2.96, y, h, 3.35, 3.17, .194)
            for i in range(16):
                hall.box('oak', x + 2.97, y - 1.44 + i * .192, h - .117, 3.29, .111, .144)
            for off in (-.91, .91):
                hall.box('light', x + 2.97 + off, y, h - .204, .091, 2.88, .046)
    # A sheltered bench and a lit, jointed stone return frame the basement
    # destination. A 2.4 m approach stays clear in front of the doors.
    court = s.east('well_soffit', '南雍楼 | 下沉庭院座凳与檐下照明')
    court.slab('pearl', 9.52, -87.91, 14.84, -84.53, -.414, -.244)
    for j in range(31):
        court.box('cedar', 9.66 + .165 * j, -86.23, -.458, .093, 3.31, .118)
    for x in (10.72, 13.49):
        court.box('light', x, -86.24, -.542, .092, 3.15, .048)
    court.box('slate', 12.98, -87.48, -4.713, 4.88, .55, .394)
    court.box('oak', 12.98, -87.446, -4.469, 4.94, .597, .11)
    for j in range(6):
        court.box('limestone' if j % 3 else 'ivory', 10.14 + j * 1.137, -87.79, -2.54,
                  1.116, .157, 3.76)
    for h in (-3.81, -1.12):
        court.box('teak', 12.95, -87.676, h, 6.73, .118, .131)
        court.box('light', 12.95, -87.638, h - .089, 6.69, .076, .045)
    for j in range(18):
        court.box('teak', 16.241, -87.62 + j * .38, -2.65, .18, .077, 4.45)
