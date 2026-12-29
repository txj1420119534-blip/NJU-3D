"""Read the approved frame-1 geometry without loading the .blend again.
World coordinates remain East, North, Up (metres). Read-only views.
"""
from pathlib import Path
import json
import numpy as np


class Stage:
    def __init__(self,src):
        self.src=Path(src)
        self.info=json.loads((self.src/'survey.parts.json').read_text())
        self.parts=self.info['meshes']
        self.objects=self.info['instances']
        self.palette=self.info['materials']
        self.raw=np.memmap(self.src/'survey.geo',mode='r',dtype=np.uint8)
        self.pos=0
        nm,n=self._at('<u4',2)
        if nm!=len(self.parts) or n!=len(self.objects):raise ValueError('Stage tables')
        self.geo=[]
        for m in self.parts:
            nv,nt,wind=self._at('<u4',3)
            if (nv,nt,wind)!=(m['vertices'],m['faces'],m['wind']):
                raise ValueError(m['name'])
            self.geo.append((self._at('<f4',nv,3),self._at('<u4',nt,3),self._at('<u4',nt)))
        a=self._at('<f4',n,22)
        self.ids=a[:,0].view('<u4').astype(int)
        if not np.array_equal(self.ids,[x[-1] for x in self.objects]):
            raise ValueError('Bad stage order')
        self.instances=a[:,1:13].reshape(-1,3,4).astype(float)
        self.inv_t=a[:,13:22].reshape(-1,3,3).astype(float)
        self.users=[np.nonzero(self.ids==i)[0] for i in range(nm)]
        k=int(self._at('<u4',1)[0])
        mats=self._at('<f4',k,4)
        self.rgb=mats[:,:3]
        self.mode=mats[:,3].view('<u4').astype(int)
        if (k!=len(self.palette) or not np.array_equal(self.mode,[p['mode'] for p in self.palette])
            or not np.allclose(self.rgb,[p['rgb'] for p in self.palette])
            or self.pos!=len(self.raw)):raise ValueError('End of stage')
        if not np.all(np.isfinite(self.instances)):raise ValueError('NaN in transforms')

    def _at(self,fmt,*shape):
        ar=np.ndarray(shape,buffer=self.raw,dtype=fmt,offset=self.pos)
        self.pos+=ar.nbytes
        return ar

    def bounds(self):
        # Conservative world AABBs for culling, including rotated instances.
        lo,hi=(np.array([reduce(p,axis=0) for p,t,f in self.geo])[self.ids] for reduce in (np.min,np.max))
        centre=(lo+hi)*.5
        extent=(hi-lo)*.5
        a=self.instances[:,:,:3]
        c=np.einsum('ijk,ik->ij',a,centre)+self.instances[:,:,3]
        half=np.einsum('ijk,ik->ij',np.abs(a),extent)
        return c-half,c+half

    def inspect(self):
        from collections import Counter
        m=self.instances[:,:,:3]
        s=np.linalg.norm(m,axis=1)
        q=m/np.maximum(1.e-10,s[:,None,:])
        shear=np.max(abs(q.transpose(0,2,1)@q-np.eye(3)),axis=(1,2))
        parts=Counter()
        for i,r in enumerate(self.parts):
            total=len(self.users[i])*int(r['faces'])
            parts[(i,r['name'][:47])]=total
        print('assets',len(self.parts),'draws',len(m),'palette',len(self.palette),'world triangles',sum(parts.values()))
        print('uniform',int((np.ptp(s,axis=1)<1e-5).sum()),
              'mirrors',int((np.linalg.det(m)<0).sum()),'singular',int((np.abs(np.linalg.det(m))<1.e-10).sum()),
              'shear',int((shear>3.e-6).sum()),'linear transforms',len(np.unique(m.round(5).reshape(-1,9),axis=0)))
        print('bounds',self.rgb.min(),self.rgb.max())
        for (i,name),n in parts.most_common(10):print(name,len(self.users[i]),n)
        for i in np.argsort([len(t) for p,t,a in self.geo])[-12:]:
            print(i,self.parts[i]['name'][:44],self.parts[i]['faces'],len(self.users[i]))
        print('scale exceptions')
        for i in np.argsort([-len(u) for u in self.users]):
            v=self.users[i]
            j=v[(np.ptp(s[v],axis=1)>1.e-5)|(np.linalg.det(m[v])<0)]
            if len(j):print(i,self.parts[i]['name'][:40],len(j),self.parts[i]['faces']*len(j))


if __name__=='__main__':
    import sys
    Stage(sys.argv[1]).inspect()
