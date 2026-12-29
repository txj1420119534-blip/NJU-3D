"""Shared landing numbers and editable car displays. Positions in metres.

Segments have actual depth. The local application can change the colours of
these vertices without changing the car's transform or its collision surface.
"""
DIGITS = {'1': 'bc', '2': 'abged', '3': 'abcdg', '4': 'fgbc',
          '5': 'afgcd', '6': 'afgecd', '7': 'abc', '8': 'abcdefg', 'B': 'fgcde'}


def segment(m, x, y, z, ch, size, material, depth=.015):
    if ch in 'agd':
        dz = .46 * (1 - 'agd'.index(ch))
        m.box(material, x, y, z + dz * size, depth, .455 * size, .075 * size)
    else:
        dy = .196 if ch in 'bc' else -.196
        dz = .226 if ch in 'bf' else -.226
        m.box(material, x, y + dy * size, z + dz * size, depth, .074 * size, .407 * size)


def numeral(m, x, y, z, digit, size=.44, material='white'):
    for ch in DIGITS[digit]:
        segment(m, x, y, z, ch, size, material)


def indicator(m, x, y, bottom, labels):
    # All doors face +X. From the door looking at the rear wall +Y is right.
    z = bottom + 1.667
    for side in (-1, 1):
        m.box('charcoal', x - .951, y + side * .93, z - .04, .021, .069, 1.106)
        m.box('opal', x - .938, y + side * .93, z - .04, .012, .018, 1.087)
        m.box('brass', x - .949, y + side * .36, z, .016, .009, 1.091)
    m.box('iron', x - .944, y, z, .031, .592, .328)
    m.box('brass', x - .924, y, z, .012, .561, .307)
    m.box('shadow', x - .912, y, z, .014, .549, .295)
    x -= .901
    glyphs = [('B' if label.startswith('B') else '') + DIGITS[label[-1]] + str(i)
              for i, label in enumerate(labels)]
    spans = []
    def start(key):
        spans.append([key, len(m.xyz) // 3])
        return 'light' if key in glyphs[0] else 'inside'
    def end():
        spans[-1].append(len(m.xyz) // 3)
    basement = any('B' in g for g in glyphs)
    if basement:
        mat = start('B')
        for ch in DIGITS['B']:
            segment(m, x, y - .034, z + .019, ch, .147, mat, .009)
        end()
    for ch in 'abcdefg':
        segment(m, x, y + (.083 if basement else .039), z + .019, ch, .173, start(ch), .009)
        end()
    for direction, key in ((1, 'U'), (-1, 'D')):
        mat = start(key)
        for side in (-1, 1):
            m.beam(mat, (x, y - .157 + side * .039, z + .019 + direction * .025),
                   (x, y - .157, z + .019 + direction * .071), .009, .013)
        end()
    for index in range(len(labels)):
        dy = (index - (len(labels) - 1) / 2) * .052
        m.box(start(str(index)), x, y + dy, z - .105, .009, .039, .012)
        end()
    return dict(glyphs=glyphs, spans=spans)
