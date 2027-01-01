"""Recess every retaining pin behind the local tangent of its bowed sheet."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from veil_track import panels,require

KEY='west_veil'


def pieces(data,streams):
    points,_,addresses,part=panels(data,streams)
    v,f,m,t=streams(part)
    solids=v.reshape(-1,8,3)
    by_vertex={tuple(box[4]):i for i,box in enumerate(solids)}
    rows=np.array([by_vertex[tuple(face[0])] for face in points])
    require(np.array_equal(solids[rows,4:],points) and len(set(rows))==1674 and
            np.all((rows[1:]-rows[:-1])>=4),'unique front face')
    pins=solids[rows+1].astype('f8')
    require(np.allclose(pins.mean(1)-points.mean(1),[-.067,0,0],atol=.00001,rtol=0),
            'plate to pin centres')
    return (v,f,m,t),points,addresses,pins,rows+1


def clearance(points,pins):
    # A panel need not be planar. Test both splits in the local yz projection.
    # For a convex box the worst distance to any plane is at a corner.
    gaps=[]
    signed=[]
    inside=[]
    for ix in [(0,1,2),(0,2,3),(0,1,3),(1,2,3)]:
        a,b,c=points[:,ix].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        require(n[:,0].min()>.03,'outward face')
        delta=pins-a[:,None]
        u=np.einsum('abc,ac->ab',delta,n)
        gaps.append(u/n[:,None,0])
        signed.append(u/np.linalg.norm(n,axis=1)[:,None])
        basis=np.stack((b-a,c-a),axis=-1)[:,1:]
        ab=np.einsum('nij,nkj->nki',np.linalg.inv(basis),delta[:,:,1:])
        weights=np.dstack([ab,1.-ab.sum(2)])
        inside.append(weights.min(2)>=-1.e-9)
    g=np.array(gaps)
    h=np.array(signed)
    masks=np.array(inside)
    splits=[]
    for i in (0,2):
        ok=masks[i:i+2]
        require(ok.any(0).all(),'pin outside the sheet')
        x=np.where(ok,g[i:i+2],-np.inf).max(0)
        y=np.where(ok,h[i:i+2],-np.inf).max(0)
        splits.append(dict(pins=int((x.max(1)>0.).sum()),corners=int((x>0).sum()),
                           max_x_mm=round(float(x.max()*1000),4),
                           max_normal_mm=round(float(y.max()*1000),4)))
    return dict(splits=splits,max_plane_mm=round(float(g.max()*1000),4),
                max_signed_mm=round(float(h.max()*1000),4),
                deepest_front_mm=round(float(g.max(2).min()*1000),4))


def shift(points,pins):
    edges=points-np.roll(points,1,axis=1)
    n=np.cross(edges,np.roll(edges,-1,axis=1)).mean(1)
    require(n[:,0].min()>.03,'local tangent')
    yz=pins[:,:,1:]-pins.mean(1)[:,None,1:]
    dx=-np.einsum('abc,ac->ab',yz,n[:,1:])/n[:,None,0]
    result=pins.copy()
    result[...,0]+=dx
    return result.astype('<f4')


def validate(before,points,pins,ids,row):
    v,f,m,t=before
    updated=row[0].reshape(-1,8,3)
    old=v.reshape(-1,8,3)
    other=np.ones(len(old),bool)
    other[ids]=False
    require(old.shape==updated.shape and np.array_equal(updated[other],old[other]) and
            all(np.array_equal(a,b) for a,b in zip(row[1:],(f,m,t),strict=True)) and
            np.array_equal(updated[:,:,1:],old[:,:,1:]),'only local x on the pins')
    fixed=updated[ids].astype('f8')
    require(np.array_equal(fixed,shift(points,pins)),'tangent or location')
    require(np.max(np.abs(fixed.mean(1)-pins.mean(1)))<.00001,'axis moved')
    # Keep each local x edge unchanged. The transformation is a shear of
    # determinant one. The front is inside a nominal 35 mm panel, rear clear.
    require(np.max(np.abs((fixed[:,[1,2,5,6],0]-fixed[:,[0,3,4,7],0])-.117))<.00002,
            'pin length')
    before_gaps=clearance(points,pins)
    after_gaps=clearance(points,fixed)
    require(all(s['pins']==414 and s['corners']==670 for s in before_gaps['splits']) and
            all(s['pins']==s['corners']==0 for s in after_gaps['splits']) and
            after_gaps['max_plane_mm']< -5 and after_gaps['deepest_front_mm']> -11,
            'crossing or insufficient cover')
    require(np.allclose(row[0].min(0),v.min(0),rtol=0,atol=0) and
            np.allclose(row[0].max(0),v.max(0),rtol=0,atol=0),'part bounds')
    return dict(pins=len(ids),before=before_gaps,after=after_gaps,
                moved_vertices=int((fixed[:,:,0]!=pins[:,:,0]).sum()),
                max_x_change_mm=round(float(np.max(abs(fixed-pins))*1000),4))


def build(data,streams):
    before,points,_,pins,ids=pieces(data,streams)
    v,f,m,t=before
    result=v.copy()
    result.reshape(-1,8,3)[ids]=shift(points,pins)
    row=(result,f,m,t)
    return row,validate(before,points,pins,ids,row)
