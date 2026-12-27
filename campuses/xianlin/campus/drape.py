"""Put linework, wheel contacts and planting points on actual terrain triangles."""
from pathlib import Path
import json

import numpy as np
import shapely as sh

from mesh import Mesh, flat


class Skin:
    """Spatial index of upward facing triangles, excluding vertical skirts."""
    def __init__(self,folder,materials):
        soup = []
        for path in sorted(Path(folder).glob('Ground_*.json')):
            mat = json.loads(path.read_text())['materials']
            yes = np.array([m in materials for m in mat])
            if not yes.any():
                continue
            with np.load(path.with_suffix('.npz'),allow_pickle=False) as data:
                tri = data['v'][data['f'][yes[data['mids']]]].astype('d')
            soup.append(tri)
        v = np.concatenate(soup)
        n = np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        keep = n[:,2] > 1.e-8
        n = n[keep]
        v = v[keep]
        self.p = v[:,0]
        self.slope = -n[:,:2]/n[:,2:]
        self.tree = sh.STRtree(sh.polygons(v[:,:,:2]))

    def height(self, x,y,default=np.nan):
        x,y = np.broadcast_arrays(x,y)
        q = np.column_stack([x.ravel(),y.ravel()])
        hit = self.tree.query(sh.points(q),predicate='intersects')
        ids,tri = hit
        z = self.p[tri,2]+np.sum((q[ids]-self.p[tri,:2])*self.slope[tri],axis=1)
        ans = np.broadcast_to(default,x.shape).ravel().astype('d',copy=True)
        ans[ids] = z
        return ans.reshape(x.shape)

    def transfer(self, mesh, mat, polys, rise=.005):
        """Intersect planar paint with each mesh face before lifting it.

        All intersections of a triangle and a marking rectangle are convex,
        so triangulation is a vectorised fan. No marks span a stair or curb.
        """
        if not polys:
            return 0,0.
        features = np.asarray(polys,dtype=object)
        ii,jj = self.tree.query(features,predicate='intersects')
        clip = sh.intersection(features[ii],self.tree.geometries[jj])
        parts,idx = sh.get_parts(clip,return_index=True)
        mask = sh.area(parts)>1.e-6
        parts,tri = parts[mask],jj[idx[mask]]
        n = sh.get_num_coordinates(parts)
        uv,ids = sh.get_coordinates(parts,return_index=True)
        j = tri[ids]
        h = self.p[j,2]+np.sum((uv-self.p[j,:2])*self.slope[j],axis=1)
        verts = np.column_stack([uv,h+rise])
        faces = []
        start = np.cumsum(n)-n
        for k in range(2,np.max(n,initial=2)-1):
            a = start[n>=k+2]
            faces.append(np.column_stack([a,a+k-1,a+k]))
        if not faces:
            return 0,0.
        f = np.vstack(faces)
        aa,bb,cc = np.swapaxes(verts[f],0,1)
        orient = np.cross(bb-aa,cc-aa)[:,2]
        f[orient<0] = f[orient<0,::-1]
        f = f[np.abs(orient)>2.e-7]
        mesh.batch(mat,verts,f)
        return int(len(f)),float(sh.area(parts).sum())
