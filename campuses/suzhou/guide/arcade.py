"""Western portico. Trace every itinerary affected by changing the 03–25 walk."""
from argparse import ArgumentParser
from heapq import heappop,heappush
import json
from math import dist
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'survey')]
from walking_pairs import MODEL,TARGET,require,digest,load,write
from leaf_replay import GRAPH

PIVOT=(3,25)
CONNECT=(3,4,12,13,15,16,17,18,19,20,46,49)


def revised(original):
    g=load(original)
    require(digest(original)==TARGET and g['model']==MODEL,'prior network')
    link=next(e for e in g['edges'] if (e['a'],e['b'])==PIVOT)
    v=link['via']
    require(len(v)==17 and abs(v[4][1]+270.3)<.01,'former portico')
    link['via']=v[:4]+[[-454.95,-278.1,v[4][2]],[-451.74,-274.66,v[4][2]],
                       [-451.81,-254.46,1.671],[-450.07,-238.37,1.663]]+v[11:]
    return g


def save(original,dst):
    g=revised(original)
    with dst.open('x') as f:json.dump(g,f,separators=(',',':'),allow_nan=False)
    require(digest(dst)==GRAPH,'new graph')
    print(' '.join(entry for k in CONNECT for entry in (f'{k}_25',f'25_{k}')))


def paths(g):
    s={int(k):v for k,v in g['stops'].items()}
    weights={k:{} for k in s}
    for e in g['edges']:
        a,b=e['a'],e['b']
        line=[s[a],*e['via'],s[b]]
        length=sum(dist(p[:2],q[:2]) for p,q in zip(line,line[1:]))
        require(a not in weights[b] and length>0,'link')
        weights[a][b]=weights[b][a]=length
    result={}
    for a in sorted(s):
        queue=[(0.,[a])]
        seen=set()
        while queue:
            length,ids=heappop(queue)
            j=ids[-1]
            if j in seen:continue
            seen.add(j)
            if j!=a:result[a,j]=(length,ids)
            for k,w in weights[j].items():
                if k not in seen:heappush(queue,(length+w,ids+[k]))
    require(len(result)==3422,'connectivity')
    return result


def contact(folder,graph):
    doc=load(folder/'verify.json')
    require(doc['model']==MODEL and doc['graph']==graph and doc['routes']==3422 and
            doc['samples']==digest(folder/'verify.txt'),'replay stream')
    raw=np.loadtxt(folder/'verify.txt')
    require(raw.shape[1]==6 and np.isfinite(raw).all(),'sample columns')
    sets={}
    offset=0
    for r in doc['results']:
        key=r['a'],r['b']
        n=r['count']
        pts=raw[offset:offset+n]
        require(key not in sets and len(pts)==n and np.array_equal(pts[:,2],np.arange(1,n+1))
                and (pts[:,:2]==key).all() and r['ok'] and not r['nearStep']
                and r['error']<.001 and r['dzMax']<.0001 and max(r['up'],r['down'])<=.229,
                'contact '+str(key))
        sets[key]=(r,pts[:,3:])
        offset+=n
    require(offset==len(raw),'leftover samples')
    return doc,sets


def witness(first,detour,replay):
    old=first/'pathways.json'
    new=detour/'pathways.json'
    require(load(new)==revised(old) and digest(new)==GRAPH,'portico')
    past,now=paths(load(old)),paths(load(new))
    affected={k for k,(length,ids) in now.items() if abs(length-past[k][0])>1.e-6}
    expected={(a,b) for k in CONNECT for a,b in ((k,25),(25,k))}
    require(affected==expected and len(affected)==24 and
            all(past[k][1]==now[k][1] for k in past),'itinerary change')
    pre,lines=contact(first,TARGET)
    current,branch=contact(detour,GRAPH)
    doc,joined=contact(replay,GRAPH)
    require(len(lines)==204 and set(branch)=={PIVOT,PIVOT[::-1]} and set(joined)==expected and
            pre['scene']==current['scene']==doc['scene']==load(new)['scene'],'scope')
    lines.update(branch)
    trips=[]
    for key in sorted(affected):
        row,points=joined[key]
        length,ids=now[key]
        seq=list(zip(ids,ids[1:]))
        require(row['ids']==ids and abs(row['metres']-length)<.00001 and
                (PIVOT in seq or PIVOT[::-1] in seq),'shortest path')
        direct=np.vstack([lines[k][1] for k in seq])
        require(len(direct)==len(points) and np.array_equal(direct.astype('f4'),points.astype('f4')),
                'changed world position at station transfer')
        trips.append(dict(ids=ids,steps=len(points),distance_m=length,end_error_m=row['error'],
                          max_delta_m=float(np.abs(direct-points).max())))
    result=dict(model=doc['model'],scene=doc['scene'],first=TARGET,graph=GRAPH,
                samples=[d['samples'] for d in (pre,current,doc)],trips=trips,
                steps=sum(r['steps'] for r in trips),length_m=sum(r['distance_m'] for r in trips),
                change_m=now[PIVOT][0]-past[PIVOT][0],other_sequences=3422-len(trips),
                scanner={p:digest(HERE/p) for p in ('arcade.py','verify.js','network.py',
                                      '../web/walk.js','../web/path.js','../web/test_stream.js')})
    require(result['steps']==137752 and abs(result['length_m']-14277.8592)<.001,'trace count')
    return result


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for cmd,keys in (('prepare',('first','file')),('check',('first','detour','replay','file'))):
        tool=sub.add_parser(cmd)
        for k in keys:tool.add_argument(k,type=Path)
    arg=cli.parse_args()
    if arg.mode=='prepare':save(arg.first/'pathways.json',arg.file)
    else:
        doc=witness(arg.first,arg.detour,arg.replay)
        write(arg.file,doc)
        require(load(arg.file)==doc,'readback')
        print(doc['steps'],doc['length_m'],doc['change_m'],digest(arg.file))
