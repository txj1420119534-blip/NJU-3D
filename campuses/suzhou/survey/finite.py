"""Finite segment tests in the shared grid, evaluated in double precision.

Build for a *set* of points including both ends of all tested segments.
Reject only parts, instances, faces or tree nodes whose bounding boxes
miss the search volume. No texture, crop, contact proxy or raster input.
"""
from math import cos,sin

import numpy as np


def bounds(v,poses):
    centre=(v.max(0).astype(float)+v.min(0))*.5
    radius=np.maximum(v.max(0)-centre,centre-v.min(0))
    x,y,z,a,s=poses.T.astype(float)
    c=np.cos(a)*s
    d=np.sin(a)*s
    pos=np.column_stack((x+c*centre[0]-d*centre[1],y+d*centre[0]+c*centre[1],z+s*centre[2]))
    extent=np.column_stack((abs(c)*radius[0]+abs(d)*radius[1],
                            abs(d)*radius[0]+abs(c)*radius[1],s*radius[2]))
    if not np.all(s>0):raise ValueError('invalid instance scale')
    return pos-extent,pos+extent


def transform(v,t):
    x,y,z,a,s=map(float,t)
    return (v.astype(float)*s)@np.array([[cos(a),sin(a),0.],[-sin(a),cos(a),0.],[0.,0.,1.]])+[x,y,z]


def chunks(data,get,low,high,allow_clear):
    opaque=np.array([m[3]!='clear' or not allow_clear for m in data['materials']])
    for index,p in enumerate(data['parts']):
        v,f,m,t=get(p['key'])
        lo,hi=bounds(v,t)
        poses=np.flatnonzero(((hi>=low)&(lo<=high)).all(axis=1))
        if not len(poses):continue
        keep=np.flatnonzero(opaque[m])
        if not len(keep):continue
        for i in poses:
            world=transform(v,t[i])
            for start in range(0,len(keep),65536):
                ids=keep[start:start+65536]
                faces=world[f[ids]]
                select=((faces.max(1)>=low)&(faces.min(1)<=high)).all(1)
                if not np.any(select):continue
                used=ids[select]
                second=used[f[used,2]!=f[used,3]]
                for j,idx,tri in ((0,used,(0,1,2)),(1,second,(0,2,3))):
                    if not len(idx):continue
                    labels=np.empty((len(idx),5),dtype=np.int32)
                    labels[:,0]=index
                    labels[:,1]=i
                    labels[:,2]=idx
                    labels[:,3]=j
                    labels[:,4]=m[idx]
                    yield world[f[idx][:,tri]],labels


class SegmentTree:
    def __init__(self,data,get,endpoints,allow_clear=True):
        p=np.asarray(endpoints,float)
        if not np.isfinite(p).all():raise ValueError('non-finite endpoints')
        self.low=p.min(0)-.012
        self.high=p.max(0)+.012
        raw=list(chunks(data,get,self.low,self.high,allow_clear))
        self.data=data
        self.points=np.vstack([c[0] for c in raw])
        self.labels=np.vstack([c[1] for c in raw])
        lo=self.points.min(1)
        hi=self.points.max(1)
        centres=(lo+hi)/2
        boxes=[]
        leaves=[]
        def split(ids):
            a=lo[ids].min(0)
            b=hi[ids].max(0)
            if len(ids)>160:
                axis=np.ptp(centres[ids],axis=0).argmax()
                mid=len(ids)//2
                seq=ids[centres[ids,axis].argpartition(mid)]
                split(seq[:mid])
                split(seq[mid:])
            else:
                boxes.append([a,b])
                leaves.append(ids)
        split(np.arange(len(self.labels)))
        bb=np.array(boxes)
        self.a=bb[:,0]-.0000001
        self.b=bb[:,1]+.0000001
        self.leaves=leaves

    def cast(self,eye,target,extra=.001):
        eye=np.asarray(eye,float)
        delta=np.asarray(target,float)-eye
        length=float(np.linalg.norm(delta))
        if not length>.001 or not 0<=extra<=.01:raise ValueError('ray length')
        d=delta/length
        if np.any(np.minimum(eye,target)<self.low) or np.any(np.maximum(eye,target)>self.high):
            raise ValueError('outside volume')
        inv=1/np.where(abs(d)>1.e-14,d,1.e-14)
        start=(self.a-eye)*inv
        end=(self.b-eye)*inv
        take=np.flatnonzero(np.maximum(np.minimum(start,end).max(1),.00001)<=
                            np.minimum(np.maximum(start,end).min(1),length+extra))
        if not len(take):return None
        idx=np.concatenate([self.leaves[i] for i in take])
        a,b,c=self.points[idx].transpose(1,0,2)
        e,f=b-a,c-a
        q=np.cross(d,f)
        det=np.einsum('ij,ij->i',q,e)
        inv=1/np.where(abs(det)>1.e-13,det,np.nan)
        rel=eye-a
        cross=np.cross(rel,e)
        u=np.einsum('ij,ij->i',rel,q)*inv
        v=(cross@d)*inv
        distance=np.einsum('ij,ij->i',cross,f)*inv
        ok=(u>=-1.e-9)&(v>=-1.e-9)&(u+v<=1.000000001)&(distance>.00001)&(distance<=length+extra)
        if not np.any(ok):return None
        k=np.where(ok,distance,np.inf).argmin()
        item,pose,face,triangle,m=map(int,self.labels[idx[k]])
        return dict(key=self.data['parts'][item]['key'],instance=pose,face=face,triangle=triangle,
                    material=self.data['materials'][m][0],ahead_m=length-float(distance[k]))
