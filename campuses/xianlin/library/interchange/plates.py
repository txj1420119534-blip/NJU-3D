"""A3 floor studies, cut at 1.30 m above the five slabs of a verified Du Xia GLB.

Run in GIS Python. The PNG base is projected directly from glTF geometry;
independent architectural controls are overlaid in millimetres on an SVG page.
"""

import argparse
import ctypes as ct
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / 'campus')]
from alignment import OFFSET, YAW
from plan import LEVEL, AZ
from sheets import drawing

# x right, y down on the paper. +Y points north on the local architectural grid.
LEFT, TOP = -77, 86
WIDTH, HEIGHT = 148, 126
PLANE = 1.30
M = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
XY = Rotation.from_euler('z', -AZ).as_matrix()


def load(p):
    return json.loads(p.read_text())


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def compile_drawing(folder):
    lib = Path(folder) / 'floor.so'
    subprocess.run(
        [
            'g++',
            '-std=c++17',
            '-O3',
            '-fPIC',
            '-shared',
            '-Wall',
            '-Wextra',
            '-Werror',
            str(HERE / 'plan.cpp'),
            '-o',
            str(lib),
        ],
        check=True,
    )
    c = ct.CDLL(str(lib.resolve()))
    ptr, n, d = ct.c_void_p, ct.c_int, ct.c_double
    c.make_plan.argtypes = [n, n, d, d, d, d, d]
    c.make_plan.restype = ptr
    c.release_plan.argtypes = [ptr]
    c.paint_plan.argtypes = [ptr, n, ptr, n]
    c.finish_plan.argtypes = [ptr, ptr, ptr, ptr]
    for fn in (c.release_plan, c.paint_plan, c.finish_plan):
        fn.restype = None
    return c


def colour(name):
    k = name.removeprefix('xianlin_mat_duxia_').removesuffix('_01')
    if k in 'bark leaf leaf2 shoot canopy loam'.split():
        return (125, 161, 117)
    if k in 'paving limestone grout toe'.split():
        return (227, 222, 199)
    if (
        k
        in 'oak lightwood honey brass cognac boards boards2 boards3 vein walnut mahogany joinery bronze pine pine2'.split()
    ):
        return (185, 139, 89)
    if k in 'silver white foil anode anodized plaster course weatherseal fin sill charcoal ashlar'.split():
        return (185, 200, 187)
    if k in 'court tile slab terrazzo linoleum readingfloor ic_floor carpet'.split():
        return (246, 241, 221)
    if k in 'clear window slit portico_glass frost entryblue acid mist'.split():
        return (118, 183, 185)
    if k in 'spines foliofelt journal cover red tabs paper wine card ink index reading'.split():
        return (140, 109, 77)
    if k in 'welt meshchair sling rose leather pinesmoke shadowline black_hide'.split():
        return (126, 152, 147)
    return (153, 160, 145)


def local(node):
    if 'matrix' in node:
        return np.array(node['matrix']).reshape(4, 4).T
    tx = np.eye(4)
    if 'rotation' in node:
        tx[:3, :3] = Rotation.from_quat(node['rotation']).as_matrix()
    tx[:3, :3] *= np.asarray(node.get('scale', [1, 1, 1]))
    tx[:3, 3] = node.get('translation', [0, 0, 0])
    return tx


def triangles(path, meta, *, names=False):
    data = np.memmap(path, dtype=np.uint8, mode='r')
    magic, version, size, js, tag = struct.unpack_from('<4s3I4s', data)
    if (magic, version, size, tag) != (b'glTF', 2, len(data), b'JSON'):
        raise ValueError('Expected a GLB 2.0 file')
    g = json.loads(data[20 : 20 + js].tobytes())
    begin = 28 + js

    def read(i):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        n = {'VEC3': 3, 'SCALAR': 1}[a['type']]
        pos = begin + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dtype = np.dtype({5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']])
        return np.ndarray(
            (a['count'], n), dtype, data, pos, (v.get('byteStride', dtype.itemsize * n), dtype.itemsize)
        )

    meshes = []
    for entry in g['meshes']:
        pieces = []
        for p in entry['primitives']:
            vertices = read(p['attributes']['POSITION'])
            faces = read(p['indices']).reshape(-1, 3)
            ink = 1 + p['material']
            label = (entry['name'], g['materials'][ink - 1]['name']) if names else ink
            pieces.append((vertices, faces, label))
        meshes.append(pieces)

    def group(k):
        return g['nodes'][k]

    scene = g['scenes'][g.get('scene', 0)]
    (root,) = map(group, scene['nodes'])
    anchor = local(root)
    if not (
        root['name'] == 'XL_DuXia'
        and np.max(np.abs(M @ anchor[:3, 3] - OFFSET)) < 0.00001
        and np.max(np.abs(anchor[:3, :3] - np.eye(3))) < 1.0e-7
    ):
        raise ValueError('A different site transform needs new controls')
    jobs = []
    for part in map(group, root['children']):
        p = local(part)
        for node in map(group, part['children']):
            world = p @ local(node)
            tx = XY @ M @ world[:3, :]
            jobs.append((meshes[node['mesh']], tx))
    if len(jobs) != meta['placements'] or len(meshes) != meta['prototypes']:
        raise ValueError('Unexpected instance count')
    palette = np.array([(0, 0, 0)] + [colour(m['name']) for m in g['materials']], np.uint8)

    def stream():
        for pieces, tx in jobs:
            for vertices, faces, ink in pieces:
                yield np.ascontiguousarray((vertices @ tx[:, :3].T + tx[:, 3])[faces], dtype='f'), ink

    return stream, palette


def finish(c, ptr, w, h, palette):
    rgb = np.empty((h, w, 3), 'u1')
    counters = np.zeros(4, 'i8')
    c.finish_plan(ptr, palette.ctypes.data, rgb.ctypes.data, counters.ctypes.data)
    assert int(counters.sum()) == h * w
    return rgb, counters


def exercise(c):
    # One closed cuboid cut by the plane, two outside it. The footprint is
    # exactly 400 pixels even though the internal diagonal passes through centres.
    ptr = c.make_plan(50, 50, 0, 5, 10, 0, PLANE)
    try:
        q = np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
        base = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 2.0], [0.0, 2.0]])
        for x, z in [(0.0, 1.0), (2.0, 2.2), (2.0, 0.25)]:
            a = np.empty((4, 3, 3), 'f')
            a[:, :, :2] = base[q] + [x, 0.0]
            a[:, :, 2] = np.array([z + 0.5, z + 0.5, z, z])[:, None]
            c.paint_plan(ptr, len(a), a.ctypes.data, 1)
        _, counts = finish(c, ptr, 50, 50, np.array([[0, 0, 0], [1, 2, 3]], 'u1'))
        if list(counts) != [400, 0, 1700, 400]:
            raise ValueError(('Depth or fill convention', counts))
    finally:
        c.release_plan(ptr)


def floor_image(c, geometry, palette, ppm, floor, meta):
    w, h = WIDTH * ppm, HEIGHT * ppm
    ptr = c.make_plan(w, h, LEFT, TOP, ppm, floor, PLANE)
    if not ptr:
        raise ValueError('Invalid drawing dimensions')
    try:
        low, high = np.full(3, np.inf), np.full(3, -np.inf)
        count = 0
        for tri, ink in geometry():
            count += len(tri)
            extent = tri.reshape(-1, 3)
            low = np.minimum(low, extent.min(0))
            high = np.maximum(high, extent.max(0))
            c.paint_plan(ptr, len(tri), tri.ctypes.data, ink)
        if count != meta['expanded'] or not np.isfinite([low, high]).all():
            raise ValueError('Missing or nonfinite geometry')
        rgb, counters = finish(c, ptr, w, h, palette)
    finally:
        c.release_plan(ptr)
    summary = dict(zip(('cut', 'inverted', 'paper', 'projected'), map(int, counters)))
    summary.update(geometry_bounds_m=[low.tolist(), high.tolist()], expanded=count, pixels_per_m=ppm)
    return Image.fromarray(rgb), summary


def main(a):
    start = time.monotonic()
    if not 8 <= a.ppm <= 64 or len(set(a.floors)) != len(a.floors):
        raise ValueError('Expected 8 to 64 pixels per metre and distinct floors')
    meta = load(a.verified)
    if meta['sha256'] != digest(a.glb):
        raise ValueError('Verify the exact GLB first')
    library = load(a.assembly / 'buildings/library/library.json')
    plates = load(a.assembly / 'inputs/library-plan.json')['slabs']
    if not np.isclose(library['projected_azimuth_deg'], YAW) or not np.isclose(np.rad2deg(AZ), YAW):
        raise ValueError('Control azimuth changed')
    stream, palette = triangles(a.glb, meta)
    result = dict(
        glb_sha256=meta['sha256'],
        unit='m',
        azimuth_deg=YAW,
        offset_m=OFFSET,
        window_m=[LEFT, TOP, WIDTH, HEIGHT],
        cut_above_floor=PLANE,
        scale=500,
        source_layers=len(plates),
        floors=[],
    )
    a.dest.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(dir=a.dest) as temp:
        c = compile_drawing(temp)
        exercise(c)
        for f in a.floors:
            level = LEVEL[f - 1]
            img, summary = floor_image(c, stream, palette, a.ppm, level, meta)
            sheet = a.dest / f'DX-{f}'
            img.save(sheet.with_suffix('.png'), compress_level=3)
            summary.update(floor=f, z=level, slab_area_m2=round(plates[f - 1]['area'], 3))
            controls = drawing(sheet, f, library, plates[f - 1], LEFT, TOP, WIDTH, HEIGHT, PLANE, XY)
            summary['controls'] = controls
            result['floors'].append(summary)
            print(
                f,
                summary['cut'],
                summary['inverted'],
                summary['projected'],
                round(time.monotonic() - start, 2),
                flush=True,
            )
    result['seconds'] = round(time.monotonic() - start, 3)
    (a.dest / 'measurements.json').write_text(
        json.dumps(result, indent=1, ensure_ascii=False, allow_nan=False) + '\n'
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('assembly', 'glb', 'verified', 'dest'):
        cli.add_argument(key, type=Path)
    cli.add_argument('--ppm', type=int, default=32)
    cli.add_argument('--floors', type=int, nargs='+', choices=range(1, 6), default=list(range(1, 6)))
    main(cli.parse_args())
