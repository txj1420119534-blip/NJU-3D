"""Closed, metrically flat ground with low-contrast bands of dry vegetation.

Only the measured outline carries spatial information. The variation inside
is seeded noise, never a tracing of individual 10 m satellite samples.
"""
import numpy as np
from scipy.spatial import Delaunay
from shapely import contains_xy, orient_polygons, points, dwithin
from materials import MAT


def ground(p,boundary,bottom,top,old=False,spacing=.514,seed=511,grades=None):
    """Triangulate the top and share the perimeter with the side faces."""
    if not boundary.is_valid or boundary.interiors or top<=bottom:
        raise ValueError("Expected a simple polygon and a positive depth")
    poly=orient_polygons(boundary)
    rim=np.asarray(poly.segmentize(spacing*.65).exterior.coords)[:-1]
    n=len(rim)
    a,b,c,d=poly.bounds
    rng=np.random.default_rng(seed)
    ix,iy=np.meshgrid(np.arange(a,c,spacing),np.arange(b,d,spacing))
    grid=np.c_[ix.ravel(),iy.ravel()]
    grid+=rng.uniform(-.401,.401,grid.shape)*spacing
    grid=grid[contains_xy(poly,*grid.T)]
    xy=np.vstack([rim,grid[~dwithin(poly.exterior,points(grid),.507*spacing)]])
    def triangulate(v):
        f=Delaunay(v).simplices
        f=f[contains_xy(poly,*v[f].mean(axis=1).T)]
        r,s,t=v[f].transpose(1,0,2)
        area=((s-r)[:,0]*(t-r)[:,1]-(s-r)[:,1]*(t-r)[:,0])*.5
        # Collinear knots on long edges can produce 1e-13 m² slivers.
        keep=area>1e-8
        if np.min(area[keep])<1e-5 or abs(area[keep].sum()-poly.area)>1e-5:
            raise ValueError("Ground triangles did not reproduce the boundary")
        return f[keep]
    faces=triangulate(xy)
    # A coarse bottom avoids creating another dense sheet. Its indices
    # refer to the very same ring at the underside of the kerb.
    bottom_faces=triangulate(rim)
    start=len(xy)
    tri=np.vstack([np.c_[xy,np.full(start,top)],np.c_[rim,np.full(n,bottom)]])
    i=np.arange(n)
    j=(i+1)%n
    sides=np.vstack([np.c_[i+start,j+start,j],np.c_[i+start,j,i]])
    # Verify connectivity even if a new outline has sharper corners.
    all_faces=np.vstack([faces,bottom_faces[:,::-1]+start,sides])
    edges=all_faces[:,[0,1,2]].astype(np.int64)*len(tri)+all_faces[:,[1,2,0]]
    rev=all_faces[:,[1,2,0]].astype(np.int64)*len(tri)+all_faces[:,[0,1,2]]
    if not np.array_equal(np.sort(edges,axis=None),np.sort(rev,axis=None)):
        raise ValueError("Open field perimeter")
    u,v=xy[faces].mean(axis=1).T
    # Coherent variation without repeated rectangular paving or a regular
    # triangular lattice. Lower frequencies cover many triangles.
    cover=(np.sin(.173*u-.053*v)+.752*np.cos(.133*v+.126*u)+
           .549*np.sin(.495*v-.241*u)+.396*np.cos(.637*u+.779*v)+
           .267*np.sin(1.241*u+1.712*v)+.195*rng.standard_normal(len(u)))
    if grades is None:
        grades=("turf4","turf3","turf0","turf1","turf2") if old else (
            "turf_pale","turf_summer","turf_straw","turf_dormant","turf_ash","turf_dust","turf0")
    if len(grades)!=(5 if old else 7):raise ValueError("Ground colour ramp")
    tone=np.digitize(cover,[-1.27,-.35,.51,1.58] if old else [-1.65,-.96,-.279,.58,1.36,2.21])
    j=len(p.materials)
    p.add(tri.tolist(),all_faces.tolist(),grades[2])
    p.materials[j:j+len(faces)]=np.asarray([MAT[k] for k in grades])[tone].tolist()
