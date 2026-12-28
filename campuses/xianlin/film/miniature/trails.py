"""Optional on-foot view for our compact campus. Bake a camera clearance grid.

Only the GLB made by glb.py and its own manifest are supported. This camera
model deliberately excludes interiors, multilayer junctions and steep steps.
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
    passable = (floor > -50.0) & ((flags & 4) == 0) & (mask != 1) & (mask != 3) & (~wet | deck)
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
    if np.any(inside & (wet & ~deck)) or np.any(inside & (mask == 1)):
        raise ValueError('Invalid walking surface')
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
