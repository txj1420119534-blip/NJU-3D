"""Closed, rolling 42 mm city tyre for the close dolly. Dimensions in mm.
Retain the hub, spokes, wheel radius and original frame joint conventions.
"""
import numpy as np
from profile6 import rgb


def casing(back):
    # Half of a symmetric section. A continuous crown, two drainage
    # channels on each shoulder, a fine bead and an inset reflector.
    table=np.array([(0,0),(7,0),(14,.09),(16,.21),(17,1.11),(20,1.19),(21,.32),
                    (23,.06),(31,.03),(36,.13),(37,1.16),(40,1.14),(41,.21),
                    (45,.09),(51,.08),(57,.01),(60,.04),(64,.19),(66,.03),
                    (70,.03),(72,.27),(74,.27),(77,.03),(81,.11),(86,.07),
                    (87,.22),(92,.22),(93,.06),(96,.08),(99,.31),(102,.07),
                    (107,.12),(114,.09),(124,0),(136,0),(148,0),(164,0),(180,0)])
    section=np.concatenate((table,table[-2:0:-1]*[-1.,1.]))
    p,recess=section.T
    phi=np.deg2rad(p)[None,:]
    arc=240
    a=np.arange(arc)[:,None]
    # Stagger the two shoulders. A shallow swept cut tapers out
    # before the rolling line so the centre has no polygonal bumps.
    t=2*np.pi*a/arc
    u=np.clip((abs(p)-6)/46,0.,1.)
    inside=np.minimum(1.,np.maximum(0.,(60.-abs(p))*.11))
    theta=t+.028*np.sin(u*np.pi*.5)*inside
    groove=(a+np.where(p>0,0,2))%5==0
    grooves=.92*groove*inside*u
    wall=21.-recess-grooves
    radius=310.+wall*np.cos(phi)
    vertices=np.stack((radius*np.cos(theta)+(-535 if back else 535),
                       wall*np.sin(phi),
                       331.+radius*np.sin(theta)),axis=-1)
    points=vertices.reshape(-1,3)*.001
    order=np.arange(len(points)).reshape(vertices.shape[:2])
    b=np.roll(order,-1,axis=1)
    c=np.roll(b,-1,axis=0)
    d=np.roll(order,-1,axis=0)
    faces=np.stack((order,b,c,order,c,d),axis=2).reshape(-1,3)
    # A small palette remains stable on transfer to a real-time engine.
    stripe=(abs(p)+np.roll(abs(p),-1))*.5
    deep=(recess+np.roll(recess,-1))>.94
    ink=np.where(stripe<57,0,1)+np.zeros_like(a)
    ink=np.where((stripe<54)&(groove|np.roll(groove,-1,axis=0)),2,ink)
    ink[:,deep]=3
    ink[:,(stripe>72)&(stripe<74)]=4
    ink[:,(stripe>87)&(stripe<92)]=5
    ink[:,(stripe>97)&(stripe<102)]=4
    ink[:,stripe>110]=6
    colors=np.array([rgb(q) for q in ('2d2d2b','272829','242526','18191b','3d3b38','968e72','202122')])
    dye=colors[np.repeat(ink.ravel(),2)]
    cross=np.cross(points[faces[:,1]]-points[faces[:,0]],points[faces[:,2]]-points[faces[:,0]])
    # Signed volume and incidence check. Every edge must have one
    # neighbour in the opposite direction, including the centre seam.
    i,j=faces.ravel(),np.roll(faces,-1,axis=1).ravel()
    if (not np.array_equal(np.sort(i*len(points)+j),np.sort(j*len(points)+i))
        or np.einsum('ij,ij->',points[faces[:,0]],cross)<=0
        or np.linalg.norm(cross,axis=1).min()<=1e-9):
        raise ValueError('Tyre winding')
    return points,faces,dye


def replace(v,f,c,back):
    hub=np.array([-.535 if back else .535,0,.331])
    q=v[:720]-hub
    rho=np.linalg.norm(q[:,[0,2]],axis=1)
    tube=np.hypot(rho-.31,q[:,1])
    original=f<720
    remove=original.all(axis=1)
    if (remove.sum()!=1440 or np.any(remove!=original.any(axis=1))
        or np.max(abs(tube-.021))>.000001 or np.unique(c[remove],axis=0).shape!=(1,3)):
        raise ValueError('Unrecognised 60 × 12 source ring')
    points,faces,dye=casing(back)
    keep=~remove
    return (np.concatenate((points,v[720:])),np.concatenate((faces,f[keep]-720+len(points))),
            np.concatenate((dye,c[keep])))
