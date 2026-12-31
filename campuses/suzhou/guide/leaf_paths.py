"""Observe the same 13 tree poses on the frozen and revised walking samples.

This is a controlled test of a single mesh, in addition to whole-campus
replay. Build conservative per-instance bounds and send *all* candidate
segments to the same continuous clip test as for the full scene.
"""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'survey')]
from walking_scan import eyes,prepare,closest,read_model,digest,load,write,require,MODEL,NETWORK
from walking_pairs import TARGET
from finite import bounds
from near_leaf import KEY
from leaf_replay import CONTROL


def streams(model,folder,origins):
    graph=digest(folder/'pathways.json')
    traces=list(eyes(folder))
    pairs=[v[1] for v in traces]
    names=np.concatenate([np.full(len(pts)-1,j,dtype=int) for j,_,pts in traces])
    steps=np.concatenate([np.arange(1,len(pts)) for _,_,pts in traces])
    left=np.vstack([pts[:-1] for _,_,pts in traces])
    right=np.vstack([pts[1:] for _,_,pts in traces])
    lo=np.minimum(left,right)-[.50001,.50001,1.31401]
    hi=np.maximum(left,right)+[.50001,.50001,.08401]
    mask=np.zeros(len(steps),bool)
    counts=[]
    for low,high in zip(*origins,strict=True):
        m=np.all(hi>=low,axis=1)&np.all(lo<=high,axis=1)
        mask|=m
        counts.append(int(m.sum()))
    ids=np.flatnonzero(mask)
    buf=BytesIO()
    info=[]
    for j,i in enumerate(ids,1):
        for k,p in enumerate((left[i],right[i])):
            buf.write(f'{j} {k} {p[0]:.17g} {p[1]:.17g} {p[2]:.17g}\n'.encode())
        info.append((*pairs[names[i]-1],int(steps[i]),left[i],right[i]))
    require(len(steps)==(426180 if graph==NETWORK else 426306) and counts[0]>0,'scope')
    return buf.getvalue(),info,dict(model=model,graph=graph,samples=digest(folder/'verify.txt'),
                   directions=len(pairs),total=len(steps),candidates=counts,union=len(info))


def test(tool,root,part,get,layout,raw,labels):
    proc=subprocess.run([tool,root/'mesh.bin',layout],input=raw,stdout=subprocess.PIPE,check=True)
    data=np.loadtxt(BytesIO(proc.stdout))
    require(data.shape==(len(labels),6) and np.array_equal(data[:,0],np.arange(1,len(labels)+1))
            and np.all(data[:,1]==1) and np.all((data[:,2]>=0)&(data[:,2]<=.5)),'segments')
    closest_rows=[]
    for pose in range(part['instances']):
        ids=np.flatnonzero(data[:,4]==pose)
        if not len(ids):
            closest_rows.append(dict(instance=pose,m=.5))
            continue
        p=int(ids[np.argmin(data[ids,2])])
        a,b,j,x,y=labels[p]
        witness=closest(np.array([x,y]),data[p:p+1],[part],get)
        require(witness['instance']==pose and witness['object']==KEY,'reading')
        witness.update(a=a,b=b,step=j)
        closest_rows.append(witness)
    return dict(below=int((data[:,2]<.18).sum()),zero=int((data[:,2]<1.e-8).sum()),
                closest=closest_rows,minimum=float(np.min(data[:,2])))


def run(site,work,first,last,tool,out):
    s,old=read_model(site)
    w,new=read_model(work)
    p=next(p for p in s['parts'] if p['key']==KEY)
    q,=w['parts']
    require(digest(site/'mesh.bin')==w['model']==MODEL and digest(site/'campus.json')==w['scene']
            and w['mesh']==digest(work/'mesh.bin') and p['instances']==q['instances']==13
            and p['key']==q['key']==KEY and np.array_equal(old(p)[-1],new(q)[-1]),'workset')
    require(digest(first/'pathways.json')==NETWORK and digest(last/'pathways.json')==TARGET,
            'stored eye sets')
    a,A=bounds(old(p)[0],old(p)[-1])
    b,B=bounds(new(q)[0],new(q)[-1])
    limits=np.minimum(a,b),np.maximum(A,B)
    summary={}
    out.mkdir()
    config=[('prior',site,p,old),('revised',work,q,new)]
    for tag,path,part,get in config:
        prepare(path,out/(tag+'.txt'),dict(parts=[part],materials=s['materials']))
    for route,folder in (('first',first),('accepted',last)):
        raw,labels,doc=streams(MODEL,folder,limits)
        for tag,path,part,get in config:
            row=test(tool,path,part,get,out/(tag+'.txt'),raw,labels)
            print(route,tag,doc['total'],doc['candidates'],row['minimum'],row['below'],row['zero'],
                  flush=True)
            doc[tag]=row
        summary[route]=doc
    require(summary['first']['prior']['zero']==2 and summary['accepted']['prior']['below']==0,
            'old obstruction')
    require(summary['accepted']['revised']['below']==0,'new obstruction')
    result=dict(routes=summary,control=CONTROL,work=w['mesh'],poses=old(p)[-1].tolist(),
                scanner=digest(tool),code={k:digest(HERE/k) for k in
                    ('walking_strip.cpp','strip.cpp','walking_scan.py','leaf_paths.py',
                     '../survey/finite.py','../survey/near_leaf.py')})
    write(out/'clearance.json',result)
    require(load(out/'clearance.json')==result,'receipt')
    print(digest(out/'clearance.json'))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','work','first','last','tool','out'):cli.add_argument(key,type=Path)
    run(**vars(cli.parse_args()))
