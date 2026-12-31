"""Perturb one genuine chained journey, retaining all release evidence."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from level import original,load,require,digest,contacts,adjacency,assemble,write


def check(site,links,source,folder,out):
    expected=load(source)
    old=original(site,links)
    base=expected['origin']
    edges=expected['edges']
    graph=assemble(old,base,edges)
    verified=load(folder/'verified.json')
    require(verified['record']['source']==digest(source),'proof')
    found=[]
    def rejects(label,fn,*data):
        try:
            fn(*data)
        except ValueError:
            found.append(label)
            return
        raise AssertionError(('accepted',label))

    first=edges[0]
    a,b=first['a'],first['b']
    rejects('changed base',assemble,old,'-',edges)
    rejects('empty',assemble,old,base,[])
    rejects('twice',assemble,old,base,[first]*2)
    rejects('reverse',assemble,old,base,[first,dict(first,a=b,b=a)])
    for tag,x in [('self',dict(b=a)),('extra',dict(side='x')),('zero',dict(a=0)),
                  ('boolean',dict(b=True)),('number',dict(a=1.5)),('unknown',dict(b=60)),
                  ('array',dict(via={})),('missing height',dict(via=[[0,1]])),
                  ('nonfinite',dict(via=[[0,1,float('nan')]])),
                  ('vertical',dict(via=[[*graph['stops'][str(a)][:2],100]]))]:
        rejects(tag,assemble,old,base,[dict(first,**x)])
    direct,all_pairs=adjacency(graph)
    require(len(direct)==len(edges)*2 and
            len(all_pairs)==verified['matrix']['pairs'],'wrong table')
    require(all((b,a) in all_pairs and a!=b and abs(v-all_pairs[b,a])<1.e-6 for
                (a,b),v in all_pairs.items()),'coverage')
    run=next(p.parent for p in sorted(folder.glob('matrix_??/scan.json'))
             if digest(p.parent/'report.json')==verified['matrix']['replay'])
    require(load(run/'paths.json')==graph,'wrong output')
    report=load(run/'report.json')
    row=next(t for t in report['rows'] if len(t['ids'])>2)
    skip=sum(t['count'] for t in report['rows'][:report['rows'].index(row)])
    n=row['count']
    with (run/'points.txt').open('rb') as f:
        for _ in range(skip+report['rows'].index(row)):next(f)
        raw=b''.join(next(f) for _ in range(n+1))
    dist=np.loadtxt(run/'distance.txt',skiprows=skip,max_rows=n)
    parts=load(site/'campus.json')['parts']
    good,pts=contacts(graph,row,raw,dist,parts)
    expected=next(r for r in verified['matrix']['rows'] if r['a']==row['a'] and r['b']==row['b'])
    require(good==expected,'wrong journey')
    for key,value in [('arrivals',[0,n]),('maxUp',.3),('maxDown',.3),('origin',[1,2,3]),
                      ('end',[1,2,3]),('metres',row['metres']-.005),('floors',{}),
                      ('count',n+1),('sha256','')]:
        rejects(key,contacts,graph,dict(row,**{key:value}),raw,dist,parts)
    for tag,col,value in [('distance number',0,-1),('stride',1,0),('infinite',2,np.inf),
                          ('too far',2,.501),('below',2,-1),('prototypes',3,len(parts)),
                          ('nonintegral',3,.25),('instances',4,100000),('faces',5,10000000)]:
        table=dist.copy()
        table[0,2:]=[.45,0,0,0]
        table[0,col]=value
        rejects(tag,contacts,graph,row,raw,table,parts)
    for tag,i,col,dx in [('number change',2,0,1),('stride order',1,1,2),('detour',3,2,.4),
                         ('rise',6,4,.031),('fall',6,4,-.034),('middle',row['arrivals'][1],3,.002)]:
        points=pts.copy()
        points[i,col]+=dx
        altered=b''.join((' '.join(map(str,v))+'\n').encode() for v in points)
        rejects(tag,contacts,graph,dict(row,sha256=sha256(altered).hexdigest()),altered,dist,parts)
    changed=deepcopy(graph)
    edge=next(e for e in changed['edges'] if {e['a'],e['b']}==set(row['ids'][:2]))
    end=changed['stops'][str(edge['b'])]
    edge['via'].append([end[0],end[1]+.22,end[2]])
    rejects('different turns',contacts,changed,row,raw,dist,parts)
    receipt=dict(source=digest(source),proof=digest(folder/'verified.json'),test=digest(Path(__file__)),
                 example=row['ids'],steps=n,pairs=len(all_pairs),negative=len(found),cases=found)
    write(out,receipt)
    print('steps',n,'rejected',len(found))


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    for name in ('site','links','source','folder','out'):
        args.add_argument(name,type=Path)
    check(**vars(args.parse_args()))
