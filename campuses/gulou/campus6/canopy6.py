"""Draw-call-friendly arboreal models fitted to VI, in local metres.

A group of connected solids is fitted to the leaf positions, independently
for each shared botanical model. No sprites. Branches stay below each crown.
"""
import numpy as np
from scipy.spatial import ConvexHull,cKDTree,QhullError


def kind(name):
    if name.startswith('gulou_urban_crown_'):return 'skyline'
    if name.startswith(('gulou_veg_grove5_tree_','gulou_veg_court6_tree_')):return 'tree'
    if name.startswith('gulou_veg_') and ('_hedge_' in name or name.endswith('_mondo') or '_azalea' in name):
        return 'bed'
    return ''


def partition(p,n):
    # Split along the longest weighted dimension. A short Lloyd relaxation
    # follows. Bounding hulls overlap at the junction of a pair of lobes.
    parts=[np.arange(len(p))]
    while len(parts)<n:
        j=max(range(len(parts)),key=lambda i:len(parts[i])*np.ptp(p[parts[i]],axis=0).max())
        a=parts.pop(j)
        d=p[a].std(0).argmax()
        order=a[np.argpartition(p[a,d],len(a)//2)]
        parts.extend((order[:len(a)//2],order[len(a)//2:]))
    for _ in range(2):
        centres=np.array([p[a].mean(0) for a in parts])
        indices=cKDTree(centres).query(p)[1]
        # Co-located leaves on opposite sides of a card can produce identical
        # centres. Merge empty cells and never normalise by a zero count.
        parts=[np.flatnonzero(indices==i) for i in np.unique(indices)]
    return parts


def fitted(p,t,slot,mode,colour,name,index,fine=False):
    habit=kind(name)
    tree=habit=='tree'
    hedge=habit=='bed'
    if not habit:raise ValueError(name)
    rng=np.random.default_rng(19360213+index)
    use=(mode[slot]==1)|(mode[slot]==18)
    if not use.any():use=np.ones(len(t),bool)
    pick=np.flatnonzero(use)
    if not len(pick):raise ValueError('Empty tree '+name)
    if len(pick)>10000:pick=rng.choice(pick,10000,replace=False)
    leaves=p[t[pick]].mean(1).astype(float)
    paint=slot[pick]
    tones=np.unique(paint)
    tones=tones[np.argsort(colour[tones]@[.22,.7,.08])]
    branch=next((int(j) for j in np.unique(slot[~use]) if mode[j] in (22,17)),int(slot[0]))
    base=p.min(0).astype(float)
    top=p.max(0).astype(float)
    h=top[2]-base[2]
    n=(13 if h<13.8 else 21) if tree else (4 if hedge and h>.36 else 1)
    if fine and tree:n=round(n*2.72)
    if habit=='skyline' and fine:n=2
    n=min(n,max(1,len(leaves)//20))
    groups=partition(leaves,n)
    n=len(groups)
    v=[];f=[];a=[]
    def add(q,tri,tints):
        f.extend((np.asarray(tri)+len(v)).tolist())
        v.extend(q)
        a.extend(np.broadcast_to(tints,len(tri)))
    def tube(start,stop,r,tip,mat,sides=5):
        axis=np.array(stop)-np.array(start)
        z=np.linalg.norm(axis)
        if z<.017:return
        axis/=z
        u=np.cross(axis,[0,1,0] if abs(axis[1])<.7 else [1,0,0])
        u/=np.linalg.norm(u)
        w=np.cross(axis,u)
        angles=2*np.pi*np.arange(sides)[:,None]/sides
        ring=np.cos(angles)*u+np.sin(angles)*w
        tri=[]
        for i in range(sides):
            j=(i+1)%sides
            tri.extend([(i,j,j+sides),(i,j+sides,i+sides)])
        add(np.vstack((start+r*ring,stop+tip*ring)),tri,mat)
    def crown(a,count):
        centre=np.median(leaves[a],axis=0)
        delta=leaves[a]-centre
        extent=np.maximum(np.quantile(np.abs(delta),.89,axis=0),.022)
        phi=np.arange(count)*2.39996323+rng.uniform(0,2*np.pi)
        z=1.-(np.arange(count)+.5)*2./count
        cap=np.sqrt(1-z*z)
        rays=np.stack([cap*np.cos(phi),cap*np.sin(phi),z],axis=1)
        probes=delta/extent
        reach=np.maximum(.55,np.quantile(probes@rays.T,.986,axis=0))
        # Retain the original skirt and top. Restrict growth beyond the
        # surveyed crown envelope and perturb cap radii for a broken edge.
        q=centre+extent*rays*reach[:,None]*rng.uniform(.978,1.236,(count,1))
        q=np.minimum(top,np.maximum(base,q))
        try: hull=ConvexHull(q)
        except QhullError:return
        tri=hull.simplices.copy()
        l,m,r=q[tri].transpose(1,0,2)
        face=np.cross(m-l,r-l)
        backwards=np.sum(face*hull.equations[:,:3],axis=1)<0
        tri[backwards]=tri[backwards,::-1]
        # Project original palette rather than assigning the colour of one
        # species to another. The undersides are usually a little darker.
        shade=((hull.equations[:,2]+1)*.5)*.38
        weights=np.array([(paint[a]==j).mean() for j in tones])
        tint=rng.choice(len(tones),p=weights/weights.sum())
        tint=np.rint((tint*.68+(.064+shade+.073*rng.normal(size=len(tri)))*(len(tones)-1)))
        keys=tones[np.clip(tint.astype(int),0,len(tones)-1)]
        add(q,tri,keys)
    if not hedge:
        woody=p[np.unique(t[~use])] if np.any(~use) else p[:0]
        low=woody[(woody[:,2]<base[2]+h*.23)] if len(woody) else woody
        centre=np.median(low[:,:2],0) if len(low) else np.zeros(2)
        radius=np.median(np.linalg.norm(low[:,:2]-centre,axis=1)) if len(low) else .018*h
        radius=np.clip(radius,.011*h,.039*h)
        bottom=np.r_[centre,base[2]]
        mid=np.r_[centre+(leaves.mean(0)[:2]-centre)*.15,base[2]+.29*h]
        high=np.r_[leaves.mean(0)[:2],base[2]+.65*h]
        tube(bottom,mid,radius*1.19,radius,branch,8 if tree else 4)
        tube(mid,high,radius,radius*.42,branch,7 if tree else 4)
        if tree:
            for j in range(min(6 if not fine else 12,n)):
                vtx=leaves[groups[j]].mean(0)
                split=mid+(high-mid)*(.7*j/n)
                joint=(split+vtx)*.5+[0,0,-.04*h]
                tube(split,joint,.54*radius,.31*radius,branch,5 if fine else 4)
                tube(joint,vtx,.31*radius,.09*radius,branch,4 if fine else 3)
    for ids in groups:crown(ids,(27 if fine else 15) if tree else (16 if hedge else 13))
    q=np.asarray(v,dtype='f')
    tri=np.asarray(f,dtype='<u4')
    tags=np.asarray(a,dtype='<u4')
    if not len(q) or len(tags)!=len(tri) or not np.isfinite(q).all():
        raise ValueError('Malformed botanical model '+name)
    return q,tri,tags
