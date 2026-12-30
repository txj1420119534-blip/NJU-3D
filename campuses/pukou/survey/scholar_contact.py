"""Blender 4.5 Python. Check painted pieces and metal shells in world metres."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


class Link:
    def __init__(self,n):
        self.index=list(range(n))

    def root(self,k):
        v=self.index
        while k!=v[k]:
            v[k]=v[v[k]]
            k=v[k]
        return k

    def join(self,i,j):
        i,j=self.root(i),self.root(j)
        self.index[max(i,j)]=min(i,j)


class Patch:
    def __init__(self,name,v,f):
        self.name=name
        self.low,self.high=v.min(axis=0),v.max(axis=0)
        self.point=tuple(v[0])
        self.bvh=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=.000012)
        self.size=len(f)
        self.area=float(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],
             v[f[:,2]]-v[f[:,0]]),axis=1).min())
        if self.area<2.e-10:raise ValueError(("Sliver",name,self.area))
        a,b,c=(v-v.mean(0))[f].transpose(1,0,2)
        self.volume=float(np.sum(np.cross(a,b)*c)/6.)
        if self.volume<=0:raise ValueError(("Orientation",name,self.volume))

    def describe(self):
        return dict(piece=self.name,center=((self.low+self.high)*.5).round(5).tolist(),
                    span=(self.high-self.low).round(5).tolist(),triangles=self.size)


def split(v,f,name):
    root=Link(len(v))
    edges=Counter()
    for a,b,c in f.tolist():
        root.join(a,b)
        root.join(a,c)
        edges[(a,b)]+=1
        edges[(b,c)]+=1
        edges[(c,a)]+=1
    if any(n!=1 or edges[b,a]!=1 for (a,b),n in edges.items()):
        raise ValueError(("Unpaired edge",name))
    pages={}
    for i,k in enumerate(f[:,0]):
        pages.setdefault(root.root(k),[]).append(i)
    for j,ids in enumerate(pages.values()):
        ids=np.asarray(ids)
        uniq,t=np.unique(f[ids].ravel(),return_inverse=True)
        yield Patch(name+"."+str(j),v[uniq],t.reshape(-1,3))


def encloses(outer,inner):
    # Only called for two disjoint, closed boundaries. A nested piece may
    # be wholly embedded in another, such as an edge in a sleeve.
    if np.any(outer.low>inner.low) or np.any(outer.high<inner.high):return False
    point,normal,_,_=outer.bvh.find_nearest(inner.point)
    return normal.dot(point)-normal.dot(inner.point)>0.


def inspect(model):
    scene=json.loads((model/"scene.json").read_bytes())
    patches=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for part in scene["parts"]:
            if part["group"]!="scholar":continue
            if part["instances"]:raise ValueError("Statue is modelled directly in world coordinates")
            k=part["key"]
            patches+=list(split(src[k+"v"].astype(float),src[k+"f"],part["name"][8:]))
    if len(patches)<80:raise ValueError("Incomplete statue")
    links=Link(len(patches))
    anchor=next(i for i,p in enumerate(patches) if p.name=="plinth.0")
    low=np.asarray([p.low for p in patches])
    high=np.asarray([p.high for p in patches])
    for i,p in enumerate(patches):
        cand=np.flatnonzero(np.all(low[:i]<=p.high+.00003,axis=1)&
                             np.all(high[:i]>=p.low-.00003,axis=1))
        for j in cand:
            if links.root(i)==links.root(j):continue
            q=patches[j]
            if p.bvh.overlap(q.bvh) or encloses(p,q) or encloses(q,p):links.join(i,j)
    loose=[p.describe() for i,p in enumerate(patches) if links.root(i)!=links.root(anchor)]
    return dict(blender=bpy.app.version_string,shells=len(patches),
                triangles=sum(p.size for p in patches),isolated=loose,
                sha256=hashlib.sha256((model/"meshes.npz").read_bytes()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("out",type=Path)
    a=parser.parse_args()
    result=inspect(a.model)
    with a.out.open("x") as fp:json.dump(result,fp,indent=2)
    print(result["shells"],result["triangles"],len(result["isolated"]))
    if result["isolated"]:raise ValueError("Detached shells")
