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


def open_branches(p,key,v,f,m,names,leaf):
    """Retain gaps between the leaders in the late-autumn shoreline.

    Pick an actual outer twig in each height and angle bin. A convex
    hull over the last leaves makes even a nearly bare crown opaque.
    """
    spire=key.endswith(("_spire","_sparse"))
    high=float(v[:,2].max())
    base=float(v[:,2].min())
    radius=.239 if spire else (.103 if key.endswith("_winter") else .19)
    p.frustum(0,0,base,radius*1.16,radius,1.1-base,"whitewash",6)
    p.frustum(0,0,1.1,radius,.034,high*.939-1.1,"trunk_grey",6)
    p.tube((0.,0.,high*.91),v[v[:,2].argmax()],.036,"trunk_brown",4,end=.009)
    sectors=5 if spire else 7
    tiers=9 if spire else 5
    z0=5.18 if spire else high*.327
    a=(np.arctan2(v[:,1],v[:,0])+np.pi)*sectors/(2.*np.pi)
    j=np.minimum(tiers-1,np.floor((v[:,2]-z0)*tiers/(high-z0)))
    phase=j*2.412
    section=np.floor((a+phase)%sectors)+sectors*j
    reach=np.linalg.norm(v[:,:2],axis=1)
    for k in range(sectors*tiers):
        ids=np.flatnonzero((section==k)&(reach>.429))
        if not len(ids):continue
        tip=v[ids[reach[ids].argmax()]]
        h=max(3.873 if spire else high*.216,tip[2]-(2.834 if spire else 1.842))
        if tip[2]<=h+.14:continue
        p.tube((0.,0.,h),tip,.051 if spire else .067,"trunk_ash",3,end=.017)
        if not spire:continue
        twig=v[ids[v[ids,2].argmax()]]
        p.tube(((tip[0]*.59),(tip[1]*.59),h*.41+tip[2]*.59),twig,
               .024,"trunk_brown",3,end=.014)
    # Keep the small leaf patches, including their own local tints,
    # separate from the open boughs. Distant specks need few facets.
    faces=f[leaf]
    if not len(faces):return
    colors=m[leaf]
    bins=section[faces[:,0]]
    for k in np.unique(bins):
        sel=np.flatnonzero(bins==k)
        idx=sel[reach[faces[sel,0]].argmax()]
        tip=v[faces[idx]].mean(axis=0)
        p.oval(*tip,.276,.253,.293,names[colors[idx]],4,2)


def branches(p,v,f,m,names,leaf):
    """One envelope per primary limb on the nine-branched street trees."""
    ids=np.flatnonzero(leaf)
    if len(ids)%9:raise ValueError(("Changed limb topology",p.name))
    parts=ids.reshape(9,-1)
    points=v[np.unique(f[ids])]
    low=points[:,2].min()
    high=points[:,2].max()
    base=v[:,2].min()
    neck=max(1.46,low-.17)
    r=float(min(.218,.026*np.ptp(points[:,:2],axis=0).max()))
    p.frustum(0.,0.,base,r*1.2,r,1.09-base,"whitewash",6)
    p.frustum(0.,0.,1.09,r,.036,neck+.611*(high-neck)-1.09,"bark",6)
    for i,limb in enumerate(parts):
        tuft=v[np.unique(f[limb])].astype(float)
        centre=tuft.mean(axis=0)
        start=min(centre[2]-.38,neck+.49*(high-neck)*i/8)
        p.tube((0.,0.,start),centre,.088,"trunk_grey",4,end=.036)
        # Inset the envelope to avoid filling all the edge gaps.
        # Each extremity keeps the local shade of its original spray.
        crown(p,centre+.787*(tuft-centre),names[m[limb[0]]])
        tips=v[f[limb]].mean(axis=1)
        reach=tips-centre
        for axis in ((centre[0],centre[1],.27),(.0,.0,1.),(-centre[1],centre[0],-.21)):
            j=(reach@axis).argmax()
            spot=centre+.793*reach[j]
            p.oval(*spot,.587,.518,.54,names[m[limb[j]]],5,2)


def distant_plant(key,v,f,m,palette):
    if key=="yunPlot_sprout":
        sub=Part("plant",key+"_far",0)
        sub.oval(0.,0.,.103,.171,.165,.143,"leaf4_2",4,2)
        return sub,41
    if len(f)<160:return
    names=[row["name"] for row in palette]
    leaf=np.asarray([row["style"]=="leaf" for row in palette])[m]
    p=Part("plant",key+"_far",0)
    if key in {"vineGarden_gardenTree","hillGarden_young","hillGarden_plum","hillGarden_lean","hillGarden_scrub",
               "hillGarden_winter","hillGarden_spire","woodGrove_spire","woodGrove_sparse","woodGrove_winter","woodGrove_lean",
               "yunShore_spire","yunShore_sparse","yunShore_bare","yunShore_winter"}:
        open_branches(p,key,v.astype(float),f,m,names,leaf)
        return p,84
    if key in {"yunShore_ash","yunShore_green","yunShore_gold","yunShore_dark",
               "yunAvenue_wash_0","yunAvenue_wash_1"}:
        branches(p,v,f,m,names,leaf)
        return p,87
    if leaf.sum()<.2*len(m):return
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
    bamboo=key.startswith(("bamboo_clump","hillBamboo_","vineHill_")) or key in {"woodGrove_brake","woodGrove_jade","woodGrove_straw"}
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
