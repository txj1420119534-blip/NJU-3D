"""A soft, asymmetrically rolled flower and discrete drops anchored to its rest mesh.

Distances in metres. Preserve the first three control sections, the seed head,
bud construction, palette and wind clock. Only use on the optional close plate.
"""

import numpy as np


def smooth(z):
    a = np.clip(z, 0, 1)
    return a * a * (3 - 2 * a)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def envelope(fine, u, v):
    """Continue each midrib into an ovate tip with an eccentric fold.

    In the original net the margins hold a fixed 4.2 mm of relief even
    as the lamina runs out. Instead tie the curl to the remaining width.
    Use the local frame of the original petal, including its twist.
    """
    t = u[:, 0]
    cut = fine.shape[1] // 2
    mid = fine[:, cut]
    seed = np.arctan2(*(mid[-1, :2] - mid[0, :2])) * 7.93 + mid[0, 2] * 13.78
    extra = 0.027 + 0.009 * np.sin(seed)
    a = np.r_[t, 1.0 + extra * np.array([0.2, 0.405, 0.6, 0.754, 0.865, 0.931, 0.978, 0.996, 0.99985])]
    run = np.gradient(mid, t, axis=0)
    along = unit(run)
    chord = fine[:, -1] - fine[:, 0]
    axis = unit(chord - (chord * along).sum(1, keepdims=True) * along)
    normal = unit(np.cross(along, axis))

    def extend(values):
        return np.vstack([values, np.repeat(values[-1:], len(a) - len(t), 0)])

    c = extend(mid)
    c[len(t) :] += (a[len(t) :] - 1.0)[:, None] * run[-1]
    side = extend(axis)
    out = extend(normal)
    radius = np.linalg.norm(chord, axis=1) * 0.5
    h = radius.max()
    w = np.interp(a, t, radius)
    fraction = np.maximum(0.0, (a - 0.573) / (0.427 + extra))
    blend = smooth((a - 0.49) * 4.19)
    w = (1.0 - blend) * w + blend * h * (1.0 - fraction**1.77) ** (0.647 + 0.086 * np.cos(seed))
    q, r = np.meshgrid(a / (1.0 + extra), v[0], indexing='ij')
    w = w[:, None]
    gently = smooth((q - 0.270) * 3.74)
    twist = 0.213 * np.cos(seed) * q**2
    rib = (0.376 - 0.233 * q) * r * r + twist * r
    flute = (0.031 + 0.009 * np.sin(seed)) * np.sin(5.4 * r + q * 5.0 + seed)
    lip = (0.028 * np.sin(14.2 * r + seed + q * 9.0) + 0.016 * np.sin(9.7 * r + q * 10.2)) * r * r
    hollow = w * (rib + flute + lip)
    hollow += h * (0.121 * np.cos(seed * 1.317) * q**3 - 0.051 * q)
    cross = w * r * (1.0 + 0.051 * np.sin(seed) * r) + 0.073 * h * q * q * np.sin(3.76 * q + seed)
    sheet = c[:, None] + side[:, None] * cross[:, :, None] + out[:, None] * hollow[:, :, None]
    n = len(fine)
    sheet[:n] = fine + (sheet[:n] - fine) * gently[:n, :, None]
    if not np.array_equal(sheet[0], fine[0]):
        raise ValueError('Petal stem moved')
    return sheet, q, r


def droplet(directions, count):
    """Closed, outward rings. Use the same poles on all meridians."""
    lat = np.arange(1, count // 2)[:, None] * np.pi / (count // 2)
    lon = np.arange(count)[None, :] * (2 * np.pi / count)
    xyz = np.stack(
        np.broadcast_arrays(np.cos(lon) * np.sin(lat), np.sin(lon) * np.sin(lat), np.cos(lat)), axis=-1
    )
    xyz = np.vstack(([0.0, 0.0, 1.0], xyz.reshape(-1, 3), [0.0, 0.0, -1.0]))
    rings = np.arange(1, len(xyz) - 1).reshape(-1, count)
    other = np.roll(rings, -1, axis=1)
    f = np.vstack(
        [
            np.column_stack((np.zeros(count, dtype=int), rings[0], other[0])),
            np.stack((rings[:-1], rings[1:], other[1:]), -1).reshape(-1, 3),
            np.stack((rings[:-1], other[1:], other[:-1]), -1).reshape(-1, 3),
            np.column_stack((other[-1], rings[-1], np.full(count, len(xyz) - 1))),
        ]
    )
    a, b, c = xyz[f].transpose(1, 0, 2)
    if ((np.cross(b - a, c - a) * a).sum(1) <= 0.0).any():
        raise ValueError('Inverted water surface')
    u = np.zeros_like(directions)
    u[:, 0] = 1
    u[abs(directions[:, 0]) > 0.81] = [0, 1, 0]
    x = unit(np.cross(u, directions))
    basis = np.stack((x, np.cross(directions, x), directions), axis=1)
    points = xyz @ basis
    return points, f


def drops(batch, salt, petal):
    """Sample the sheet by area. Anchor each bead to a barycentric foot.
    UV.x below -10 identifies a water layer and encodes its support.
    UV.y is the optical radius before applying the instance scale.
    """
    v, f, tag, n, uv = batch
    rng = np.random.default_rng(salt)
    a, b, c = v[f].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    facing = unit(area)
    up = np.abs(facing[:, 2])
    s = uv.mean(axis=1)
    mask = (
        (s[:, 0] > 0.228) & (s[:, 0] < 0.926) & (abs(s[:, 1]) < 0.81)
        if petal
        else (s[:, 0] < -3.1) & (s[:, 0] > -3.891)
    )
    weights = mask * np.linalg.norm(area, axis=1) * (np.maximum(up - 0.197, 0) ** 1.21)
    if weights.sum() < 1.0e-7:
        return batch
    goal = int(rng.integers(2, 9)) if petal else int(rng.integers(31, 63))
    idx = rng.choice(len(f), size=3 * goal, p=weights / weights.sum())
    bary = rng.dirichlet([2, 2, 2], size=len(idx))
    foot = np.einsum('nkj,nk->nj', v[f[idx]], bary)
    radius = 0.00057 + (0.00188 if petal else 0.00283) * rng.random(len(idx)) ** 2.36
    accepted = []
    for i in range(len(idx)):
        if all(np.linalg.norm(foot[i] - foot[j]) > 1.46 * (radius[i] + radius[j]) for j in accepted):
            accepted.append(i)
            if len(accepted) == goal:
                break
    idx = idx[accepted]
    d = facing[idx] * np.sign(facing[idx, 2, None])
    normal, tri = droplet(d, 14)
    r = radius[accepted, None, None]
    centre = foot[accepted] + d * r[:, 0] * rng.uniform(0.37, 0.63, size=(len(idx), 1))
    xyz = (centre[:, None] + normal * r).reshape(-1, 3)
    faces = tri + len(v) + np.arange(len(idx))[:, None, None] * normal.shape[1]
    paint = np.repeat(tag[idx] | (1 << 31), len(tri))
    label = np.zeros((len(idx), len(tri), 3, 2))
    label[:, :, :, 0] = s[idx, 0, None, None] - 12.0
    label[:, :, :, 1] = r
    return (
        np.vstack((v, xyz)),
        np.vstack((f, faces.reshape(-1, 3))),
        np.r_[tag, paint],
        np.vstack((n, np.rint(normal.reshape(-1, 3) * 32766))),
        np.vstack((uv, label.reshape(-1, 3, 2))),
    )
