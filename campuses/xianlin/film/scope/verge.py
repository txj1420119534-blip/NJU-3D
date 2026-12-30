"""Close mown grass in the narrow break between the two Jinda Road bicycle bays."""

import numpy as np
import struct

import borders


def read_packet(stream, nv, nt):
    verts = np.fromfile(stream, '<f4', 3 * nv).reshape(-1, 3)
    faces = np.fromfile(stream, '<u4', 3 * nt).reshape(-1, 3)
    slots = np.fromfile(stream, '<u4', nt)
    return verts, faces, slots


def local(q):
    angle = np.deg2rad(9.88)
    return (q[..., :2] - [71.03, -429.55]) @ np.array(
        [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    )


def blocks(stream, names, palette, count):
    """Extract the triangular plan of this build, regardless of prototype ordering."""
    start = stream.tell()
    lawn = palette.index('xl_mat_grass')
    slab = palette.index('xl_mat_grit_806563')
    apron = names.index('xl_BicycleAprons')
    used = {apron}
    areas, bays = [], []
    for i in range(count):
        nv, nt, bits = struct.unpack('<III', stream.read(12))
        pos = stream.tell()
        if i == apron or (i < len(names) and names[i].startswith('xl_Ground_')):
            v, f, s = read_packet(stream, nv, nt)
            tri = v[f[(s & (2**31 - 1)) == (slab if i == apron else lawn)]].astype(float)
            q = local(tri)
            keep = (
                (q[:, :, 0].min(1) < -35.94)
                & (q[:, :, 0].max(1) > -39.02)
                & (q[:, :, 1].min(1) < 41.15)
                & (q[:, :, 1].max(1) > 32.9)
            )
            if keep.any():
                used.add(i)
                (bays if i == apron else areas).append(tri[keep])
        stream.seek(
            pos + nv * 12 + nt * 16 + (nv * 6 if bits & 512 else 0) + (nt * 24 if bits & 256 else 0)
        )
    stream.seek(start)
    if not areas or not bays:
        raise ValueError('Check street terrain')
    return np.concatenate(areas), np.concatenate(bays), used


def elevation(triangles, xy):
    """Return the top surface only where all three barycentric weights agree."""
    z = np.full(len(xy), -np.inf)
    for tri in triangles:
        a, b, c = tri
        mat = tri[1:, :2] - a[:2]
        if np.linalg.det(mat) <= 1.0e-9:
            continue
        inside = ((xy >= tri[:, :2].min(0)) & (xy <= tri[:, :2].max(0))).all(1)
        if not inside.any():
            continue
        q = np.flatnonzero(inside)
        uv = (xy[q] - a[:2]) @ np.linalg.inv(mat)
        keep = (uv.min(1) >= 0.0) & (uv.sum(1) <= 1.0)
        ii = q[keep]
        z[ii] = np.maximum(z[ii], a[2] + uv[keep] @ (tri[1:, 2] - a[2]))
    return z


def fringe(land, parking, materials):
    # Reuse the gate blades. Reject complete blades whose root misses the
    # lawn triangles, or whose footprint would cover a parking slab.
    _, (verts, faces, slots, _) = borders.mow(materials)
    rng = np.random.default_rng(8279)
    plants = []
    for x in np.arange(-38.66, -36.22, 0.432):
        for y in np.arange(34.93, 39.56, 0.401):
            dx, dy = rng.uniform(-0.127, 0.127, 2)
            r = np.deg2rad(9.88)
            center = np.array(
                [
                    71.03 + np.cos(r) * (x + dx) - np.sin(r) * (y + dy),
                    -429.55 + np.sin(r) * (x + dx) + np.cos(r) * (y + dy),
                ]
            )
            angle = rng.uniform(0.0, 2 * np.pi)
            v = verts.astype(float)
            v[:, :2] = center + v[:, :2] @ np.array(
                [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
            ) * rng.uniform(0.62, 0.86)
            v[:, 2] *= rng.uniform(0.36, 0.847)
            plants.append(v.reshape(-1, 5, 3))
    allverts = np.concatenate(plants)
    roots = allverts[:, :2, :2].mean(1)
    u, v = local(roots).T
    z = elevation(land, roots)
    ok = (v > 34.99) & (v < 39.31) & (u + 0.0052 * v < -36.13) & (u + 0.0052 * v > -38.55)
    free = ok & np.isfinite(z) & ~np.isfinite(elevation(parking, roots))
    if not 9200 < free.sum() < 50000:
        raise ValueError('Check the two aprons and red path')
    grass = allverts[free]
    grass[:, :, 2] += z[free, None]
    xyz = grass.reshape(-1, 3).astype('<f4')
    tri = (faces[:3] + 5 * np.arange(len(grass))[:, None, None]).reshape(-1, 3).astype('<u4')
    tint = np.tile(slots.reshape(-1, 3), (len(plants), 1))[free].ravel()
    print('Trimmed verge', len(grass), 'blades fitted to', len(land), 'lawn triangles')
    return xyz, tri, tint, borders.normals(xyz.astype(float), tri)


def place(f, out, nv, nt, flags, grass, paving):
    v, tri, t = read_packet(f, nv, nt)
    if flags or np.any(t & (1 << 31)):
        raise ValueError('Check original parking triangles')
    u, more, s, n = grass
    out.write(struct.pack('<III', nv + len(u), nt + len(more), 512 | paving))
    for data in (v, u, tri, more + nv, t, s, np.zeros_like(v, dtype='<i2'), n):
        data.tofile(out)
