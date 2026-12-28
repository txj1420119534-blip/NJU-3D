"""Direct glTF 2.0 architectural study. Float metre positions and linear vertex colours."""

from pathlib import Path
from collections import defaultdict
import argparse
import struct
import json
import sys
import time
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from form import near_sites, kind_of, reduce
from cache import require, stage, colours, digest

G = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]], dtype='f')
UNIT = np.eye(4, dtype='f')[:3][None, :, :]


def packed(form, is_tree):
    v, f, tints = form
    require(len(f) and f.max() < len(v) and f.min() >= 0, 'Invalid faces')
    rgb = np.rint(255.0 * np.clip(tints, 0, 1.0)).astype('u4')
    if is_tree:
        # Average close shades at shared branch vertices.
        ix = f.ravel()
        weights = np.bincount(ix, minlength=len(v))
        rgb = np.stack(
            [
                np.rint(
                    np.bincount(ix, weights=np.repeat(channel, 3), minlength=len(v))
                    / np.maximum(weights, 1.0)
                )
                for channel in rgb.T
            ],
            axis=1,
        )
        return v, f, rgb.astype('u1')
    tint = rgb[:, 0] + (rgb[:, 1] << 8) + (rgb[:, 2] << 16)
    # A hard material break needs a different colour index even at shared XYZ.
    code = (f.ravel().astype('i8') << 24) | np.repeat(tint, 3)
    unique, mapping = np.unique(code, return_inverse=True)
    return v[unique >> 24], mapping.reshape(-1, 3), ((unique[:, None] >> [0, 8, 16]) & 255).astype('u1')


def boxes(source, matrices):
    lo = source.min(0)
    hi = source.max(0)
    mid = matrices[:, :, :3] @ ((lo + hi) * 0.5) + matrices[:, :, 3]
    half = np.abs(matrices[:, :, :3]) @ ((hi - lo) * 0.5)
    return np.vstack([(mid - half).min(0), (mid + half).max(0)])


def blocks(x):
    tiles = np.floor(x[:, :2, 3] / 180.0).astype('i')
    order = np.lexsort(tiles.T)
    for ids in np.split(order, np.flatnonzero((np.diff(tiles[order], axis=0) != 0).any(axis=1)) + 1):
        yield tuple(int(i) for i in tiles[ids[0]]), x[ids]


def bake(v, f, rgb, matrix):
    m = matrix[:, :, :3]
    count = len(m)
    verts = (v[None, :, :] @ m.transpose(0, 2, 1) + matrix[:, None, :, 3]).reshape(-1, 3)
    faces = np.broadcast_to(f, (count, len(f), 3)).copy()
    neg = np.linalg.det(m) < 0.0
    faces[neg] = faces[neg, :, ::-1]
    faces = faces + np.arange(count)[:, None, None] * len(v)
    return verts, faces.reshape(-1, 3), np.tile(rgb, (count, 1))


def join(gather):
    points, polys, colours = zip(*gather)
    base = 0
    out = []
    for p, f in zip(points, polys):
        out.append(f + base)
        base += len(p)
    return np.vstack(points), np.vstack(out), np.vstack(colours)


class Writer:
    def __init__(self):
        self.views = []
        self.access = []
        self.nodes = []
        self.components = []
        self.data = bytearray()
        self.groups = defaultdict(list)
        self.stats = defaultdict(lambda: dict(prototypes=0, placements=0, vertices=0, faces=0, expanded=0))
        self.places = []
        self.error = 0.0

    def accessor(self, arr, typ, token, **extra):
        n = len(self.views)
        raw = memoryview(np.ascontiguousarray(arr)).cast('B')
        self.views.append(
            dict(
                buffer=0,
                byteOffset=len(self.data),
                byteLength=len(raw),
                target=34963 if token == 'SCALAR' else 34962,
            )
        )
        self.data.extend(raw)
        self.data.extend(b'\0' * (-len(self.data) % 4))
        self.access.append(dict(bufferView=n, componentType=typ, type=token, count=len(arr), **extra))
        return n

    def node(self, name, **kwargs):
        n = len(self.nodes)
        self.nodes.append(dict(name=name, **kwargs))
        return n

    def add(self, kind, name, v, f, rgb, matrices):
        points = np.ascontiguousarray(v @ G.T, dtype='<f4')
        require(np.isfinite(points).all(), 'Nonfinite mesh')
        lo = points.min(0).tolist()
        hi = points.max(0).tolist()
        idx = self.accessor(points, 5126, 'VEC3', min=lo, max=hi)
        rgba = np.full((len(points), 4), 255, 'u1')
        rgba[:, :3] = rgb
        tint = self.accessor(rgba, 5121, 'VEC4', normalized=True)
        small = len(points) < 65536
        faces = self.accessor(
            np.ascontiguousarray(f.reshape(-1), dtype='<u2' if small else '<u4'),
            5123 if small else 5125,
            'SCALAR',
        )
        packed = dict(attributes=dict(POSITION=idx, COLOR_0=tint), indices=faces, material=0)
        model = len(self.components)
        # Distinct linked libraries can each supply a mesh named xl_hero_mesh_ventilator.
        name = f'P{model:04d}_' + name.encode()[:51].decode(errors='ignore')
        self.components.append(dict(name=name, primitives=[packed]))
        stats = self.stats[kind]
        stats['prototypes'] += 1
        stats['placements'] += len(matrices)
        stats['vertices'] += len(points)
        stats['faces'] += len(f)
        stats['expanded'] += len(f) * len(matrices)
        world = np.broadcast_to(np.eye(4), (len(matrices), 4, 4)).copy()
        world[:, :3, :3] = G.astype('d') @ matrices[:, :, :3] @ G.T
        world[:, :3, 3] = matrices[:, :, 3] @ G.T
        # Test axis conversion through translated nonuniform instances too.
        ix = [0, len(v) // 3, 3 * len(v) // 4, len(v) - 1]
        mapped = points[ix].astype('d') @ world[:, :3, :3].transpose(0, 2, 1) + world[:, None, :3, 3]
        source = v[ix].astype('d') @ matrices[:, :3, :3].transpose(0, 2, 1) + matrices[:, None, :, 3]
        self.error = max(self.error, float(np.abs(mapped @ G - source).max()))
        a = boxes(v, matrices)
        for j, T in enumerate(world):
            label = name if len(world) == 1 else f'{name}_{j + 1:04d}'
            tx = {} if np.array_equal(T, np.eye(4)) else dict(matrix=T.T.reshape(-1).tolist())
            self.groups[kind].append(self.node(label, mesh=model, **tx))
        self.places.append(
            dict(mesh=model, group=kind, name=name, n=len(world), bounds=a.round(4).tolist())
        )

    def final(self, file, frame, public=False):
        require(self.error < 0.0001, 'Basis conversion failed')
        branches = [self.node('XL_' + k, children=v) for k, v in self.groups.items()]
        root = self.node('Xianlin', children=branches)
        material = dict(
            name='XL_Display',
            pbrMetallicRoughness=dict(metallicFactor=0.012, roughnessFactor=0.763),
            doubleSided=True,
        )
        credit = 'NJU-3D. Base geometry © OpenStreetMap contributors, ODbL. See NOTICE.txt. Internal study.'
        if public:
            credit = (
                'NJU-3D. Base geometry © OpenStreetMap contributors, ODbL 1.0. '
                'Source acknowledgements and data terms: '
                'https://github.com/txj1420119534-blip/NJU-3D/blob/dev/xianlin/campus-01/campuses/xianlin/survey/NOTICE.txt'
            )
        asset = dict(generator='NJU-3D / Xianlin architectural model', version='2.0', copyright=credit)
        meta = dict(
            metres=True, east='+X', up='+Y', north='-Z', snapshot_frame=frame, usage='Exterior scale study'
        )
        if public:
            meta['public_campus'] = True
        payload = dict(
            asset=asset,
            extras=meta,
            scene=0,
            scenes=[dict(name='Xianlin', nodes=[root])],
            nodes=self.nodes,
            meshes=self.components,
            materials=[material],
            accessors=self.access,
            bufferViews=self.views,
            buffers=[{'byteLength': len(self.data)}],
        )
        manifest = json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
        manifest += b' ' * (-len(manifest) % 4)
        with file.open('xb') as fp:
            fp.write(
                struct.pack(
                    '<4sIIII', b'glTF', 2, len(manifest) + len(self.data) + 28, len(manifest), 0x4E4F534A
                )
            )
            fp.write(manifest)
            fp.write(struct.pack('<II', len(self.data), 0x004E4942))
            fp.write(self.data)


def window_table(header, palette, parts):
    """Identify Du Xia vision glazing by source material, never by hue.

    This tiny sidecar index is keyed by the *exact* sRGB-independent bytes
    written by packed(). Check for collisions in that same group before using
    its colours as keys. Frosted films and lettering stay on the opaque pass.
    """
    names = {'xianlin_mat_duxia_' + k + '_01' for k in ('window', 'clear', 'pinesmoke', 'portico_glass')}
    ids = {i for i, row in enumerate(header['materials']) if row['name'] in names}
    rgb = np.rint(255.0 * np.clip(palette, 0, 1)).astype('u4')
    keys = (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
    glass, solid = set(), set()
    triangles = 0
    for p in parts:
        if kind_of(p['name']) != 'library' or not len(p['tx']):
            continue
        labels, counts = np.unique(p['ids'], return_counts=True)
        for j, count in zip(labels.tolist(), counts.tolist()):
            code = int(keys[j])
            if j in ids:
                glass.add(code)
                triangles += count * len(p['tx'])
            else:
                solid.add(code)
    require(not (glass & solid), 'Ambiguous window colours in Du Xia')
    return dict(codes=sorted(glass), triangles=triangles)


def make(args):
    t = time.monotonic()
    log = args.dest.with_suffix('.json')
    if args.dest.exists() or log.exists():
        raise FileExistsError(args.dest)
    args.dest.parent.mkdir(exist_ok=True, parents=True)
    public = args.require_public is not None
    if public:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from open_build import check_public

        check_public(args.movie, args.require_public)
    head, parts = stage(args.movie, args.frame)
    palette, kinds = colours(args.movie, head)
    print('Read', len(parts), 'templates in', round(time.monotonic() - t, 2), flush=True)
    W = Writer()
    cells = defaultdict(list)
    rejected = defaultdict(int)
    for p in parts:
        name = p['name']
        kind = kind_of(name)
        tx = near_sites(p, kind)
        if not len(tx):
            rejected[kind] += 1
            continue
        form = reduce(p, kind, palette, kinds)
        if form is None:
            rejected[kind] += 1
            continue
        grove = kind in ('trees', 'bushes')
        v, f, rgb = packed(form, grove)
        if kind in ('inscriptions', 'water'):
            canon = np.sort(f.astype('u8'), axis=1)
            keys = (canon[:, 0] * len(v) + canon[:, 1]) * len(v) + canon[:, 2]
            require(
                len(np.unique(keys)) == len(keys) and np.all(canon[:, 1:] != canon[:, :2]),
                'Overlapping or collapsed faces: ' + name,
            )
        if grove:
            for key, m in blocks(tx):
                cells[kind, key].append(bake(v, f, rgb, m))
        else:
            # The glTF node convention cannot carry shear. Bake rare sheared
            # or reflected objects and keep explicitly shared meshes elsewhere.
            r = tx[:, :, :3].astype('d')
            scale = np.linalg.norm(r, axis=1, keepdims=True)
            require(np.all(scale > 1.0e-8), 'Zero scale')
            directions = r / scale
            loss = np.abs(directions.transpose(0, 2, 1) @ directions - np.eye(3)).max((1, 2))
            exceptional = (loss > 8.0e-6) | (np.linalg.det(directions) < 0.0)
            if exceptional.any():
                W.add(kind, name + '_world', *bake(v, f, rgb, tx[exceptional]), UNIT)
            if not exceptional.all():
                W.add(kind, name, v, f, rgb, tx[~exceptional])
        if p['index'] % 200 == 0:
            print(p['index'], round(len(W.data) / 2**20, 1), 'MiB', flush=True)
    for (kind, (x, y)), g in sorted(cells.items()):
        W.add(kind, 'XL_{}_{:+d}_{:+d}'.format(kind, x, y), *join(g), UNIT)
    W.final(args.dest, args.frame, public)
    report = dict(
        panes=window_table(head, palette, parts),
        stats=dict(W.stats),
        placements=W.places,
        rejected_prototypes=rejected,
        total={k: sum(g[k] for g in W.stats.values()) for k in next(iter(W.stats.values()))},
        nodes=len(W.nodes),
        max_basis_error_m=W.error,
        frame=args.frame,
        sha256=digest(args.dest),
        bytes=args.dest.stat().st_size,
        seconds=time.monotonic() - t,
    )
    if public:
        report['public_campus'] = True
    log.write_text(json.dumps(report, ensure_ascii=False, indent=1, allow_nan=False) + '\n')
    print('Saved', args.dest, report['bytes'], round(report['seconds'], 1), report['total'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--frame', type=int, default=580)
    parser.add_argument(
        '--require-public',
        type=Path,
        metavar='BUILD',
        help='Check the separate unsigned build before export',
    )
    make(parser.parse_args())
