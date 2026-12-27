"""Campus ground controls in UTM metres. This is landscape design, not levelling."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

import numpy as np
import rasterio.features
from rasterio.transform import Affine
from scipy import ndimage as ndi
import shapely as sh
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parent / 'survey'
sys.path[:0] = [str(SURVEY),str(HERE)]
import terrain
import alignment
from hydraulics import LEVEL
from portico import SITE as WEST

GULF = 'w608727939'
RIVER = 'w99814416.2'
DX = 'r14737621'
SOUTH = (71.03, -429.55, 9.88)
EAST = (386.15, 11.8, 107.0)
GRID = (-1370, -1000, 970, 1820)
PAVED = .029
EMPTY = sh.Polygon()
CREDIT = '© OpenStreetMap contributors · ODbL 1.0'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def write(path, obj):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=1)


def rect(pose, x, y, w, d):
    a = math.radians(pose[2])
    u, v = math.cos(a), math.sin(a)
    pts = [(pose[0]+u*i-v*j, pose[1]+v*i+u*j)
           for i, j in [(x-w/2, y-d/2), (x+w/2, y-d/2), (x+w/2, y+d/2), (x-w/2, y+d/2)]]
    return sh.Polygon(pts)


def blend(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def dem(grid, x, y):
    """Broadcast-safe metre sampler for either scale."""
    x, y = np.broadcast_arrays(x, y)
    source = np.asarray(grid['z'], dtype='f')
    coords = np.array([(y-grid['y0'])/grid['step'], (x-grid['x0'])/grid['step']])
    return ndi.map_coordinates(source, coords, order=1, mode='nearest')


def extent():
    x0, y0, x1, y1 = GRID
    return np.arange(x0, x1+1, dtype='f')[None, :], np.arange(y0, y1+1, dtype='f')[:, None]


def burn(objects, default=0., dtype='float32'):
    x0, y0, x1, y1 = GRID
    return rasterio.features.rasterize(objects, out_shape=(y1-y0+1, x1-x0+1),
            transform=Affine(1, 0, x0-.5, 0, 1, y0-.5), fill=default, dtype=dtype)


def water_z(grid, x, y):
    """Lake stage from deck reflections. Keep a continuous reduced canal fall."""
    z = -3.15 + (LEVEL+3.15)*np.clip((x+310)/226, 0., 1.) - np.where(x < -350,
                                                         .75*np.clip((y-55)/135, 0., 1.), 0.)
    return np.where(y > 750, np.where(x < -500, grid['basins']['w882820204'],
                                     grid['basins']['w882820203']), z)


def freeboard(x,y):
    """Preserve surveyed banks as the centre canal/lake water elevation changes."""
    x,y = np.asarray(x),np.asarray(y)
    return np.where((x > -84) & (y < 70), .90, .64) + (-.95-LEVEL)*np.clip((x+310)/226,0.,1.)*np.clip((750-y)/80,0.,1.)


def baseline():
    main = terrain.load()
    far = terrain.load(SURVEY / 'context/horizon.json')
    x, y = extent()
    margin = np.minimum(np.minimum(x-main['x0'], main['x0']+(len(main['z'][0])-1)*main['step']-x),
                        np.minimum(y-main['y0'], main['y0']+(len(main['z'])-1)*main['step']-y))
    a = blend(margin/140.)
    return ndi.gaussian_filter(a*dem(main, x, y) + (1-a)*dem(far, x, y), 4.)


def scalar(z, x, y):
    return float(z[round(y)-GRID[1], round(x)-GRID[0]])


def components(keys, pairs):
    parent = {k: k for k in keys}

    def find(k):
        while parent[k] != k:
            k = parent[k]
        return k

    for a, b in pairs:
        if a in parent and b in parent:
            parent[find(b)] = find(a)
    result = defaultdict(list)
    for k in keys:
        result[find(k)].append(k)
    return list(result.values())


def grade_pads(controls):
    """Reconcile nearby inferred levels before cutting pads into a coarse DEM."""
    from scipy.optimize import minimize
    pads = [p for _, p, _, _ in controls]
    src = np.array([h for _, _, h, _ in controls])
    lo, hi = zip(*[(h, h) if hard else (h-8., h+8.) for _, _, h, hard in controls])
    i, j = sh.STRtree(pads).query(pads, predicate='dwithin', distance=55.)
    a, b = i[i < j], j[i < j]
    separation = sh.distance(np.array(pads)[a], np.array(pads)[b])
    limit = .073*np.maximum(0., separation-1.75)

    def energy(h):
        delta = h[a]-h[b]
        residual = np.sign(delta)*np.maximum(0., abs(delta)-limit)
        value = .5*(np.sum((h-src)**2) + 90.*np.sum(residual**2))
        dy = h-src
        np.add.at(dy, a, 90.*residual)
        np.add.at(dy, b, -90.*residual)
        return value, dy

    fit = minimize(energy, src, method='L-BFGS-B', jac=True, bounds=list(zip(lo, hi)))
    if not fit.success:
        raise ValueError(fit.message)
    return [round(float(h), 3) for h in fit.x]


def fair_roads(site, surface, fixed):
    """Grade road profiles as a shared network, including their actual junctions.

    Highway centre lines sample a coarse trend. The secondary smoothing reduces
    building-shaped DSM remnants. Pinned entrances, stairs and shorelines win.
    """
    lanes = []
    for k in site.keys('road'):
        way, tag = site.geo[k], site.tags[k].get('highway', '')
        if tag in ('steps', 'path'):
            continue
        wide = tag not in ('footway', 'cycleway')
        lanes.append((way.buffer(4.6 if wide else 1.95), 1))
    mask = burn(lanes, dtype='uint8')
    weight = np.minimum(1., 1.45*ndi.gaussian_filter(mask.astype('f'), 2.2))
    pinned = fixed > -999
    weight[pinned] = 0.
    for radius in (19, 13, 9, 7, 5, 3, 2, 2):
        # Reduce the long component of the crossfall before smoothing the verges.
        surface += (ndi.uniform_filter(surface, radius)-surface)*weight
    return surface


def lobbies(site):
    """Reserve the raised entries that extend beyond the OSM shell."""
    zones = []
    for item in site.groups:
        key = item['key']
        frame = (*item['anchor'], math.degrees(item['yaw']))
        extra = {
            'changzhou': (-39.3,-6.,8.,24.),
            'zhu': (-52.2,0.,12.1,34.4),
            'kunshan': (-22.68,5.3,11.4,33.8),
            'conference': (-75.7, 9.8, 15.1, 49.9),
            'life': (-49.5, -35.8, 12.6, 18.9),
            'medicine': (-27.4, 0., 12.6, 16.1),
            'engineering': (-74.5, -2.4, 12.6, 30.1),
        }
        if key in extra:
            zones.append((item['ids'][0], rect(frame, *extra[key])))
        if key == 'pan':
            # West-facing principal edge(s), local origin at the centre of mass.
            g = sh.orient_polygons(site.geo[item['ids'][0]])
            coords = sh.get_coordinates(g.exterior)
            co, si = math.cos(item['yaw']), math.sin(item['yaw'])
            pt = (coords-np.array(frame[:2])) @ np.array([[co,-si],[si,co]])
            for a, b in zip(pt[:-1], pt[1:]):
                dx, dy = b-a
                if dy > -38.95 or abs(dx/dy) > .08:
                    continue
                y = a[1]+dy*.35
                zones.append((item['ids'][0], rect(frame, a[0]-4.61, y, 12.12,
                                                      5.1-dy*.34)))
    return zones


# Metres relative to the DX entry, not an altitude above sea level. The
# summit fit from the 2026 northern obliques is higher than the uncorrected
# DSM samples. Keep one site control for structure, cameras, road and pads.
OBSERVATORY = 'w188142630'
TERRACE = 74.0


def summit_profile(site, raw, x, y):
    """Return volume lost at a sharply crowned hill by coarse DEM filtering.

    Use broad falloff before cutting the actual terrace. This keeps the
    neighbouring ridges independent and avoids a step around the hillside.
    """
    dx, dy = x-37., y-891.
    d = np.sqrt(.94*dx**2+dy**2)
    extra = TERRACE-scalar(raw, 47., 889.)
    return raw + extra*blend((185.-d)/152.)


def grade_summit(site, fixed):
    """Continuous rise from Xuanji Rd to the last flat apron.

    Control distances are measured along the mapped centreline. Slopes are
    design targets guided by the terrain, not a survey of the carriageway.
    """
    from scipy.interpolate import PchipInterpolator
    from scipy.spatial import cKDTree
    road, loop = (site.geo[k] for k in ('w609088107','w188142627'))
    line = sh.LineString([*road.coords,*list(loop.coords)[1:]])
    a = road.length
    heights = PchipInterpolator(
        [-226.,-180.,-129.,-81.,-23.,0.,26.,61.,88.,112.,136.,158.,169.,loop.length],
        [38.72,41.84,48.24,55.45,61.55,63.88,66.31,69.24,70.85,72.27,73.23,
         TERRACE-.157,TERRACE,TERRACE])
    s = np.linspace(a-226.,line.length,1670)
    q = sh.get_coordinates(sh.line_interpolate_point(line,s))
    zone = np.s_[786-GRID[1]:1086-GRID[1],-124-GRID[0]:155-GRID[0]]
    z = fixed[zone]
    iy,ix = np.indices(z.shape)
    d,j = cKDTree(q).query(np.stack([ix-124.,iy+786.],axis=-1))
    free = (z<-999)&(d<=2.38)
    z[free] = heights(s[j[free]]-a)-PAVED


def foundations(site, raw):
    """Merge connected footprints, joined teaching bridges and linked stands."""
    ids = sorted(k for k in site.core if site.kind[k] in {'building', 'stadium', 'pitch', 'track'})
    groups = [g['level_ids'] for g in site.groups]
    groups += [['r2531860', 'r2531861'], ['w188142630', 'w448907852', 'w448907853'],
               ['w194504452', 'w194504460'], ['w99814435', 'w1584012239']]
    pairs = [(g[0], k) for g in groups if g for k in g[1:]]
    geoms = [site.footprint(k) for k in ids]
    a, b = sh.STRtree(geoms).query(geoms, predicate='dwithin', distance=4.3)
    pairs.extend((ids[i], ids[j]) for i, j in zip(a, b) if i < j)
    reserved = {
        DX: 0., 'w194504452': -4.43, 'w99814435': -1.48, 'r2531860': -1.41,
        'w99814426': 1.07, OBSERVATORY: TERRACE, 'w187494656': 30.65,
        'w99661837': -3.49, 'w609155597': -.12,
        'r8461730': 3.36, 'r2531870': -3.10, 'w187964910': -3.18,
        'r2524611': -1.85, 'r2524612': -1.35}
    pads, levels, controls = [], {}, []
    stairs = lobbies(site)
    for group in components(ids, pairs):
        anchors = [reserved[k] for k in group if k in reserved]
        if anchors and max(anchors)-min(anchors) > .05:
            raise ValueError(f'Incompatible linked control heights {group}')
        footprints = [site.footprint(i) for i in group]
        shape = sh.union_all(footprints)
        p = shape.centroid
        h = anchors[0] if anchors else round(scalar(raw, p.x, p.y) * 5)/5
        pad = shape.buffer(1.55, join_style='mitre', mitre_limit=2.)
        for key, threshold in stairs:
            if key in group:
                pad = pad.union(threshold.buffer(1.2))
        if DX in group:
            ring = site.library.get('2f_all_rings')
            if ring:
                pad = pad.union(sh.Polygon(ring[0]).buffer(3.45))
            pad = pad.union(sh.Polygon(site.library['deck_outline']).buffer(4.3))
            pad = pad.union(rect((*alignment.OFFSET[:2], alignment.YAW), 0, 4, 131, 77))
            pad = pad.union(rect((*alignment.OFFSET[:2], alignment.YAW), 61.6, 25, 12.1, 91))
            pad = pad.difference(site.geo[GULF].buffer(1.35))
        elif 'r2531861' in group:
            pad = pad.union(site.geo['w672579640'].buffer(5))
        elif 'w99814435' in group:
            pad = pad.union(sh.Polygon([(-268,-37),(-244,-51),(-182,-67),(-164,-58),
                                         (-150,-28),(-199,-10),(-235,-35)]).buffer(2.1))
        elif 'w188142630' in group:
            pad = pad.union(site.geo['w188142629'].buffer(1.7))
        controls.append((group, pad, h, bool(anchors)))
    for (group, pad, _, _), h in zip(controls, grade_pads(controls)):
        for i in group:
            levels[i] = h
        pads.append((pad, h-PAVED))
    # Keep a true, flat entrance plane under the monument, doorways and wheel tracks.
    plazas = [('south', SOUTH, 0, 1., 166., 31., -4.43),
              ('west', WEST, 0, 7.5, 56, 35, -4.06),
              ('east', EAST, 0, 0, 34, 22, 1.11)]
    for key, pose, x, y, w, d, h in plazas:
        pads.append((rect(pose, x, y, w, d), h-PAVED))
        levels['gate_'+key] = h
    for k, h in [('w458031317', -1.04), ('w608727928', -1.48)]:
        pads.append((site.geo[k].buffer(1.4), h-PAVED))
        levels[k] = h
    for group in site.groups:
        values = {levels[k] for k in group['level_ids'] if k in levels}
        if len(values) != 1:
            raise ValueError(f"Unresolved platform {group['key']}: {values}")
        levels[group['key']] = values.pop()
    return levels, pads


class Site:
    def __init__(self, vectors, library, landmarks, base=None):
        v, ctx = read(vectors), read(SURVEY/'context/vectors.json')
        if v['origin'] != ctx['origin']:
            raise ValueError('Mixed map frames')
        self.library = alignment.metadata(read(library)) if library is not None else None
        document = read(landmarks)
        self.groups = document['groups']
        self.cuts = [sh.Polygon(p) for p in document.get('cuts', [])]
        self.context_skip = set(document.get('context_skip', ()))
        self.core = [i['id'] for i in v['items']]
        self.items = {i['id']: i for i in v['items'] + ctx['items'] + ctx['extensions']}
        self.kind = {k: r['kind'] for k, r in self.items.items()}
        self.tags = {k: r['tags'] for k, r in self.items.items()}
        self.geo = {k: shape(r['geometry']) for k, r in self.items.items()}
        import shoreline
        shoreline.update(self.geo)
        alignment.resize_plan(self.geo)
        # Overrides are non-destructive alternatives to the old extents. The
        # student towers use three polygons where the map still shows two uses.
        self.alternatives = {}
        for group in self.groups:
            if group.get('pad_rings'):
                a, *rest = group['ids']
                self.alternatives[a] = sh.union_all([sh.Polygon(q) for q in group['pad_rings']])
                for i in rest:
                    self.alternatives[i] = EMPTY
        self.context = sorted(set(self.geo) - set(self.core))
        self.owned = {k for g in self.groups for k in g['ids']} | {DX}
        self.grid = terrain.load()
        if base:
            self.z = np.load(base/'field.npy', mmap_mode='r')
            data = read(base/'pads.json')
            self.level = data['levels']
            self.exterior = data['exterior_water']

    def footprint(self, k):
        return self.alternatives.get(k, self.geo[k])

    def keys(self, *kinds, where='core'):
        keys = self.core if where == 'core' else self.context if where == 'context' else self.geo
        return [k for k in keys if self.kind[k] in kinds]

    def height(self, x, y):
        if np.isscalar(x) and np.isscalar(y):
            return self.point(x, y)
        x, y = np.broadcast_arrays(x, y)
        return ndi.map_coordinates(self.z, [y-GRID[1], x-GRID[0]], order=1, mode='nearest')

    def point(self, x, y):
        u, v = x-GRID[0], y-GRID[1]
        i, j = math.floor(u), math.floor(v)
        s, t = u-i, v-j
        if not (0 <= j < self.z.shape[0]-1 and 0 <= i < self.z.shape[1]-1):
            raise ValueError(f'Point outside local surface {(x, y)}')
        z = self.z
        return float((1-t)*(float(z[j, i])*(1-s)+float(z[j, i+1])*s)
                     + t*(float(z[j+1, i])*(1-s)+float(z[j+1, i+1])*s))


def build(site, dest):
    dest.mkdir(parents=True, exist_ok=False)
    z = baseline()
    x, y = extent()
    z = summit_profile(site, z, x, y)
    levels, pads = foundations(site, z)
    lake = sh.union_all([site.geo[k] for k in site.keys('water')])
    outside = {}
    for k in site.keys('water', where='context'):
        g = site.geo[k]
        p = g.representative_point()
        v = -7. if p.x < -830 else round(scalar(z, p.x, p.y)-.75, 2)
        outside[k] = v
        pads.insert(0, (g.buffer(2.), v+.6))
    trend = water_z(site.grid, x, y).astype('f')
    # A bank is a retaining edge. Do not let a 30 m terrain sample tilt the lake.
    shore = burn([(lake.buffer(1.75), 1)], dtype='uint8')
    street = burn([(site.geo[i].buffer(4), 1) for i in site.keys('bridge')
                   if site.items[i].get('role') == 'deck'], dtype='uint8')
    fixed = burn(pads, default=-1000.)
    # A single platform would bury the rear storey visible in the architect's
    # photos (projects 92/93). Keep the public entrance on the indicated level.
    for key, center, direction, change, setback, width in [
            ('w188142630', (43.12,892.95), (-.887,.462), 3.14, .28, 18.6),
            ('w187494656', (-225.1,495.9), (.407,.913), 3.49, 0., 11.3)]:
        a,b = center
        fy,fx = round(b)-GRID[1], round(a)-GRID[0]
        local = np.s_[fy-46:fy+46, fx-46:fx+46]
        region = fixed[local]
        rel = (x[0,fx-46:fx+46]-a)*direction[0]+(y[fy-46:fy+46]-b)*direction[1]
        drop = change*blend((rel-setback)/width)
        sel = np.abs(region-(levels[key]-PAVED))<.003
        region[sel] -= drop[sel]
    grade_summit(site,fixed)
    river_controls = (shore != 0) & (fixed < -999)
    # Keep the plaza level fixed when re-estimating depth. Gentle banks
    # opposite the library and the low crossing are controlled separately.
    bank0 = freeboard(x, y)
    # The two short bridges at Jingwen share a facing pair of approach slabs.
    on_quay = (x > -307) & (x < -160) & (y > -79) & (y < -5)
    bank0 = np.where(on_quay, np.maximum(bank0, -1.67-trend), bank0)
    fixed[river_controls] = (trend + bank0)[river_controls]
    # Flatten bank approaches across a span only where the carriageway actually rises.
    for i in site.keys('bridge'):
        if site.items[i].get('role') != 'deck':
            continue
        for px, py in site.geo[i].coords:
            h = float(water_z(site.grid, px, py)) + float(freeboard(px,py))
            r, c = round(py)-GRID[1], round(px)-GRID[0]
            view = fixed[r-3:r+4, c-3:c+4]
            view[view < -999] = h
    from shoreline import grade_walk
    grade_walk(site, fixed, burn, GRID)
    pinned = fixed > -999
    # Smooth the *correction* instead of smoothing the building controls themselves.
    # Multiscale diffusion leaves DEM relief in the unbuilt hills.
    correction = np.where(pinned, fixed-z, 0)
    distance, nearest = ndi.distance_transform_edt(~pinned, return_indices=True)
    distance = distance.astype('f')
    extend = fixed[tuple(nearest)]-z
    del nearest
    # Extend cuts on steep hills beyond the building perimeter. Short transitions
    # otherwise form vertical DSM spikes at the outside of the fixed footprint.
    delta = extend * blend(1.-distance/np.clip(35.+abs(extend)*5., 35., 112.))
    del distance, extend
    for radius, iterations in [(12, 3), (6, 5), (3, 5), (2, 3), (1, 6)]:
        for _ in range(iterations):
            delta = ndi.uniform_filter(delta, 2*radius+1)
            delta[pinned] = correction[pinned]
    surface = (z+delta).astype('f')
    surface[pinned] = fixed[pinned]
    surface = fair_roads(site, surface, fixed)
    for _ in range(10):
        surface = ndi.uniform_filter(surface, 3)
        surface[pinned] = fixed[pinned]
    if not np.isfinite(surface).all():
        raise ArithmeticError('Invalid terrain')
    np.save(dest / 'field.npy', surface, allow_pickle=False)
    gy, gx = np.gradient(surface)
    slope = np.hypot(gx, gy)
    checks = {}
    for k in ('south', 'west', 'east'):
        checks[k] = round(scalar(surface, *dict(south=SOUTH, west=WEST, east=EAST)[k][:2])+PAVED, 4)
    for name in ('lower_west', 'west_passage'):
        px, py, _ = site.library['entrance'][name]
        checks[name] = round(scalar(surface, px, py)+PAVED, 4)
    for i, (px, py, _) in enumerate(site.library['entrance']['east']):
        checks[f'east_library_{i}'] = round(scalar(surface, px, py)+PAVED, 4)
    if max(abs(z) for k, z in checks.items() if k not in ('north', 'south', 'west', 'east')) > .002:
        raise ValueError(f'Library threshold displaced: {checks}')
    data = dict(notice=(SURVEY / 'NOTICE.txt').read_text(), datum='model estimates only, metres',
                library_shift_m=alignment.OFFSET, lake_level_m=LEVEL,
                bounds=GRID, levels=levels, controls=checks, exterior_water=outside,
                p99_grade=float(np.percentile(slope, 99)), max_grade=float(slope.max()),
                bridge_p95_grade=float(np.percentile(slope[street != 0], 95)))
    print('Door & gate controls', checks, 'grade', data['p99_grade'], data['max_grade'],
          'deck bands p95', data['bridge_p95_grade'])
    write(dest / 'pads.json', data)


def parser(label):
    p = argparse.ArgumentParser(description=label)
    p.add_argument('vectors', type=Path)
    p.add_argument('library', type=Path)
    p.add_argument('landmarks', type=Path)
    p.add_argument('base', type=Path)
    return p


if __name__ == '__main__':
    opt = parser(__doc__).parse_args()
    build(Site(opt.vectors, opt.library, opt.landmarks), opt.base)
