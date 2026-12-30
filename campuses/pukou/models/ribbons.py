"""Paved areas clipped to both triangles of the campus terrain cells."""
import numpy as np
from shapely import (get_coordinates,get_parts,polygons,intersection,area,
                     constrained_delaunay_triangles,orient_polygons,make_valid)


def ground(s,xy):
    from hillside import ground_grid
    return ground_grid(s,*np.asarray(xy).T)


def triangulate(s,shape):
    if shape.is_empty:raise ValueError("Empty surface")
    x0,y0,x1,y1=shape.bounds
    def cells(a,b,k):
        return np.arange(max(0,np.searchsorted(k,a)-1),min(len(k)-1,np.searchsorted(k,b)))
    i,j=np.meshgrid(cells(x0,x1,s.X),cells(y0,y1,s.Y))
    xy=np.c_[s.X[i.ravel()],s.Y[j.ravel()]]
    corners=xy[:,None,:]+s.step*np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    grid=polygons(corners[:,[0,1,2,0,2,3]].reshape(-1,3,2))
    # The input can have holes and disconnected components.
    patches=get_parts(intersection(grid,shape if shape.is_valid else make_valid(shape)))
    patches=patches[area(patches)>1.e-8]
    faces=orient_polygons(get_parts(constrained_delaunay_triangles(patches)))
    data=get_coordinates(faces).reshape(-1,4,2)[:,:3,:]
    # Use welded float positions and reject collapses after export rounding.
    data=data.astype("f4")
    a,b=data[:,1]-data[:,0],data[:,2]-data[:,0]
    valid=a[:,0]*b[:,1]-a[:,1]*b[:,0]>1.1e-7
    points,indices=np.unique(data[valid].reshape(-1,2),axis=0,return_inverse=True)
    tri=indices.reshape(-1,3)
    return points.astype(float),tri


def cover(s,p,shape,mat,offset,skirt=True,*,adjust=None):
    xy,faces=triangulate(s,shape)
    if len(faces)==0:raise ValueError((shape.bounds,mat))
    xyz=np.c_[xy,ground(s,xy)+offset]
    if adjust is not None:xyz[:,2]=adjust(xy,xyz[:,2])
    if skirt:
        # Original orientation -> exterior points to the right of each edge.
        pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
        _,where,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
        rim=where[count==1]
        indices,ends=np.unique(pairs[rim],return_inverse=True)
        a,b=pairs[rim].T
        c,d=ends.reshape(-1,2).T+len(xyz)
        xyz=np.r_[xyz,xyz[indices]-[0.,0.,offset+.161]]
        faces=np.r_[faces,np.c_[a,c,d],np.c_[a,d,b]]
    p.add(xyz.tolist(),faces.tolist(),mat)


def lane(s,name,route,width,margin=1.15):
    s.reserve.append(route.buffer(width*.5+margin))
    s.c.lanes.append(dict(name=name,width=width,points=list(route.coords)))
    s.routes.append(route)
