"""Route a local detour after a full-geometry scan, retaining the earlier graph."""
import argparse
import json
from pathlib import Path
import hashlib

import numpy as np


def read(path):
    return json.loads(path.read_text())


def name(a,b):
    return str(int(min(a,b)))+'_'+str(int(max(a,b)))


def load_hits(path):
    return np.loadtxt(path,skiprows=1,delimiter=',')


def conflicts(table):
    # 12 radial directions at five heights. The second check also catches
    # a camera between branches, directly above a figure or over a seam.
    return ((table[:,6]<.18)|(table[:,8]<.084)|
            (table[:,9]<1.39)|(table[:,9]>1.91))


def feedback(folder,materials):
    report=read(folder/'verify.json')
    if report['graph']!=hashlib.sha256((folder/'pathways.json').read_bytes()).hexdigest():
        raise ValueError('Obsolete contact samples')
    samples=load_hits(folder/'verify.csv')
    if len(samples)!=sum(r['count'] for r in report['results']):
        raise ValueError('Incomplete ray tests')
    marks={}
    for a,b,i,x,y,z,side,lateral,up,down,above,below in samples[conflicts(samples)]:
        k=name(a,b)
        values=marks.setdefault(k,[])
        mat=materials[int(lateral if side<.18 else above if up<.084 else below)][0]
        r=.58 if mat.startswith('fig_') else .805
        if mat in ['green','gan','linden','flax','leaf','box','fir','young','reed']:r=1.091
        if down>1.91:r=.22
        if not any((x-u)**2+(y-v)**2<(.51*min(r,t))**2 and abs(z-w)<.44 for u,v,w,t in values):
            values.append([round(float(q),4) for q in (x,y,z,r)])
    for row in report['results']:
        if max(row['up'],row['down'])>.229:
            marks.setdefault(name(row['a'],row['b']),[])
    return marks


def write(args):
    mats=read(args.model/'campus.json')['materials']
    graph=read(args.prior/'pathways.json')
    marks=feedback(args.prior,mats)
    options={}
    history=args.history or args.prior/'edits.json'
    past={}
    if args.history or history.is_file():
        state=read(history)
        if state['graph']['model']!=graph['model']:
            raise ValueError('collision feedback for another model')
        past=state['options']
    for k,hits in marks.items():
        prior=past.get(k,{})
        options[k]=dict(hits=prior.get('hits',[])+hits)
        for mode in ('props','maxStep'):
            if mode in prior:options[k][mode]=prior[mode]
    if args.replace:
        for path in sorted(args.replace.glob('*.json')):
            trial=read(path)
            if not trial['reached']:continue
            if trial['model']!=graph['model']:raise ValueError('different model')
            a,b=trial['request']['a'],trial['request']['b']
            if type(a)!=int:a=14
            if type(b)!=int:b=14
            k=name(a,b)
            points=trial['points']
            if a>b:points=points[::-1]
            options.setdefault(k,{})['via']=points[1:-1]
    if args.changes:
        for k,overrides in read(args.changes).items():
            if overrides is None:options.pop(k,None)
            else:options.setdefault(k,{}).update(overrides)
    args.out.mkdir()
    with (args.out/'edits.json').open('x') as f:
        json.dump(dict(options=options,graph=graph),f,separators=(',',':'))
    print(len(options),'selected links',sum(len(e.get('hits',[])) for e in options.values()),'guides')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('model',type=Path)
    p.add_argument('prior',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--replace',type=Path)
    p.add_argument('--history',type=Path,help='Carry exclusions through a graph extension')
    p.add_argument('--changes',type=Path)
    write(p.parse_args())
