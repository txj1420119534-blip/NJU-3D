"""Path checks in the local drawing grid, independent of building meshes.

The JS driver moves a body continuously between samples. No waypoint snaps
between stairs, landings or bridges. Stop tests must hit the indicated object.
"""
from arcwalk import exits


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
    both('east_court_link', [(49.28, -70.84, 9.52), (49.28, -100.71, 9.52)])
    both('av_to_terrace', [(-1.42, -49.66, 5.25), (-47., -49.66, 5.25),
                           (-51., -49.24, 5.25)])
    # The old low soffit moved south with the first wooden return. Pass
    # through the old blocking location and test both sides of the new base.
    original=[(4.1,-90.45,0.),(10.77,-90.45,0.),(10.77,-68.88,0.)]
    links.append(track('well_edge',original,True))
    links.append(track('well_edge_back',original[::-1],True))
    both('high_soffit',[original[0],(15.12,-90.45,0.),(15.12,-86.22,0.),(15.37,-86.22,0.)])
    straight=[(1.31,-106.62,0.),(13.73,-106.62,0.)]
    links.append(track('low_soffit', straight, True))
    links.append(track('low_soffit_back', straight[::-1], True))
    both('court_well_rim', [(4.1,-90.45,0.),(4.1,-97.86,0.),(15.12,-97.86,0.),
                            (15.12,-86.22,0.),(15.37,-86.22,0.)])
    both('court_well_basin', [(12.45, -86.22, -4.91), (15.12, -86.22, -4.91),
                              (14.44, -80.32, -4.91), (14.44, -69.99, 0.), (14.44, -68.32, 0.)])
    both('court_well_seats',[(8.66,-86.22,-4.91),(10.24,-86.22,-4.91),
                             (10.24,-84.03,-4.91),(12.52,-84.04,-4.91),(14.66,-84.04,-4.91)])
    for q in links[-2:]:q['stepFree']=True
    both('east_garden', [(23.15, -132.51, 5.25), (18.22, -132.51, 5.25),
                         (13.23, -132.51, 5.435), (1.42, -132.51, 5.435)])
    # At the two bends: leave the curved stair through a real handrail opening.
    exits(both)
    for key, x, y in (('west', -23.55, -46.12), ('north', 20.57, -64.11),
                      ('south', 20.57, -109.24)):
        both(key + '_cab', [(x + 3.61, y, 0.), (x, y, 0.)])
        links.append(track(key + '_closed', [(x + 3.61, y, 5.25), (x, y, 5.25)], True))
    links.append(track('well_closed', [(15.37, -86.22, 0.), (12.45, -86.22, 0.)], True))
    return links
