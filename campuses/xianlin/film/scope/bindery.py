"""Rebind the four uniform editions of library/folios.py for a close lens.

Keep the boards, the paper edge, volume order, slips and edition pigments.
Fold the raised rectangular brass proxies into the curved cloth as tooling.
The varied-height open stacks keep their original boxes and shader.
"""

import struct

import numpy as np

COVERS = 1 << 21
SOFT = 1 << 31
UV, NORMAL = 256, 512


def cover(index, board, stock, sticker):
    left, low, bottom = board[0]
    right, high, top = board[6]
    span = high - low
    theta = np.linspace(-np.pi / 2, np.pi / 2, 17)
    # Preserve the front and back extents of the unlabelled book.
    radius = 0.008
    arc = np.column_stack([right - 0.002 + radius * np.cos(theta), low + span * (np.sin(theta) + 1) * 0.5])
    outline = np.vstack(([left, low], arc, [left, high]))
    circle = np.column_stack([span * 0.5 * np.cos(theta), radius * np.sin(theta)])
    n = np.vstack(([-1, 0], circle, [-1, 0]))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    # Rings approach the rounded head and tail. Face and spine share
    # vertices. The end papers lie inside the flat part of the binding.
    heights = [bottom, bottom + 0.0014, top - 0.0014, top]
    vertices, normals = [], []
    for z, bevel in zip(heights, (-1, 0, 0, 1), strict=True):
        xy = outline - n * 0.00085 * abs(bevel)
        vertices.extend(np.column_stack((xy, np.full(len(xy), z))))
        normals.extend(np.column_stack((n, np.full(len(n), bevel * 0.97))))
    size = len(outline)
    tris, labels = [], []
    for k in range(3):
        for j in range(size):
            a = j + k * size
            b = (j + 1) % size + k * size
            tris.extend(((a, b, b + size), (a, b + size, a + size)))
            labels.extend([int(stock) | SOFT] * 2 if 1 <= j < size - 2 else [stock] * 2)
    for i in range(1, size - 1):
        tris.extend(((0, i + 1, i), (3 * size, 3 * size + i, 3 * size + i + 1)))
        labels.extend((stock, stock))
    pts = np.array(vertices)
    triangles = np.asarray(tris)
    normals = np.array(normals)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    # The integer part records the volume. The fractional part follows
    # the curvature of the spine. A +2 offset carries the old paper slip.
    u = np.arange(size, dtype=float).clip(1, size - 2)
    u = index + 0.01 + (u - 1) * (0.98 / (size - 3))
    v = (pts[:, 2] - bottom) / (top - bottom) + 2 * int(sticker)
    uv = np.stack((np.tile(u, 4), v), axis=1)[triangles]
    return pts, triangles, np.array(labels), np.rint(normals * 32766), uv


def install(source, output, nv, nt):
    boxes = np.fromfile(source, '<f4', nv * 3).reshape(-1, 8, 3)
    faces = np.fromfile(source, '<u4', nt * 3).reshape(-1, 12, 3)
    slots = np.fromfile(source, '<u4', nt).reshape(-1, 12)
    geom = bindings(boxes, faces, slots)
    v, f = geom[:2]
    output.write(struct.pack('<III', len(v), len(f), COVERS | UV | NORMAL))
    for values in geom:
        values.tofile(output)
    print(len(v) // 84, 'bound volumes at', len(f), 'triangles')


def bindings(boxes, faces, slots):
    if len(slots) != len(boxes) or not np.all(slots == slots[:, :1]):
        raise ValueError('Check binding materials')
    if not np.all(faces // 8 == np.arange(len(boxes))[:, None, None]):
        raise ValueError('Expected one original box per binding part')
    extents = np.rint(1000 * (boxes[:, 6, 0] - boxes[:, 0, 0])).astype(int)
    starts = np.flatnonzero(extents == 196)
    if len(starts) not in (26, 28) or starts[0] != 0:
        raise ValueError('Expected original 913 mm folio bay')
    parts = [[] for _ in range(5)]
    offset = 0
    for i, (a, b) in enumerate(zip(starts, np.r_[starts[1:], len(boxes)], strict=True)):
        if b - a not in (7, 8) or extents[a:b].tolist() != [196, 7, 181, 2, 2, 2, 2] + [3] * (b - a - 7):
            raise ValueError('Check spine, three foils, band and paper slip')
        k = a + 2
        volume = cover(i, boxes[a].astype(float), slots[a, 0], b - a == 8)
        paper = (
            boxes[k],
            (faces[k] % 8).astype(int),
            slots[k],
            np.zeros((8, 3)),
            np.full((12, 3, 2), -1.0),
        )
        for v, f, mat, normals, uv in (volume, paper):
            for array, item in zip(parts, (v, f + offset, mat, normals, uv), strict=True):
                array.append(item)
            offset += len(v)
    geom = [
        np.concatenate(group).astype(t)
        for group, t in zip(parts, ('<f4', '<u4', '<u4', '<i2', '<f4'), strict=True)
    ]
    v, f = geom[:2]
    a, b, c = v[f].transpose(1, 0, 2)
    if np.min(np.linalg.norm(np.cross(b - a, c - a), axis=1)) < 1.0e-9 or not np.isfinite(v).all():
        raise ValueError('Check new folio meshes')
    return geom
