"""Clip road paint to actual road triangles, including crown changes at junctions."""
import numpy as np
from shapely import polygons, STRtree, intersection, area, orient_polygons

LIFT=.0036


def triangles(site):
    rows=[np.asarray(p.vertices,dtype=np.float64)[np.asarray(p.faces)]
          for p in (site.p,site.paths,site.grades) if p.faces]
    tri=np.concatenate(rows)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    keep=n[:,2]>1.e-7
    return tri[keep],n[keep]


def project(site):
    """The portion of a stripe outside all paved faces is omitted.

    Each independent pavement receives paint only at its own height.
    Overlapping lower lanes are still buried under higher intersection pads.
    """
    if not site.markings:
        return {}
    tri,n=triangles(site)
    bases=polygons(tri[:,:,:2])
    index=STRtree(bases)
    paint=np.asarray([m[1] for m in site.markings])
    i,j=index.query(paint,predicate="intersects")
    chunks=orient_polygons(intersection(bases[j],paint[i]))
    keep=np.flatnonzero(area(chunks)>1.e-6)
    ids=set()
    faces=0
    # Sorting removes any dependency on STRtree visitation order.
    for k in keep[np.lexsort((j[keep],i[keep]))]:
        part,_,mat=site.markings[i[k]]
        q=tri[j[k],0]
        normal=n[j[k]]
        xy=np.asarray(chunks[k].exterior.coords)[:-1,:2]
        z=q[2]-(xy-q[:2])@normal[:2]/normal[2]+LIFT
        v=np.column_stack((xy,z))
        # Intersection of two convex polygons. Drop tiny slivers after
        # rounding to the precision used in the exported mesh.
        test=v[:,:2].astype("f4")
        a,b=test[1:-1]-test[0],test[2:]-test[0]
        valid=np.flatnonzero(a[:,0]*b[:,1]-a[:,1]*b[:,0]>1.e-6)
        if len(valid)==0:
            continue
        part.add(v.tolist(),[(0,int(x+1),int(x+2)) for x in valid],mat)
        ids.add(int(i[k]))
        faces+=len(valid)
    missing=[]
    for k in sorted(set(range(len(paint)))-ids):
        part,outline,material=site.markings[k]
        missing.append(dict(stroke=k,part=part.name,material=material,
                            xy=list(outline.centroid.coords[0])))
    info=dict(strokes=len(paint),supported=len(ids),missing=missing,
              lift_m=LIFT,triangles=faces)
    print("Markings",info,flush=True)
    return info
