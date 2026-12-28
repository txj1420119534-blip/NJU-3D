"""Hall relative to the teaching group 1 datum, in metres."""

ANCHOR = (-49.61144104014548, -257.55155611651986)
ANGLE = 0.17583542018368803
X, Y = 38.22, 81.22
GRADE = 0.526
# Width and depth of tower, height, landing. Projecting glass case
# x/y overhang, two spans, base and top. Entrance piers and soffit.
# Outer toe position and going. Height origin = surface at stair corner.
DESIGN = (
    12.65,
    20.70,
    19.28,
    1.314,
    1.25,
    1.33,
    9.92,
    9.89,
    5.40,
    14.76,
    2.84,
    7.70,
    4.80,
    44.96,
    110.12,
    0.333,
)
GROUP = 'xl_hero_teach1'
NAME = 'xl_teach1_w189263726'
ORIGINAL = ('xl_teach1_sign', 'xl_teach1_sign.001', 'xl_teach1_sign.002')
W, D, H, PAD, A, B, P, Q, LOW, HIGH, R, S, L, E, N, PACE = DESIGN
WALL = X - W
BACK = Y - D
RIGHT = X + A
FACE = Y + B
HEIGHT = GRADE + H
DECK = GRADE + PAD
HEAD = GRADE + L
BOTTOM = GRADE + LOW
TOP = GRADE + HIGH
STONE = PAD / 9
