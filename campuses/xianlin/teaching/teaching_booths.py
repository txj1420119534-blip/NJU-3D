"""Reading booths at the assembly hall, loosely scaled from NJU 340131."""

from math import sin, cos, pi
from facade import glazing
from kit import SWATCHES
from teaching_room import ZONE, bevel

SWATCHES.update(
    {
        'booth_tile': 'c5c4bb',
        'booth_cushion': '777d78',
        'booth_table': 'c4a27a',
        'booth_pile': '343839',
        'booth_opal': 'f7f4e9',
        'glass_booth': '758487',
    }
)


def globe(g, x, y, z):
    # Build a closed, low-poly spherical diffuser.
    vertices = [(x, y, z - 0.111)]
    faces = []
    for v in range(1, 7):
        theta = pi * v / 7
        for k in range(12):
            a = k * pi / 6
            vertices.append(
                (
                    x + 0.111 * sin(theta) * cos(a),
                    y + 0.111 * sin(theta) * sin(a),
                    z - 0.111 * cos(theta),
                )
            )
    vertices.append((x, y, z + 0.111))
    for k in range(12):
        a, b = k + 1, (k + 1) % 12 + 1
        faces.append((0, b, a))
        for v in range(5):
            c, d = v * 12 + a, v * 12 + b
            faces.append((c, d, d + 12, c + 12))
        faces.append((a + 60, b + 60, 73))
    g.add('booth_opal', vertices, faces)


def arch(g, y, mat):
    # Continuous rounded edge on the two front and back doors.
    verts = []
    faces = []
    for height, width, r in ((2.294, 1.222, 0.135), (2.182, 1.110, 0.079)):
        for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(6):
                a = (k + j / 5.0) * pi / 2
                x = sx * (width / 2 - r) + r * cos(a)
                z = ZONE + 1.182 + sz * (height / 2 - r) + r * sin(a)
                verts.extend(((x, y, z), (x, y + 0.073, z)))
    for i in range(24):
        a = i * 2
        b = (i + 1) % 24 * 2
        faces.extend(
            (
                (a, b, b + 48, a + 48),
                (a + 1, a + 49, b + 49, b + 1),
                (a + 1, b + 1, b, a),
                (a + 49, a + 48, b + 48, b + 49),
            )
        )
    g.add(mat, verts, faces)


def booth(g):
    for y in (-0.509, 0.44):
        arch(g, y, 'foyer_white')
        g.box('glass_booth', 0.0, y + 0.038, ZONE + 0.093, 1.103, 0.024, 2.173)
    for s in (-1, 1):
        g.box('booth_pile', s * 0.578, 0.0, ZONE + 0.138, 0.062, 0.871, 2.085)
        g.box('course_charcoal', s * 0.617, 0.0, ZONE + 0.143, 0.022, 0.836, 2.045)
    for z in (0.047, 2.245):
        g.box('booth_pile', 0.0, 0.0, ZONE + z, 1.132, 0.916, 0.066)
    g.box('lamp_white', 0.0, -0.112, ZONE + 2.208, 0.677, 0.108, 0.034)
    bevel(g, 'booth_cushion', 0.0, 0.206, ZONE + 0.398, 0.985, 0.386, 0.104, 0.052)
    g.box('booth_pile', 0.0, 0.213, ZONE + 0.11, 0.89, 0.229, 0.287)
    g.box('booth_cushion', 0.0, 0.408, ZONE + 0.594, 1.063, 0.028, 0.515)
    bevel(g, 'booth_table', 0.267, -0.17, ZONE + 0.868, 0.531, 0.332, 0.034, 0.037)
    g.box('class_black', 0.357, -0.073, ZONE + 1.263, 0.336, 0.061, 0.308)
    g.box('class_screen', 0.357, -0.111, ZONE + 1.282, 0.308, 0.024, 0.277)
    g.box('class_rail', 0.487, -0.553, ZONE + 0.918, 0.029, 0.072, 0.308)


def waiting(g):
    # Place booths opposite the walk so they are legible from the doorway.
    for x in (9.479, 14.528):
        f = g.turn(x, 17.542)
        f.repeat('teach_booth', booth)
    for dy in (-1, 1):
        g.box('foyer_white', 8.679 + dy * 0.062, 15.232, ZONE, 0.107, 6.268, 3.6)
    glazing(g, 12.0, 18.363, ZONE + 0.029, 4.43, 2.519, 'glass_booth', 4, False)
    for i in (-1, 1):
        g.box('steel', 12.0 + i * 0.078, 18.268, ZONE + 0.971, 0.027, 0.072, 0.356)
        g.box('foyer_lining', 12.0 + i * 3.205, 18.343, ZONE, 0.269, 0.169, 3.553)
    g.box('foyer_lining', 12.0, 18.351, ZONE + 3.27, 6.55, 0.191, 0.319)
    g.box('lamp_course', 15.966, 15.214, ZONE + 3.09, 0.323, 5.684, 0.084)
    g.box('foyer_white', 16.871, 15.163, ZONE, 0.304, 6.24, 3.49)
    for x in (9.48, 14.53):
        g.box('lamp_course', x, 16.87, ZONE + 3.074, 0.904, 0.213, 0.043)
    glazing(g.turn(15.348, 15.232, pi / 2), 0.0, 0.0, ZONE + 0.092, 6.268, 3.375, 'glass_booth', 5)
    g.box('class_dark', 15.347, 15.232, ZONE, 0.147, 6.268, 0.096)
    for j in (-1, 1):
        g.box('foyer_lining', 15.351, 15.232 + j * 3.0, ZONE, 0.31, 0.32, 3.57)
    g.box('booth_tile', 12.0, 15.191, ZONE, 6.631, 6.286, 0.012)
    for i in range(1, 6):
        g.box('class_slip', 8.72 + 1.087 * i, 15.191, ZONE + 0.012, 0.008, 6.28, 0.003)
        g.box('class_slip', 12.0, 12.067 + 1.047 * i, ZONE + 0.011, 6.62, 0.011, 0.003)
    for i in range(6):
        for j in range(6):
            x = 9.325 + 1.069 * i
            y = 12.632 + 1.026 * j
            bevel(g, 'foyer_white', x, y, ZONE + 3.114, 0.985, 0.931, 0.071, 0.127)
            if i % 2 == 0 and j % 2 == 0:
                u = x + 0.529
                g.rod('class_steel', (u, y, ZONE + 3.41), (u, y, ZONE + 3.052), 0.023, 7)
                globe(g, u, y, ZONE + 2.974)
            if j % 3 == 2:
                g.box('lamp_course', x, y + 0.514, ZONE + 3.181, 0.932, 0.069, 0.063)
    # Increase light transmission for interior glazing, keep Fresnel effects.
    nodes = g.kit.surface('glass_booth').node_tree.nodes
    fresnel = next(n for n in nodes if n.type == 'MATH' and n.operation == 'MULTIPLY_ADD')
    fresnel.inputs[1].default_value = -0.745
    fresnel.inputs[2].default_value = 0.745
    # Gloss on porcelain, satin on opal. Private tags keep the other courts unchanged.
    for tag, r in (('booth_tile', 0.164), ('booth_opal', 0.36)):
        bs = g.kit.surface(tag).node_tree.nodes['Principled BSDF']
        bs.inputs['Roughness'].default_value = r
        if tag == 'booth_opal':
            bs.inputs['Emission Color'].default_value = (0.94, 0.89, 0.812, 1.0)
            bs.inputs['Emission Strength'].default_value = 1.81
