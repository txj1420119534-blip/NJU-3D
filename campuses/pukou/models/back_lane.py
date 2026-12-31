"""Terrain cut and tree-lined drive along the bamboo bank east of Hall 15."""
from math import floor

import numpy as np
import shapely as sh

import dining as d
import rear as g
import rear_lane as a
from ribbons import cover


def terrain_cut(s,t):
    """Cut both drive-side wells before editing the triangle indices."""
    import refectory_east as meal
    hole=sh.union_all([a.void(),meal.void()])
    x1,y1,x2,y2=hole.bounds
    n=len(s.X)
    i0,i1=(floor((x-s.X[0])/s.step) for x in (x1,x2))
    j0,j1=(floor((y-s.Y[0])/s.step) for y in (y1,y2))
    idx=[2*(j*(n-1)+i)+k for i in range(i0,i1+1)
         for j in range(j0,j1+1) for k in range(2)]
    inside=0.
    vertices={}
    for k in sorted(idx,reverse=True):
        old=t.faces[k]
        tri=sh.Polygon([t.vertices[i][:2] for i in old])
        if not tri.intersects(hole):continue
        trim=tri.difference(hole)
        inside+=tri.area-trim.area
        for i in old:vertices[t.vertices[i][:2]]=i
        material=t.materials.pop(k)
        t.faces.pop(k)
        clipped=sh.orient_polygons(sh.constrained_delaunay_triangles(trim))
        for poly in clipped.geoms:
            face=[]
            for pt in list(poly.exterior.coords)[:3]:
                if pt not in vertices:
                    vertices[pt]=len(t.vertices)
                    t.vertices.append((*pt,s.z(*pt)))
                face.append(vertices[pt])
            t.faces.append(tuple(face))
            t.materials.append(material)
    if abs(inside-hole.area)>1.e-7:raise ValueError(("Side stair",inside,hole.area))


def axis(points):
    return sh.LineString([d.world(*q) for q in points])


def strips():
    yield "学生公寓东侧",a.CROSS,5.071,3.8,[(-651,-100.5),(-551,-100.5)]
    yield "学生公寓东侧",a.CAP,a.WIDTH,3.8,[(-651,24.49),(-551,24.49)]
    yield "学生公寓东侧",[d.local(-651,52.),d.local(-570.906,52.)],3.8,3.8,[(-651,52.),(-551,52.)]
    for i in (16,17,19,20):
        import residence
        y=residence.survey_portal(i)[1]
        xy=[(-550.,d.world(0.,y)[1]),d.world(-556.-d.X,y)]
        yield "学生公寓后门",a.row(i),2.46,2.46,xy
    yield "学生公寓东路",a.AXIS,a.WIDTH,4.4,[(-550,-314),(-550,64)]
    yield "学生公寓北弯",a.SPUR,3.36,0.,[]


def drive(s):
    """Unite intersections before draping. The old strips below are used
    only by the random nursery, never by the ground or by collision tests.
    """
    pavement=[]
    for name,points,width,prior,old in strips():
        if prior:s.reserve.append(sh.LineString(old).buffer(.5*prior+1.15))
        line=axis(points)
        trace=dict(name=name,width=width,points=list(line.coords),rear_seed=(prior,old))
        s.c.lanes.append(trace)
        s.routes.append(line)
        pavement.append(line.buffer(.5*width,cap_style="flat"))
    main=sh.union_all(pavement).buffer(1.279,quad_segs=9).buffer(-1.279,quad_segs=9)
    main=main.simplify(.004)
    # Edge of the cross path below the stair to 19. Fill only the small
    # horizontal landing in front of the lightwell. The cut stays open.
    spur=axis([(a.WELL_X+a.WELL_W*.5,46.55),(a.WELL_X+a.WELL_W*.5,a.WELL_START-.039)])
    toe=spur.buffer(.5*a.WELL_W+.175,cap_style="flat")
    main=main.union(toe).difference(a.void())
    s.rear_paving=main
    cover(s,s.p,main,"concrete",a.OFFSET)
    # Extend the toe plates into the lanes. The last few centimetres of
    # the lower cheek sit on a foundation, below the wearing surface.
    for i in g.STAIRS:
        x,y,_=g.face(i)
        end=a.east(y)-.5*a.WIDTH
        top=max(end+.073,x+g.DEPTH+.087)
        u=g.CLEAR*.5+g.CAP+.047
        with s.paths.at(*d.world(0.,0.,0.),d.ANGLE):
            s.paths.block(x+g.DEPTH-.046,top,y-u,y+u,g.GRADE[i]-.273,g.GRADE[i]+.004,"rear_concrete")
