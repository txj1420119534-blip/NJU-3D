"""Glazed openings in the Xianlin teaching courts.

A bay is modelled at full height and width, repeated with an X scale only.
Y points inside. All elevations are from the finish, not the frame soffit.
"""

from kit import SWATCHES
from facade import glazing

SWATCHES.update(
    {
        'course_stone': '726f6b',
        'course_joint': '494641',
        'course_bead': '514b46',
        'course_grout': 'a47863',
        'course_clay': 'a55745',
        'course_red': 'a25b4d',
        'course_reveal': 'b46a55',
        'course_warm': 'dbd0bb',
        'course_alabaster': 'e3d9c8',
        'course_charcoal': '383b3b',
        'course_bronze': '766956',
        'course_porcelain': 'cdc0ab',
        'course_return': '81766a',
        'course_edge': '595247',
        'lamp_course': 'fffcf1',
    }
)
FLOORS = (0.0, 3.80, 7.60, 11.50, 15.40, 19.30)
TOP = 21.30


def obscure(g, x, w, h, seed, back=2.4):
    """Only shallow rooms outside the accessible strip."""
    tone = ('darkroom', 'coolroom', 'warmroom', 'shadow')[seed % 4]
    g.box(tone, x, back, 0.14, w - 0.028, 0.087, h - 0.53)
    for sign in (-1, 1):
        g.box('ash', x + sign * (w / 2 - 0.036), back / 2 + 0.151, 0.18, 0.065, back - 0.222, h - 0.58)
    if seed in (0, 3):
        g.box('blind', x, 1.0, 2.40, w - 0.246, 0.091, 0.80)
    if seed in (1, 2):
        g.box('curtain', x + w * 0.32, 0.86, 0.38, w * 0.22, 0.07, h - 0.71)


def transoms(g, x, y, z, w, h, three=False):
    """One thin glazing shell per opening, inset meeting stile and high transom."""
    w2 = w / 2
    g.box('glass_blue' if three else 'glass_sage', x, y + 0.035, z + 0.018, w - 0.04, 0.018, h - 0.041)
    for sign in (-1, 1):
        g.box('course_charcoal', x + sign * (w2 - 0.032), y, z, 0.064, 0.103, h)
    top = h - 0.481
    for k, t in enumerate((0.031, top, h - 0.032)):
        g.box('course_charcoal', x, y, z + t - 0.031, w - 0.128, 0.105, 0.062)
    for pos in (-0.28, 0.19) if three else (0.064,):
        g.box('course_charcoal', x + w * pos, y - 0.009, z + 0.061, 0.057, 0.099, h - 0.122)
    g.box('aluminium', x, y - 0.055, z - 0.044, w + 0.093, 0.24, 0.045)


def upper(g, variant, seed, live):
    """One 3.60 m cell. Its return, clay panels and actual reveal are separate."""
    wide = variant == 'wide'
    left = -1.46 if variant != 'left' else -0.31
    right = 1.46 if variant != 'right' else 0.31
    x = (left + right) / 2
    width = right - left
    # Granite from 295 mm below finished floor. Setbacks leave the weather
    # face of the ceramic apron 52 cm behind its drip edge.
    g.box('course_stone', 0.0, 0.06, -0.295, 3.6, 1.13, 0.736)
    g.box('course_bead', 0.0, -0.512, 0.427, 3.592, 0.046, 0.019)
    for dz in (-0.174, 0.142):
        g.box('course_joint', 0.0, -0.509, dz, 3.59, 0.012, 0.011)
    for u, v in ((-1.8, left), (right, 1.8)):
        g.box('course_stone', (u + v) / 2, 0.06, 0.441, v - u, 1.13, 2.864)
        for dz in (1.28, 2.13):
            g.box('course_joint', (u + v) / 2, -0.509, dz, v - u - 0.01, 0.012, 0.009)
    # Red facade with alternating flank and a wider clear middle window.
    pane = 2.09 if wide else 1.264
    dx = (width - pane) * (0.334 if seed % 2 else -0.334)
    a, b = x + dx - pane / 2, x + dx + pane / 2
    g.box('course_grout', x, 0.254, 0.441, width, 0.341, 0.83)
    for i in range(4):
        colour = ('course_red', 'course_clay', 'course_reveal')[(i + seed) % 3]
        g.box(colour, x, 0.066, 0.449 + i * 0.202, width - 0.015, 0.036, 0.197)
    for u, v in ((left, a), (b, right)):
        g.box('course_red' if seed else 'course_clay', (u + v) / 2, 0.232, 1.271, v - u, 0.368, 2.034)
        for k in (1.46, 1.85, 2.25, 2.65):
            g.box('course_grout', (u + v) / 2, 0.044, k, v - u - 0.004, 0.011, 0.009)
    transoms(g, x + dx, 0.162, 1.271, pane, 2.034, wide)
    g.box('course_return', x + dx, 0.116, 1.188, pane + 0.123, 0.697, 0.057)
    g.box('course_bead', x, -0.122, 0.444, width - 0.01, 0.716, 0.033)
    if not live:
        obscure(g, 0.0, 3.60, 3.6, seed)
        if seed == 1:
            for k in range(3):
                g.box('sheets', -0.46, 0.926, 1.356 + 0.044 * k, 0.225, 0.326, 0.042)
            g.box('oak', 0.0, 0.966, 1.297, 2.692, 0.65, 0.059)
    else:
        # Interior lining under the window and two plaster returns.
        g.box('course_warm', 0.0, 0.517, 0.0, 3.6, 0.21, 1.271)
        g.box('porcelain', x + dx, 0.581, 1.227, pane + 0.038, 0.372, 0.05)
        for u, v in ((-1.8, a), (b, 1.8)):
            g.box('course_alabaster', (u + v) / 2, 0.517, 1.271, v - u, 0.205, 2.034)


def lower(g, idx, high, live=False):
    h = 3.00 if high else 3.6
    top = h - 0.198
    sill = 0.434
    angle = 'course_alabaster' if idx % 3 else 'course_warm'
    for sign in (-1, 1):
        g.box(angle, sign * 0.69, 0.163, 0.0, 0.42, 0.326, h)
        g.box('course_porcelain', sign * 0.69, -0.003, 0.0, 0.009, 0.009, h)
        for j in (0.6, 1.2, 1.8, 2.4):
            g.box('course_porcelain', sign * 0.69, -0.004, j, 0.414, 0.01, 0.009)
    g.box(angle, 0, 0.163, 0.0, 0.96, 0.326, sill)
    g.box(angle, 0, 0.163, top, 0.96, 0.326, h - top)
    glazing(
        g,
        0.0,
        0.187,
        sill,
        0.96,
        top - sill,
        'glass_blue' if idx % 3 else 'glass_sage',
        1,
        False,
        'course_bronze',
    )
    g.box('course_charcoal', 0.0, 0.142, 1.35, 0.91, 0.083, 0.056)
    g.box('course_return', 0.0, 0.065, sill - 0.066, 1.046, 0.416, 0.066)
    if not live:
        obscure(g, 0.0, 1.80, h, idx, 1.89)
