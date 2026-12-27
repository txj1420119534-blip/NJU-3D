"""Extrude the exact 2D ink outline of one Kit.letters mesh.

The font tessellator produces separate wall / cap vertices at coincident
coordinates. Preserve holes, split point-contact strokes, then validate area.
"""
from collections import defaultdict
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def contour_mesh(mesh, uv0):
    """Replace only this sign's mesh geometry, retaining material and transform."""
    points = {}
    boundary = []
    before = 0.
    z = max(v.co.z for v in mesh.vertices)
    for tri in mesh.loop_triangles:
        upper = [v for i in tri.vertices if (v := mesh.vertices[i].co).z > 0.]
        if len(upper) == 3:
            before += tri.area
        elif len(upper) == 2:
            boundary.append(tuple(points.setdefault((v.x,v.y),len(points)) for v in upper))
    uv = [Vector(v) for v in points]
    verts, _, faces, *_ = delaunay_2d_cdt(uv,boundary,[],1,1.e-6,False)
    # Even-odd test on centroids. The constrained triangulation never straddles
    # ink contours. This keeps tiny counters even on a multi-part CJK character.
    cx,cy = np.asarray(verts)[faces].mean(axis=1).T
    ink = np.zeros(len(faces),dtype=bool)
    for a,b in boundary:
        x,y = uv[a]
        u,w = uv[b]
        if w != y:
            ink ^= ((y>cy)!=(w>cy)) & (cx<x+(u-x)*(cy-y)/(w-y))
    caps = [f for f,keep in zip(faces,ink) if keep]
    area = sum((verts[j]-verts[i]).cross(verts[k]-verts[i])*.5 for i,j,k in caps)
    if before<=0 or abs(area/before-1)>.0002:
        raise ValueError(('Ink shape',mesh.name,before,area))
    # Triangles meeting only at a single point require distinct side-wall
    # vertices even if their coordinates happen to be identical.
    fans = defaultdict(list)
    for index,f in enumerate(caps):
        for v in f:
            fans[v].append(index)
    xy = []
    remap = {}
    for v,incident in fans.items():
        while incident:
            comp = [incident.pop()]
            ring = set(caps[comp[0]])-{v}
            while True:
                pair = next((i for i in incident if ring.intersection(caps[i])),None)
                if pair is None:
                    break
                comp.append(pair)
                ring.update(set(caps[pair])-{v})
                incident.remove(pair)
            for index in comp:
                remap[(index,v)] = len(xy)
            xy.append(verts[v])
    m = len(xy)
    tris, sides = [], set()
    for i,f in enumerate(caps):
        a,b,c = [remap[(i,k)] for k in f]
        tris.extend(((a,b,c),(a+m,c+m,b+m)))
        for u,v in ((a,b),(b,c),(c,a)):
            if (v,u) in sides:
                sides.remove((v,u))
            else:
                sides.add((u,v))
    tris.extend((v,u,u+m,v+m) for u,v in sorted(sides))
    mesh.clear_geometry()
    mesh.from_pydata([(*p,level) for level in (z,-z) for p in xy],[],tris)
    mesh.update()
    if mesh.validate():
        raise ValueError(('Sign mesh',mesh.name))
    uv0(mesh)
