"""Screen-distance substitutes. Never used by Blender, the film or collisions."""
import numpy as np
from scipy.spatial import ConvexHull, QhullError

from forms import Part

# Support in 26 directions gives a compact convex envelope of an actual
# crown. Keep horizontal and vertical limits even on asymmetric trees.
_AXES=np.indices((3,3,3)).reshape(3,-1).T-1
_AXES=_AXES[np.any(_AXES,axis=1)]


def crown(p,sample,material):
    vertices=sample[np.unique((sample@_AXES.T).argmax(axis=0))]
    if len(vertices)<4:return
    try:hull=ConvexHull(vertices)
    except QhullError:return
    faces=hull.simplices.copy()
    a,b,c=vertices[faces].transpose(1,0,2)
    inward=np.einsum("ij,ij->i",np.cross(b-a,c-a),hull.equations[:,:3])<0
    faces[inward]=faces[inward,::-1]
    p.add(vertices.tolist(),faces.tolist(),material)


def pads(p,v,f,m,names):
    # Reduce each folded 11-sector lotus leaf to a hexagonal rim. Use
    # original rim samples at their actual heights, one per second sector.
    # Ignore stems, fibres and blossoms at the distant scale.
    for i in np.unique(m):
        if names[i] not in {"lotus_deep","lotus_mid","lotus_light","lotus_olive",
                           "lotus_warm","reed"}:continue
        centers=f[m==i,0]
        key,count=np.unique(centers,return_counts=True)
        for base in key[count==11]:
            rim=int(base)+np.arange(2,23,4)
            if rim[-1]>=len(v):continue
            ring=v[rim]
            p.add(ring.tolist(),[(0,1,2,3,4,5)],names[i])


def distant_plant(key,v,f,m,palette):
    if len(f)<160:return
    names=[row["name"] for row in palette]
    leaf=np.asarray([row["style"]=="leaf" for row in palette])[m]
    if leaf.sum()<.2*len(m):return
    p=Part("plant",key+"_far",0)
    if "_lotus_" in key or "_lilypads_" in key:
        pads(p,v,f,m,names)
        if p.faces:return p,42
        return
    points=v[np.unique(f[leaf])].astype(float)
    if len(points)<10:return
    low,high=points.min(0),points.max(0)
    size=high-low
    if min(size)<.02:return
    # Select hues from the detailed tree itself, including autumn foliage.
    colors,counts=np.unique(m[leaf],return_counts=True)
    order=[names[k] for k in colors[counts.argsort()[::-1]]]
    base=float(v[:,2].min())
    bamboo=key.startswith("bamboo_clump")
    if bamboo:
        for x,y in ((.22,.13),(-.16,.33),(.03,-.42)):
            p.frustum(x,y,base,.055,.031,(low[2]+.56*size[2])-base,"culm",4)
    elif low[2]-base>.15:
        r=min(.239,max(.046,.028*size[:2].max()))
        p.frustum(0,0,base,r,r*.64,(low[2]+.47*size[2])-base,"bark",5)
    axis=int(np.argmax(size[:2]))
    mid=(low[axis]+high[axis])*.5
    for i,sign in enumerate((1.,-1.)):
        crown(p,points[(points[:,axis]-mid)*sign<.136*size[axis]],order[i%len(order)])
    if len(p.faces)<8 or len(p.faces)>.65*len(f):return
    return p,(83 if size[2]>3 else 48)


def distant_faces(key,group,v,tri,styles):
    """Cull subpixel facets by projected area, preserving original indices.

    Floor tiles and land joins have to stay watertight. Always keep those
    layers together with their support, even at the low resolution.
    """
    if (len(tri)<72 or group in {"land","city","grove","copse"} or
            key.endswith(("_glazing","_tiles","_deck","_floor","_paving","_bed","_water","_terrain",
                          "_basin","_paths","_bank","_slopes","_court","_platform","_discs"))):
        return None,None
    a,b,c=v[tri].transpose(1,0,2)
    area2=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    keep=area2>.115
    low=tri[keep].ravel() if keep.sum()<.52*len(tri) else None
    # At the campus scale, a 70 cm object covers less than a pixel.
    # Keep window and curtain infills so facade openings stay glazed.
    visible=(area2>1.12)|((area2>.115)&np.isin(styles,(4,5,13)))
    wide=tri[visible].ravel() if visible.sum()<.58*(keep.sum() if low is not None else len(tri)) else None
    return low,wide
