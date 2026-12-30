"""Audit directed links and all 59×58 replays against the delivered graph."""
import argparse
import hashlib
import json
from math import ceil,dist
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from connect import DECK,digest
from refine import conflicts,load_hits,read


def check(test,reason):
    if not test:
        raise ValueError(reason)


def station_key(i,j):
    return f'{i}_{j}'


def graph_links(scene,g):
    pts={int(i):p for i,p in g['stops'].items()}
    check(set(pts)==set(range(1,60)),'station numbers')
    for i,v in pts.items():
        ref=DECK[:2]+[DECK[2]+1.63] if i==14 else scene['cameras'][f'At{i:02}']['eye']
        check(dist(v,ref)<.001,('station',i))
    lengths={}
    table=np.full((59,59),np.inf)
    np.fill_diagonal(table,0)
    for e in g['edges']:
        a,b=e['a'],e['b']
        check(a<b and (a,b) not in lengths,('edge',a,b))
        line=[pts[a],*e['via'],pts[b]]
        check(np.all(np.isfinite(line)),('position',a,b))
        legs=[dist(p[:2],q[:2]) for p,q in zip(line,line[1:])]
        check(min(legs)>0 and sum(legs)<5000,('length',a,b))
        lengths[a,b]=lengths[b,a]=(sum(legs),len(legs),sum(ceil(d/.104) for d in legs))
        table[a-1,b-1]=table[b-1,a-1]=sum(legs)
    # Independent shortest distance check for every pair of stations.
    for i in range(59):
        table=np.minimum(table,table[:,i,None]+table[i,None,:])
    check(np.all(np.isfinite(table)),'disconnected routes')
    return pts,lengths,table


def direct(folder,v,pts,lengths):
    results=v['results']
    check(len(results)==len(lengths)==len(v['profiles']),'missing directions')
    expected=set(lengths)
    counts={}
    samples=folder/'verify.txt'
    check(digest(samples)==v['samples'],'different sampled walk')
    xyz=np.loadtxt(samples)
    rays=load_hits(folder/'verify.csv')
    check(rays.shape==(len(xyz),12) and xyz.shape[1]==6,'ray count')
    check(np.all(np.isfinite(rays)) and np.all(np.isfinite(xyz)),'non-finite samples')
    check(np.array_equal(xyz[:,:3],rays[:,:3]),'ray keys')
    check(np.max(np.abs(xyz[:,3:6]-rays[:,3:6]))<.0001,'ray origins')
    collision=conflicts(rays)
    check(not collision.any(),('clearance',rays[collision][:5].tolist()))
    offset=0
    for r in results:
        a,b=r['a'],r['b']
        expected.remove((a,b))
        d,segments,count=lengths[a,b]
        check(r['ok'] and r['error']<.001 and abs(r['metres']-d)<.00001,(a,b,'end'))
        check(r['segment']==segments and r['count']==count,(a,b,'stride'))
        check(r['dzMax']<.0001 and not r['nearStep'] and
              max(r['up'],r['down'])<=.229,(a,b,'floor'))
        seq=xyz[offset:offset+count]
        check(np.all(seq[:,0]==a) and np.all(seq[:,1]==b) and
              np.array_equal(seq[:,2],np.arange(1,count+1)),(a,b,'sequence'))
        path=np.vstack([pts[a],seq[:,3:6]])
        delta=np.diff(path,axis=0)
        strides=np.linalg.norm(delta[:,:2],axis=1)
        check(strides.max()<.104001 and abs(strides.sum()-d)<.000001 and
              np.max(np.abs(delta[:,2]))<=.229 and dist(path[-1],pts[b])<.001,(a,b,'trace'))
        section=v['profiles'][station_key(a,b)]
        chainage=np.r_[0.,np.cumsum(strides)]
        z=np.interp(np.linspace(0,d,ceil(d)+1),chainage,path[:,2])-1.63
        check(len(section)==len(z) and np.max(np.abs(z*1000-section))<.501,(a,b,'profile'))
        offset+=count
        counts[a,b]=count
    check(not expected and offset==len(rays),'unused rays')
    summary=dict(steps=offset,rays=offset*62,side_min_m=float(rays[:,6].min()),
                 above_min_m=float(rays[:,8].min()),below_min_m=float(rays[:,9].min()),
                 below_max_m=float(rays[:,9].max()),max_step_m=max(max(r['up'],r['down']) for r in results),
                 max_error_m=max(r['error'] for r in results),ray_file=digest(folder/'verify.csv'))
    return counts,summary


def matrix(folder,v,shortest,lengths,counts):
    groups={}
    total,steps=0.,0
    longest={}
    worst=0.
    outputs=hashlib.sha256()
    for a in range(1,60):
        path=folder/'journeys'/f'{a:02}.json'
        doc=read(path)
        outputs.update(path.read_bytes())
        check(doc['a']==a and all(doc[k]==v[k] for k in ['samples','model','graph']),('headers',a))
        expected=set(range(1,60))-{a}
        for row in doc['results']:
            b,ids=row['b'],row['ids']
            expected.remove(b)
            check(ids[0]==a and ids[-1]==b and len(set(ids))==len(ids),(a,b,'itinerary'))
            links=list(zip(ids,ids[1:]))
            d=sum(lengths[k][0] for k in links)
            check(abs(d-row['metres'])<.00001 and abs(d-shortest[a-1,b-1])<.00001,(a,b,'optimum'))
            check(row['count']==sum(counts[k] for k in links) and row['error']<.001,(a,b,'contacts'))
            steps+=row['count']
            total+=d
            worst=max(worst,row['error'])
            if not longest or row['metres']>longest['metres']:
                longest={'a':a,**row}
        check(not expected,('unfinished',a))
        groups[str(a)]=doc['results']
    summary=dict(journeys=59*58,steps=steps,metres=round(total,6),
                 longest=longest,max_error_m=worst,outputs_sha256=outputs.hexdigest())
    return groups,summary


def proof(args):
    folder=args.folder
    graph=folder/'pathways.json'
    g,v=read(graph),read(folder/'verify.json')
    check(g['version']==1 and v['routes']==3422 and v['graph']==digest(graph),'graph identity')
    check(g['model']==v['model']==digest(args.model/'mesh.bin'),'model')
    source=args.model/'campus.json'
    check(g['scene']==v['scene']==digest(source),'scene')
    scene=read(source)
    pts,lengths,shortest=graph_links(scene,g)
    check(abs(shortest.max()-v['longest'])<1e-5,'network diameter')
    counts,stats=direct(folder,v,pts,lengths)
    print('direct',len(lengths),stats,flush=True)
    if args.links_only:
        return
    trips,replay=matrix(folder,v,shortest,lengths,counts)
    total=round(sum(d for d,_,_ in lengths.values())/2,6)
    web=HERE.parent/'web'
    code={p.name:digest(p) for p in [HERE/f for f in (
          'verify.js','clearance.cpp','journeys.js','proof.py','network.py','refine.py')]+
          [web/f for f in ('path.js','walk.js','test_stream.js')]+[HERE.parent/'film/preview.cpp']}
    summary=dict(links=len(lengths)//2,metres=total,replay=replay,clearance=stats,code=code)
    complete={**v,**summary,'trips':trips}
    with args.target.open('x') as out:
        json.dump(complete,out,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        out.write('\n')
    if args.summary:
        keep={k:v[k] for k in ('model','scene','graph','routes','longest','samples')}
        examples=[]
        for a,b in [(8,4),(4,8),(8,44),(24,43),(14,39),(27,11),(51,57),(58,57),(50,49),(8,21)]:
            examples.append({'a':a,**next(item for item in trips[str(a)] if item['b']==b)})
        with args.summary.open('x') as out:
            json.dump({**keep,**summary,'examples':examples,'proof':digest(args.target)},out,
                      ensure_ascii=False,indent=2,allow_nan=False)
            out.write('\n')
    print('checked',total,replay,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('folder',type=Path)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--target',type=Path)
    target.add_argument('--links-only',action='store_true')
    parser.add_argument('--summary',type=Path)
    proof(parser.parse_args())
