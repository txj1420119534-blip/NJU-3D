"""Watertight horizontal plates for joined galleries and courtyard decks."""
from math import isfinite

import shapely as sh

from terrain import polygons


def extrude(m,mat,shape,bottom,top,*,base=None,edge=None,place=None):
    """Shared cap/wall indices. Optional placement must preserve handedness."""
    assert isfinite(bottom) and isfinite(top) and bottom<top
    for piece in polygons(sh.orient_polygons(sh.set_precision(shape,.0001))):
        if piece.area<1e-6:continue
        assert piece.is_valid
        poly=sh.orient_polygons(piece)
        loops=[list(ring.coords)[:-1] for ring in [poly.exterior,*poly.interiors]]
        nodes=list(dict.fromkeys(p for ring in loops for p in ring))
        lookup={v:i for i,v in enumerate(nodes)}
        n=len(nodes)
        points=[(x,y,z) for z in (bottom,top) for x,y in nodes]
        if place:points=[place(*p) for p in points]
        start=m.verts(points)
        caps=[]
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
            caps.append(tuple(lookup[q] for q in list(sh.orient_polygons(tri).exterior.coords)[:-1]))
        m.index(start,[(a,c,b) for a,b,c in caps],base or mat)
        m.index(start,[(n+a,n+b,n+c) for a,b,c in caps],mat)
        for loop in loops:
            ids=[lookup[v] for v in loop]
            m.index(start,[(a,b,n+b,n+a) for a,b in zip(ids,ids[1:]+[ids[0]])],edge or mat)
