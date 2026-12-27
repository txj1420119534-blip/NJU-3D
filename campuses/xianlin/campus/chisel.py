"""Make real pockets for the gold on Xianlin's four inclined stones.

In the winter close-up the upper lips of the horizontal strokes are dark
and the lower lips catch skylight. Interpret this as gilding within a hollow.
The VI artwork fixes each entire outline and every counter. Groove profile
and depth are visual estimates. This module never stores an original path.
"""
from math import hypot

import numpy as np
import shapely as sh

from mesh import indices, border, side_faces
import tablets as stone


def triangulate(poly):
    parts=sh.get_parts(sh.constrained_delaunay_triangles(poly))
    return sh.get_coordinates(parts).reshape(-1,4,2)[:,:3]


def contours(rings,scale):
    a=[np.asarray(q)*scale for q in rings]
    return sh.Polygon(a[0],a[1:])


def section(poly):
    # The exterior border is untouched. Smaller offsets towards the
    # shoulder give the gold a soft roll and a sharp, readable silhouette.
    prior=poly
    layers=[]
    for radius in (.0024,.0051,.011,.019,.032,.052,.084):
        inner=sh.set_precision(poly.buffer(-radius,quad_segs=4).simplify(.0007),.00002)
        inner=sh.union_all([p for p in sh.get_parts(inner) if p.area>3.6e-5])
        if inner.is_empty:
            break
        if not sh.contains_properly(prior,inner):
            raise ValueError('Touching stroke offsets')
        layers.append(triangulate(prior.difference(inner)))
        prior=inner
    layers.append(triangulate(prior))
    uv,faces=indices(np.concatenate(layers))
    a,b=border(faces).T
    if len(a)!=sh.get_num_coordinates(poly)-1-sh.get_num_interior_rings(poly):
        raise ValueError('Gilding changed the trace')
    d=sh.distance(sh.points(uv),poly.boundary)
    # Distance in local Y from the historical plane used in the camera solve.
    depression=.0121+.0268*(1-np.exp(-d/.0247))
    return uv,faces,depression


def inlay(mesh,mark,x,z):
    norm=hypot(1.,stone.TILT)
    outlines=[]
    for part in mark['faces']:
        poly=contours(part['rings'],stone.SIZE)
        uv,f,drop=section(poly)
        xx=x+uv[:,0]
        zz=z+uv[:,1]/norm
        yy=stone.FRONT+zz*stone.TILT-stone.RAISED
        top=np.column_stack((xx,yy+drop,zz))
        # The back is flat, slightly behind the pocket floor. The gold-leaf
        # colour is a coating, modelled as a closed, independently auditable skin.
        back=np.column_stack((xx,yy+stone.DEPTH*(1+stone.TILT**2),zz))
        n=len(top)
        t=np.vstack([f,f[:,::-1]+n,side_faces(border(f),n)])
        mesh.batch('leaf_gold',np.vstack([top,back]),t,np.arange(len(t))<len(f))
        outlines.append(sh.transform(poly,lambda u:u/[1.,norm]+[x,z]))
    return sh.union_all(outlines)


def carve(points,triangles,rim,outline):
    """Cut a pocket without dragging the chisel grid across fine stroke tips."""
    xz=points[:,(0,2)]
    centres=xz[triangles].mean(1)
    sh.prepare(outline)
    remove=sh.dwithin(outline,sh.points(centres),.025)
    region=sh.coverage_union_all(sh.polygons(xz[triangles[remove]]))
    if not sh.contains_properly(region,outline):
        raise ValueError('Insufficient stone around carved letter')
    bridge=triangulate(region.difference(outline))
    bed=triangulate(outline)
    # Keep the same float coordinates on either side of each shared edge.
    # The first rows preserve the plate grid and the exact outer rim indices.
    keep=triangles[~remove]
    uv,t=indices(np.concatenate((xz[keep],bridge,bed)))
    n=len(uv)
    lookup={tuple(row):i for i,row in enumerate(uv)}
    surface=np.column_stack((uv[:,0],stone.FRONT+uv[:,1]*stone.TILT,uv[:,1]))
    orig=np.unique(keep)
    surface[[lookup[tuple(row)] for row in xz[orig]]]=points[orig]
    loop=np.array([lookup[tuple(row)] for row in xz[rim]])
    bottom=t[-len(bed):]
    sides=border(bottom)
    ix,keys=np.unique(bottom,return_inverse=True)
    floor=surface[ix].copy()
    floor[:,1]+=.0222
    a,b=sides.T
    u=n+np.searchsorted(ix,a)
    v=n+np.searchsorted(ix,b)
    shell=np.vstack([t[:-len(bed)],np.stack([a,b,u],1),np.stack([b,v,u],1),
                     n+keys.reshape(-1,3)])
    return np.vstack([surface,floor]),shell,loop


def confirm(vertices,triangles):
    # Equal and opposite directed pairs, including all newly cut walls.
    e=np.concatenate([triangles[:,[j,(j+1)%3]] for j in range(3)])
    _,n=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    if np.any(n!=2):
        raise ValueError('Open or nonmanifold chisel seams')
    _,counts=np.unique(e,axis=0,return_counts=True)
    if (counts!=1).any():
        raise ValueError('Inconsistent winding')
    a,b,c=np.asarray(vertices,'f')[triangles].transpose(1,0,2)
    if (np.linalg.norm(np.cross(b-a,c-a),axis=1)==0).any():
        raise ValueError('Collapsed plate face')
