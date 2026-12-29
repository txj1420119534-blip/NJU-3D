"""Check both sides and the headroom of the two enclosed bridges.

Read triangles back in the Nanyong frame. Sample the main decks, the garden
beneath and the continuous eastern galleries. The separate web walk also sees
the vertical faces, branches and prop instances absent from these soundings.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import tri,shaft
from geometry import read_model,AXIS
from ridge import trail,height


def run(model):
    data,read=read_model(model)
    local=[]
    walk=next(i for i,m in enumerate(data['materials']) if m[0]=='walk')
    for p in data['parts']:
        if p['group']!='01_nanyong':continue
        v,f,c,t=read(p)
        assert len(t)==1 and abs(t[0,3]-AXIS)<.00001 and np.linalg.norm(t[0,:3])<.0001
        local.append(v[tri(f)].astype('f8'))
        if p['key']=='ridge_links':
            deck=v[f[c==walk]].astype('f8')
            deck=deck[np.ptp(deck[:,:,2],axis=1)<.0001]
            top=deck[deck[:,:,2].min(axis=1)>13.79]
            assert len(top)==2
    mesh=np.concatenate(local)
    results={}
    failures=[]
    def measure(key,xyz,bounds,band=.036):
        ray=shaft(mesh,bounds)
        hits=[]
        for x,y,z in xyz:
            levels=ray(x,y)
            floor=levels[np.abs(levels-z)<band]
            if not len(floor):
                failures.append((key,'gap',x,y))
                continue
            head=levels[levels>floor[-1]+.024]
            clear=head[0]-floor[-1] if len(head) else np.inf
            hits.append((clear,x,y,floor[-1]))
            if clear<2.1:
                failures.append((key,'obstruction',x,y,floor[-1],clear))
        if hits:
            results[key]=dict(rays=len(hits),covered=sum(int(np.isfinite(q[0])) for q in hits),
                minimum_clearance_at_xyz=np.round(min(hits),5).tolist(),
                floor_m=np.round([min(a[-1] for a in hits),max(a[-1] for a in hits)],5).tolist())
    stats=[]
    for name,face in zip(['north','south'],sorted(top,key=lambda A:-A[:,1].mean())):
        x,y,z=face.min(0)
        X,Y,Z=face.max(0)
        d=-(y+Y)/2
        stats.append(dict(name=name,d_m=round(float(d),4),deck_size_m=np.round([X-x,Y-y],4).tolist(),
                          surface_m=round(float(z),4)))
        measure(name+'_deck',((u,-d+v,z) for u in np.linspace(-16.84,23.71,339)
                             for v in [-.92,-.46,0.,.46,.92]),(-17.,-d-1.,24.,-d+1.))
        measure(name+'_trail',((trail(u)+v,-u,height(u)) for u in np.linspace(d-2.4,d+2.4,149)
                              for v in [-.77,-.39,0.,.39,.77]),(-10.,-d-2.5,1.,-d+2.5),.18)
    for name,z in [('four',13.79),('five',18.06)]:
        measure('east_'+name,((x,-d,z) for d in np.linspace(23.1,146.97,853)
                               for x in [14.691,15.19,15.68,16.13]),(14.5,-147.,16.29,-23.))
    return dict(decks=stats,probes=results,rays=sum(s['rays'] for s in results.values()),
                failures=len(failures),examples=failures[:10])


def validate(r):
    assert r['failures']==0 and len(r['probes'])==6
    for s,d in zip(r['decks'],(42.3,112.13)):
        assert abs(s['d_m']-d)<2.22 and abs(s['surface_m']-13.79)<.025
        assert s['deck_size_m'][0]>22. and s['deck_size_m'][1]>3.46
    for k,p in r['probes'].items():
        assert p['minimum_clearance_at_xyz'][0]>=2.1
        assert p['covered']>p['rays']*(.7 if 'trail' in k else .99)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model)
    with args.report.open('x') as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(result)
    if args.strict:validate(result)
