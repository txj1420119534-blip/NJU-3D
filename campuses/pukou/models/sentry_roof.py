"""Continuous valleys where the three pitched wings meet."""
from collections import Counter
from random import Random

import numpy as np
import shapely as sh
from materials import MAT
import sentry_site as q


def surfaces():
    z,h,b,u,w,d,r,m=q.EAVE,q.H,q.TAIL,-q.W,q.LEFT,-q.EAST,q.RIDGE,q.LOW
    v=h-.5*q.SPAN
    i=(u+w)*.5
    j=.5*d
    # Axis of the courses, planar rings. Explicit valley intersections.
    yield 0,[(u,v,r),(i,v,r),(0.,v,r),(0.,h,z),(u,h,z)]
    yield 0,[(u,b,z),(i,v,r),(u,v,r)]
    yield 0,[(w,b,z),(d,b,z),(j,q.KNOT,m),(0.,b,z),(0.,v,r),(i,v,r)]
    for a,c,eave,knot,peak in [(u,w,q.SHORT,v,r),(d,0.,0.,q.KNOT,m)]:
        centre=.5*(a+c)
        yield 1,[(a,eave,z),(centre,eave,peak),(centre,knot,peak),(a,b,z)]
        yield 1,[(centre,eave,peak),(c,eave,z),(c,b,z),(centre,knot,peak)]


def tiles(p,axis,shape,xyz,r):
    # Slope varies on only one axis. Clip ridges and courses at the
    # valleys instead of hiding two independent roofs inside one another.
    height=np.linalg.lstsq(np.c_[xyz[:,:2],np.ones(len(xyz))],xyz[:,2],rcond=None)[0]
    if np.max(abs(xyz[:,:2]@height[:2]+height[2]-xyz[:,2]))>1.e-6:raise ValueError("Fold")
    def pos(x,y,offset):
        return x,y,x*height[0]+y*height[1]+height[2]+offset
    left,front,right,back=shape.bounds
    for k in (axis,1-axis):
        start,end=(left,right) if k==0 else (front,back)
        pieces=round((end-start)/(.211 if k==axis else .263))
        offset=.029 if k==axis else .011
        radius=.041 if k==axis else .021
        for j in range(pieces):
            t=start+(j+.5)*(end-start)/pieces
            line=sh.LineString([(t,front),(t,back)] if not k else [(left,t),(right,t)])
            for a in sh.get_parts(line.intersection(shape)):
                if a.length<.062:continue
                x,y=a.coords[0];u,v=a.coords[-1]
                tone=r.choice(("slope_red","slope_scarlet","slope_scarlet","slope_patch","tile_maroon"))
                p.tube(pos(x,y,offset),pos(u,v,offset),radius,tone if k==axis else "slope_plum",5)


def build(c):
    roof=c.part(q.KEY,"pitched")
    detail=c.part(q.KEY,"tiles",1)
    joint=c.part(q.KEY,"caps")
    points=[]
    faces=[]
    idx={}
    def addvertex(x,y,z):
        if (x,y) not in idx:
            idx[x,y]=len(points)
            points.append((x,y,z))
        if abs(points[idx[x,y]][2]-z)>1.e-6:raise ValueError("Height discontinuity")
    edges=Counter()
    r=Random(37619)
    with detail.at(q.X,q.Y,0.,q.YAW):
        for axis,ring in surfaces():
            for x,y,z in ring:addvertex(x,y,z)
            plane=sh.orient_polygons(sh.Polygon([p[:2] for p in ring]))
            if not plane.is_valid:raise ValueError("Roof valley")
            tiles(detail,axis,plane,np.asarray(ring),r)
            for t in sh.orient_polygons(sh.constrained_delaunay_triangles(plane)).geoms:
                tri=tuple(idx[x,y] for x,y in list(t.exterior.coords)[:-1])
                faces.append(tri)
                edges.update(zip(tri,tri[1:]+tri[:1]))
    top=len(faces)
    n=len(points)
    faces.extend([tuple(i+n for i in reversed(a)) for a in faces[:top]])
    pts=points+[(x,y,q.EAVE-.264) for x,y,z in points]
    with joint.at(q.X,q.Y,0.,q.YAW):
        for a,b in edges:
            if edges[b,a]:continue
            faces.extend([(b,a,a+n),(b,a+n,b+n)])
            x,y,z=points[a];l,t,h=points[b]
            rake=abs(z-h)>.002
            if rake:
                joint.tube((x,y,z+.056),(l,t,h+.056),.083,"stone",8)
            else:
                joint.tube((x,y,z-.036),(l,t,h-.036),.065,"slope_drain",7)
        mid=q.H-q.SPAN*.5
        for a,b in [((-q.W,mid,q.RIDGE),(0.,mid,q.RIDGE)),
                    ((-q.W+q.WEST*.5,q.SHORT,q.RIDGE),(-q.W+q.WEST*.5,mid,q.RIDGE)),
                    ((-q.EAST*.5,0.,q.LOW),(-q.EAST*.5,q.KNOT,q.LOW))]:
            def up(t,d):return (*t[:2],t[2]+d)
            joint.tube(up(a,.062),up(b,.062),.108,"tile_maroon",11)
            length=np.linalg.norm(np.subtract(a,b))
            for i in range(round(length/.313)):
                frac=(i+.5)/round(length/.313)
                u=np.array(a)+np.subtract(b,a)*frac
                half=np.subtract(b,a)*(.021/length)
                joint.tube(up(u-half,.064),up(u+half,.064),.124,"slope_red",11)
            for i in (-1.,1.):
                u,v,z=a
                if b[0]==u:
                    w=q.WEST if z==q.RIDGE else q.EAST
                    joint.tube((u+i*w*.5,q.TAIL,q.EAVE+.041),up(b,.048),.069,"slope_drain",7)
    with roof.at(q.X,q.Y,0.,q.YAW):
        roof.add(pts,faces,"wall")
    roof.materials[:top]=[MAT["slope_red"]]*top
