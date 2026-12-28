"""Optional on-foot view for our compact campus. Bake a camera clearance grid.

Only the GLB made by glb.py and its own manifest are supported. The outdoor
walk covers terrain, bridge decks and the gym terrace with its east stair.
Do not use the result as navigation or accessibility data for the real site.
"""

from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import ctypes as ct
import gzip
import json
import struct
import subprocess
import sys

import numpy as np
import rasterio.features
from rasterio.transform import Affine
from scipy import ndimage as ndi
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cache import digest
from webpack import locations

X0, Y0 = -1030.0, -610.0
STEP = 0.4
W, H = 4051, 5051
VOID = -32768


def primitive(src, card):
    raw = src.read_bytes()
    if digest(src) != card['sha256']:
        raise ValueError('Rebuild the GLB and its manifest together')
    tag, version, total, length, kind = struct.unpack_from('<4sIIII', raw)
    if (tag, version, total, kind) != (b'glTF', 2, len(raw), 0x4E4F534A):
        raise ValueError('Not a GLB v2')
    root = json.loads(raw[20 : 20 + length])
    data = memoryview(raw)[28 + length :]
    if len(data) != root['buffers'][0]['byteLength']:
        raise ValueError('Position buffer changed')

    def attr(k):
        a = root['accessors'][k]
        v = root['bufferViews'][a['bufferView']]
        t = {5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        return np.frombuffer(
            data, t, offset=v['byteOffset'], count=a['count'] * {'SCALAR': 1, 'VEC3': 3}[a['type']]
        ).reshape(-1, 3)

    tx = [[] for _ in root['meshes']]
    for n in root['nodes']:
        if 'mesh' in n:
            transform = np.array(n.get('matrix', np.eye(4)), dtype='f').reshape(4, 4).T
            tx[n['mesh']].append(transform)
    for k, geo in enumerate(root['meshes']):
        meta = card['placements'][k]
        if meta['name'] != geo['name'] or len(tx[k]) != meta['n']:
            raise ValueError('Unexpected GLB node')
        item = geo['primitives'][0]
        vertices = attr(item['attributes']['POSITION'])
        if not np.isfinite(vertices).all():
            raise ValueError('Invalid GLB support')
        index = attr(item['indices'])
        yield meta['group'], geo['name'][6:], vertices, index, np.array(tx[k])


def library(temp):
    file = temp / 'clearance.so'
    subprocess.run(
        [
            'c++',
            '-Wall',
            '-Wextra',
            '-O3',
            '-std=c++17',
            '-shared',
            '-fPIC',
            str(HERE / 'clearance.cpp'),
            '-o',
            str(file),
        ],
        check=True,
    )
    fn = ct.CDLL(str(file)).clearance
    pos = np.ctypeslib.ndpointer(dtype=np.float32, flags=('C_CONTIGUOUS', 'ALIGNED'))
    bits = np.ctypeslib.ndpointer(dtype=np.uint8, flags=('C_CONTIGUOUS', 'ALIGNED'))
    fn.argtypes = [
        ct.c_int,
        ct.c_int,
        ct.c_float,
        ct.c_float,
        ct.c_float,
        pos,
        bits,
        pos,
        ct.c_int,
        ct.c_int,
        ct.c_float,
        ct.c_float,
    ]
    fn.restype = None
    return fn


def exercise(fn):
    """Run a scale, row order and clearance check before trusting the compiled kernel."""
    plane = np.full((5, 7), -500.0, dtype='f')
    flags = np.zeros_like(plane, dtype='u1')

    def place(face, mode):
        a = np.asarray(face, dtype='f')
        fn(7, 5, -1.2, -0.8, 0.4, plane, flags, a, 1, mode, -5.0, 5.0)

    place([(-6, -6, -1), (6, -6, -1), (0, 6, -1)], 0)
    place([(-6, -6, -0.5), (6, -6, -0.5), (0, 6, -0.5)], 2)
    if not np.all((plane == -1) & (flags == 2)):
        raise RuntimeError('Water cannot support an eye')
    place([(-6, -6, 0), (6, -6, 0), (0, 6, 0)], 1)
    place([(-6, -6, -1), (6, -6, 4), (0, 6, 4)], 1)
    if not np.all((plane == 0) & (flags == 3)):
        raise RuntimeError('Steep faces must not replace the bridge deck')
    # A kerb and a canopy clear the standing body. A vertical wall at x=.17
    # occupies both adjacent columns even though it misses all sample centres.
    for height in (0.22, 2.1):
        place([(-6, -6, height), (6, -6, height), (0, 6, height)], 3)
    place([(0.17, -5, 0), (0.17, 5, 0), (0.17, 0, 6)], 3)
    if not np.all(flags == [3, 3, 3, 7, 7, 3, 3]):
        raise RuntimeError('Clearance or axis scale mismatch')


def transformed(vertices, index, t):
    # glTF +Y up, -Z north. Matrices in the file use column-major order.
    # Bound temporary memory on large instance groups.
    batch = max(1, 115000 // len(index))
    for off in range(0, len(t), batch):
        world = t[off : off + batch]
        xyz = vertices @ world[:, :3, :3].transpose(0, 2, 1) + world[:, None, :3, 3]
        xyz = xyz[:, :, [0, 2, 1]]
        xyz[:, :, 1] *= -1
        triangles = xyz[:, index].reshape(-1, 3, 3)
        if not np.isfinite(triangles).all() or np.abs(triangles).max() > 100000.0:
            raise ValueError('Invalid triangle coordinates')
        yield np.ascontiguousarray(triangles)


def east_steps(a):
    """Find the two runs, their landing and platform in the surveyed sports hall.

    Distinguish the seven platform triangles from the horizontal tops of
    walls, canopies and railings. Stay off all other roofs. A changed mesh
    that no longer matches the registration needs a new walkability review.
    """
    xy = a[:, :, :2].astype(float)
    z = a[:, :, 2]
    area = np.linalg.det(xy[:, 1:] - xy[:, :1]) / 2
    base = -3.60
    rise = 4.59 / 34
    run = 12.62
    landing = 1.65
    going = (run - landing) / 34
    levels = np.rint((z[:, 0] - base) / rise).astype(int)
    flat = np.max(np.abs(z - (base + levels[:, None] * rise)), axis=1) < 0.0002
    lengths = np.linalg.norm(xy - np.roll(xy, 1, axis=1), axis=2)
    risers = (
        flat
        & (levels >= 1)
        & (levels <= 34)
        & (area > 0)
        & (np.abs(lengths.max(1) - 11.465) < 0.002)
        & (np.abs(lengths.min(1) - going - 0.019) < 0.002)
    )
    indices = np.flatnonzero(risers)
    if not len(indices):
        return None  # The simpler, unregistered hall has no verified access.
    if not np.array_equal(np.sort(levels[indices]), np.repeat(np.arange(1, 35), 2)):
        raise ValueError('Verify the 34 gym treads')
    steps = xy[indices[np.argsort(levels[indices])]].reshape(34, 6, 2).mean(axis=1)
    axis = steps[-1] - steps[0]
    axis /= np.linalg.norm(axis)
    offsets = (np.arange(34) + 0.5) * going - 0.013 + (np.arange(34) >= 17) * landing
    origin = steps[0] - offsets[0] * axis
    if np.max(np.abs(steps - origin - offsets[:, None] * axis)) > 0.002:
        raise ValueError('Check the gym landing and tread spacing')
    across = np.array([axis[1], -axis[0]])
    top = xy[flat & (levels == 34) & (area > 13.5)]
    platform = sh.union_all(sh.polygons(top))
    if (
        len(top) != 7
        or platform.geom_type != 'Polygon'
        or not 1285 < platform.area < 1289
        or platform.boundary.distance(sh.Point(origin + axis * run)) > 0.002
    ):
        raise ValueError('Confirm the gym platform')

    def boundary(s, t):
        return origin + s * axis + t * across

    half = 11.46 / 2
    # Keep full cells inside the footprint at drop-offs. Extend only the
    # bottom edge slightly to mate to the actual pavement. Wall and rail
    # clearance still use the unmodified triangles, including every riser.
    apron = sh.Polygon(
        [
            boundary(j, k)
            for j, k in ((-1.35, -half), (-1.35, half), (run + 0.04, half), (run + 0.04, -half))
        ]
    )
    mask = platform.union(apron).buffer(-0.29)
    west, south, east, north = mask.bounds
    yy, xx = np.mgrid[
        int((south - Y0) / STEP) : int((north - Y0) / STEP) + 2,
        int((west - X0) / STEP) : int((east - X0) / STEP) + 2,
    ]
    X, Y = X0 + STEP * xx, Y0 + STEP * yy
    t = (X - origin[0]) * axis[0] + (Y - origin[1]) * axis[1]
    u = (X - origin[0]) * across[0] + (Y - origin[1]) * across[1]
    on_stair = (np.abs(u) <= half) & (t >= -0.0225) & (t < run)
    # At the foot the map polygon includes a 24 cm exterior building
    # buffer and all raster cells it touches. Keep terrain under that
    # narrow strip. Never extend a stair height out onto the ground.
    entry = (np.abs(u) <= half) & (t >= -1.0) & (t < -0.0225)
    keep = sh.contains_xy(mask, X, Y) & (on_stair | entry | sh.contains_xy(platform, X, Y))
    # A 40 cm cell can straddle two nosings. Pass the camera support
    # through each modelled tread centre instead of skipping a full rise.
    guide = np.r_[0.0, offsets[:17], 17 * going, 17 * going + landing, offsets[17:], run]
    heights = np.r_[0.0, np.arange(1, 18), 17, 17, np.arange(18, 35), 34]
    level = np.where(on_stair, np.interp(t, guide, heights), 34)
    return yy[keep], xx[keep], base + rise * level[keep], entry[keep]


def project(fn, shapes, grid):
    floor = np.full((H, W), -500.0, dtype='f')
    flags = np.zeros_like(floor, dtype='u1')
    water = json.loads((grid / 'crossings.json').read_text())['crossings']
    bridges = {q['id']: q for q in water if q['type'] in ('bridge', 'boardwalk')}

    def draw(mesh, mode, lo=-50.0, hi=130.0):
        for t in transformed(*mesh[2:]):
            fn(W, H, X0, Y0, STEP, floor, flags, t, len(t), mode, lo, hi)

    for mesh in shapes:
        group, name = mesh[:2]
        if name.startswith('xl_Ground_'):
            draw(mesh, 0)
        elif group == 'water':
            draw(mesh, 2)
    if (floor > -50.0).mean() < 0.65:
        raise ValueError('Missing support in GLB')
    # Use the top surface of the *exported* span within the checked
    # design height envelope. Exclude upper storey corridors.
    for mesh in shapes:
        name = mesh[1]
        key = name.rsplit('_', 1)[-1]
        if mesh[0] == 'shore' and key in bridges:
            b = bridges[key]
            ends = np.atleast_1d(b.get('deck_z', b.get('deck_z_range')))
            draw(mesh, 1, min(ends) - 0.054, max(ends) + b.get('rise_m', 0.0) + 0.054)
    # Terrain clearance at ground level would treat the stair as a wall.
    # Put only verified deck and tread cells at their constructed height.
    for group, name, *mesh in shapes:
        if name == 'xl_hero_mesh_gym':
            step = east_steps(np.concatenate(list(transformed(*mesh))))
            if step is not None:
                y, x, z, at_grade = step
                if np.any(flags[y, x] & 3):
                    raise ValueError('Gym overlaps water or bridge')
                if np.max(np.abs(floor[y[at_grade], x[at_grade]] + 3.60)) > 0.1:
                    raise ValueError('Check the east stair pavement')
                floor[y, x] = np.where(at_grade, floor[y, x], z)
                flags[y, x] |= 8
    # The full body and the whole cell must be clear, even for an
    # infinitesimally thin vertical face between two neighbouring samples.
    for mesh in shapes:
        # Test steep terrain faces too. Earth must not overhang a low deck.
        if mesh[0] not in ('water', 'horizon'):
            draw(mesh, 3)
    return floor, flags


def footprint(grid):
    data = json.loads((grid / 'layers.json').read_text())
    shapes = [sh.from_wkb(data[k]).buffer(0.24) for k in ('buildings', 'all_water')]
    items = json.loads((grid.parents[1] / 'inputs/map/vectors.json').read_text())['items']
    boundary = next(sh.from_geojson(json.dumps(f['geometry'])) for f in items if f['id'] == 'w89910837')
    # Include the outside of the gates, the station, and the hillside.
    # Distant massing does not have the same provision for collision.
    extent = sh.union_all(
        [boundary.buffer(48), sh.box(-180, -591, 150, -390), sh.box(-178, 695, 228, 1113)]
    )
    return rasterio.features.rasterize(
        [(extent, 0), (shapes[1], 2), (shapes[0], 1)],
        fill=3,
        out_shape=(H, W),
        transform=Affine(STEP, 0, X0 - STEP / 2, 0, STEP, Y0 - STEP / 2),
        all_touched=True,
        dtype='uint8',
    )


def flood(floor, flags, grid):
    deck = (flags & 1) != 0
    mask = footprint(grid)
    wet = (mask == 2) | ((flags & 2) != 0)
    podium = (flags & 8) != 0
    passable = (floor > -50.0) & ((flags & 4) == 0) & ((mask != 1) | podium) & (mask != 3) & (~wet | deck)
    # Reject both sides of discontinuities instead of bridging retaining
    # walls, roof edges, or separate levels with a height interpolation.
    valid = passable.copy()
    for axis in range(2):
        z = np.swapaxes(floor, axis, 0)
        a = np.swapaxes(passable, axis, 0)
        v = np.swapaxes(valid, axis, 0)
        jump = (np.abs(np.diff(z, axis=0)) > 0.262) & a[1:] & a[:-1]
        v[1:][jump] = False
        v[:-1][jump] = False
    components, count = ndi.label(valid)
    sizes = np.bincount(components.ravel())
    if not count:
        raise ValueError('No walkable surface')
    largest = 1 + sizes[1:].argmax()
    report = dict(
        gym_support=int(np.count_nonzero(podium)),
        gym_connected=int(np.count_nonzero(podium & (components == largest))),
        components=count,
        passable=int(valid.sum()),
        connected=int(sizes[largest]),
        bridges=int(np.count_nonzero(deck)),
        deck_connected=int(np.count_nonzero(deck & (components == largest))),
    )
    # Only the component accessible from the central courtyard is offered.
    inside = components == largest
    at_lane = inside[round((-405 - Y0) / STEP), round((32.2 - X0) / STEP)]
    if not at_lane or sizes[largest] * STEP**2 < 800000 or report['deck_connected'] < 3000:
        raise ValueError('The central walks or bridges lost outside access')
    if np.any(inside & (wet & ~deck)) or np.any(inside & (mask == 1) & ~podium):
        raise ValueError('Invalid walking surface')
    if report['gym_support'] and (
        report['gym_connected'] < 6200 or np.count_nonzero(inside & podium & (floor > 0.98)) < 5600
    ):
        raise ValueError('Check gym stair and upper terrace access')
    raster = np.where(inside, np.rint(floor * 100.0), VOID).astype('<i2')
    return raster, report


def sample(points, field):
    checks = {}
    for p in points:
        x, y, z = p['centre']
        cx, cy = int(round((x - X0) / STEP)), int(round((y - Y0) / STEP))
        rad = round(156.0 / STEP)
        sx, sy = max(0, cx - rad), max(0, cy - rad)
        sub = field[sy : cy + rad + 1, sx : cx + rad + 1]
        jj, ii = np.nonzero(sub != VOID)
        if not len(ii):
            checks[p['id']] = None
            continue
        d2 = np.square((ii + sx) * STEP + X0 - x) + np.square((jj + sy) * STEP + Y0 - y)
        i = d2.argmin()
        checks[p['id']] = [
            round(float(d2[i] ** 0.5), 2),
            round((int(ii[i]) + sx) * STEP + X0, 2),
            round((int(jj[i]) + sy) * STEP + Y0, 2),
            float(sub[jj[i], ii[i]]) / 100,
        ]
    return checks


def main(a):
    dest = a.dest
    if dest.exists() or dest.with_suffix('.json').exists():
        raise FileExistsError(dest)
    card = json.loads(a.glb.with_suffix('.json').read_text())
    data = list(primitive(a.glb, card))
    grid = a.assembly / 'landscape/grid'
    with TemporaryDirectory(dir=dest.parent) as d:
        fn = library(Path(d).resolve())
        exercise(fn)
        floor, flags = project(fn, data, grid)
    field, report = flood(floor, flags, grid)
    print(report, flush=True)
    checks = sample(locations(a.assembly), field)
    missing = [k for k, q in checks.items() if q is None]
    if missing:
        raise ValueError(f'No outside approach to {missing}')
    # Horizontal differences are signed centimetres modulo 2**16.
    # Keep row starts absolute so each row can be decoded independently.
    delta = field.copy()
    delta[:, 1:] -= field[:, :-1]
    packed = gzip.compress(delta.tobytes(), compresslevel=5, mtime=0)
    if not np.array_equal(
        field,
        np.cumsum(np.frombuffer(gzip.decompress(packed), dtype='<i2').reshape(H, W), axis=1, dtype='<i2'),
    ):
        raise ValueError('Walking field data loss')
    with dest.open('xb') as out:
        out.write(packed)
    record = dict(
        encoding='row-delta-i16-cm',
        x=X0,
        y=Y0,
        pitch=STEP,
        w=W,
        h=H,
        void=VOID,
        glb=card['sha256'],
        file=digest(dest),
        report=report,
        targets=checks,
    )
    dest.with_suffix('.json').write_text(json.dumps(record, indent=2, allow_nan=False) + '\n')
    print('Bytes', len(packed), 'approaches', len(checks), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('glb', 'assembly', 'dest'):
        cli.add_argument(name, type=Path)
    main(cli.parse_args())
