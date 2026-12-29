"""Path checks in the local drawing grid, independent of building meshes.

The JS driver moves a body continuously between samples. No waypoint snaps
between stairs, landings or bridges. Stop tests must hit the indicated object.
"""
from math import pi, sin


def cases(track):
    levels = (0., 5.25, 9.52, 13.79, 18.06)
    links = []
    def both(name, points):
        links.append(track(name, points))
        links.append(track(name + '_back', points[::-1]))

    for key, x, y, d, top in (
        ('wn', -28.16, -42.47, -1, 5), ('ws', -28.16, -85.08, -1, 5),
        ('en', 27.92, -66.52, 1, 5), ('es', 27.92, -104.98, -1, 4)
    ):
        route = [(x - 1, y - d * 1.31, 0.)]
        for z, high in zip(levels, levels[1:top]):
            mid = (z + high) / 2
            end = y + d * 4.64
            route += [(x - 1, y, z), (x - 1, end, mid),
                      (x - 1, end + d * .97, mid), (x + 1, end + d * .97, mid),
                      (x + 1, end, mid), (x + 1, y, high),
                      (x + 1, y - d * 1.31, high), (x - 1, y - d * 1.31, high)]
        both(key + '_tower', route)

    for key, y, z in [('north', -31., 13.79), ('high', -68.5, 18.06), ('south', -102.5, 13.79)]:
        both(key + '_link', [(-17., y, z), (23.68, y, z)])
    both('south_return', [(-16.37, -127., 9.52), (-16.37, -138.8, 9.52), (23.39, -138.8, 9.52)])
    both('stair_court_link', [(40.28, -70.84, 9.52), (40.28, -100.71, 9.52)])
    both('av_to_terrace', [(-1.42, -49.66, 5.25), (-47., -49.66, 5.25),
                           (-51., -49.24, 5.25)])
    # A direct line under the floating stair hits the soffit. Keep the original
    # start and end. The usable approach wraps around its lower end to the east.
    straight = [(4.1, -90.45, 0.), (11.22, -90.45, 0.), (11.22, -86.22, 0.)]
    links.append(track('low_soffit', straight, True))
    links.append(track('low_soffit_back', straight[::-1], True))
    both('court_well_rim', [straight[0], (4.1, -99.82, 0.), (13.73, -99.82, 0.),
                            (13.73, -86.22, 0.), straight[-1]])
    both('court_well_basin', [(8.22, -86.22, -4.91), (14.44, -86.22, -4.91),
                              (14.44, -80.32, -4.91), (14.44, -69.99, 0.), (14.44, -68.32, 0.)])
    both('east_garden', [(23.15, -132.51, 5.25), (18.22, -132.51, 5.25),
                         (13.23, -132.51, 5.435), (1.42, -132.51, 5.435)])
    # At the two bends: leave the curved stair through a real handrail opening.
    warm = []
    for i in range(69):
        f = i / 68
        z = 5.25 * min(1, i / 32) + 4.27 * max(0, min(1, (i - 38) / 26))
        warm.append((9.01 + 1.65 * sin(f * 2 * pi - .4), -96.9 + 38.4 * f, z))
    both('floating_second', warm[:36] + [(13.6, -77.14, 5.25), (16.8, -77.14, 5.25),
                                        (16.8, -73.98, 5.25), (23.64, -73.98, 5.25)])
    both('floating_third', warm + [(11.37, -59.38, 9.52), (16., -59.97, 9.52),
                                   (22.9, -60.17, 9.52)])
    for key, x, y in (('west', -23.55, -46.12), ('north', 20.57, -64.11),
                      ('south', 20.57, -109.24)):
        both(key + '_cab', [(x + 3.61, y, 0.), (x, y, 0.)])
        links.append(track(key + '_closed', [(x + 3.61, y, 5.25), (x, y, 5.25)], True))
    links.append(track('well_closed', [(11.22, -86.22, 0.), (8.22, -86.22, 0.)], True))
    return links
