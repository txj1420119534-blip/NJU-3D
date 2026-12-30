"""Backlit shoots along the north side of the camphor over the lake path.

Refine the nearest crown in the photographic stage. Preserve its skin, tilt,
shoot anchors and material indices from botany.spray. All other instances
share the unmodified original. No view-dependent switches during a dolly.
"""

import numpy as np


TREE = 'xl_tree_camphor_high2'
BASE = [114.847, -48.859]
DYES = '28432c 3d602e 597638 738737'.split()
SMOOTH = 1 << 31
FLAGS = 1 | 256 | 512


def read(f, out, nv, nt, flags):
    if flags != FLAGS:
        raise ValueError('Check camphor motion, normals and texture coordinates')
    data = (
        np.fromfile(f, '<f4', nv * 3).reshape(-1, 3),
        np.fromfile(f, '<u4', nt * 3).reshape(-1, 3),
        np.fromfile(f, '<u4', nt),
        np.fromfile(f, '<i2', nv * 3).reshape(-1, 3),
        np.fromfile(f, '<f4', nt * 6).reshape(-1, 3, 2),
    )
    if len(data[-1]) != nt:
        raise EOFError('Missing texture coordinates')
    for array in data:
        array.tofile(out)
    return data


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def blade(rng, root, axis, side):
    """A short petiole, smooth sides at the shoulder and a long recurved tip."""
    u = np.array([0.065, 0.13, 0.162, 0.214, 0.29, 0.391, 0.508, 0.609, 0.706, 0.801, 0.867, 0.913, 0.957])[
        None, :, None
    ]
    shape = np.array(
        [0.035, 0.04, 0.255, 0.555, 0.795, 0.95, 1.0, 0.98, 0.866, 0.642, 0.412, 0.221, 0.085]
    )[None, :, None]
    n = len(root)

    def vary(a, b):
        return rng.uniform(a, b, (n, 1, 1))

    # The midrib curves sideways. One half blade can catch the light while
    # the other is in shadow. Tip roll is independent of the lateral curl.
    x = axis[:, None]
    y = side[:, None]
    z = unit(np.cross(x, y)) * np.linalg.norm(x, axis=2, keepdims=True)
    yaw = vary(-0.076, 0.076)
    rise, fall = vary(0.019, 0.184), vary(0.119, 0.366)
    phase = vary(-np.pi, np.pi)
    wave = 0.012 * np.sin(14 * u + phase)
    centre = root[:, None] + x * u + y * (yaw * u * (1.0 - u) * 3.61) + z * (rise * u - fall * u**2)
    edge = root[:, None] + x + z * (rise - fall + wave[:, -1:] * 0.21)
    breadth = shape * (1.0 + wave * 1.48)
    fold = vary(-0.032, 0.068)
    twist = vary(-0.158, 0.158) * (u - 0.291)
    skew = vary(-0.114, 0.114)
    half = [centre + breadth * (d * y * (1.0 + d * skew) + z * (fold + d * twist + wave)) for d in (-1, 1)]
    xyz = np.concatenate(
        [root[:, None], np.stack([half[0], centre, half[1]], 2).reshape(n, -1, 3), edge], 1
    )
    strip = np.arange(1, 40).reshape(-1, 3)[:-1, :2].reshape(-1, 1, 1)
    f = (strip + np.array([[0, 3, 4], [0, 4, 1]])).reshape(-1, 3)
    faces = np.vstack(([[0, 1, 2], [0, 2, 3]], f, [[37, 40, 38], [38, 40, 39]]))
    return xyz, faces


def sprays(net, tones, twig, palette):
    """Grow three alternating blades from each of the source crown's fans."""
    n = len(net)
    rng = np.random.default_rng(20261230)
    root = net[:, 0]
    axis = (net[:, 6] - root) / 0.453
    side = (net[:, 4] - net[:, 2]) * 0.5
    bend = root + axis - net[:, 3]
    # Allow small deviations from the rest pose in the evaluated Breeze shape key.
    if (
        np.abs(root + 0.64 * axis + side - 0.0896 * bend - net[:, 4]).max() > 0.0024
        or np.abs(root + 0.24 * axis - 0.75 * side + 0.1824 * bend - net[:, 1]).max() > 0.0024
    ):
        raise ValueError('Recheck broad-leaf fan')
    size = np.linalg.norm(axis, axis=1, keepdims=True)
    a, b, c = unit(axis), unit(side), unit(np.cross(axis, side))
    u = np.array([0.0, 0.102, 0.247, 0.383, 0.439])[None, :, None]
    spine = root[:, None] + axis[:, None] * u - bend[:, None] * u**2
    radius = size[:, None] * (0.0109 - 0.0123 * u)
    section = np.stack((b, c, -b, -c), 1)
    stem = (spine[:, :, None] + radius[:, :, None] * section[:, None]).reshape(n, 20, 3)
    edge = np.arange(4)
    quads = np.stack((edge, (edge + 1) % 4, edge + 4, 4 + (edge + 1) % 4), 1)
    facets = (quads[None, :, [[0, 1, 3], [0, 3, 2]]] + np.arange(4)[:, None, None, None] * 4).reshape(-1, 3)
    parts, faces, mats = [stem], [facets], [np.full((n, len(facets)), twig)]
    sign = rng.choice([-1, 1], (n, 1))
    for j in range(3):
        turn = (
            sign * rng.uniform(0.59, 1.14, (n, 1)) * (-1) ** j
            if j < 2
            else rng.uniform(-0.351, 0.351, (n, 1))
        )
        length = size * rng.uniform(0.471, 0.644, (n, 1))
        forward = unit(a * np.cos(turn) + b * np.sin(turn) + c * rng.uniform(-0.51, 0.36, (n, 1)))
        roll = rng.uniform(-0.74, 0.74, (n, 1))
        across = unit(np.cross(c, forward))
        across = across * np.cos(roll) + np.cross(forward, across) * np.sin(roll)
        width = length * rng.uniform(0.187, 0.281, (n, 1))
        leaf, patch = blade(rng, spine[:, [1, 2, 4][j]], forward * length, across * width)
        parts.append(leaf)
        faces.append(20 + j * 41 + patch)
        tint = np.where(rng.random(n) < 0.773, tones, rng.choice(palette, n))
        mats.append(np.broadcast_to(tint[:, None], (n, len(patch))))
    xyz = np.concatenate(parts, 1).astype('<f4').reshape(-1, 3)
    tri = (np.vstack(faces)[None] + 143 * np.arange(n)[:, None, None]).astype('<u4').reshape(-1, 3)
    slots = np.hstack(mats).astype('<u4').ravel() | SMOOTH
    return xyz, tri, slots


def texcoords(vertices, faces):
    # Per-face tiling from the dominant plane, as in campus/surfaces.py.
    p = vertices[faces]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    axis = np.argmax(np.abs(n), axis=1)
    uv = p[:, :, :2].copy()
    uv[axis == 0] = p[axis == 0, :, 1:3]
    uv[axis == 1, :, 1] = p[axis == 1, :, 2]
    side = np.where(axis == 0, n[:, 0], np.where(axis == 1, -n[:, 1], n[:, 2]))
    uv[side < 0, :, 0] *= -1
    return uv


def grow(v, f, t, materials, frame, selection=None):
    labels = [m['name'] for m in materials]
    shades = [labels.index('xl_mat_leaf_' + c) for c in DYES]
    twig = labels.index('xl_mat_twig')
    pick = np.flatnonzero(np.isin(t & (SMOOTH - 1), shades)).reshape(-1, 6)
    fans = f[pick]
    if (
        not np.array_equal(fans[:, :, 0], np.roll(fans[:, :, 1], 1, axis=1))
        or np.ptp(fans[:, :, 2], axis=1).any()
        or np.ptp(t[pick], axis=1).any()
    ):
        raise ValueError('Expected six triangles in every leaf')
    selection = v if selection is None else selection
    anchor = selection[fans[:, 0, 0]] @ frame[:, :3].T + frame[:, 3]
    # Include a margin for the wind, reflections and the full length of the rail.
    near = (anchor[:, 1] > -48.81) & (anchor[:, 2] < 8.26)
    if near.sum() == 0:
        raise ValueError('Check the side of the crown facing the lake')
    branch = np.column_stack((fans[near, :, 0], fans[near, 0, 2]))
    keep = np.ones(len(f), bool)
    keep[pick[near]] = False
    outside, remap = np.unique(f[keep], return_inverse=True)
    if np.intersect1d(branch, outside).size or len(outside) + branch.size != len(v):
        raise ValueError('Expected separate blades on the authored camphor')
    xyz, tri, slots = sprays(v[branch].astype(float), t[pick[near, 0]], twig, shades)
    # The render engine derives the phase of the wind from nv mod 17.
    # 20 twig vertices + 3 * 41 vertices per shoot replace 7. Delta = 8 * 17.
    if (len(outside) + len(xyz) - len(v)) % 17:
        raise ValueError('Retain wind phase')
    print('Camphor', len(branch), 'shoots', len(branch) * 3, 'leaves')
    return (
        np.vstack((v[outside], xyz)),
        np.vstack((remap.reshape(-1, 3), len(outside) + tri)).astype('<u4'),
        np.concatenate((t[keep], slots)),
        outside,
        keep,
        tri,
    )


def crown(packet, materials, frame, normals):
    v, f, t, n, uv = packet
    points, faces, slots, outside, keep, tri = grow(v, f, t, materials, frame)
    xyz = points[len(outside) :]
    return (
        points,
        faces,
        slots,
        np.vstack((n[outside], normals(xyz.astype(float), tri))),
        np.vstack((uv[keep], texcoords(xyz, tri))),
    )
