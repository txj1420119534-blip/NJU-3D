"""Closest building, street or vegetation surface on each finite sightline.

Both the query eye and survey landmarks are in the common grid. Mesh buffers
and all instance poses are those actually sent to the renderer. Clear panes
are transparent; opaque reflective panels still obscure the view behind.
"""
import numpy as np


def hits(meta, streams, eye, targets, pad=.14):
    eye = np.array(eye, float)
    delta = np.array(targets, float)-eye
    distances = np.linalg.norm(delta, axis=1)
    rays = delta/distances[:, None]
    near = distances.copy()
    keys = [None for _ in targets]
    for p in meta['parts']:
        if p['group'].startswith('12_'):
            continue
        v, faces, ma, poses = streams(p)
        if not len(poses):
            continue
        low, high = v.min(0), v.max(0)
        # Conservative first pass in instance space including rotated meshes.
        origins = poses[:, :3].astype(float)
        radius = np.linalg.norm(np.maximum(abs(low), abs(high))) * poses[:, 4]
        keep = np.linalg.norm(origins-eye, axis=1) < (radius+distances.max())
        if not np.any(keep):
            continue
        opaque = np.array([a[3] != 'clear' for a in meta['materials']])
        faces = faces[opaque[ma]]
        tri = np.vstack([faces[:, :3], faces[faces[:, 2] != faces[:, 3]][:, [0, 2, 3]]])
        if not len(tri):
            continue
        buf = None
        for x, y, z, a, k in poses[keep]:
            c, s = np.cos(float(a)), np.sin(float(a))
            rot = np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])/float(k)
            o = (eye-[x, y, z]) @ rot
            d = rays @ rot
            inv = 1/np.where(abs(d) < 1e-14, 1e-14, d)
            t0, t1 = (low-o)*inv, (high-o)*inv
            sel = np.minimum(np.minimum(t0, t1).max(1), 1e8)
            end = np.maximum(t0, t1).min(1)
            valid = np.where(np.maximum(.006, sel) <= np.minimum(near, end))[0]
            if not len(valid):
                continue
            if buf is None:
                T = v[tri].astype(float)
                buf = (T.min(1), T.max(1), T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])
            lo, hi, A, E, F = buf
            for j in valid:
                t0, t1 = (lo-o)*inv[j], (hi-o)*inv[j]
                take = np.where(np.maximum(.006, np.minimum(t0, t1).max(1)) <=
                                np.minimum(near[j], np.maximum(t0, t1).min(1)) + 1e-7)[0]
                if not len(take):
                    continue
                e, f = E[take], F[take]
                q = np.cross(d[j], f)
                det = (e*q).sum(1)
                r = o-A[take]
                b = np.cross(r, e)
                co = 1/np.where(abs(det) > 1e-12, det, np.nan)
                u = (r*q).sum(1)*co
                v1 = (b@d[j])*co
                t = (f*b).sum(1)*co
                mask = ((u >= -1.e-8) & (v1 >= -1.e-8) & (u+v1 <= 1.00000001)
                        & (t >= .006) & (t < near[j]))
                if np.any(mask):
                    near[j] = t[mask].min()
                    keys[j] = p['key']
    return [dict(distance_m=round(dist, 3), foreground_m=round(gap, 3), part=key,
                 blocked=bool(gap > pad))
            for dist, gap, key in zip(distances, distances-near, keys)]
