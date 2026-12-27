"""Lightweight geometry exchange from GIS Python to Blender Python, with no pickle."""
from __future__ import annotations

from collections import defaultdict
from math import cos, sin, radians, tau, hypot
from pathlib import Path
import json

import numpy as np
import shapely as sh


def vector(p):
    p = np.asarray(p, dtype=float)
    return p / max(1.e-12, np.linalg.norm(p))


def xy(frame, x, y):
    h = radians(frame[2])
    return (frame[0]+cos(h)*x-sin(h)*y, frame[1]+sin(h)*x+cos(h)*y)


def pose(pose, x=0., y=0., angle=0.):
    return (*xy(pose, x, y), pose[2]+angle)


def rings(g):
    for poly in polygons(g):
        yield poly.exterior
        yield from poly.interiors


def polygons(g):
    if g.geom_type == 'Polygon':
        if not g.is_empty and g.area > 1.e-7:
            yield g
    elif hasattr(g, 'geoms'):
        for p in g.geoms:
            yield from polygons(p)


def lines(g):
    if g.geom_type in ('LineString', 'LinearRing'):
        if g.length > 1.e-5:
            yield g
    elif hasattr(g, 'geoms'):
        for p in g.geoms:
            yield from lines(p)


def flat(g, step=0.):
    if g.is_empty:
        return np.empty((0, 2)), np.empty((0, 3), dtype=np.int32)
    clean = sh.make_valid(g) if not g.is_valid else g
    if step:
        clean = clean.segmentize(step)
    faces = sh.constrained_delaunay_triangles(clean)
    return indices(sh.get_coordinates(faces).reshape((-1, 4, 2))[:, :3])


def indices(points):
    """Merge vertices in XY and orient top faces upward."""
    v, ids = np.unique(points.reshape((-1, 2)), axis=0, return_inverse=True)
    faces = ids.reshape((-1, 3)).astype(np.int32)
    u, w = points[:, 1]-points[:, 0], points[:, 2]-points[:, 0]
    flip = u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0] < 0
    faces[flip] = faces[flip, ::-1]
    return v, faces


def at(h, v):
    if callable(h):
        return np.asarray(h(*v.T), dtype=float)
    return np.full(len(v), h)


class Mesh:
    """Vertices in a local frame. Z parameters are absolute in that frame."""
    def __init__(self, frame=(0., 0., 0.), z=0.):
        self.frame, self.z0 = tuple(frame), z
        self.verts, self.faces, self.mids, self.soft = [], [], [], []
        self.batches = []
        self.mats = {}
        self.instances = defaultdict(list)

    def point(self, x, y, z):
        return (*xy(self.frame, x, y), self.z0+z)

    def id(self, mat):
        return self.mats.setdefault(mat, len(self.mats))

    def patch(self, mat, coords, smooth=False):
        self.poly(mat, coords, smooth=smooth)

    def poly(self, mat, coords, faces=None, smooth=False):
        n = len(self.verts)
        self.verts.extend(coords)
        m = self.id(mat)
        for row in ([range(len(coords))] if faces is None else faces):
            for i in range(2, len(row)):
                self.faces.append((n+row[0], n+row[i-1], n+row[i]))
                self.mids.append(m)
                self.soft.append(smooth)

    def batch(self, mat, xyz, faces, smooth=False):
        if len(faces) == 0:
            return
        if isinstance(mat, str):
            mids = np.full(len(faces), self.id(mat), dtype='H')
        else:
            mids = np.asarray(mat, dtype='H')
        self.batches.append((np.asarray(xyz, dtype='f'), np.asarray(faces, dtype='i'),
                             mids, np.broadcast_to(smooth, (len(faces),))))

    def box(self, mat, x, y, z, dx, dy, dz, angle=0., *, lean=(0., 0.), taper=(1., 1.)):
        """Box with a lower face at z, optional displaced/tapered upper face."""
        a = radians(angle)
        c, s = cos(a), sin(a)
        verts = []
        for j in range(2):
            for i, k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                u = dx*.5*i*(taper[0] if j else 1)+lean[0]*j
                v = dy*.5*k*(taper[1] if j else 1)+lean[1]*j
                verts.append((x+c*u-s*v, y+s*u+c*v, z+dz*j))
        self.poly(mat, verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                               (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def bar(self, mat, a, b, width, depth=None):
        p, q = np.array(a), np.array(b)
        w = vector(q-p)
        u = vector(np.cross(w, [0., 0., 1.] if abs(w[2]) < .99 else [1., 0., 0.]))
        v = np.cross(w, u)
        u *= width*.5
        v *= (depth if depth is not None else width)*.5
        self.poly(mat, [z+i*u+j*v for z in (p, q) for i, j in [(-1,-1), (1,-1), (1,1), (-1,1)]],
                  [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)])

    def tube(self, mat, a, b, r, r2=None, n=8, caps=True):
        if r2 is None:
            r2 = r
        ax, ay, az = a
        bx, by, bz = b
        dx, dy, dz = bx-ax, by-ay, bz-az
        h = hypot(dx, dy)
        d = hypot(h, dz)
        if d < 1.e-6:
            return
        ux, uy = ((-dy/h, dx/h) if h else (1., 0.))
        vx, vy, vz = -dz*uy/d, dz*ux/d, h/d
        radial = [(cos(tau*i/n), sin(tau*i/n)) for i in range(n)]
        pts = [(ox+radius*(x*ux+y*vx), oy+radius*(x*uy+y*vy), oz+radius*y*vz)
               for ox, oy, oz, radius in [(*a, r), (*b, r2)] for x, y in radial]
        faces = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
        if caps:
            faces.extend([range(n-1, -1, -1), range(n, 2*n)])
        self.poly(mat, pts, faces, smooth=n >= 12)

    def sphere(self, mat, centre, radii, n=10, m=7):
        x, y, z = centre
        a, b, c = radii
        pts = [(x, y, z-c)]
        faces = []
        for j in range(1, m):
            f = tau*(.5*j/m-.25)
            for i in range(n):
                u = tau*i/n
                pts.append((x+a*cos(f)*cos(u), y+b*cos(f)*sin(u), z+c*sin(f)))
                k, l = 1+i+(j-1)*n, 1+(i+1)%n+(j-1)*n
                if j > 1:
                    faces.append((k-n, l-n, l, k))
                else:
                    faces.append((0, l, k))
                if j == m-1:
                    faces.append((k, l, 1+n*(m-1)))
        pts.append((x, y, z+c))
        self.poly(mat, pts, faces, smooth=True)

    def horizontal(self, mat, g, z, bottom=None, step=0, smooth=False):
        uv, f = flat(g, step)
        if not len(f):
            return
        n = len(uv)
        top = np.column_stack((uv, at(z, uv)))
        if bottom is None:
            self.batch(mat, top, f, smooth)
            return
        edges = border(f)
        pts = np.vstack([top, np.column_stack((uv, at(bottom, uv)))])
        walls = side_faces(edges, n)
        self.batch(mat, pts, np.vstack([f, f[:, ::-1]+n, walls]), smooth)

    def instance(self, kind, x, y, z, rot=0., size=1., *, tilt=0., pitch=0.):
        dims = (size,)*3 if np.isscalar(size) else size
        self.instances[kind].append((*self.point(x, y, z), tilt, pitch, rot+radians(self.frame[2]), *dims))

    def merge(self, obj):
        if obj.mats:
            p, f, mids, smooth = obj.arrays()
            remap = np.array([self.id(m) for m in obj.mats])
            self.batch(remap[mids], p, f, smooth)
        for k, rows in obj.instances.items():
            self.instances[k].extend(rows)

    def arrays(self, *, unit=1.):
        parts = list(self.batches)
        if self.faces:
            parts.append((np.array(self.verts, dtype='f'), np.array(self.faces, dtype='i'),
                          np.array(self.mids, dtype='H'), np.array(self.soft, dtype='?')))
        if not parts:
            raise ValueError('Empty mesh')
        v = np.concatenate([p[0] for p in parts])
        if unit != 1.:
            if self.instances or not (0. < unit < float('inf')):
                raise ValueError('Local unit must be positive and applies to mesh geometry only')
            v *= unit
        n = 0
        faces = []
        for p, f, _, _ in parts:
            faces.append(f+n)
            n += len(p)
        alpha = radians(self.frame[2])
        if alpha:
            v[:, :2] = v[:, :2] @ np.float32([[cos(alpha), sin(alpha)], [-sin(alpha), cos(alpha)]])
        v += np.array((*self.frame[:2], self.z0), dtype='f')
        t = np.concatenate(faces)
        mids = np.concatenate([p[2] for p in parts])
        soft = np.concatenate([p[3] for p in parts])
        if (not np.isfinite(v).all() or t.max() >= len(v) or t.min() < 0 or
                len(t) != len(mids) or mids.max() >= len(self.mats)):
            raise ValueError('Invalid geometry or face assignment')
        # GEOS works in double precision. A sliver from a clipped stripe
        # or a tile skirt can reduce to a line after the final translation
        # to Blender's float32 coordinates (about 0.12 mm at 1 km).
        # Test the *stored* positions. No epsilon, weld or hole filling.
        a, b, c = v[t.T]
        keep = np.any(np.cross(b-a, c-a) != 0., axis=1)
        self.collapsed_at_storage = int((~keep).sum())
        if self.collapsed_at_storage:
            if not keep.any():
                raise ValueError('All triangles collapsed at float32 precision')
            t, mids, soft = t[keep], mids[keep], soft[keep]
        return v, t, mids, soft

    def save(self, path, name, group='Site', bevel=0., prototype=False, note='', *, unit=1.):
        """The interchange is internal. The .blend files are the editable artefacts."""
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        data = {'name': name, 'group': group, 'bevel': bevel, 'prototype': prototype, 'note': note}
        if self.mats:
            v, f, mids, smooth = self.arrays(unit=unit)
            data.update(verts=len(v), triangles=len(f), materials=list(self.mats))
            if self.collapsed_at_storage:
                data['collapsed_at_storage'] = self.collapsed_at_storage
            with (path / (name+'.npz')).open('xb') as out:
                np.savez(out, v=v, f=f, mids=mids, smooth=smooth)
        if self.instances:
            data['points'] = {k: len(v) for k, v in self.instances.items()}
            with (path / (name+'.points.npz')).open('xb') as out:
                np.savez(out, **{k: np.asarray(v, dtype='f') for k, v in self.instances.items()})
        if self.mats or self.instances:
            with (path / (name+'.json')).open('x') as out:
                json.dump(data, out, ensure_ascii=False)
        return data


def border(f):
    """Unpaired directed edges of a CCW triangle soup."""
    edges = np.concatenate([f[:, [j, (j+1)%3]] for j in range(3)])
    keys = np.minimum(edges[:, 0], edges[:, 1]).astype('int64') << 32
    keys += np.maximum(edges[:, 0], edges[:, 1])
    _, i, counts = np.unique(keys, return_index=True, return_counts=True)
    return edges[i[counts == 1]]


def side_faces(edges, n):
    a, b = edges.T
    return np.vstack([np.column_stack([b, a, a+n]), np.column_stack([a+n, b+n, b])])


def script(mesh, data, mark, index, anchor, height, depth, slope=0., mat='gilt', *, metric=False):
    """Triangulated face and closed sides, baseline in local X. Slope = dY/dZ."""
    if data is None:  # A public unlettered build never fabricates the original calligraphy.
        return
    glyph = data[mark][index]
    x, y, z = anchor
    for shape in glyph['faces']:
        points = np.array(shape['triangles'])
        uv, f = indices(points)
        h = height*uv[:, 1] / (hypot(slope,1.) if metric else 1.)
        face = np.column_stack((x+height*uv[:, 0], y+h*slope, z+h))
        rear = face + [0., depth, -slope*depth]
        n = len(face)
        mesh.batch(mat, np.vstack([face, rear]),
                   np.vstack([f, f[:, ::-1]+n, side_faces(border(f), n)]))
