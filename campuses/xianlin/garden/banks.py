"""Sculpt the northern pond inside w99814416 without replacing campus water."""
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate

from ground import water_z
from land import tessellate, skin
from mesh import Mesh, xy
from architecture import CHAIN, EAST, HALL, BRIDGE, WEST, deck, rail

ORIGIN = (-641., 573., 17.7)
GREEN = 'w608727860'
WATER = 'w99814416'
RED = 'w609088088'
PLUM = (-17.875, -87.192)
SOUTH = (11.036, -56.58, -5.784)
HUT = (-15.671, 29.48)
# Traced against the aerial winter view and two VR views. The channel is open southwards.
POND = [
    (-19.135, 4.98), (-17.69, 1.16), (-18.42, -.82), (-17.33, -4.04),
    (-14.51, -7.852), (-11.862, -8.797), (-7.37, -8.956), (-4.612, -8.151),
    (1.618, -8.406), (5.815, -8.208), (9.122, -9.41), (12.081, -11.47),
    (13.07, -13.85), (15.18, -17.482), (14.638, -19.648), (14.05, -20.62),
    (11.331, -59.), (9.1, -80.), (6., -116.), (23., -116.), (26., -60.),
    (25.92, -24.85), (23.152, -21.278), (24.085, -16.72), (22.1, -13.85),
    (24.426, -10.68), (22.637, -6.67), (20.19, -5.008), (19.947, -3.56),
    (20.497, -.524), (19.857, 1.2), (20.372, 2.45), (18.811, 3.829),
    (17.132, 7.782), (15.285, 10.075), (13.317, 10.863), (11.1, 11.868),
    (8.762, 12.48), (6.415, 12.039), (5.389, 11.059), (1.23, 10.34),
    (-5.485, 10.492), (-8.869, 11.47), (-10.658, 11.519), (-12.86, 12.788),
    (-16.83, 11.302), (-19.75, 8.635), (-19.5, 6.713)]
WALK = [
    [(-27.11, -18.42), (-23.976, -15.686), (-17.72, -13.447), (-10.79, -12.21),
     (-4.841, -11.842), (1.16, -12.102), (6.536, -12.926), (11.56, -12.987)],
    [(20.67, -6.47), (23.871, -4.078), (25.03, .833), (25.484, 6.394),
     (25.263, 9.387), (27.4, 11.616), (29.347, 12.344)],
    [(22.87, 12.303), (25.17, 11.604), (26.203, 10.774)],
    [(-8.821, 14.455), (-10.417, 18.56), (-12.093, 21.147),
     (-15.718, 24.378), (-15.73, 27.489)],
    [(-25.814, -18.03), (-27.847, -20.747), (-31.166, -21.002)],
    [(-10.084, -11.922), (-10.412, -17.624), (-11.464, -21.803), (-11.69, -25.922)],
    [(-9.511, -9.936), (-10.084, -11.93)],
    [(24.969, -1.107), (29.635, -2.163), (30.4, -5.461), (28.84, -7.75),
     (26.1, -8.113), (24.31, -6.672), (21.318, -6.172)],
    [(-6.462, -107.373), (-11.962, -102.394), (-13.514, -97.971), (-15.534, -94.513),
     (-17.241, -90.14), (-16.514, -85.106), (-14.811, -81.398), (-9.39, -79.938),
     (-5.944, -81.562), (-5.416, -86.471), (-8.392, -91.812), (-10.142, -96.854),
     (-11.974, -102.489)],
    [(-19.321, -87.316), (-23.247, -87.902), (-27.895, -90.883), (-31.416, -92.138)],
    [(-6.61, -80.853), (-3.172, -77.437), (2.645, -74.758),
     (5.777, -70.631), (5.712, -64.142), (5.936, -55.858), (6.534, -54.225)],
    [(6.471, -54.222), (5.577, -51.017), (5.6, -38.324), (5.981, -28.25),
     (4.181, -24.596), (2.745, -23.972), (-9.494, -22.716), (-12., -22.605)]]
WIDTHS = [2.15, 1.514, 1.753, 1.159, 1.719, 2.204, 2.44, 1.468, 1.443, 1.568, 1.32, 1.53]


def local(g):
    return rotate(translate(g, -ORIGIN[0], -ORIGIN[1]), -ORIGIN[2], (0., 0.))


def curved(pts, closed=False, rounds=2):
    """Chaikin rounds with fixed end points for the paths."""
    v = np.asarray(pts, float)
    for _ in range(rounds):
        a, b = (v, np.roll(v, -1, axis=0)) if closed else (v[:-1], v[1:])
        w = np.stack([.75*a+.25*b, .25*a+.75*b], axis=1).reshape(-1, 2)
        v = w if closed else np.vstack([v[0], w, v[-1]])
    return v


def zone(x, y, a, b, angle=0.):
    return rotate(sh.box(x-a*.5, y-b*.5, x+a*.5, y+b*.5), angle)


class Garden:
    """Model coordinates use the water as local vertical datum."""
    def __init__(self, site, surface):
        self.site = site
        self.water = float(water_z(site.grid, *ORIGIN[:2]))
        # Check the actual imported raster water plane; refuse stale surface directories.
        with np.load(Path(surface)/('Water_'+WATER+'.npz'), allow_pickle=False) as source:
            v = source['v']
            # Heights alone do not detect a stale straight bank: both
            # surfaces may have the very same nominal water plane.
            test = xy(ORIGIN, 9.155, -55.456)
            offset = v[source['f'], :2].astype(float)-test
            u, w = offset, np.roll(offset,-1,axis=1)
            sign = u[:,:,0]*w[:,:,1]-u[:,:,1]*w[:,:,0]
            on_mesh = bool(np.any((sign.min(1)>=-1.e-7)|(sign.max(1)<=1.e-7)))
            if on_mesh!=bool(sh.contains_xy(site.geo[WATER],*test)):
                raise ValueError('Stale shoreline under the boat: rebuild the surface from the current Site')
            if abs(float(v[v[:, 1]>455., 2].max())-self.water) > .001:
                raise ValueError('Water plane disagrees with the campus surface')
        self.entry = float(site.level[RED])-self.water
        self.green = local(site.geo[GREEN])
        self.water_poly = local(site.geo[WATER])
        # Recovered historical shoreline. When built against an earlier
        # rectangular OSM surface the deck is moved offshore as a unit.
        self.shift = .0 if sh.contains_xy(self.water_poly, 9.155, -55.456) else 1.942
        self.boat = (SOUTH[0]+self.shift, SOUTH[1], SOUTH[2])
        self.pool = sh.Polygon(curved(POND, True)).intersection(self.water_poly)
        self.fill = self.water_poly.difference(self.pool).intersection(sh.box(-33, -24.83, 34., 35.))
        self.paths = [sh.LineString(curved(walk)).buffer(w*.5, quad_segs=4)
                      for walk, w in zip(WALK, WIDTHS)]
        self.path = sh.union_all(self.paths).intersection(self.green)
        self.built = sh.union_all([
            sh.LineString(CHAIN).buffer(1.533), zone(*HALL, 10.61, 7.42),
            zone(.41, 10.683, 10.397, 4.86), zone(*HUT, 6.834, 4.966),
            zone(*EAST, 5.277, 5.275), zone(*WEST, 4.04, 4.04),
            zone(-9.171, -10.39, 6.513, 3.74),
            zone(*BRIDGE[:2], 4.322, 12.7, BRIDGE[2]), zone(*self.boat[:2], 4.34, 8.54, self.boat[2]),
            zone(8.267, -54.109, 5.37, 2.36),
            zone(-12.75, -25.805, 33.21, 3.89), zone(2.074, -44.86, 2.708, 38.34),
            zone(-10.739, -70.829, 25.914, 8.955), zone(*PLUM, 5.622, 5.622), local(site.geo['w991507956']).buffer(1.52)])
        self.court = sh.union_all([
            sh.box(-24.174, -76.531, 4.792, -66.493),
            sh.box(2.51,-66.631, 6.563, -26.518),
            sh.box(-29.907,-99.781,-26.313,-88.023)])
        self.no_roots = sh.union_all([
            self.path.buffer(.38), self.built.buffer(.35), self.pool,
            self.court.buffer(.601), zone(-30.01,-93.638,1.481,12.96),
            zone(-19.71,14.313,2.647,1.198,39.16),
            zone(-12.122,-90.109,9.3,4.388,-22.1)])
        self.bank = self.pool.boundary
        self.shore = self.pool.boundary.intersection(sh.box(-23., -25.2, 29., 17.))
        for p in [self.no_roots, self.green, self.fill, self.pool, self.built]:
            sh.prepare(p)

    def mesh(self):
        return Mesh(ORIGIN, self.water)

    def ground(self, x, y):
        u, v = xy(ORIGIN, x, y)
        return self.site.height(u, v)-self.water

    def height(self, x, y):
        """Smooth banks approach the old edge height without replacing road triangles."""
        x, y = np.broadcast_arrays(x, y)
        uv = sh.points(x, y)
        dist = sh.distance(uv, self.bank)
        blend = np.clip(sh.distance(uv, self.water_poly.boundary)/2.17, 0, 1)
        relief = .164*np.cos(.63*x+.012*y**2)+.082*np.cos(.378*y+.794*x)
        relief += .697*np.exp(-.043*((x+21)**2+(y-16)**2))
        relief += .581*np.exp(-.131*((x-14)**2+(y-14)**2))
        relief += .474*np.exp(-.082*((x-24)**2+(y-5)**2))
        val = .47+(.671+relief)*np.clip(dist*.678, 0., 1.)
        # Do not bury the perimeter of the plastered gallery.
        val = np.minimum(val, 1.257+.155*np.maximum(0., sh.distance(uv, self.built)-1.5))
        # The east terrace rises slightly with the terminal bower.
        val += .318*np.exp(-.047*((x-EAST[0])**2+(y-EAST[1])**2))
        approach = np.clip((2.72-np.abs(x+10.77))*.86, 0., 1.)*np.clip((-y-7.0)*.36, 0., 1.)
        val = val*(1.-approach)+approach*np.clip(.221-.0198*y, .4, .75)
        blend *= sh.contains_xy(self.water_poly, x, y)
        return self.ground(x, y)*(1-blend)+val*blend

    def z(self, x, y):
        if sh.contains_xy(self.fill, x, y):
            return float(self.height(x, y))
        return float(self.ground(x, y))

    def surf(self, g, mat, area, step, delta, skirt):
        uv, faces = tessellate(area, step)
        if len(faces):
            z = self.height(*uv.T)+delta
            skin(g, mat, uv, faces, z, True, wall=skirt, edge='rock_moss')

    def build(self, dst):
        g = self.mesh()
        self.surf(g, 'grass', self.fill, .58, .013, 2.096)
        # The generic campus quay is a 0.59 m wide band. Cover it where
        # the shoreline is inland, retaining the original substrate elsewhere.
        apron = self.fill.buffer(.813).difference(self.water_poly).intersection(self.green)
        apron = apron.intersection(sh.box(-32, -21.16, 34., 31.))
        self.surf(g, 'grass', apron, .326, .041, .086)
        self.surf(g, 'stone_a9a59d', self.court, .481, .078, .173)
        # Drainage slots and edging at the junction of the stone forecourt
        # with the plum beds. Alternate long and short channels.
        for i in range(17):
            x = -23.8+i*1.558
            y = -74.574
            z = self.ground(x,y)+.082
            g.box('granite', x, y, z, 1.53, .173, .027)
            for j in range(17):
                g.box('flint', x+(j-8)*.084, y, z+.026, .031, .116, .004)
        self.surf(g, 'granite', self.path.buffer(.065), .451, .075, .168)
        self.surf(g, 'stone_path', self.path, .434, .113, .109)
        # Turned pavers across the southern walk match the diagonal checkerboard
        # visible between the red hall and the bridge in the VR flight.
        area = self.paths[0].union(self.paths[1]).intersection(self.green)
        pavers = []
        dots = []
        for i in range(-35, 36):
            for j in range(-30, 18):
                x, y = i*.801, j*.797
                if sh.contains_xy(area, x, y):
                    pavers.append(zone(x, y, .524, .524, 45.))
                if sh.contains_xy(area, x+.4, y+.398):
                    dots.append(zone(x+.4, y+.398, .412, .412, 45.))
        for mat, group in [('stone_c5b196', pavers), ('grit_745c51', dots)]:
            self.surf(g, mat, sh.union_all(group).intersection(area), .294, .142, .047)
        # A low landing above the old water, approached from the upper west door.
        landing = Mesh((-9.11, -10.84, 0.), 1.114)
        deck(landing, 0., 0., 5.883, 3.419)
        rail(landing, (-2.791, 1.624), (2.792, 1.624), 0., bays=3)
        rail(landing, (-2.823, .189), (-2.823, 1.514), 0.)
        rail(landing, (2.823, .189), (2.823, 1.514), 0.)
        g.merge(landing)
        for i in range(4):
            g.box('stone', -10.52, -12.533-.302*i, .413, 2.279, .318, .622-.087*i)
        return g.save(dst, 'Xiangxuehai_banks', 'Garden',
                      note='Infill over the old rectangular survey polygon. Water retained.')
