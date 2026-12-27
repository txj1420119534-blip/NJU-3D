"""Laboratory elevations seen from the west gate and Wenqu Road.

Use the real plate edges. No duplicate slabs under the facade work.
See registration/precinct.py for the independently intersected glass return.
"""

from math import pi, hypot
import numpy as np
import bpy
from kit import SWATCHES, lines
from facade import rail, glazing, light_room

SWATCHES.update(
    {
        'sci_brise': '91463f',
        'sci_bottle': '2f6378',
        'sci_casement': '3d5257',
        'sci_panel': 'bda999',
        'sci_pier': 'cb755d',
        'sci_honeycomb': 'a8a699',
        'sci_dark': '514849',
    }
)


def inscription(g, key, text, points, size, y, tag, depth=0.084, x_scale=1.0):
    """Replace only the signed edition's placeholder with individual solids."""
    data = g.kit.data.get('faculty', {}).get(key)
    if data is None:
        for c, (x, z) in zip(text, points):
            g.letters(c, x, y, z, size, tag)
        return
    from stamp import extrude, check

    if len(data) != len(points) or len(data) != len(text):
        raise ValueError(key)
    for i, ((x, z), glyph) in enumerate(zip(points, data)):
        name = f'{key}_{i + 1}'
        mesh = bpy.data.meshes.new('xl_relief_' + name)
        radius = 0.5 * np.array([size * x_scale * glyph['width'], size * glyph['height'], depth])
        mesh.from_pydata([-radius, radius], [], [])
        extrude(mesh, glyph, 1.0)
        check(mesh)
        mesh.materials.append(g.kit.surface(tag))
        ob = g.kit.link(name, mesh)
        ob.location = (*g.at(x, y), z)
        ob.rotation_euler = (pi / 2, 0, g.a)
        ob['label'] = text[i]
        ob['study'] = key
        ob['ink_source'] = 'xl-5-12' if key == 'environment_roof' else 'xl-5-07'
        ob['relief_m'] = depth


def pier(g, x, z, top, glass, code):
    """A projected red fin on a recessed opening, with slats across the relief."""
    h = top - z
    g.box('brick', x, -0.086, z, 4.36, 0.41, h)
    glazing(g, x - 0.13, -0.356, z + 0.51, 2.184, h - 0.82, glass, 3, True, 'sci_casement')
    light_room(g, x - 0.13, -0.33, z + 0.52, 2.17, h - 0.85, code, 1.68)
    g.box('graphite', x - 0.13, -0.55, z + 0.438, 2.28, 0.51, 0.079)
    g.box('sci_dark', x + 1.62, -0.427, z, 0.964, 0.34, h)
    g.box('oxide', x + 1.03, -0.5, z, 0.178, 0.55, h)
    for j in range(8):
        g.box('sci_brise', x + 1.15 + j * 0.134, -0.726, z + 0.092, 0.064, 0.185, h - 0.184)
    for j in range(4):
        g.box('sci_brise', x + 1.635, -0.781, z + 0.186 + j * (h - 0.373) / 3, 1.29, 0.103, 0.047)
    if code in (0, 4, 6):
        g.box('ashlar', x + 1.64, -0.804, z + 0.51, 0.887, 0.35, 0.703)
        g.rod('sci_dark', (x + 1.65, -0.972, z + 0.87), (x + 1.65, -0.999, z + 0.87), 0.498, 18)
        for j in range(7):
            g.box('nickel', x + 1.65, -1.001, z + 0.654 + j * 0.068, 0.53, 0.013, 0.014)


def arcade(g, width):
    """Five storeys. The lower wall has a second plane behind stone piers."""
    n = round(width / 4.26)
    d = width / n
    for i in range(n):
        x = (i + 0.5) * d
        g.box('graphite', x, 0.51, -0.32, d, 0.37, 4.91)
        g.box('brick', x, 0.52, 4.6, d, 0.35, 4.12)
        for z, h in ((0.79, 2.84), (4.83, 2.74)):
            glazing(g, x, 0.241, z, 2.49, h, 'glass_shop', 3, True, 'sci_casement')
        g.box('ashlar', x, 0.019, -0.15, 0.517, 0.726, 8.75)
        g.box('sandstone', x, 0.028, 4.21, d, 0.671, 0.393)
    g.box('ashlar', width * 0.5, -0.231, 7.31, width, 1.13, 0.269)


def red_wing(g):
    # Distances from the outer corner along the full front. Independent
    # alignment of the historic NW corner is reported from the map ring.
    for panel in (0, 1, 2):
        start = 0.066 + panel * 24.53
        f = g.turn(-start - 7.99, 0)
        f.box('limestone', 0, -0.403, 7.38, 18.09, 1.41, 0.85)
        f.box('sandstone', 0, -0.539, 21.19, 18.09, 1.26, 0.589)
        f.box('steel', 0, -0.566, 21.77, 18.16, 1.29, 0.11)
        for sign in (-1, 1):
            f.box('limestone', 8.79 * sign, -0.463, 7.51, 0.515, 1.337, 13.758)
            for j in range(14):
                f.box('ashlar', 8.79 * sign, -1.136, 7.956 + 0.927 * j, 0.521, 0.012, 0.016)
        for j, (z, top) in enumerate(((8.22, 12.65), (12.65, 16.6), (16.6, 21.21))):
            for col in range(4):
                code = (j + col * 2 + panel * 5) % 9
                f.repeat(
                    f'env_screen_{j}_{code}',
                    lambda part: pier(
                        part, 0, 0, top - z, 'glass_blue' if code % 3 else 'glass_shadow', code
                    ),
                    (col - 1.5) * 4.24,
                    -0.116,
                    z,
                    4.24 / 4.36,
                )
            f.box('brick', 0, -0.519, z, 17.04, 0.34, 0.22)
        if panel < 2:
            k = f.turn(-12.265, 0)
            k.box('sandstone', 0, 0.177, 7.55, 6.49, 0.543, 13.72)
            for z in (8.35, 12.65, 16.6):
                glazing(k, 0, -0.15, z + 0.457, 4.13, 2.95, 'glass_blue', 4)
                rail(k, 0, -0.687, z + 0.17, 4.53, 'oxide', 1.07, 3)
                k.box('ashlar', 0, -0.286, z - 0.015, 6.498, 0.79, 0.251)
    for i in (16.49, 41.25, 65.42):
        g.rod('nickel', (-i, -1.246, 7.5), (-i, -1.246, 21.986), 0.164, 10)


def glass_return(g):
    """Later glass projection. X runs south, west is negative Y."""
    x0, x1, y0, y1 = 8.91, 18.89, -9.49, -5.185
    base, top = 9.52, 33.948
    center = (x0 + x1) * 0.5
    width = x1 - x0
    g.box('graphite', center, (y0 + y1) / 2, -0.72, width, y1 - y0, base + 0.72)
    lines(g, center, y0, 0, width, base, 9, 14, 'basalt')
    for z in (1.46, 2.751, 5.881, 7.17):
        glazing(g, x0 + 2.04, y0 - 0.104, z, 1.58, 0.813, 'glass_shadow')
    # Three open sides and a rear screen. The west and return widths are
    # independently intersected in the cube panoramas.
    boundary = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    for i, ((x, y), (u, v)) in enumerate(zip(boundary, boundary[1:] + boundary[:1])):
        f = g.side((x, y), (u, v))
        length = hypot(u - x, v - y)
        n = 8 if i % 2 == 0 else 4
        for z, end in zip(
            [base, 13.164, 17.172, 21.169, 25.124, 29.01], [13.164, 17.172, 21.169, 25.124, 29.01, top]
        ):
            h = end - z
            glazing(f, length * 0.5, 0.109, z, length, h, 'glass_blue', n, False, 'darkmetal')
            f.box('sci_bottle', length / 2, 0.187, z + 0.01, length, 0.022, h - 0.02)
            f.box('glass_silver', length / 2, 0.071, end - 0.986, length, 0.025, 0.932)
            for p in (0.0, 0.227, 0.427, 0.658, 0.811):
                f.box('sci_casement', length * 0.5, 0.057, z + h * p, length, 0.105, 0.066)
        f.box('nickel', length * 0.5, 0.137, top - 0.12, length + 0.04, 0.36, 0.12)
        f.box('darkmetal', length * 0.5, 0.285, top - 1.97, length, 0.161, 1.915)
        f.box('sci_dark', length * 0.5, 0.014, base - 0.14, length, 0.128, 0.175)
    g.box('slate', center, (y0 + y1) / 2, top - 2.11, width, y1 - y0, 0.202)
    # The levels and parapet are visible. Flights behind spandrels are a study.
    for j, z in enumerate((0.006, 4.58, 8.66, 12.61, 16.56, 20.51)):
        g.box('ashlar', center, (y1 + 0.48) / 2, z - 0.147, width, 0.48 - y1, 0.173)
        g.box('shadow', center, 0.092, z + 0.036, width, 0.169, 3.961)
        for f in [g.turn(x0, y1, pi / 2), g.turn(x1, 0, -pi / 2)]:
            rail(f, 2.58, 0.21, z + 0.02, 5.131, 'steel', 1.23, 3)
            f.box('ashlar', 2.58, 0.19, z - 0.449, 5.26, 0.39, 0.448)


def end_wall(g, width):
    # Full-height blank limestone panels punctuated by staggered slit windows.
    g.box('limestone', 4.24, -0.448, 7.341, 10.41, 1.131, 14.433)
    g.box('steel', 4.24, -0.434, 21.771, 10.51, 1.268, 0.113)
    slots = [
        (2.0, 13.205, 0.547, 7.784),
        (1.594, 8.293, 1.262, 4.96),
        (4.398, 13.069, 0.597, 7.88),
        (6.291, 8.408, 0.663, 3.816),
        (8.656, 8.745, 0.991, 12.405),
    ]
    inscription(
        g,
        'environment_end',
        '环境学院',
        [(0.445, z) for z in (19.23, 17.31, 15.41, 13.49)],
        1.682,
        -1.046,
        'burgundy',
        0.109,
        0.883,
    )
    lines(g, 4.23, -1.015, 7.41, 10.41, 14.246, 7, 12, 'sandstone')
    for i in range(5):
        a = 18.794 + i * (width - 17.795) / 5
        d = (width - 17.795) / 5
        g.box('limestone', a + d / 2, -0.394, 7.33, d, 1.241, 14.448)
        g.box('steel', a + d / 2, -0.381, 21.769, d, 1.41, 0.121)
        lines(g, a + d / 2, -1.018, 7.404, d, 14.25, 7, 12, 'sandstone')
        slots.extend(
            [
                (a + 1.56, 14.15, 0.578, 6.95),
                (a + 2.75, 8.331, 0.672, 7.232),
                (a + 5.448, 9.205, 1.813, 11.727),
                (a + 8.134, 11.163, 0.618, 9.86),
            ]
        )
    for x, z, w, h in slots:
        g.box('ashlar', x, -1.032, z - 0.069, w + 0.117, 0.063, h + 0.145)
        glazing(g, x, -1.114, z, w, h, 'glass_shop', 2 if w > 1 else 1, False, 'sci_casement')
        for dz in np.arange(1.35, h - 0.18, 1.56):
            g.box('sci_casement', x, -1.123, z + dz, w, 0.061, 0.043)
        if w > 1.7:
            for dz in (3.116, 7.104):
                g.box('brick', x, -1.126, z + dz, w, 0.085, 0.854)
    for i in range(12):
        x = 3.4 + 5.89 * i
        for h, r in ((21.04, 0.51), (22.18, 0.18)):
            g.rod('steel', (x - 3, 1.31, h), (x + 3.06, 1.31, h), r, 9)
        g.rod('aluminium', (x, 1.35, 20.55), (x, 1.35, 23.555), 0.597, 11)
        g.rod('steel', (x, 1.35, 23.55), (x, 1.35, 23.72), 0.785, 11)
        g.rod('black', (x, 1.35, 23.713), (x, 1.35, 23.746), 0.59, 11)
        g.rod('aluminium', (x, 1.37, 22.62), (x, 5.198, 22.62), 0.289, 9)
    glass_return(g)


def chemistry_terrace(g, width, named):
    """Wings on either side of the blue glazed stair gap."""
    n = round(width / 3.486)
    d = width / n
    for j in range(n):
        x = (j + 0.5) * d
        for k, (z, e) in enumerate(
            ((0.0, 4.65), (4.65, 8.98), (8.98, 13.16), (13.16, 17.34), (17.34, 21.52))
        ):
            rear = 0.718 if k < 2 else 1.937
            g.box('sci_panel' if k > 1 else 'sandstone', x, rear, z - 0.011, d, 0.329, e - z + 0.013)
            if k <= 1 or (3 * j + k) % 7 not in (2, 6):
                w = 1.986 if (j + k) % 3 else 1.468
                a = z + 0.872 if k < 2 else z + 0.41
                glazing(
                    g,
                    x - 0.058,
                    rear - 0.256,
                    a,
                    w,
                    2.413 if k < 2 else 2.977,
                    'glass_sage' if k < 2 else 'glass_shadow',
                    2,
                )
            g.box('limestone', x, -0.163, e - 0.42, d, 0.906, 0.408)
        if j == 0 or j == n - 1 or j % 2 == 0:
            g.box('sandstone', x - 0.32 * d, 0.193, -0.6, 0.485, 1.11, 9.4)
        for k, z in enumerate((8.98, 13.16, 17.34)):
            for dx in (-0.37, 0.33) if (3 * j + 2 * k) % 5 in (1, 3, 4) else (-0.07,):
                g.box('sci_pier', x + d * dx, 0.313, z - 0.16, 0.461 if j % 3 else 0.368, 1.936, 4.18)
            rail(g, x, -0.348, z, d, 'aluminium', 1.04, 3)
    g.box('ashlar', width / 2, -0.483, 4.51, width, 0.378, 1.367)
    g.box('sandstone', width / 2, -0.117, 21.279, width, 1.697, 0.422)
    g.box('ashlar', width / 2, 0.298, 21.7, width, 0.71, 3.983)
    g.box('graphite', width / 2, 0.066, 23.409, width, 0.33, 3.141)
    g.box('nickel', width / 2, 0.077, 26.531, width, 0.418, 0.082)
    for extent in (0, width):
        g.box('ashlar', extent, 1.454, 23.36, 0.139, 3.063, 3.194)
    # Slits alternate with the raised metal glyphs. Both return depths and
    # the positions of the small equipment enclosures are inferred.
    columns = 8 if named else round(width / 3.68)
    step = (width - 1.34) / columns
    for i in range(columns):
        x = 0.67 + (i + 0.5) * step
        g.box('steel', x, -0.094, 23.458, 0.389, 0.079, 2.238)
        g.box('shadow', x, -0.142, 23.494, 0.315, 0.022, 2.092)
        g.box('sci_pier', x, -0.157, 23.47, 0.351, 0.034, 0.579)
        for dz in (1.18, 1.93):
            g.box('nickel', x, -0.174, 23.41 + dz, 0.342, 0.044, 0.061)
    if named:
        coords = [
            (0.67 + (j + 1) * step, z)
            for j, z in enumerate((25.14, 25.12, 25.12, 25.11, 25.11, 25.11, 25.08))
        ]
        inscription(g, 'chemistry_west', '南京大学化学楼', coords, 1.653, -0.157, 'aluminium', 0.162, 1.043)
        for x, z in coords:
            for h in (-0.38, 0.22):
                g.box('steel', x, -0.135, z + h, 0.094, 0.271, 0.087)
    for j in range(n):
        x = (j + 0.5) * d
        g.rod('aluminium', (x, 2.41, 24.1), (x, 2.41, 27.15), 0.81, 10)
        g.rod('steel', (x, 2.41, 27.12), (x, 2.41, 27.159), 0.865, 10)
        g.rod('nickel', (x, 2.41, 26.879), (x, 7.84, 26.879), 0.476, 10)
        g.rod('steel', (x, 7.86, 24.23), (x, 7.86, 26.87), 0.449, 10)
        g.box('aluminium', x, 3.85, 26.41, d, 0.629, 0.442)


def frontage(batch, row, a, b, width):
    """Match moved edges only within the two surveyed footprint IDs."""
    if row['id'] not in ('r2534398', 'r9602132'):
        return False
    v = row['vertices']
    if row['id'] == 'r9602132':
        for j in (1, 9):
            if a == v[j] and b == v[j + 1]:
                chemistry_terrace(batch.side(a, b), width, j == 9)
                return True
        return False
    if a == v[1] and b == v[2]:
        g = batch.side(a, b)
        arcade(g, width)
        end_wall(g, width)
        return True
    if a == v[22]:
        # Join the slight jog at 23-0 on the long north elevation. Only
        # the western 67 m are clearly visible in the ground photograph.
        edge = batch.side(v[22], v[1])
        length = hypot(v[22][0] - v[1][0], v[22][1] - v[1][1])
        arcade(edge, length)
        red_wing(edge.turn(length, 0))
        red_wing(edge.turn(68.94, 0))
        for x, w in ((1.01, 2.121), (70.29, 4.33)):
            edge.box('sandstone', x, 0.072, 7.32, w, 0.583, 14.17)
            for j in range(3):
                glazing(edge, x, -0.272, 8.327 + j * 4.161, w - 0.47, 3.021, 'glass_shop')
        return True
    return a in (v[0], v[23]) and b in (v[0], v[1])
