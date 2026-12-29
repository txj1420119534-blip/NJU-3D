"""Map street ribbons onto the actual terrain triangles, including the seam.

Compute exact terrain height for each clipped vertex. A narrow road can
cross several 4/32 metre cells in one curve without slicing through a ridge.
"""
import numpy as np
import shapely as sh
from shapely.geometry import box, Point

from materials import MAT


class Field:
    def __init__(self,site,hills,extent):
        terrain=site.c.parts["land_terrain"][0]
        parts=[]
        inner=site.boundary.buffer(-28)
        for model,count in [(terrain,len(terrain.faces)),(hills,len(hills.faces)-2)]:
            tri=np.asarray(model.vertices,dtype=float)[np.asarray(model.faces[:count],dtype=int)]
            xy=tri[:,:,:2].mean(axis=1)
            good=~sh.contains_xy(inner,xy[:,0],xy[:,1])
            good&=sh.contains_xy(extent.buffer(64),xy[:,0],xy[:,1])
            parts.append(tri[good])
        self.faces=np.concatenate(parts)
        self.xy=self.faces[:,:,:2].mean(axis=1)
        self.polys=sh.polygons(self.faces[:,:,:2])
        self.index=sh.STRtree(self.polys)
        # Group faces, never cut the terrain at tile boundaries.
        ij=np.floor(self.xy/288).astype(int)
        labels=ij[:,0]+ij[:,1]*64
        self.tiles=[]
        for label in np.unique(labels):
            mask=np.where(labels==label)[0]
            tri=self.faces[mask,:,:2].reshape(-1,2)
            self.tiles.append((mask,box(*tri.min(axis=0),*tri.max(axis=0))))
        q=self.faces
        n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        if n[:,2].min()<=0:raise ValueError("Inverted grade")
        self.slopes=-n[:,:2]/n[:,2:3]

    def at(self,x,y):
        ids=self.index.query(Point(x,y),predicate="covered_by")
        if not len(ids):raise ValueError(("outside context",x,y))
        i=ids[0]
        v=self.faces[i,0]
        return float((np.array((x,y))-v[:2])@self.slopes[i]+v[2])

    def mark(self,part,areas,material,offset):
        if not areas:return 0
        regions=sh.STRtree(areas)
        counts=0
        for mask,bounds in self.tiles:
            refs=regions.query(bounds,predicate="intersects")
            if not len(refs):continue
            shape=sh.union_all(regions.geometries[refs])
            sh.prepare(shape)
            pick=mask[sh.intersects(shape,self.polys[mask])]
            if not len(pick):continue
            # Delaunay triangulation also handles crescents and interior holes.
            cuts=sh.intersection(self.polys[pick],shape)
            pieces,id0=sh.get_parts(cuts,return_index=True)
            good=sh.area(pieces)>1.e-5
            pieces=pieces[good]
            if not len(pieces):continue
            tris,id1=sh.get_parts(sh.constrained_delaunay_triangles(pieces),return_index=True)
            ids=pick[id0[good][id1]]
            xy=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3,:]
            slopes=self.slopes[ids,None,:]
            base=self.faces[ids,:1,:]
            z=base[:,:,2]+np.sum((xy-base[:,:,:2])*slopes,axis=2)+offset
            q=np.concatenate([xy,z[:,:,None]],axis=2).astype("<f4")
            d=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,2]
            q[d<0]=q[d<0,::-1]
            q=q[np.abs(d)>1.e-5]
            if not len(q):continue
            v,order=np.unique(q.reshape(-1,3),axis=0,return_inverse=True)
            start=len(part.vertices)
            part.vertices.extend(v.tolist())
            part.faces.extend((order.reshape(-1,3)+start).tolist())
            part.materials.extend([MAT[material]]*len(q))
            counts+=len(q)
        return counts
