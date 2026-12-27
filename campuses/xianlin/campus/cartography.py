"""From linework to paved area. Resolve priorities before meshing, including the banks."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import json
import math
import sys
import time

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import Site, WEST, EAST, SOUTH, DX, GULF, RIVER, GRID, EMPTY, lobbies, rect, read, write, parser
from mesh import xy, pose, polygons, lines

# Explicitly modelled stairs and elevated enclosed links must not become roads.
STAIR_ASSETS = {'w974593076', 'w974593078', 'w974593079'}
SKY_ASSETS = {'w672579640', 'w672579642'}
WOODS_FILE = Path(__file__).resolve().parent.parent/'survey/context/woods.json'
LAKE_FOOT = (0., 0., 9.88)
CENTRAL = (18.31, -132.54, 9.88)
HIGHLIGHT = sh.box(-480, -530, 432, 214)
COARSE = sh.box(*GRID)
GEOMETRY = {
    'w187478937': 6.1, 'w187478938': 6.1, 'w448869972': 7.38, 'w448965352': 7.38,
    'w164252643': 6.78, 'w1518652371': 2.66, 'w1518652372': 2.74,
    'w608727924': 5.67, 'w118862433': 8.24, 'w608727892': 7.55,
    # 2021 oblique sections: the eastern bridge has almost twice the
    # clear width of its western neighbours. Carry widths into the aprons.
    'w164252644': 11.10, 'w164252642': 5.80, 'w164252647': 5.90,
    'w164252646': 10.82, 'w448869950': 10.81,
    'w448870001': 7.50, 'w188116865': 7.90, 'w448869988': 7.76,
    'w187478927': 6.1, 'w187478932': 6.1, 'w187478936': 6.1, 'w672579636': 6.1,
    'w448870055': 5.1, 'w920885703': 5.1,
}
TYPES = {
    'primary': 11., 'primary_link': 5.4, 'secondary': 8., 'tertiary': 7.1,
    'service': 4.1, 'residential': 6.15, 'unclassified': 5.4, 'living_street': 4.75,
    'steps': 2.4, 'cycleway': 2.67, 'footway': 2.14, 'path': 1.57, 'pedestrian': 3.48,
    'track': 3.02, 'trunk': 11.5, 'motorway': 11.5,
}


def width(site, key):
    old = site.items[key].get('extension_of', key)
    tag = site.tags[key]
    hw, title = tag.get('highway', 'residential'), tag.get('name', '')
    if old in GEOMETRY:
        return GEOMETRY[old]
    if hw in ('residential', 'living_street'):
        return {'中大路': 7.92, '金大路': 7.92, '三江路': 7.4,
                '南雍大道': 6.86, '远东大道': 7.38}.get(title, TYPES[hw])
    if hw in ('primary', 'secondary', 'tertiary') and tag.get('lanes', '').isdigit():
        return float(tag['lanes'])*3.42+.58
    return TYPES.get(hw, 3.75)


def clean(g, grid=.009):
    """Snap only display geometry, never the survey records or the building rings."""
    if not g.is_valid:
        g = sh.make_valid(g)
    h = sh.set_precision(g, grid)
    if h.geom_type not in ('Polygon', 'MultiPolygon'):
        return sh.union_all(list(polygons(h))) if not h.is_empty else EMPTY
    return h


def unite(geoms, tolerance=.009):
    parts = [g for g in geoms if not g.is_empty]
    if not parts:
        return EMPTY
    return clean(sh.union_all(parts, grid_size=tolerance), tolerance)


def round_rect(frame, i, j, w, d, r):
    return rect(frame, i, j, w-2*r, d-2*r).buffer(r, quad_segs=6)


def frame_of(g):
    q = sh.get_coordinates(g.minimum_rotated_rectangle)
    dif = np.diff(q, axis=0)
    lengths = np.linalg.norm(dif, axis=1)
    v = dif[lengths.argmax()]
    yaw = math.degrees(math.atan2(v[1], v[0])) % 180.
    if yaw > 135:
        yaw -= 180.
    p = np.mean(q[:-1], axis=0)
    return (*p, yaw), max(lengths), min(lengths)


def rooms(site):
    pieces = [site.footprint(k) for k in site.keys('building')]
    pieces += [sh.Polygon(site.library['deck_outline']), sh.Polygon(site.library['2f_all_rings'][0])]
    return unite(pieces)


def bank_z(site, x, y):
    from ground import water_z, freeboard
    # The highway aprons meeting the first-floor entries stay 29 mm below the slab.
    return water_z(site.grid, x, y) + freeboard(x,y)


def special_greens():
    island = round_rect(SOUTH, 0., 5.18, 35.9, 32.17, 1.85)
    west = round_rect(WEST, 0., -.83, 13.17, 10.72, .46)
    west_mid = round_rect(WEST, .07, 36.02, 4.42, 15.36, .88)
    east = round_rect(EAST, 0., 1.69, 5.39, 14.76, 1.28)
    return unite([island, west, west_mid, east])


def campus_plan(site):
    tick = time.monotonic()
    data = {}
    road = defaultdict(list)
    volumes = rooms(site).union(site.geo['w118862429'])
    core = site.geo['w89910837']
    water = unite([site.geo[i] for i in site.keys('water')])
    water2 = unite([site.geo[i] for i in site.keys('water', where='context')])
    data.update(buildings=volumes, water=water, water2=water2)
    for i in site.keys('road', where='all'):
        if i in STAIR_ASSETS:
            continue
        geom, tags = site.geo[i], site.tags[i]
        if i=='w448907824':
            # Final 24.65 m is a raised link, built with the weather station.
            geom = sh.LineString(list(geom.coords)[:2])
        hw, w = tags.get('highway', 'residential'), width(site, i)
        if hw in ('steps', 'footway', 'cycleway', 'pedestrian', 'path'):
            surface = 'path' if hw not in ('steps', 'path') else 'stone_path'
        else:
            surface = 'drive' if hw in ('service', 'living_street', 'track') else 'avenue'
        if tags.get('area') == 'yes' and geom.geom_type in ('Polygon', 'MultiPolygon'):
            band = geom
        else:
            band = geom.buffer(w*.5, quad_segs=4, join_style='round')
        road[surface].append(band)
    # The terminal grass island projects south beyond the part classified as
    # leisure=common. Add both carriageways and the apron visible in the aerial.
    road['avenue'].extend([rect(SOUTH, 0, -23., 59.72, 75.6),
                           rect(SOUTH, 0, 12.5, 59.72, 25.2),
                           rect(SOUTH, 0., 24.12, 91.1, 7.67),
                           rect(SOUTH, 0, 38., 43.12, 25.1),
                           # Through junction by the flag. Two diverging mapped
                           # carriageways leave a false grass island at centre.
                           rect(LAKE_FOOT, -4.71, -86.3, 37.44, 16.91),
                           rect(WEST, .1, 4., 25., 26.),
                           rect(WEST, .1, 20.8, 22.7, 17.51),
                           rect(EAST, 0, -.55, 15.26, 11.54)])
    for sign in (-1, 1):
        road['path'] += [round_rect(SOUTH, sign*29.03, 3.61, 6.12, 28.91, .58),
                         rect(EAST, sign*9.76, .62, 5.21, 14.49)]
    # Faculty, sports and administrative courtyards. Parking markings follow
    # these areas only, never crossing roads, doors or bridge decking.
    data['parking'] = unite([site.geo[i] for i in site.keys('parking')])
    isles = special_greens()
    data['isles'] = isles
    paved = [site.geo[k] for k in site.keys('plaza')]
    paved.extend([
        rect(LAKE_FOOT, 2., -20., 110., 42.1), rect(LAKE_FOOT, 59., 14.6, 25.3, 108.),
        # Keep space around the two shifted entries and the east quay.
        rect(LAKE_FOOT, -65., 42., 16., 16.1),
        rect(LAKE_FOOT, -12., 82., 98., 10.),
        rect(LAKE_FOOT, 1., 33., 135., 82.6),
        rect(LAKE_FOOT, -.21, -60.03, 64.1, 13.),
        # Museum forecourt and the Jingwen Student Centre.
        site.geo['w99814426'].buffer(5.6),
        site.geo['w99814435'].buffer(10.), site.geo['w1584012239'].buffer(4.2),
        sh.Polygon([(-304.,-1.),(-268.,-45.),(-245.,-57.),(-182.,-73.),(-145.,-68.),
                    (-99.,-47.),(-123.,-12.),(-133.,24.),(-199.,68.),(-268.,39.)]),
        rect(SOUTH, 0., 42., 37.2, 20.1),
        rect(LAKE_FOOT, -4.32, -73.76, 57.36, 7.86),
        rect(LAKE_FOOT, -4.93, -89.73, 53.35, 14.21),
        rect(LAKE_FOOT, -36.83, -36.05, 29.51, 25.91),
        rect(LAKE_FOOT, -4.63, -45.46, 109.13, 8.681),
        rect(LAKE_FOOT, -4.36, -73.15, 59.72, 8.37),
        rect(EAST, 2.26, 6.69, 34., 3.25),
        rect(WEST, 0., 15.69, 48., 12.13)])
    paved += [zone.buffer(.85) for _, zone in lobbies(site)]
    data['plaza_scope'] = unite(paved)
    data['library_deck'] = sh.Polygon(site.library['deck_outline'])
    data['landing'] = unite([rect(LAKE_FOOT, 1., -29., 52., 20.3), data['library_deck']])
    park = data['parking']
    fields = unite([site.geo[i] for i in site.keys('stadium', 'pitch', 'track')])
    data['sport'] = fields
    grass = [site.geo[i] for i in site.keys('green') if site.tags[i].get('natural') != 'wood']
    data['lawn_scope'] = unite(grass)
    extwoods = [sh.geometry.shape(q['geometry']) for q in read(WOODS_FILE)['items']]
    extwoods += [site.geo[k] for k in site.keys('green') if site.tags[k].get('natural') == 'wood'
                 or site.tags[k].get('landuse') == 'forest']
    data['wood_scope'] = unite(extwoods)
    # Hand-aligned rectangular and curved planting strips flanking the forecourt.
    arrival = unite([round_rect(LAKE_FOOT, u, -50.25, length, 1.91, .29)
                     for u,length in [(-49.,15.), (-5.04,53.02),(40.46,18.39)]])
    central_beds = unite([site.geo[k] for k in ('w458031318','w458031319')])
    apron = unite([volumes.buffer(1.92), data['plaza_scope']])
    deck = unite([site.geo[k].buffer(width(site, k)*.5, cap_style='flat')
                  for k in site.keys('bridge') if site.items[k].get('role') == 'deck'])
    # Priority is shared by camera/vegetation QA and the visual mesh.
    data['all_water'] = unite([water, water2])
    data['cuts'] = unite(site.cuts)
    reserved = unite([data['all_water'], data['cuts']])

    def take(name, shape):
        nonlocal reserved
        g = clean(shape.difference(reserved)).intersection(COARSE)
        data[name] = g
        reserved = unite([reserved, g])
        return g

    take('field', fields)
    islands = take('island', unite([isles, central_beds, arrival]))
    take('island_kerb', islands.buffer(.158, quad_segs=4))
    service = unite(road['drive'])
    major = unite(road['avenue'])
    # GateDec 003 shows pedestrian wickets and a separate exit, in addition
    # to both traffic lanes. Keep the original OSM centrelines unmodified.
    for sign in (-1,1):
        walk = sh.Polygon([xy(SOUTH, sign*x,y) for x,y in (
            (25.97,-9.22),(25.84,1.28),(25.96,12.83),(26.33,15.84),
            (26.85,17.17),(28.04,18.32),(30.01,19.09),(33.11,19.26),
            (32.97,2.81),(32.96,-9.22))])
        major = major.difference(walk)
        # Round the kerbs at the two sides of Sanjiang Road.
        flare = sh.Polygon([xy(SOUTH, sign*x,y) for x,y in (
            (25.53,14.74),(26.5,15.07),(27.31,16.89),(28.35,18.04),
            (30.29,18.97),(32.61,19.61),(34.29,20.36),(34.47,24.29),
            (29.71,28.71),(26.41,31.08),(24.06,31.88))])
        major = major.union(flare)
        road['path'].append(walk)
    data['intersection'] = clean(major.intersection(service))
    # Keep the library entry free of the obsolete OSM staircase polygon.
    major = major.difference(data['landing'])
    take('main', major)
    service = service.difference(data['landing']).difference(
        rect(LAKE_FOOT, 65.2, 18., 15.4, 115.6))
    take('minor', service)
    data['road'] = unite([data['main'], data['minor']])
    take('parking_lot', park)
    take('quad', apron)
    take('foot', unite(road['path']))
    take('trail', unite(road['stone_path']))
    take('side', data['main'].buffer(1.45, quad_segs=2).intersection(core.buffer(23.)))
    take('drive_kerb', data['road'].buffer(.169, quad_segs=2))
    take('lakeside', water.buffer(1.14).intersection(sh.box(-87., -102., 169., 123.)))
    take('bank', water.buffer(.59))
    # Render the top material right up to the boundary of every hard surface.
    data['paved'] = unite([data[k] for k in
        ('main','minor','parking_lot','quad','foot','trail','side','bank','field','lakeside')])
    data['canopy_block'] = unite([volumes.buffer(3.4), data['paved'].buffer(.43), water.buffer(.58),
                                   deck.buffer(1.15), isles, site.geo['w448907824'].buffer(3.826),
                                   data['cuts'].buffer(1.84)])
    available = core.union(data['wood_scope']).difference(reserved)
    data['understory'] = clean(available)
    data['woodland'] = clean(data['wood_scope'].difference(reserved))
    data['lawns'] = clean(available.difference(data['woodland']))
    data['rural'] = clean(COARSE.difference(unite([reserved, available])))
    print('continuous paving %.2f ha; planted %.2f ha; %.2f s' %
          (data['paved'].area/10000., data['understory'].area/10000., time.monotonic()-tick))
    return data


def load(folder):
    with open(folder/'layers.json') as f:
        return {k: sh.from_wkb(v) for k, v in json.load(f).items()}


if __name__ == '__main__':
    p = parser(__doc__)
    args = p.parse_args()
    s = Site(args.vectors, args.library, args.landmarks, args.base)
    layers = campus_plan(s)
    write(args.base/'layers.json', {k: sh.to_wkb(v, hex=True) for k, v in layers.items()})
