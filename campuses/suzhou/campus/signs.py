"""Raised lettering. The input contains original typeset lines in mm."""
from math import cos, sin, pi
import json
from pathlib import Path
import shapely as sh


def relief(m, mat, line, x, y, z, depth, width=1., height=1., *, source='reliefs.json',
           horizontal=False,south=False,lean=0.):
    printed = json.loads(Path(__file__).with_name(source).read_text())
    for rings in printed[line]:
        poly = sh.orient_polygons(sh.Polygon(rings[0], rings[1:]))
        if not poly.is_valid:
            raise ValueError(line)
        pos = []
        lookup = {}
        for ring in [poly.exterior, *poly.interiors]:
            for p in list(ring.coords)[:-1]:
                lookup[p] = len(pos)
                pos.append(p)
        n = len(pos)
        if horizontal:
            start=m.verts((x + b*width/1000, y + h*height/1000, a)
                          for a in (z-depth,z) for b,h in pos)
        elif south:
            start=m.verts((x + b*width/1000, a - lean*h*height/1000, z + h*height/1000)
                          for a in (y+depth,y) for b,h in pos)
        else:
            start = m.verts((a, y + b*width/1000, z + h*height/1000)
                            for a in (x-depth, x) for b, h in pos)
        faces = []
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
            a, b, c = [lookup[p] for p in list(sh.orient_polygons(tri).exterior.coords)[:-1]]
            faces.extend([(a, c, b), (n+a, n+b, n+c)])
        for ring in [poly.exterior, *poly.interiors]:
            loop = [lookup[p] for p in ring.coords]
            faces.extend((a, b, n+b, n+a) for a, b in zip(loop, loop[1:]))
        m.index(start, faces, mat)


def waterline(s, axis):
    p = s.east('court_letters', '羲和广场 | 校训排字与可替换色板', tags=(9, 44))
    p.box('slate', 13.34, axis, .083, .48, 17.9, .123)
    p.box('alum', 13.27, axis, .213, .16, 16.45, .114)
    for side in (-1, 1):
        for off in (1.56, 3.19, 4.82, 6.45):
            p.box('pearl', 13.31, axis+side*off*1.16, .581, .096, .044, .91)
    relief(p, 'white', 'motto', 13.54, axis, .865, .164, 1.16, .89)
    # Plain interchangeable enamel, no imitation of the seal.
    for mat, x, width, height in (('pearl', 13.455, .547, .746), ('lilac', 13.492, .50, .68)):
        outline = [(width*cos(i*pi/12), .733-.516*height*sin(i*pi/12)) for i in range(13)]
        outline.extend([(-width, .79+height), (width, .79+height)])
        outline = [(y, .565+1.19*(z-.733)) for y, z in reversed(outline)]
        n = len(outline)
        base = p.verts((X, axis+y, z) for X in (x-.152, x) for y, z in outline)
        p.index(base, [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)], mat)
        p.index(base, [(0, i+1, i) for i in range(1, n-1)], mat)
        p.index(base, [(n, n+i, n+i+1) for i in range(1, n-1)], mat)
    for z in (.612, 1.338):
        p.box('pearl', 13.51, axis, z, .036, .78, .025)


def boulder(s, axis):
    p = s.east('gate_stone', '东门 | 切面山石和印刷体校名', tags=(44,))
    # Broken crown, tapered ends, nearly flat cut on the eastern face.
    outline = [(-4.03, -.09), (-3.94, .62), (-3.31, 1.36), (-2.51, 1.65),
               (-1.18, 1.86), (.05, 2.09), (.78, 2.12), (2.34, 1.91),
               (3.29, 1.49), (3.79, .78), (4.03, -.09)]
    outline.reverse()
    rings = [(39.71, .72, .63), (40.45, 1.03, 1.02), (41.75, 1., 1.)]
    n = len(outline)
    base = p.verts((x + (.18*sin(i*7.5) if j == 1 else 0),
                    axis+y*w, h*z+.008*cos(j+i*4.2))
                   for j, (x, w, h) in enumerate(rings) for i, (y, z) in enumerate(outline))
    for j in range(2):
        for i in range(n):
            a, b = i+n*j, (i+1)%n+n*j
            p.index(base, [(a, b, b+n, a+n)], 'sand' if (i+j)%4 else 'limestone')
    for j in (0, 2):
        q = p.verts([(rings[j][0], axis, .73)])
        for i in range(n):
            a, b = base+j*n+i, base+j*n+(i+1)%n
            p.index(0, [(q, a, b) if j else (q, b, a)], 'limestone')
    relief(p, 'brass', 'stone', 41.808, axis, .947, .074)
    for v in (-2.39, 0., 2.39):
        p.cylinder('anodized', 42.67, axis+v, .09, .135, .119, 10)
        p.cylinder('light', 42.67, axis+v, .131, .15, .092, 10)
