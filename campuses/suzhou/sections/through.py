"""Check crossings on the saved east-wing DXF inputs, in model metres.

Recompute selected heights at the building stations, without reading the mesh
or the WebGL contact map. This is a check between representations, not survey.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import check,put,sha
from schedule import valid


class Trace:
    def __init__(self,root):
        self.root=root
        self.book=json.loads((root/'index.json').read_text())
        check(valid(self.book),'edition')
        self.pages={e['code']:e for e in self.book['slices']}
        self.sheet={}
        self.rows=[]

    def get(self,code):
        if code not in self.sheet:
            p=self.root/(code+'.npz')
            s=self.pages[code]
            check(sha(p)==s['sha256'],code)
            with np.load(p,allow_pickle=False) as f:
                v,q=f['segments'],f['addresses']
            check(v.shape==(s['segments'],2,2) and q.shape==(len(v),5),code)
            k=np.array([self.book['parts'][str(i)]['key'] for i in q[:,0]])
            w=np.array([self.book['materials'][i][0] for i in q[:,4]])
            self.sheet[code]=v,q,k,w
        return self.sheet[code]

    def sample(self,code,u,z,key,material,name):
        v,q,k,w=self.get(code)
        # Probe the actual straight segment, never an interpolated grid.
        ok=((k==key)&(w==material)&(np.abs(v[:,0,1]-v[:,1,1])<1.e-6)&
            (v[:,:,0].min(1)<=u)&(u<v[:,:,0].max(1)))
        hit=np.flatnonzero(ok)
        check(len(hit),(code,u,key,material))
        j=hit[np.argmin(abs(v[hit,0,1]-z))]
        dz=abs(float(v[j,0,1])-z)
        check(dz<2.e-5,(code,u,z,'height',dz))
        self.rows.append(dict(code=code,feature=name,u_m=u,expected_m=z,
                              address=q[j].tolist(),row=int(j),error_m=dz))

    def east(self):
        check(self.book['version']=='SZ01-cuts/2','missing entrance')
        for bottom,top,n in ((.031,5.21,8),(5.21,10.89,9)):
            rise=(top-bottom)/(2*n+16)
            # East run, for each of the two spiral stairs, measured on G1.
            for sign in (1,-1):
                for i in range(n):
                    u=sign*(28.38+2.85*(i+.5)/n)
                    self.sample('G1',u,bottom+(i+1)*rise,'tianshu_return','alabaster','stair')
            # At this transverse station both runs of each flight are cut.
            j=int((29.563-28.38)/2.85*n)
            for u,i in ((-10.70,j+1),(-14.44,2*n+16-j)):
                self.sample('G4',u,bottom+i*rise,'tianshu_return','alabaster','stair')
        for u in np.linspace(-13.55,13.55,111).tolist():
            self.sample('G2',u,5.21,'gate_garden','walk','bridge')
        for u in [-28.8,-27.417,-24.,-22.19]:
            self.sample('G3',u,5.21,'gate_garden','walk','bridge')
        self.sample('G3',-27.417,.034,'gate_garden','walk','under')
        self.sample('G3',39.21,.108,'east_forecourt','pond','pool')
        # 28 equal rises. H1 slices the upper run and H2 the lower run.
        lift=(4.62-.038)/28.
        for code in ('H1','H2'):
            for i in range(14):
                u=-.96-(i+.5)*4.65/14
                j=28-i if code=='H1' else i+1
                self.sample(code,u,.038+j*lift,'wenzheng_study','step','stair')
            self.sample(code,-6.1,.038+14*lift,'wenzheng_study','step','landing')
        for x in (-14.47,16.23):
            j=int((3.241-.96)/4.65*14)
            for dx,i in ((-.892,j+1),(.892,28-j)):
                self.sample('H4',x-2.8875+dx,.038+i*lift,'wenzheng_study','step','stair')
        for u in np.linspace(-19.31,19.5,101).tolist():
            for z in (.038,4.62):
                self.sample('H3',u,z,'wenzheng','walk','hall')
        check(set(r['code'] for r in self.rows)==set('G1 G2 G3 G4 H1 H2 H3 H4'.split()),
              'scope')
        return dict(points=len(self.rows),by_code=Counter(r['code'] for r in self.rows),
                    by_type=Counter(r['feature'] for r in self.rows),
                    max_m=max(r['error_m'] for r in self.rows),rows=self.rows)


def old_f1(new,old):
    check(old.book['version']=='SZ01-cuts/1','old edition')
    changed=[]
    for k,s in old.pages.items():
        for obj in (old,new):check(sha(obj.root/(k+'.npz'))==obj.pages[k]['sha256'],k)
        if new.pages[k]['sha256']!=s['sha256']:changed.append(k)
    check(changed==['F1'],changed)
    def table(obj):
        v,q,k,_=obj.get('F1')
        # Reindex by source part name, not by order within the assembly.
        t=(k=='canteen_17_guest_3')&(q[:,1]==4)
        return v[~t],q[~t,1:],k[~t],int(t.sum())
    a,b=table(new),table(old)
    check(all(np.array_equal(x,y) for x,y in zip(a[:3],b[:3],strict=True)) and
          a[-1]==6 and b[-1]==22,'unexpected change')
    return dict(old=sha(old.root/'index.json'),identical=len(old.pages)-1,changed=changed,
                kept=len(a[0]),instance=['canteen_17_guest_3',4],before=b[-1],after=a[-1])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--old',type=Path)
    args=parser.parse_args()
    doc=Trace(args.source)
    result=doc.east()
    result['cuts']=sha(args.source/'index.json')
    if args.old:result['comparison']=old_f1(doc,Trace(args.old))
    put(args.out,result)
    print({k:v for k,v in result.items() if k!='rows'})
