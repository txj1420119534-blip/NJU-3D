"""Front triangle and underside plate for the close blue city bicycle.

For each new triangle, bound its nearest approach to the front axle in
the XZ section. Take the support line normal to its centroid. The whole
triangle lies beyond the least projected corner. This is conservative for
the cylinder swept by the tyre, regardless of the steering-side offset Y.
All dimensions in this drawing are mm.
"""
import numpy as np
from profile6 import Skin

PAINT='3468a7'
AXLE=np.array([535.,331.])
TYRE=331.
FENDER=363.4
PLANS=[(10,(-94,294),(145,329)),(10,(145,329),(221,375)),(10,(221,375),(424,774)),
       (8,(-144,478),(132,421)),(8,(132,421),(226,463)),(8,(226,463),(409,790)),
       (4,(82,237.5),(82,296.5))]


def sweep(v,t):
    p=v[t][:,:,[0,2]]-AXLE
    center=p.mean(axis=1)
    axis=center/np.linalg.norm(center,axis=1)[:,None]
    support=np.sum(p*axis[:,None,:],axis=-1).min()
    return round(float(support),3)


def rail(nodes,steps):
    p=np.array(nodes,dtype=float)
    if len(nodes)%3!=1:raise ValueError('Cubic segments')
    w=np.arange(steps)[:,None]/steps
    basis=np.hstack(((1-w)**3,3*w*(1-w)**2,3*w*w*(1-w),w**3))
    points=np.concatenate([basis@p[i:i+4] for i in range(0,len(nodes)-1,3)]+[p[-1:]])
    return np.insert(points,1,0,axis=1)


def draw():
    g=Skin()
    lower=rail([(-94,294),(-46,301),(38,312),(81,320),
                (114,326),(116,340),(125,394),
                (157,586),(244,638),(424,774)],24)
    upper=rail([(-149,478),(-116,471),(-10,449),(27,452),
                (92,457),(98,537),(174,612),
                (230,667),(319,738),(416,796)],20)
    # The stepped lower tube rolls up around the front mudguard. Fillets
    # live on the fixed frame. Neither dropouts nor fork crown move.
    g.line(lower,np.linspace(31.7,29.8,len(lower)),PAINT,32)
    g.line(upper,15.35,PAINT,24)
    g.oval((-94,0,294),(33,31,33),PAINT,n=26)
    g.oval((-149,0,478),(18,18,18),PAINT,n=22)
    # Radiused guard tilted along the tube. Conceal the back edge under
    # the bracket without entering the chain plane (63 mm to the right).
    def at(x,y,z):
        return np.array([x*.99034-z*.13868+18.,y,281.+x*.13868+z*.99034])
    def boxrail(w,h,edge,b):
        a=np.arange(32)*np.pi/16
        ring=np.stack([at(b,(w-edge)*np.sign(np.cos(u+.001))+edge*np.cos(u),
                           (h-edge)*np.sign(np.sin(u+.001))+edge*np.sin(u))
                       for u in a])
        return ring
    row=(-103,-97,-89,89,97,103)
    mesh=np.stack([boxrail(41.5-r,21.2-r,10.-min(r,8),b)
                   for b,r in zip(row,[9.,2.,0.,0.,2.,9.])])
    first=np.broadcast_to(mesh[0].mean(0),mesh[0].shape).copy()
    last=np.broadcast_to(mesh[-1].mean(0),mesh[-1].shape).copy()
    g.patch(np.concatenate((first[None],mesh,last[None])),'3e464c',True)
    for side in (-1,1):
        for height in (-8.,-2.,4.):
            p=[at(x,side*41.15,height) for x in (-70.,69.)]
            g.line(p,1.52,'687076',10)
            for x in p:g.oval(x,(1.52,)*3,'687076',n=8)
        for x in [-82.,82.]:
            g.oval(at(x,side*41.2,-2.),(3.85,1.55,3.85),'b4b7b5',n=16)
    verts,panels,dye=g.result()
    clearance=sweep(verts*1000,panels)
    if clearance<FENDER+9:raise ValueError(('Front triangle insufficient',clearance))
    return verts,panels,dye,clearance


def build(v,t,c):
    if (v.shape,t.shape)!=((3213,3),(5350,3)):raise ValueError('Use the blue step-through frame')
    begin=at=1588
    for n,a,b in PLANS:
        row=v[at:at+2*n]*1000
        centroids=row.reshape(2,n,3).mean(axis=1)
        if np.max(abs(centroids-[[a[0],0,a[1]],[b[0],0,b[1]]]))>.0001:
            raise ValueError(('Earlier frame revision',at,centroids))
        at+=n*2
    changed=(t>=begin)&(t<at)
    mask=changed.all(1)
    if np.any(mask!=changed.any(1)) or mask.sum()!=204:raise ValueError('Linked panels')
    new,faces,colors,least=draw()
    keep=np.r_[0:begin,at:len(v)]
    remap=np.zeros(len(v),int)
    remap[keep]=np.arange(len(keep))
    note=dict(replaced=int(mask.sum()),fitted=len(faces),clearance_radius_mm=least,
              tyre_mm=round(least-TYRE,3),mudguard_mm=round(least-FENDER,3))
    return (np.vstack((v[keep],new)),np.vstack((remap[t[~mask]],faces+len(keep))),
            np.vstack((c[~mask],colors)),note)
