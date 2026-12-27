"""Review the director's reel against the geometry exported for this cut."""

import argparse
import json
from pathlib import Path

import numpy as np


def minima(values, ix):
    finite=np.isfinite(values)&(values>=0)
    if not np.any(finite):
        return None
    j=int(np.argmin(np.where(finite,values,np.inf)))
    return [round(float(values[j]),4),int(ix[j])]


def intervals(mask, ix):
    out=[]
    for idx in ix[mask]:
        if not out or idx>out[-1][-1]+1:
            out.append([int(idx),int(idx)])
        else:
            out[-1][1]=int(idx)
    return out


def by_cut(path,csv):
    edit=json.loads(path.read_text())
    tab=np.genfromtxt(csv,names=True,delimiter=',')
    last=0
    out=[]
    for i,c in enumerate(edit['cuts']):
        head,tail=c['start'],c['end']
        rows=tab[head-1:tail]
        ix=np.arange(head,tail+1)
        if last+1!=head or len(rows)!=len(ix):
            raise ValueError(f'Nonconforming cut {head}-{tail} after {last}')
        last=tail
        stats={key:minima(rows[key],ix)
               for key in ('clearance_m','view_min_m','down_m') if key in rows.dtype.names}
        bad=intervals(rows['segment_m']>=0,ix)
        stats.update(id=i,name=c['name'],range=[head,tail],hits=bad)
        out.append(stats)
    if last!=len(tab):
        raise ValueError('Sweep rows beyond edit')
    return out,tab


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('edit',type=Path)
    ap.add_argument('csv',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    a=ap.parse_args()
    out,rows=by_cut(a.edit,a.csv)
    print('Index / cut / frames / nearest / view / ground / collisions')
    for r in out:
        print('{:02d} {:24s} {:5d}-{:5d}'.format(r['id'],r['name'],*r['range']),end='')
        for key in ('clearance_m','view_min_m','down_m'):
            v=r.get(key)
            print('  {:7.3f}@{:5d}'.format(*v) if v else '          —   ',end='')
        print('',r['hits'] or '')
    if a.output:
        a.output.write_text(json.dumps(dict(cuts=out,frames=len(rows)),ensure_ascii=False,indent=2)+'\n')
    if a.strict and any(r['hits'] for r in out):
        raise SystemExit('Camera line intersects scene geometry')


if __name__=='__main__':
    main()
