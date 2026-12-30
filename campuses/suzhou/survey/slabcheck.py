"""Do the 27 generated floor and roof slabs leave the nine U-courts open?

Use the exported face indices. Boundary preservation alone cannot detect
a fan that folds a pair of triangles over the courtyard or roof.
"""
from collections import Counter
from pathlib import Path
import sys
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,Part
from check import tri
from photogates import command


def cap(v,f,plan,n):
    # The two caps each have n-2 triangles and the skirt has n quads.
    assert len(v)==2*n and len(f)==3*n-4
    assert (f[:n,2]!=f[:n,3]).all() and (f[n:,2]==f[n:,3]).all()
    edge=Counter()
    for a,b,c in tri(f):
        for x,y in [(a,b),(b,c),(c,a)]:edge[(int(x),int(y))]+=1
    paired=all(value==1 and edge[(y,x)]==1 for (x,y),value in edge.items())
    result={}
    for side,faces,sign in [('top',f[2*n-2:,:3],1),('base',f[n:2*n-2,:3],-1)]:
        panels=v[faces].astype(float)
        assert np.ptp(panels[:,:,2])<1.e-5
        vectors=panels[:,1:]-panels[:,:1]
        area=sign*np.cross(vectors[:,0],vectors[:,1])[:,2]/2
        footprints=sh.polygons(panels[:,:,:2])
        cover=sh.union_all(footprints)
        result[side]=dict(outside=cover.difference(plan).area,missing=plan.difference(cover).area,
                          overlap=float(np.abs(area).sum()-cover.area),flipped=int((area<=0).sum()))
    result['paired']=paired
    result['ok']=bool(paired and all(not p['flipped'] and
                      max(p['outside'],p['missing'],p['overlap'])<.001
                      for p in [result['top'],result['base']]))
    return result


def measure(model):
    meta,read=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    result={}
    for b in meta['meta']['residences']:
        key=b['key']
        plan=sh.Polygon(b['plan'])
        n=len(b['plan'])
        assert plan.is_valid and n in (8,10)
        kind='_foyer' if key+'_foyer' in parts else '_public'
        for suffix,count in [('_roof',1),(kind,2)]:
            p=parts[key+suffix]
            v,f,ma,_=read(p)
            for j in range(count):
                a,h=2*n*j,(3*n-4)*j
                face=f[h:h+3*n-4]
                assert face.min()==a and face.max()==a+2*n-1
                mat=meta['materials'][int(ma[h])][0]
                assert mat in ('tar','step','stone')
                result[p['key']+'_'+mat]=cap(v[a:a+2*n],face-a,plan,n)
    assert len(result)==27
    failed=sum(not p['ok'] for p in result.values())
    return dict(count=len(result),failed=failed,slabs=result,
                largest_leak=max(r['top']['outside'] for r in result.values()),
                largest_overlap=max(r['top']['overlap'] for r in result.values()),
                inverted_caps=sum(r[s]['flipped'] for r in result.values() for s in ('top','base')))


def permutations(meta):
    """Check that choosing another first coordinate or winding is harmless."""
    from types import SimpleNamespace
    count=0
    for b in meta['meta']['residences']:
        plan=b['plan']
        for q in (plan,plan[::-1]):
            for i in range(len(q)):
                p=Part(SimpleNamespace(parts=[]),'test',b['key'],'plate',None)
                p.prism('step',q[i:]+q[:i],-1.,1.)
                v=np.array(p.xyz).reshape(-1,3)
                f=np.array(p.faces).reshape(-1,4)
                assert cap(v,f,sh.Polygon(plan),len(q))['ok']
                count+=1
    return count


def run(model,out=None,tool=None,spp=4):
    report=measure(model)
    report['outline_variants']=permutations(read_model(model)[0])
    print('housing plates',report['count'],'failed',report['failed'],
          'outside',report['largest_leak'],'overlap',report['largest_overlap'],flush=True)
    if report['failed']:raise ValueError(report)
    return report


if __name__=='__main__':
    command(run)
