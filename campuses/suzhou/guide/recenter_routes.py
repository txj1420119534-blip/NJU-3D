"""Splice passing local moves into the original surveyed links. Keep all stops."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from recenter import digest,require,load,write,NETWORK,MODEL,line,stride


def splice(links,options,passed,out,choices):
    src=links/'direct1/pathways.json'
    g=load(src)
    tests=load(options)
    require(tests['source']==digest(src)==NETWORK and tests['model']==g['model']==MODEL,
            'parent paths')
    idx={(edge['a'],edge['b']):edge for edge in g['edges']}
    jobs=defaultdict(list)
    idmap={}
    for case,hits in zip(tests['jobs'],load(passed),strict=True):
        key=case['a'],case['b']
        uid='_'.join(map(str,(*key,case['step'])))
        require(key in idx and uid not in idmap and all(case[k]==hits[k] for k in ('a','b','step')),
                'candidate keys')
        pick=choices.get(uid,0)
        require(type(pick) is int and 0<=pick<len(hits['pass']),'candidate index '+uid)
        answer=hits['pass'][pick]
        trial,=[item for item in case['trials'] if item['curve']==answer['id']]
        vertices=np.asarray(answer['line'])
        v=np.asarray(trial['vertices'])
        require(vertices.shape==v.shape and vertices.shape[1]==3 and
                np.array_equal(vertices[:,:2],v[:,:2]) and
                np.abs(vertices[:,2]-v[:,2]).max()<=.204 and
                np.isfinite(vertices).all(),'snap differs')
        jobs[key].append((*trial['ends'],vertices))
        idmap[uid]=dict(pick=pick,id=answer['id'],offset=trial['dist'])
    require(not choices.keys()-idmap.keys(),'unknown selector')
    for key,segments in jobs.items():
        route=line(g,*key)
        d=stride(route)
        new=[]
        prev=-1
        for start,end,pts in sorted(segments,key=lambda row:row[0]):
            require(prev+.1<start and start>0 and start<end and end<d[-1],'interleaved segments')
            new.extend(route[(d>prev+.01)&(d<start-.01)])
            new.extend(pts)
            prev=end
        new.extend(route[d>prev+.01])
        require(np.array_equal(np.array(new)[[0,-1]],route[[0,-1]]) and
                np.diff(stride(np.array(new))).min()>.001,'turns')
        idx[key]['via']=[v.tolist() for v in new[1:-1]]
    require(len(idx)==102 and len(g['stops'])==59,'inventory')
    out.mkdir()
    dst=out/'pathways.json'
    with dst.open('x') as f:json.dump(g,f,allow_nan=False,separators=(',',':'))
    diff=dict(model=MODEL,source=NETWORK,graph=digest(dst),choices=idmap,
              changed=[list(i) for i in jobs],script=digest(Path(__file__)))
    write(out/'changes.json',diff)
    print(len(jobs),len(idmap),digest(dst),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('links','options','passed','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--choices',type=json.loads,default={})
    splice(**vars(cli.parse_args()))
