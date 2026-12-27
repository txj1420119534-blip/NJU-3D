"""Three-view local bundle using target priors and pairwise epipolar residuals.

Image axes point right and down on a 1600 x 900 canvas. All 3D coordinates
are local metres in the survey frame. The four dome marks have no Z prior
except in explicitly requested constrained trials.
"""
import csv
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


HERE = Path(__file__).resolve().parent
PRINCIPAL = np.array([800., 450.])
# Approximate exterior orientations only. XYZ, grid bearing, depression and
# clockwise camera roll in degrees. The final variable is shared focal length.
START = np.array([[-16., 1012., 103., 170.9, 14.48, -1.8],
                  [-26., 1012., 104., 168.3, 14.42, -1.9],
                  [-48.5, 1005., 106., 159.9, 14.93, -2.2]])


def read_targets():
    with (HERE/'targets.csv').open(encoding='utf8') as f:
        rows = list(csv.reader(f))[1:]
    names = [r[0] for r in rows]
    table = np.array([r[1:] for r in rows], float)
    if len(set(names)) != len(rows) or table.shape != (20, 13):
        raise ValueError('Changed control network')
    return names, table[:, :3], table[:, 3:6], table[:, 6], table[:, 7:].reshape(-1, 3, 2)


NAMES, XYZ, SIGMA, ERROR, UV = read_targets()
PAIRS = np.loadtxt(HERE/'ties.csv', delimiter=',', skiprows=1)


def frames(poses):
    yaw, pitch, roll = np.deg2rad(poses[:, 3:6]).T
    s, c = np.sin(yaw), np.cos(yaw)
    x = np.stack((c, -s, s*0.), axis=1)
    z = np.stack((s*np.cos(pitch), c*np.cos(pitch), -np.sin(pitch)), axis=1)
    y = np.cross(z, x)
    a, b = np.cos(roll)[:, None], np.sin(roll)[:, None]
    return poses[:, :3], np.stack((a*x+b*y, a*y-b*x, z), axis=1), poses[0, -1]


def project(pose, xyz):
    center, rot, f = frames(pose[None, :])
    q = (np.asarray(xyz)-center[0])@rot[0].T
    if np.min(q[..., 2]) <= 0:
        raise ArithmeticError('Target behind camera')
    return q[..., :2]/q[..., 2:]*f+PRINCIPAL


def ray(pose, uv):
    _, rot, f = frames(pose[None, :])
    xy = (np.array(uv)-PRINCIPAL)/f
    return np.concatenate([xy, np.ones((*xy.shape[:-1], 1))], axis=-1)@rot[0]


def intersect(pose, uv, z):
    v = ray(pose, uv)
    return pose[:3]+v*((z-pose[2])/v[..., 2])[..., None]


def camera(pose, label):
    c, rot, f = frames(pose[None, :])
    return dict(eye=c[0].tolist(), aim=(c[0]+240*rot[0, 2]).tolist(), lens=f*36/1600,
                shift=[0., 0.], aspect=16/9, roll_rad=np.deg2rad(pose[5]), label=label)


def sampson(c, r, f, pairs, principal):
    """First order symmetric epipolar error in image pixels."""
    a, b = pairs[:, :2].T.astype(int)
    x, y = [np.einsum('bij,bi->bj', r[index], np.c_[uv-principal, np.full(len(a), f)])
            for index, uv in ((a, pairs[:, 2:4]), (b, pairs[:, 4:6]))]
    baseline = c[b]-c[a]
    left = np.cross(y, baseline)
    right = np.cross(baseline, x)
    dl = np.einsum('bij,bj->bi', r[a, :2], left)
    dr = np.einsum('bij,bj->bi', r[b, :2], right)
    return np.einsum('ij,ij->i', x, left)/np.sqrt((dl**2+dr**2).sum(1))


def points_at_pose(c, r, f, seed, prior, uv):
    """Profile out the independent XYZ blocks with four local Newton steps."""
    points = seed.copy()
    weight = (prior*ERROR[:, None])**2
    for _ in range(4):
        view = np.einsum('aij,baj->bai', r, points[:, None, :]-c)
        depth = view[:, :, 2:3]
        xy = view[:, :, :2]/depth
        jac = (r[None, :, :2, :]-r[None, :, 2:3, :]*xy[..., None])*(f/depth)[..., None]
        normal = np.einsum('baij,baik->bjk', jac, jac)+np.eye(3)*weight[:, :, None]
        rhs = np.einsum('baij,bai->bj', jac, uv-xy*f)+(seed-points)*weight
        points += np.linalg.solve(normal, rhs[..., None])[..., 0]
    view = np.einsum('aij,baj->bai', r, points[:, None, :]-c)
    return points, view[:, :, :2]/view[:, :, 2:]*f-uv


def solve(*, exclude=(), focus=(1250., 140.), roll=1., flat=.4, center_z=None,
          principal=PRINCIPAL, pair_sigma=.27, offset=0.):
    """Run a robust adjustment. Dropped controls do not affect the camera fit."""
    keep = ~np.isin(NAMES, list(exclude))
    seed = XYZ.copy()
    seed[4:18, 2] += offset
    prior = 1./SIGMA
    if center_z is not None:
        seed[:2, 2] = center_z
        prior[:2, 2] = 1./.5
    prior[~keep] = 0.

    def fn(p, save=False):
        poses = np.c_[p[:-1].reshape(-1, 6), np.full(3, p[-1])]
        c, r, f = frames(poses)
        points, diff = points_at_pose(c, r, f, seed, prior, UV-principal)
        pair = sampson(c, r, f, PAIRS, principal)
        if save:
            return poses, points, diff, pair
        return np.r_[((points-seed)*prior).ravel(),
                     (diff[keep]/ERROR[keep, None, None]).ravel(), pair/pair_sigma,
                     (f-focus[0])/focus[1], poses[:, 5]/roll, (c[:, 2]-c[:, 2].mean())/flat]

    res = least_squares(fn, np.r_[START.ravel(), 1230.], loss='soft_l1',
                        f_scale=1.6, x_scale='jac', max_nfev=125)
    if not res.success or not np.isfinite(res.x).all():
        raise ArithmeticError('Network did not converge')
    return fn(res.x, True)


def stereo(poses):
    """Closest approach of two sight rays. No vegetation/ground classification."""
    i, j = PAIRS[:, :2].T.astype(int)
    c, r, f = frames(poses)
    x, y = [np.einsum('nij,ni->nj', r[idx], np.c_[uv-PRINCIPAL, np.full(len(i), f)])
            for idx, uv in ((i, PAIRS[:, 2:4]), (j, PAIRS[:, 4:6]))]
    cross = np.cross(x, y)
    gap = c[j]-c[i]
    a, b = [np.sum(np.cross(gap, v)*cross, axis=1)/np.sum(cross*cross, axis=1)
            for v in [y, x]]
    return (c[i]+c[j]+a[:, None]*x+b[:, None]*y)*.5
