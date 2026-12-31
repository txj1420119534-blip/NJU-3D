"""Estimate the tint from western views of the folded glass.

Optical trial under approximate site weather. No photographic pixels are
placed in the campus or returned to the caller. Geometry is held fixed.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_pixels import locate,display,targets,sha256,digest,read,write,require,INDEX

CLOUD=np.array([.821,.881,.94])
HAZE=np.array([.461,.553,.625])
BASE=[139,166,182]
ZONES=('slope','return','upper','well')
GATES=(0,10,16,22,25,29,35,52,74)


def load(folder,samples,secondary,observations):
    a,p,n,ids,error,names=locate(folder,samples)
    info=read(secondary/'report.json')
    rays=np.load(secondary/'reflection.npz',allow_pickle=False)['hits']
    require(info['parent']==digest(samples/'terms.json') and
            info['sha256']==sha256(rays).hexdigest() and len(rays)==len(a),'reflection data')
    sky=rays[:,3]<0
    require(sky.sum()==info['sky']==40251 and np.max(error)<.0001,'hits')
    truth=targets(observations,a)
    cam=a[:,0].astype(int)
    gap=np.abs(cam[:,None]-np.array(GATES)).min(1)
    require(sorted(GATES)==sorted(INDEX),'holdout')
    subset={'fit':gap>1,'adjacent':gap==1,'held':gap==0}
    names=np.where(np.isin(names,['east','west']),'well',names)
    old=display(a[:,16:19])
    full=(.689+.21*a[:,9:10])
    test=display(a[:,10:13]*((np.array(BASE)/255)**2.2)*full+a[:,13:16]*(1-full))
    require(np.max(np.abs(old-test))<.005,'unmodified transfer')
    return dict(rows=a,labels=names,ids=ids,hit=sky,truth=truth,cam=cam,part=subset,old=old,
                zone={k:names==k for k in ZONES},distance=float(np.max(error)))


def evaluate(rows,sky,cloud,haze,passage):
    f=.689+.21*rows[:,9:10]
    reflect=rows[:,10:13].copy()
    reflect[sky]=reflect[sky]*(1-cloud)+CLOUD*cloud
    reflect[~sky]=reflect[~sky]*(1-haze)+HAZE*haze
    return reflect*f,rows[:,13:16]*passage*(1.-f)


def tint(R,T,truth):
    """Per-channel minimisation of a robust display loss, in 8-bit sRGB."""
    values=np.arange(67,238,dtype=int)
    ids=[]
    for j in range(3):
        y=truth[:,j]
        def loss(c):
            err=display(R[:,j]*(float(c)/255.)**2.2+T[:,j])-y
            return float(np.mean(np.sqrt(144.+err**2)))
        broad=min(values[::8],key=loss)
        c=min(values[np.abs(values-broad)<8],key=loss)
        ids.append(int(c))
    return ids


def error(pred,truth):
    residual=pred-truth
    return [round(float(z),4) for z in
            (np.mean(abs(residual)),np.median(np.abs(residual)),
             np.mean(residual),np.quantile(np.abs(residual),.9))]


def trial(data,key,params,rgb=None):
    clip=data['zone'][key]
    select={k:v[clip] for k,v in data['part'].items()}
    old=data['old'][clip]
    train=select['fit']
    obs=data['truth'][clip]
    R,T=evaluate(data['rows'][clip],data['hit'][clip],*params)
    if rgb is None:rgb=tint(R[train],T[train],obs[train])
    values=display(R*(np.asarray(rgb)/255.)**2.2+T)
    scores={}
    for k,v in select.items():
        scores[k]=dict(count=int(v.sum()),old=error(old[v],obs[v]),new=error(values[v],obs[v]))
    return dict(zone=key,parameters=list(params),rgb=rgb,scores=scores),values


def explore(data):
    for k in ZONES:
        q=data['zone'][k]
        print(k,q.sum(),len(set(data['ids'][q])),int(data['hit'][q].sum()),flush=True)
        for params in ((0.,0.,1.),(.72,0.,1.),(.72,.12,.8),(.84,.24,.69),
                       (.89,.39,.66),(.89,.52,.52),(.84,.0,.35),(.84,.0,.61)):
            out,_=trial(data,k,params)
            line=[out['scores'][j] for j in ('fit','held')]
            print(' ',params,out['rgb'],*[tuple(round(a,1) for a in (r['old'][0],
                      r['new'][0],r['new'][2],r['new'][3])) for r in line],flush=True)
    print('other',int((data['labels']=='other').sum()),'max',data['distance'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('folder','samples','secondary','observations'):cli.add_argument(k,type=Path)
    explore(load(**vars(cli.parse_args())))
