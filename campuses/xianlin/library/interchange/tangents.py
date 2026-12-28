"""Complete missing GLB tangents on acute planar triangles from the local exporter.

A float32 angle at a long thin triangle can round to zero. Only accept
a single incident face and two matching witnesses. Preserve the handedness
recorded by MikkTSpace. This runs on a newly created staging file only.
"""

from collections import Counter
import json
import struct
import numpy as np


def derivative(points, uv, normal):
    duv = uv[1:] - uv[0]
    if abs(np.linalg.det(duv)) < 1e-13:
        raise ValueError('Tangent needs a non-degenerate UV chart')
    u, _ = np.linalg.solve(duv, points[1:] - points[0])
    u -= normal * (np.dot(normal, u) / np.dot(normal, normal))
    length = np.linalg.norm(u)
    if not np.isfinite(length) or length < 1e-12:
        raise ValueError('No tangent parallel to the surface')
    return u / length


def complete(staging):
    # Read only the uncompressed accessor layout produced by this handoff.
    data = np.memmap(staging, dtype='u1', mode='r+')
    magic, version, length, size, tag = struct.unpack_from('<4s3I4s', data)
    base = 28 + size
    if (magic, version, length, tag) != (b'glTF', 2, len(data), b'JSON') or struct.unpack_from(
        '<I4s', data, base - 8
    ) != (len(data) - base, b'BIN\x00'):
        raise ValueError('Unexpected GLB header')
    doc = json.loads(data[20 : 20 + size].tobytes())

    def read(index, item):
        a = doc['accessors'][index]
        v = doc['bufferViews'][a['bufferView']]
        if a['type'] != item or a.get('normalized') or 'sparse' in a or v['buffer'] != 0:
            raise ValueError('Unexpected accessor layout')
        k = a['componentType']
        if item == 'SCALAR':
            dtype = {5121: 'u1', 5123: '<u2', 5125: '<u4'}[k]
            n = 1
        else:
            dtype = {5126: '<f4'}[k]
            n = int(item[-1])
        off = base + v.get('byteOffset', 0)
        view = data[off : off + v['byteLength']]
        b = np.dtype(dtype).itemsize
        return np.ndarray(
            (a['count'], n), dtype, view, a.get('byteOffset', 0), (v.get('byteStride', n * b), b)
        )

    edits = []
    counts = Counter()
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            a = primitive['attributes']
            tangents = read(a['TANGENT'], 'VEC4')
            bad = np.flatnonzero(np.all(tangents[:, :3] == 0, axis=1))
            if not len(bad):
                continue
            pos = read(a['POSITION'], 'VEC3')
            normals = read(a['NORMAL'], 'VEC3')
            coords = read(a['TEXCOORD_0'], 'VEC2')
            faces = read(primitive['indices'], 'SCALAR').reshape(-1, 3)
            for k in bad:
                rows = faces[(faces == k).any(axis=1)]
                if len(rows) != 1 or len(set(rows[0])) != 3:
                    raise ValueError(('Check shared or degenerate tangent', mesh['name'], k))
                face = rows[0]
                direction = derivative(
                    pos[face].astype('d'), coords[face].astype('d'), normals[k].astype('d')
                )
                peers = tangents[face[face != k]]
                if not (
                    np.all(peers[:, 3] == tangents[k, 3])
                    and np.allclose(peers[:, :3], direction, atol=0.0002, rtol=0)
                ):
                    raise ValueError(('Tangent discontinuity', mesh['name'], k))
                counts[mesh['name']] += 1
                edits.append((tangents[k], direction))
    for row, vector in edits:
        row[:3] = vector
    data.flush()
    return dict(counts)
