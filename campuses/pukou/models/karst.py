"""Original volumetric reconstruction of the pierced stone in 2-01.

Axes parallel to campus east, north, up. Ground truth is limited to
two views of a largely natural outline. Internal bores, north wall,
weathering bands and their depths are artistic approximations.
"""
from math import cos,sin
import numpy as np


def mesh(density,origin,step):
    """Surface nets on a uniform metric grid. One editable vertex per cell.

    Each sign change owns one quad, with corners shared by all incident
    quads. The average of interpolated crossings need not be the cell centre.
    Interior is negative. Do not use the room, text or tree meshes as input.
    """
    inside=density<0
    edges=[]
    roots=[]
    for axis in range(3):
        i=np.array(np.nonzero(np.diff(inside,axis=axis))).T
        if i.min()<1 or (i>=np.array(inside.shape)-1).any():
            raise ValueError("Field reaches boundary")
        a,b,c=np.roll(np.eye(3,dtype=int),-axis,axis=0)
        left=density[tuple(i.T)]
        right=density[tuple((i+a).T)]
        foot=i+a*(left/(left-right))[:,None]
        cells=i[:,None,:]-[np.zeros(3,int),b,b+c,c]
        v=np.ravel_multi_index(tuple(cells.transpose(2,0,1)),inside.shape)
        v[left>0]=v[left>0,::-1]
        edges.append(v)
        roots.append(foot)
    origin=np.asarray(origin)
    root=np.repeat(np.vstack(roots),4,axis=0)
    _,index=np.unique(np.vstack(edges).ravel(),return_inverse=True)
    n=np.bincount(index)
    vertices=np.column_stack([np.bincount(index,weights=w)/n for w in root.T])
    quad=index.reshape(-1,4)
    p,q,r,s=vertices[quad].transpose(1,0,2)
    flip=np.sum((p-r)**2,axis=1)>np.sum((q-s)**2,axis=1)
    quad[flip]=np.roll(quad[flip],1,axis=1)
    return vertices*step+origin,quad[:,[0,1,2,0,2,3]].reshape(-1,3)


def field(x,y,z):
    """A ridged crest above an undercut flank. The mouth and two
    smaller holes are subtraction volumes open on both sides."""
    # Uneven strata wrap continuously onto the hidden back.
    low=np.sin(4.54*x+3.3*y+1.14*z)
    wave=.018*np.sin(7.69*z-6.3*y+low)+.011*np.sin(12.98*x+5.36*z+6.*y)
    bedding=z-.136*x+.061*np.sin(2.778*x+2.139*y)+wave+.027*np.sin(7.*z+.72*x)
    grain=x-.192*z-.078*np.sin(4.17*z+2.59*y)+.058*low
    band=.5+.5*np.sin(bedding*37.25)
    edge=.5+.5*np.sin(grain*24.31-.937*y)
    p=x+.697*wave+.041*np.maximum(0.,x-1.718)
    q=y+.031*low+.012*np.cos(11.04*y+5.13*x-7.33*z)
    r=z+.021*np.sin(x*7.3+y*5.47)+.677*wave
    r=r+np.clip((z-2.17)*1.471,0.,1.)*(.126-.09*np.exp(-((x-1.42)*5.689)**2))
    def stone(a,b,h,w,d,t,angle=0.,power=2.):
        u=p-a
        v=q-b
        m=r-h
        C,S=cos(angle),sin(angle)
        s=np.abs((C*u+S*m)/w)**power+np.abs(v/d)**power+np.abs((C*m-S*u)/t)**power
        return (s**(1./power)-1.)*min(w,d,t)
    def merge(a,b,k):
        return np.minimum(a,b)-.25/k*np.maximum(0.,k-np.abs(a-b))**2
    def cut(a,b,k):
        return -merge(-a,b,k)
    # Hindquarters, folds in front of the tail and a squat support.
    f=stone(-.557,1.497,1.137,.953,.692,.683,.51,2.35)
    f=merge(f,stone(-1.246,1.266,.877,.659,.463,.303,1.219),.134)
    f=merge(f,stone(-1.319,1.076,.397,.393,.437,.204,.318,2.19),.127)
    f=merge(f,stone(-1.24,1.067,.132,.493,.431,.237,.144,2.8),.067)
    f=merge(f,stone(-.847,1.226,.133,.532,.582,.164,-.073),.054)
    f=merge(f,stone(-.536,1.124,.823,.656,.438,.357,-.88),.219)
    f=merge(f,stone(-.289,1.259,.481,.311,.436,.582,-.165,2.93),.119)
    f=merge(f,stone(-.272,1.561,1.604,.583,.432,.358,.637,2.2),.116)
    # Tilted shoulder, breast and underside. The narrow strut at the
    # right supports the elevated mass and meets the soil-capped base.
    f=merge(f,stone(.574,1.632,1.762,1.304,.811,.836,1.046,2.64),.183)
    f=merge(f,stone(.857,1.249,1.14,.887,.739,.603,.257,2.35),.171)
    f=merge(f,stone(.913,1.524,.77,.662,.743,.377,.216),.165)
    f=merge(f,stone(1.818,1.205,.544,.839,.569,.231,.653,2.28),.102)
    f=merge(f,stone(1.646,1.511,.23,.472,.535,.401,.239),.107)
    f=merge(f,stone(1.522,1.146,1.572,.959,.831,.412,.032,2.26),.156)
    # Crest, brows, snout and the light bridge around the mouth.
    f=merge(f,stone(1.289,1.374,2.342,.736,.84,.755,-.463,2.72),.159)
    f=merge(f,stone(1.533,1.237,2.854,1.018,.724,.263,-.112,2.44),.138)
    f=merge(f,stone(2.039,1.072,2.62,.508,.543,.275,-.196,2.78),.093)
    f=merge(f,stone(1.719,.99,2.143,.409,.621,.603,-.231,2.25),.119)
    f=merge(f,stone(2.18,1.12,1.81,.499,.596,.307,.395,2.37),.103)
    f=merge(f,stone(2.423,1.117,2.157,.175,.391,.505,-.111),.086)
    f=cut(f,stone(2.091,1.136,2.139,.184,1.401,.302,-.323,2.68),.063)
    f=cut(f,stone(.934-.081*(y-1.18),1.19,.964+.079*(y-1.18),
                      .118,1.586,.118,-.334),.077)
    f=cut(f,stone(.511,1.384,.555,.123,1.333,.222,-.118),.065)
    f=cut(f,stone(.043,1.257,.361,.211,1.263,.382,.218),.059)
    f=cut(f,stone(-.958,.708,.604,.329,.585,.064,-.403),.053)
    # Layering cuts more deeply on the snout, vertically at the crest,
    # and obliquely down the smaller ridges behind the shoulder.
    front=np.clip((x-.862)*1.26+(1.846-z)*.89,0.,1.)
    back=np.clip((.18-x)*1.4,0.,1.)
    flank=.5+.5*np.cos(21.1*(grain-.696*z)+2.98*y)
    fine=np.sin(31.2*x-16.*y+21.3*z)*np.sin(28.275*y+13.9*z)
    scale=.41+.59*np.maximum(front*(.79-.18*low),.78*back)
    return f+.0096*fine+scale*(.047*band**3*front+.058*edge**4*(1.-front)+.075*flank**3*back)-.012


def regularize(field,sigma=.92):
    from scipy.ndimage import binary_fill_holes,gaussian_filter,label
    # Checkerboard signs on a cell face would give a four-way edge.
    # Only relax the field on such faces, leaving openings intact.
    h=gaussian_filter(field,sigma)
    for i in range(9):
        inside=h<0
        edits=[]
        for axis in range(3):
            t=inside.transpose(np.roll(np.arange(3),-axis))
            a,b=t[:,:-1,:-1],t[:,1:,:-1]
            u,v=t[:,:-1,1:],t[:,1:,1:]
            d=(a==v)&(b==u)&(a!=b)
            indices=np.array(np.nonzero(d)).T
            if len(indices):
                f=np.insert(np.array([[0,0],[1,0],[0,1],[1,1]]),axis,0,axis=1)
                edits.append(np.roll(indices,axis,axis=1)[:,None,:]+f)
        if not edits:break
        q=np.unique(np.concatenate(edits).reshape(-1,3),axis=0)
        avg=gaussian_filter(h,.9+i*.17)
        h[tuple(q.T)]=avg[tuple(q.T)]
    # The observed holes communicate with the outside. Close sub-voxel
    # isolated bubbles and retain only connected mineral in this block.
    chunks,count=label(binary_fill_holes(h<0))
    if not count:raise ValueError("Empty rock")
    main=np.argmax(np.bincount(chunks.ravel())[1:])+1
    return np.maximum(np.abs(h),.00061)*np.where(chunks==main,-1.,1.)


def carve(points):
    # Shape the western saddle and curb the heavy brow, without
    # changing the vertical bearing faces under the stone.
    x,y,z=points.T
    def fade(v):return np.clip(v,0.,1.)**2*(3.-2.*np.clip(v,0.,1.))
    neck=.212*np.exp(-((x-.055)/.667)**2)+.062*np.exp(-((x-.688)/.564)**2)
    saddle=.087*np.exp(-((x+1.217)/.713)**2)
    top=z+(saddle-neck)*fade((z-1.227)/.727)
    head=-.065*np.exp(-((z-2.274)/.456)**2)-.167*np.exp(-((z-1.437)/.383)**2)
    point=.192*np.exp(-((z-.522)/.242)**2)
    tip=x+fade((x-1.44)/.802)*(head+point)
    return np.column_stack((tip,y,top))


def sculpt(p,step=.0341):
    base=(-2.144,-.32,-.468)
    tip=(3.1,3.01,3.708)
    grid=[np.arange(a,b,step,dtype=np.float32) for a,b in zip(base,tip)]
    values=field(*np.ix_(*grid))
    pts,tri=mesh(regularize(values),base,step)
    pts=carve(pts)
    p.add(pts.tolist(),tri.tolist(),"karst_stone")
    # Large contiguous mineral veins use neighbouring face colours.
    # Keep a single connected mesh with a single vertex table.
    from materials import MAT
    x,y,z=pts[tri].mean(1).T
    stain=z+.102*np.sin(5.91*x+y)-.195*np.cos(x*2.23+2.01*y)
    level=np.sin(9.812*stain+1.191*y+2.82*x)+.46*np.cos(18.41*z-3.24*x)
    shades=np.where(stain<.279,MAT["karst_base"],np.where(level<-.848,MAT["karst_band"],
                    np.where(level>1.,MAT["karst_light"],MAT["karst_stone"])))
    p.materials[-len(tri):]=shades.tolist()
