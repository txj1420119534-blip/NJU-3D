"""A close lens on 松风水月榭. Keep the garden grounds and all placements fixed."""

from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'garden'))
import needles

PLANTS = 'xl_Xiangxuehai_plants'
HALL = 'xl_Xiangxuehai_lake_room'
LACQUER = 1 << 20


def project(points, faces):
    # Same dominant plane and bark repeat as campus/surfaces.py. The new
    # flat needles use the original pigments. Only the trunks sample a map.
    xyz = points[faces]
    a, b, c = xyz.transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    if not np.isfinite(n).all() or np.min(np.linalg.norm(n, axis=1)) < 1.0e-8:
        raise ValueError('Inspect pine mesh after conversion to campus float32 metres')
    axis = np.argmax(np.abs(n), axis=1)
    u = xyz[:, :, :2].copy()
    x, y = axis == 0, axis == 1
    u[x] = xyz[x, :, 1:3]
    u[y, :, 1] = xyz[y, :, 2]
    sign = np.where(x, n[:, 0], np.where(y, -n[:, 1], n[:, 2]))
    u[sign < 0, :, 0] *= -1
    return u / 2.15


def install(source, output, nv, nt, flags, materials):
    # These are world-space trees, in the same static mesh as rocks,
    # reeds and the other four pines. Keep the unselected UVs byte exact.
    if flags != 256:
        raise ValueError('Expected static garden with loop UVs')
    tags = [m['name'].removeprefix('xl_mat_') for m in materials]
    v = np.fromfile(source, '<f4', 3 * nv).reshape(-1, 3)
    f = np.fromfile(source, '<u4', 3 * nt).reshape(-1, 3)
    slot = np.fromfile(source, '<u4', nt)
    uv = np.fromfile(source, '<f4', nt * 6).reshape(-1, 3, 2)
    count, per, geom = meshes(v, f, slot, uv, tags, nt, nv)
    output.write(struct.pack('<III', len(geom[0]), count, flags | 5 | (per << 11)))
    for values in geom:
        values.tofile(output)


def meshes(v, f, slot, uv, tags, nt, nv):
    if len(uv) != nt or slot.max() >= len(tags) or f.max() >= nv:
        raise ValueError('Check garden materials, indices and shading')
    keep, pair = needles.geometry(v, f, slot, tags)
    ids, mapped = np.unique(f[keep], return_inverse=True)
    data = [[v[ids]], [mapped.reshape(-1, 3)], [slot[keep]], [uv[keep]]]
    start = len(ids)
    for root, pts, tri, labels in pair:
        points = np.asarray(root + pts, dtype='<f4')
        data[0].append(points)
        data[1].append(start + tri)
        data[2].append(labels)
        data[3].append(project(points, tri))
        start += len(points)
    count = sum(len(t) for t in data[1])
    if len(pair) != 2 or count - nt != 250560:
        raise ValueError('Expected two garden pines with 41,040 needles each')
    print(PLANTS, nt, 'to', count, 'triangles')
    # Motion 5 has its own use for the upper 21 bits. All vertices
    # preceding these two equal-size nets keep their original positions.
    per = len(pair[0][1])
    if per != len(pair[1][1]) or not 7 <= per < 1 << 21:
        raise ValueError('Expected identical pine topology')
    return (
        count,
        per,
        [
            np.concatenate(values).astype(dtype)
            for values, dtype in zip(data, ('<f4', '<u4', '<u4', '<f4'), strict=True)
        ],
    )
