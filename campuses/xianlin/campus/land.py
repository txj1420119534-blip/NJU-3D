"""Mesh the 1 m height controls at variable tessellation. No water hidden below the grass."""
from __future__ import annotations

import json
from math import ceil
from pathlib import Path
import sys
import time

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cartography import load, COARSE, HIGHLIGHT
from ground import Site, parser, GRID, PAVED, SURVEY, terrain, dem, water_z
from mesh import Mesh, indices, border, side_faces, polygons

# name, material, relative top, max horizontal cell dimension, smooth
SURFACES = [
    ('main', 'avenue', PAVED, 4., True), ('minor', 'asphalt', PAVED, 3.5, True),
    ('side', 'paving_dark', .109, 4., True), ('foot', 'path', .082, 3.5, True),
    ('trail', 'stone_path', .051, 2.5, True), ('drive_kerb', 'border', .122, 2.5, False),
    ('quad', 'paving', .004, 4., True), ('parking_lot', 'asphalt', PAVED, 4., True),
    ('field', 'turf', -.019, 10., True), ('island', 'lawn', .181, 3., True),
    ('island_kerb', 'border', .19, 2., False), ('lakeside', 'granite', .006, 2.5, False),
    ('bank', 'quay', .011, 2.7, False), ('woodland', 'woods', -.004, 7., True),
    ('lawns', 'grass', -.009, 5.5, True), ('rural', 'rural', -.063, 13., True),
]


def tessellate(g, step):
    """Break each sector into grid cells and constrain the Delaunay boundary in each.

    Common cell edges use snapped endpoints. At both sides of the campus frame
    the same evaluator controls z. Perimeter skirts close sub-cell level changes.
    """
    if g.is_empty:
        return np.empty((0, 2)), np.empty((0, 3), dtype='i')
    xmin, ymin, xmax, ymax = g.bounds
    nx, ny = max(1, ceil((xmax-xmin)/step)), max(1, ceil((ymax-ymin)/step))
    x, y = np.linspace(xmin, xmax, nx+1), np.linspace(ymin, ymax, ny+1)
    cells = sh.box(x[None, :-1], y[:-1, None], x[None, 1:], y[1:, None]).ravel()
    sh.prepare(g)
    cells = cells[sh.intersects(g, cells)]
    inside = sh.contains_properly(g, cells)
    parts = []
    if inside.any():
        pt = sh.get_coordinates(cells[inside]).reshape((-1, 5, 2))
        parts.append(np.concatenate((pt[:, :3], pt[:, [2, 3, 0]])))
    pieces = sh.intersection(cells[~inside], g)
    try:
        polys = sh.constrained_delaunay_triangles(pieces)
        coords = sh.get_coordinates(polys)
    except sh.GEOSException:
        polys = sh.constrained_delaunay_triangles(sh.make_valid(sh.set_precision(pieces, .002)))
        coords = sh.get_coordinates(polys)
    if len(coords):
        parts.append(coords.reshape((-1, 4, 2))[:, :3])
    if not parts:
        return np.empty((0, 2)), np.empty((0, 3), dtype='i')
    packed = np.round(np.vstack(parts), 4)
    a, b = packed[:, 1]-packed[:, 0], packed[:, 2]-packed[:, 0]
    return indices(packed[np.abs(a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]) > .000012])


def skin(m, mat, p, f, z, smooth, wall=.33, edge=None):
    if len(f) == 0:
        return
    v = np.column_stack([p, z])
    m.batch(mat, v, f, smooth)
    if wall:
        ids, remap = np.unique(border(f).ravel(), return_inverse=True)
        top = v[ids]
        walls = side_faces(remap.reshape((-1, 2)), len(top))
        m.batch(edge or mat, np.vstack([top, top-[0., 0., wall]]), walls)


def sector(g, area):
    if g.is_empty or not g.intersects(area):
        return sh.Polygon()
    # Keep full-precision coordinates while doing the local grid cuts.
    return sh.set_precision(g.intersection(area), 0)


def land(site, data, dst, mask=None):
    begin = time.monotonic()
    active = [(n, mat, h, step, smooth) for n, mat, h, step, smooth in SURFACES]
    for name, *_ in active:
        sh.prepare(data[name])
    count, triangles = 0, 0
    for x in range(GRID[0], GRID[2], 300):
        for y in range(GRID[1], GRID[3], 300):
            tile = sh.box(x, y, x+300, y+300).intersection(COARSE)
            if mask is not None:
                tile = tile.intersection(mask)
            if tile.is_empty or tile.area < 1.:
                continue
            core = HIGHLIGHT.intersects(tile)
            m = Mesh()
            for key, mat, h, step, smooth in active:
                clipped = sector(data[key], tile)
                if clipped.area < .002:
                    continue
                if core and key in ('main', 'minor', 'quad', 'lawns', 'foot', 'island'):
                    step *= .74
                uv, faces = tessellate(clipped, step)
                if not len(faces):
                    continue
                elev = site.height(*uv.T) + h
                if key in ('island','island_kerb'):
                    # In the low-angle south footage the kerb is a single
                    # narrow course. Keep 9 cm upstand above the carriageway.
                    local = (uv-[71.03,-429.55]) @ np.array([[.9852,-.17159],[.17159,.9852]])
                    elev -= np.where((abs(local[:,0])<18.3)&(abs(local[:,1]-5.2)<16.4),.063,0.)
                skin(m, mat, uv, faces, elev, smooth, .78 if key in ('woodland','lawns','rural') else .34)
            info = m.save(dst, 'Ground_%+05d_%+05d' % (x, y), 'Ground' if core else 'District')
            triangles += info.get('triangles', 0)
            count += 1
        print('terrain', count, triangles, round(time.monotonic()-begin, 2), flush=True)


def lakes(site, data, dst, mask=None):
    for k in site.keys('water', where='all'):
        poly = site.geo[k]
        inner = k in site.core
        if mask is not None:
            poly = poly.intersection(mask)
        if poly.is_empty or poly.area < .01:
            continue
        m = Mesh()
        step = 3.35 if inner else 11.
        if k=='w608727939':
            step = .297  # 4 to 13 samples per geometric wavelength
        elif k=='w99814416.2':
            step = .643
        v, f = tessellate(poly, step)
        if not len(f):
            continue
        if inner:
            z = water_z(site.grid, *v.T)
        else:
            z = np.full(len(v), site.exterior[k])
        key = 'water' if k == 'w608727939' else 'canal'
        m.batch(key, np.column_stack([v, z]), f, True)
        # A visible bed gives a real bottom to the transmissive surface. Vertical
        # shore faces are generated from the union below, not across the river joints.
        m.batch('mud', np.column_stack([v, z-(1.38 if inner else 1.84)]), f)
        m.save(dst, 'Water_'+k.replace('.', '_'), 'Lake' if inner else 'DistrictWater')
    for k in ('water','water2'):
        g = data[k] if mask is None else data[k].intersection(mask)
        quay = Mesh()
        for p in polygons(g):
            for ring in [p.exterior, *p.interiors]:
                uv = sh.get_coordinates(sh.segmentize(ring, 1.65))
                top = np.column_stack([uv, site.height(*uv.T)+.007])
                btm = top-[0, 0, 4.1]
                count = len(uv)
                pair = np.column_stack([np.arange(count-1), np.arange(1, count)])
                quay.batch('quay' if k == 'water' else 'rock',
                           np.vstack([top, btm]), side_faces(pair, count))
        quay.save(dst, 'Bank_'+k, 'Lake' if k == 'water' else 'DistrictWater')


def horizon(site, dst):
    far = terrain.load(SURVEY / 'context/horizon.json')
    outer = Mesh()
    fill = sh.box(-8000., -8000., 8000., 8000.).difference(COARSE)
    uv, f = tessellate(fill, 80.)
    z = dem(far, *uv.T)
    skin(outer, 'hills', uv, f, z-.23, True, 28.)
    outer.save(dst, 'DistantHills', 'Horizon')


def main():
    p = parser(__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('--bounds', nargs=4, type=float)
    opt = p.parse_args()
    site = Site(opt.vectors, opt.library, opt.landmarks, opt.base)
    data = load(opt.base)
    mask = sh.box(*opt.bounds) if opt.bounds else None
    lakes(site, data, opt.output, mask)
    if mask is None:
        horizon(site, opt.output)
    land(site, data, opt.output, mask)


if __name__ == '__main__':
    main()
