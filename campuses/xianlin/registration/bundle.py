"""Metric block adjustment for ten obliques. No image or metadata reader.

Coordinates in the local campus frame. Both manually identified points and
sparse feature pairs are optimized in 3D, with the camera exterior parameters
and a shared pinhole calibration. Roof elevations always remain free.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


HERE = Path(__file__).resolve().parent
# Approximate local camera locations, heading from projected north and pitch
# below horizontal. These are weak priors / starting poses, not control surveys.
SEED = np.array([
    [117.5, -634.5, 182, -11, 20], [139, -813.5, 181, -10, 1],
    [-321.5, -462, 166, -24, 31], [-222, -226, 181, -100, 90],
    [-275, -202, 182, 15, 34], [-344, -267, 181.5, -24, 90],
    [-344, -267, 181.5, -24, 35], [-344, -267, 181.5, 80, 32],
    [38, -234, 131, -9, 23], [-24, -362, 160, -56, 38]], float)

# Rounded plan anchors © OpenStreetMap contributors (ODbL 1.0). Court centers
# and gate traffic islands are approximate. Starting Z does not constrain roofs.
CONTROL = {
    'ballNW': (-263, -181, -3.5), 'ballSW': (-244, -283, -3.5),
    'ballSE': (-179, -271, -3.5), 'ballNE': (-196, -169, -3.5),
    'basketNE': (-330, -222, -4), 'basketNW': (-382, -245, -4),
    'basketSW': (-355, -306, -4), 'basketSE': (-303, -283, -4),
    'lowNE': (-357, -74, 8), 'lowNW': (-422, -103, 8),
    'roofE': (-166, -52, 24), 'roofW': (-305, -2, 7), 'lip': (-266, -40, 1),
    'teach1NW': (-96, -235, 20), 'teach1SE': (-3, -280, 20),
    'teach2NW': (-145, -155, 20), 'teach2SE': (-60, -202, 20),
    'panSE': (228, -351, 22), 'panNE': (216, -280, 22), 'panNW': (99, -300, 22),
    'eastSW': (94, -261, 25), 'eastSE': (188, -244, 25),
    'libSW': (-65, -30, 28), 'libNW': (-81, 66, 28), 'libNE': (48, 88, 28),
    'gateA': (46, -431, -4), 'gateB': (94, -423, -4),
}
SIGMA = {'field': (2.2, 2.2, .7), 'court': (6., 6., .9), 'roof': (4.2, 4.2, np.inf),
         'road': (3., 3., 4.5)}
IMAGE_SIGMA = {'field': 1.3, 'court': 1.2, 'roof': 1.9, 'road': 4.}
FRAMES = len(SEED)
CAM = FRAMES * 6


def read_marks():
    marks, kinds = {}, {}
    with (HERE/'marks.csv').open(encoding='utf8') as f:
        for row in csv.DictReader(f):
            key = row['mark']
            i = int(row['frame'])-1
            if i in marks.setdefault(key, {}) or not 0 <= i < FRAMES:
                raise ValueError('Duplicate mark or invalid frame')
            marks[key][i] = (float(row['u']), float(row['v']))
            kinds[key] = row['kind']
    if set(CONTROL) != {k for k in marks if kinds[k] != 'check'}:
        raise ValueError('Check the manual control table')
    return marks, kinds


class Block:
    def __init__(self):
        yaw, pitch = np.deg2rad(SEED[:, 3:]).T
        fwd = np.stack((np.sin(yaw)*np.cos(pitch), np.cos(yaw)*np.cos(pitch),
                        -np.sin(pitch)), axis=1)
        right = np.stack((np.cos(yaw), -np.sin(yaw), 0*yaw), axis=1)
        self.C = SEED[:, :3].copy()
        self.R = np.stack((right, np.cross(fwd, right), fwd), axis=1)
        self.K = np.array([900., 600., 450.])

    def project(self, i, xyz):
        local = np.einsum('...ij,...j->...i', self.R[i], xyz-self.C[i])
        if np.any(local[..., 2] <= 0):
            raise ValueError('Point behind camera')
        return local[..., :2]/local[..., 2:]*self.K[0]+self.K[1:]

    def rays(self, i, uv):
        q = np.atleast_2d((np.array(uv)-self.K[1:])/self.K[0])
        v = np.column_stack((q, np.ones(len(q))))
        return np.einsum('...ji,...j->...i', self.R[i], v/np.linalg.norm(v, axis=1)[:, None])

    def intersect(self, i, uv, z):
        d = self.rays(i, uv)
        depth = (z-self.C[i, 2])/d[:, 2]
        if np.min(depth) <= 0:
            raise ValueError('No ground intersection')
        return self.C[i, :2] + depth[:, None]*d[:, :2]

    def triangulate(self, i, uv):
        rays = self.rays(i, uv)
        M = np.eye(3)-rays[:, :, None]*rays[:, None, :]
        return np.linalg.solve(M.sum(axis=0), np.einsum('nij,nj->i', M, self.C[i]))

    def free_point(self, obs):
        i = np.array(list(obs))
        uv = np.array(list(obs.values()))
        x0 = self.triangulate(i, uv)
        r = least_squares(lambda x: (self.project(i, x)-uv).ravel(), x0)
        return r.x, r.fun.reshape(-1, 2)

    def assemble(self, manual, pairs, scale):
        data = manual.copy()
        for n, (a, b, u, v, x, y, ortho) in enumerate(pairs):
            i, j = int(a)-1, int(b)-1
            xyz = self.triangulate([i, j], [[u, v], [x, y]])
            data['p%d'%n] = (xyz, {i: (u, v), j: (x, y)}, (np.inf,)*3,
                            (.58 if ortho else .46)*scale)
        self.labels = list(data)
        self.origin = np.array([r[0] for r in data.values()], float)
        self.precision = 1./np.square([r[2] for r in data.values()])
        self.X = self.origin.copy()
        rows = [(j, i, *uv, sig) for j, (_, obs, _, sig) in enumerate(data.values())
                for i, uv in obs.items()]
        obs = np.array(rows)
        self.point, self.frame = obs[:, :2].T.astype(int)
        self.pixels = obs[:, 2:4]
        self.sigma = obs[:, 4]

    def step(self, loss, gps):
        """Robust normal equations. Eliminate independent XYZ blocks first."""
        p, i = self.point, self.frame
        cam = np.einsum('nij,nj->ni', self.R[i], self.X[p]-self.C[i])
        uv = cam[:, :2]/cam[:, 2:]
        err = uv*self.K[0]+self.K[1:]-self.pixels
        norm = np.linalg.norm(err, axis=1)/self.sigma
        # Square root weight for soft-L1, applied jointly to both image axes.
        scale = 1./self.sigma/(1+(norm/loss)**2)**.25
        err *= scale[:, None]
        unit = np.broadcast_to(np.eye(2), (len(cam), 2, 2))
        D = np.concatenate((unit, -uv[:, :, None]), axis=2)*(scale*self.K[0]/cam[:, 2])[:, None, None]
        J = D@self.R[i]  # point
        G = np.concatenate((-J, np.cross(cam[:, None, :], D)), axis=2)  # pose
        Q = np.concatenate((uv[:, :, None], unit), axis=2)*scale[:, None, None]  # intrinsics
        m = CAM+3
        H = np.zeros((m, m))
        b = np.zeros(m)
        H[-3:, -3:] = Q.reshape(-1, 3).T@Q.reshape(-1, 3)
        b[-3:] = -Q.reshape(-1, 3).T@err.ravel()
        A = np.zeros((len(self.X), 3, 3))
        M = np.zeros((len(self.X), 3, m))
        a = np.zeros_like(self.X)
        JT = J.transpose(0, 2, 1)
        np.add.at(A, p, JT@J)
        np.add.at(a, p, -np.einsum('nji,nj->ni', J, err))
        np.add.at(M[:, :, -3:], p, JT@Q)
        for k in range(FRAMES):
            sel = i == k
            ix = slice(k*6, k*6+6)
            g = G[sel].reshape(-1, 6)
            H[ix, ix] = g.T@g
            H[ix, -3:] = g.T@Q[sel].reshape(-1, 3)
            H[-3:, ix] = H[ix, -3:].T
            b[ix] = -g.T@err[sel].ravel()
            M[p[sel], :, ix] = JT[sel]@G[sel]
        A[:, np.arange(3), np.arange(3)] += self.precision
        a -= (self.X-self.origin)*self.precision
        W = M.transpose(0, 2, 1)@np.linalg.inv(A)
        H -= W.transpose(1, 0, 2).reshape(m, -1)@M.reshape(-1, m)
        b -= np.einsum('ijk,ik->j', W, a)
        # Horizontal location and relative altitude priors. A shared vertical
        # offset remains more uncertain than the differences in flying height.
        for n in range(3):
            d = 6*np.arange(FRAMES)+n
            w = np.eye(FRAMES)/(2.2*gps)**2
            if n == 2:
                w = np.eye(FRAMES)/3.7**2+(np.eye(FRAMES)-1./FRAMES)/(gps*.85)**2
            H[np.ix_(d, d)] += w
            b[d] -= w@(self.C[:, n]-SEED[:, n])
        w = 1./np.square([48., 6., 6.])
        H[CAM:, CAM:] += np.diag(w)
        b[CAM:] -= w*(self.K-[875, 600, 450])
        update = np.linalg.solve(H, b)
        self.X += np.linalg.solve(A, (a-M@update)[:, :, None])[:, :, 0]
        pose = update[:CAM].reshape(-1, 6)
        self.C += pose[:, :3]
        self.R = Rotation.from_rotvec(pose[:, 3:]).as_matrix()@self.R
        self.K += update[CAM:]
        return np.max(abs(update))

    def cameras(self):
        cams = {}
        for i, (c, R) in enumerate(zip(self.C, self.R), 1):
            f, u, v = self.K
            axis = R[2]
            right = np.cross(axis, [0., 0., 1.])
            right /= np.linalg.norm(right)
            down = np.cross(axis, right)
            roll = np.arctan2(down@R[0], right@R[0])
            cams['XL_%02d'%i] = dict(eye=c.tolist(), aim=(c+240*axis).tolist(),
                                     lens=f*.03, shift=[(600-u)/1200., (v-450)/1200.],
                                     aspect=4/3, roll_rad=float(roll),
                                     label='NJU 2021 aerial %02d'%i)
        return cams


def solve(gps=1., scale=1., use_roofs=True, offset=0.):
    block = Block()
    marks, kinds = read_marks()
    manual = {}
    for k, xyz in CONTROL.items():
        kind = kinds[k]
        if kind == 'roof' and not use_roofs:
            continue
        if kind in ('field', 'court'):
            xyz = (*xyz[:2], xyz[2]+offset)
        manual[k] = (xyz, marks[k], SIGMA[kind], IMAGE_SIGMA[kind])
    pairs = np.loadtxt(HERE/'pairs.csv', delimiter=',', skiprows=1)
    block.assemble(manual, pairs, scale)
    for n in range(32):
        if block.step(1.5, gps) < 1.e-5:
            break
    else:
        raise ArithmeticError('Adjustment did not converge')
    block.residual = block.project(block.frame, block.X[block.point])-block.pixels
    block.nmanual = len(manual)
    block.iterations = n+1
    return block
