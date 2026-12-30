"""Intersect the loaded bicycle track with the evaluated road, in metres.
Coordinates are in the surveyed stage. Heights and layer names come from
triangles in survey.geo and survey.parts.json, not a hard-coded z shift.
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from travelling6 import digest

PREFIX='gulou_way_surface_'


class Bearing:
    def __init__(self,stage,points):
        s=Stage(stage)
        lo,hi=points.min(axis=0)-.54,points.max(axis=0)+.54
        self.labels=[]
        blocks=[];ids=[]
        for i,(_,key,idx) in enumerate(s.objects):
            if key!='gulou_terrain_site_02' and not key.startswith(PREFIX):continue
            xyz,f,m=s.geo[idx]
            a=s.instances[i]
            w=(xyz@a[:,:3].T+a[:,3])[f]
            use=w[(w.min(axis=1)<=hi).all(axis=1)&(w.max(axis=1)>=lo).all(axis=1)]
            if not len(use):continue
            ids.extend([len(self.labels)]*len(use))
            blocks.append(use)
            self.labels.append(key.removeprefix(PREFIX))
        if len(set(self.labels))!=len(self.labels) or 'asphalt' not in self.labels:
            raise ValueError('Unexpected road assembly')
        t=np.concatenate(blocks)
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        valid=abs(n[:,2])>1e-10
        self.tris=t[valid]
        self.base=np.array(ids)[valid]
        self.lo=self.tris.min(axis=1)[:,:2]-.000001
        self.hi=self.tris.max(axis=1)[:,:2]+.000001
        n=n[valid]*np.sign(n[valid,2:3])
        self.up=n/np.linalg.norm(n,axis=1)[:,None]
        self.inv=np.linalg.inv((self.tris[:,1:,:2]-self.tris[:,:1,:2]).transpose(0,2,1))

    def query(self,xy):
        # Split flat batches to bound memory on long routes. Include both
        # triangles along a seam, and choose the highest supporting plane.
        z=[];norm=[]
        for a in range(0,len(xy),384):
            q=xy[a:a+384]
            j,k=np.nonzero((q[:,None,0]>=self.lo[:,0])&(q[:,None,1]>=self.lo[:,1])&
                           (q[:,None,0]<=self.hi[:,0])&(q[:,None,1]<=self.hi[:,1]))
            ab=np.einsum('nij,nj->ni',self.inv[k],q[j]-self.tris[k,0,:2])
            weights=np.column_stack((1.-ab.sum(axis=1),ab))
            mask=weights.min(axis=1)>=-1e-6
            j,k,weights=j[mask],k[mask],weights[mask]
            levels=np.einsum('ij,ij->i',weights,self.tris[k,:,2])
            order=np.lexsort((-levels,j))
            unique,first=np.unique(j[order],return_index=True)
            if not np.array_equal(unique,np.arange(len(q))):raise ValueError('No support')
            chosen=order[first]
            ix=k[chosen]
            bad=self.base[ix]!=self.labels.index('asphalt')
            if bad.any():
                failure=np.flatnonzero(bad)[0]
                raise ValueError(('Unexpected riding layer',a+failure,self.labels[self.base[ix[failure]]]))
            z.append(levels[chosen])
            norm.append(self.up[ix])
        return np.concatenate(z),np.concatenate(norm)


def finish(stage,points,direction,preload_mm):
    if not 0<=preload_mm<=3:raise ValueError('Check the nominal deflection')
    base=np.concatenate(points)
    deck=Bearing(stage,base)
    surface,normal=deck.query(base[:,:2])
    change=surface-base[:,2]
    # This alignment is for a constant thickness resurfacing. Do not
    # introduce a jump in the rider or silently pass a new speed bump.
    if change.min()<0 or change.max()>.05 or np.ptp(change)>.0001:
        raise ValueError(('Uneven wearing course',change.min(),change.max()))
    tangent=np.tile(direction,(len(points),1))
    side=np.stack((-tangent[:,1],tangent[:,0]),axis=1)
    for along in (-.066,0.,.066):
        for across in (-.021,.021):
            deck.query(base[:,:2]+along*tangent+across*side)
    delta=round(float(np.median(change)),6)-preload_mm*.001
    actual=base.copy()
    actual[:,2]=surface
    lifted=base.copy()
    lifted[:,2]+=delta
    proof=dict(geometry=digest(stage/'survey.geo'),index=digest(stage/'survey.parts.json'),
               source='gulou_way_surface_asphalt',centres=len(base),clearance_probes=6*len(base),
               minimum_up=float(normal[:,2].min()),preload_mm=preload_mm,shift_mm=1000*delta,
               surface_mm=[1000*float(change.min()),1000*float(change.max())],
               residual_mm=1000*float(np.max(abs(change-delta-preload_mm*.001))))
    return list(np.split(lifted,2)),np.split(actual,2),proof
