"""Shared physical openings and mechanical details for the teaching and residential courts."""
from math import floor, pi, cos, sin, tau

from kit import rings, edges, distance

GLASS = ('glass_sage', 'glass_blue', 'glass_shadow', 'glass_silver', 'glass_amber', 'glass_shadow')
ROOM = ('coolroom', 'darkroom', 'darkroom', 'warmroom', 'ivory', 'darkroom')


def glazing(g, x, y, z, w, h, tone, panes=2, transom=True, trim='darkmetal'):
    g.box(tone, x, y+.043, z+.012, w-.034, .019, h-.024)
    for j in range(panes+1):
        g.box(trim, x+(j/panes-.5)*w, y, z, .059, .115, h)
    for h1 in (.029, h-.029):
        g.box(trim, x, y, z+h1-.029, w, .11, .058)
    if transom:
        g.box(trim, x, y, z+h*.74, w, .12, .05)


def sill(g, x, y, z, w):
    g.box('aluminium', x, y, z-.046, w+.08, .38, .046)


def light_room(g, x, y, z, w, h, code, depth=2.68, furniture=False):
    """Three-sided room, curtain, blind or visible desk partition."""
    g.box(ROOM[code % 6], x, y+depth, z, w, .092, h)
    for sign in (-1, 1):
        g.box('ash', x+sign*(w/2-.03), y+depth/2, z, .054, depth, h)
    if code%5 == 2:
        g.box('blind', x, y+.1, z+h*.48, w*.96, .04, h*.485)
    if code%5 == 4:
        g.box('lamp', x, y+depth*.58, z+h-.105, min(1.52, w*.73), .32, .069)
    if code%5 in (1, 3):
        g.box('curtain', x-w*.31, y+.18, z+.16, w*.31, .105, h-.28)
    if furniture:
        g.box('oak', x, y+1.01, z+.79, w*.73, .64, .075)
        for i in (-.25, .25):
            g.box('steel', x+i*w, y+1.01, z, .068, .54, .79)
            g.box('seat', x+i*w, y+1.56, z+.44, .43, .4, .064)
            g.box('seat', x+i*w, y+1.75, z+.42, .43, .058, .49)
            g.box('steel', x+i*w, y+1.56, z, .095, .24, .44)


def bay(g, x, z, w, h, code, wall='ash', opening=.67, bottom=.22, head=.17,
        depth=.36, frame='darkmetal', recess=0, room=True, glass=None, count=2, inside=False):
    """A real reveal. Leave the centre free of opaque wall solids."""
    gap = w*opening
    post = (w-gap)/2
    for sign in (-1, 1):
        g.box(wall, x+sign*(w-post)/2, recess+depth/2, z, post, depth, h)
    lo, hi = h*bottom, h*(1-head)
    if lo:
        g.box(wall, x, recess+depth/2, z, gap, depth, lo)
        sill(g, x, recess+.06, z+lo, gap)
    if hi < h:
        g.box(wall, x, recess+depth/2, z+hi, gap, depth, h-hi)
    glazing(g, x, recess+depth-.05, z+lo, gap, hi-lo, glass or GLASS[code%6],
            count, hi-lo > 1.43, frame)
    if room:
        light_room(g, x, recess+depth+.09, z, w-.026, h-.14, code, furniture=inside)


def rail(g, x, y, z, w, metal='steel', high=1.06, bars=2):
    for i in range(bars+1):
        g.box(metal, x, y, z+.18+(high-.20)*i/bars, w, .043, .038)
    count = max(1, round(w/1.37))
    for j in range(count+1):
        g.box(metal, x+(j/count-.5)*w, y, z, .051, .051, high)


def entrance(g, x, z, w, h, label='graphite', shade=True):
    y = 1.12
    for sign in (-1, 1):
        g.box(label, x+sign*(w/2-.16), y/2, z, .32, y, h)
    g.box(label, x, y/2, z+h-.56, w-.64, y, .56)
    glazing(g, x, y, z+.054, w-.64, h-.61, 'glass_shop', max(2, round((w-.64)/1.12)))
    g.box('steel', x, y-.012, z+.03, w-.58, .25, .062)
    g.box('lamp_white', x, y*.55, z+h-.65, .51*w, .25, .045)
    if shade:
        g.box('steel', x, -.85, z+h-.44, w+.64, 2.15, .16)
        g.box('porcelain', x, -1.92, z+h-.46, w+.71, .14, .3)
        for sign in (-1, 1):
            g.rod('steel', (x+w*.36*sign, -1.72, z+h-.36), (x+w*.36*sign, 0, z+h+.64), .057)
    for dx in (-.26, .26):
        g.box('aluminium', x+dx, y-.104, z+.92, .039, .08, .64)
    g.box('warmroom', x, 4.7, z, w-.18, .16, h-.12)
    g.box('oak', x-.4, 3.6, z, min(w*.6, 3.2), .61, 1.04)


def plant_unit(g):
    g.box('ash', 0, 0, 0, 1.31, 1.57, .24)
    g.box('porcelain', 0, 0, .24, 1.15, 1.44, 1.05)
    for y in (-.33, .33):
        g.rod('shadow', (0, y, 1.29), (0, y, 1.326), .61, 12)
        g.rod('steel', (0, y, 1.326), (0, y, 1.37), .2, 7)
    for i in range(7):
        g.box('steel', 0, -.733, .41+.093*i, 1.03, .04, .037)


def coping(g, row, z, height=.74, wall='ash'):
    for loop in rings(row):
        for p, q in edges(loop):
            d = distance(p, q)
            side = g.side(p, q)
            side.box(wall, d/2, .062, z-.08, d+.035, .218, height+.08)
            side.box('aluminium', d/2, .054, z+height, d+.041, .283, .082)


def services(g, row, z, code, main=True):
    """Place plant along one long outer edge, away from the courtyard."""
    a, b = max(edges(next(rings(row))), key=lambda pair: distance(*pair))
    w = distance(a, b)
    side = g.side(a, b)
    if w < 10:
        return
    if main:
        side.box('brick' if code%3 == 1 else 'ashlar', w*.26, 3.86, z, 6.02, 4.4, 2.82)
        side.box('slate', w*.26, 3.86, z+2.82, 6.26, 4.6, .167)
        side.box('steel', w*.26, 1.61, z+.87, 3.7, .13, 1.24)
        for i in range(7):
            side.box('darkmetal', w*.26, 1.521, z+1.02+.14*i, 3.56, .05, .06)
    n = min(8, max(1, floor(.33*w/1.68)))
    for i in range(n):
        side.repeat('ventilator', plant_unit, .55*w+1.68*i, 3.07, z)
    side.box('aluminium', w*.56, 4.31, z+.051, w*.69, .25, .205)


def stair(g, x, y, base, width, length, rise, n, railings=True):
    """Runs from y to y+length. Keep a clear space beneath the flight."""
    step = length/n
    for i in range(n):
        height = base+rise*(i+1)/n
        g.box('ashlar', x, y+step*(i+.5), height-.37, width, step, .37)
        g.box('limestone', x, y+step*(i+.46), height, width+.016, step+.03, .036)
    g.slope('limestone', x, y+length/2, base-.46, width, length, rise, .32)
    if railings:
        for shift in (-width/2, 0, width/2):
            for j in (.41, 1.08):
                g.rod('aluminium', (x+shift, y, base+j), (x+shift, y+length, base+rise+j), .076)
            for j in range(0, n+1, 4):
                g.box('steel', x+shift, y+j*step, base+j*rise/n-.04, .055, .055, 1.12)
        for shift in (-width/2, width/2):
            g.slope('ash', x+shift, y+length/2, base-.36, .16, length, rise, .69)
