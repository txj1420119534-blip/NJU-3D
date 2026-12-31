"""Replay optional step-free campus links in both directions and between stops.

A partial subnetwork is intentional. A path in the ordinary network does not
qualify because its endpoints happen to have valid landings. The release
proof includes the radius test against every stride of the chained journeys.
"""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
WEB = HERE.parent/'web'
sys.path.insert(0, str(HERE))
from network import call
from figures_check import swept


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, info):
    with path.open('x') as f:
        json.dump(info, f, ensure_ascii=False, allow_nan=False, indent=1)
        f.write('\n')


def original(site, links):
    base = links/'direct1/pathways.json'
    graph = load(base)
    require(graph['version'] == 1 and graph['model'] == digest(site/'mesh.bin') and
            graph['scene'] == digest(site/'campus.json'), 'different scene')
    require(set(graph['stops']) == set(map(str, range(1,60))) and
            len(graph['edges']) == 102, 'ordinary network')
    return graph, digest(base)


def assemble(original, source, edges):
    graph, sha = original
    require(sha == source, 'wrong base stops')
    seen = set()
    for edge in edges:
        a,b = edge['a'],edge['b']
        require(set(edge)=={'a','b','via'} and
                type(a) is int and type(b) is int and 1<=a<=59 and 1<=b<=59 and
                a!=b and tuple(sorted((a,b))) not in seen, 'link')
        seen.add(tuple(sorted((a,b))))
        require(isinstance(edge['via'],list), 'turns')
        line = [graph['stops'][str(a)],*edge['via'],graph['stops'][str(b)]]
        require(all(len(v)==3 and all(type(x) in (int,float) and math.isfinite(x)
                    for x in v) for v in line), 'bad turn')
        require(all(math.dist(x[:2],y[:2])>.0002 for x,y in zip(line,line[1:])), 'zero stride')
    require(len(seen)>0,'no links')
    return dict(graph, edges=edges, origin=source)


def seek(links, requests, out):
    scripts = [d/(m+'.js') for d, names in
               [(WEB, 'reflection draw walk path test_stream'),(HERE,'objects solve level_find')]
               for m in names.split()]
    program = '\n'.join(f.read_text() for f in scripts)
    spec = dict(scripts={p.name:digest(p) for p in scripts},input=digest(requests),
                scene=digest(links/'contacts.bin'),graph=digest(links/'direct1/pathways.json'))
    out.mkdir(exist_ok=True)
    if not (out/'inputs.json').exists():
        require(not list(out.iterdir()),'choose a fresh directory')
        write(out/'inputs.json',spec)
    require(load(out/'inputs.json')==spec,'search inputs changed')
    records=load(requests)
    require(len(records)==len({r['key'] for r in records}), 'duplicate candidate')
    with (links/'contacts.bin').open('rb') as f:
        status = subprocess.run(['node','--max-old-space-size=1325','-e',program,
                                 links/'direct1/pathways.json',requests,out],stdin=f)
    require(status.returncode==0, ('search', status.returncode))


def replay(site, links, tool, graph, out, matrix=False):
    out.mkdir()
    write(out/'paths.json',graph)
    mode='matrix' if matrix else 'links'
    call(links/'contacts.bin','level_replay',[out/'paths.json',out/'report.json',
                                             out/'points.txt', mode])
    require((out/'points.txt').stat().st_size>0,'no completed trip')
    with (out/'points.txt').open('rb') as inp, (out/'distance.txt').open('xb') as dest:
        run=subprocess.run([tool,site/'mesh.bin',links/'layout.txt'],stdin=inp,
                           stdout=dest, stderr=subprocess.PIPE,text=True)
        require(run.returncode==0, run.stderr)
    columns=run.stderr.split()
    require(len(columns)==10 and columns[::2]==
            ['segments','prototypes','instances','triangles','after_instance_cull'], 'strip output')
    stats=dict(zip(columns[::2],map(int,columns[1::2])))
    scene=load(site/'campus.json')
    require([stats[k] for k in ('prototypes','instances','triangles')] ==
            [scene['summary'][k] for k in ('parts','instances','triangles')], 'strip scene')
    write(out/'scan.json',dict(stats=stats,binary=digest(tool),layout=digest(links/'layout.txt'),
          points=digest(out/'points.txt'),distances=digest(out/'distance.txt'),
          report=digest(out/'report.json'),code=code()))


def code():
    return {p.name:digest(p) for p in
            [HERE/'level_replay.js',HERE/'strip.cpp',HERE/'figures_check.py',HERE/'level.py',
             HERE/'network.py',WEB/'path.js',WEB/'walk.js',WEB/'test_stream.js']}


def adjacency(graph):
    lengths={}
    for row in graph['edges']:
        a,b=row['a'],row['b']
        path=[graph['stops'][str(a)],*row['via'],graph['stops'][str(b)]]
        lengths[a,b]=lengths[b,a]=sum(math.dist(p[:2],q[:2]) for p,q in zip(path,path[1:]))
    optimum=np.full((60,60),np.inf)
    np.fill_diagonal(optimum,0.)
    for (i,j),v in lengths.items():
        optimum[i,j]=v
    for k in range(1,60):
        optimum=np.minimum(optimum,optimum[:,k,None]+optimum[None,k,:])
    complete={(int(a),int(b)):float(optimum[a,b]) for a,b in zip(*np.where(np.isfinite(optimum)))
              if a!=b}
    return lengths,complete

def contacts(graph, item, raw, distances, parts):
    a,b = item['a'],item['b']
    key = a*100+b
    ids = item['ids']
    n=item['count']
    require(n>0 and sha256(raw).hexdigest()==item['sha256'],('contact hash',a,b))
    points=np.loadtxt(raw.splitlines())
    require(points.shape==(n+1,5) and np.isfinite(points).all() and (points[:,0]==key).all() and
            np.array_equal(points[:,1],np.arange(n+1)), ('track',key))
    require(distances.shape==(n,6) and np.isfinite(distances).all() and
            (distances[:,0]==key).all() and np.array_equal(distances[:,1],np.arange(1,n+1)) and
            ((distances[:,2]>=0)&(distances[:,2]<=.5)).all(),('measurement rows',key))
    identity=distances[:,3:].astype(int)
    require(np.array_equal(distances[:,3:],identity),'indices')
    empty=distances[:,2]==.5
    require((identity[empty]==-1).all(),'missing hit')
    for k,j,i in np.unique(identity[~empty],axis=0):
        require(0<=k<len(parts) and 0<=j<parts[k]['instances'] and 0<=i<parts[k]['faces'],
                ('bad hit',k,j,i))
    steps=item['arrivals']
    require(len(steps)==len(ids) and steps[0]==0 and steps[-1]==n and
            min(np.diff(steps))>0 and sum(item['floors'].values())==n+1, ('stop indices',key))
    require(np.array_equal(points[[0,-1],2:],np.array([item['origin'],item['end']])), 'ends')
    for i,k in zip(steps,ids):
        require(math.dist(points[i,2:],graph['stops'][str(k)])<=.001,('entry',key,k))
    delta=np.diff(points[:,2:],axis=0)
    ds=np.linalg.norm(delta[:,:2],axis=1)
    dz=delta[:,2]
    require(0<ds.min() and ds.max()<=.104002 and dz.min()>=-.028001 and dz.max()<=.026001
            and abs(ds.sum()-item['metres'])<.00001 and
            abs(item['maxUp']-dz.max(initial=0))<1.e-10 and
            abs(item['maxDown']+dz.min(initial=0))<1.e-10,('physical stride',key))
    # Reconstruct the prescribed turns and sampling from the stops alone.
    # Compare XY at every step and each Z at its original turn.
    cursor=0
    edge_by_id={frozenset((e['a'],e['b'])):e for e in graph['edges']}
    for leg,(p,q) in enumerate(zip(ids,ids[1:])):
        e=edge_by_id[frozenset((p,q))]
        path=[graph['stops'][str(p)],*(e['via'] if p==e['a'] else e['via'][::-1]),
              graph['stops'][str(q)]]
        for left,right in zip(path,path[1:]):
            m=math.ceil(math.dist(left[:2],right[:2])/.104)
            line=np.linspace(left[:2],right[:2],m+1)
            actual=points[cursor:cursor+m+1,2:4]
            require(actual.shape==line.shape and np.max(np.abs(actual-line))<1.e-6 and
                    abs(points[cursor+m,4]-right[2])<=.018001, ('turn',key,cursor))
            cursor+=m
        require(cursor==steps[leg+1], ('count',key,leg))
    i=int(np.argmin(distances[:,2]))
    proto,j,f=map(int,identity[i])
    return dict(a=a,b=b,ids=ids,steps=n,metres=item['metres'],max_up_m=item['maxUp'],
                max_down_m=item['maxDown'],minimum_m=float(distances[i,2]),
                hit=(None if proto<0 else [i+1,parts[proto]['key'],j,f]),
                floors=item['floors']), points


def audit(site,links,out):
    graph=load(out/'paths.json')
    scan=load(out/'scan.json')
    require(graph==assemble(original(site,links),graph['origin'],graph['edges']),'network')
    for k,p in [('report','report.json'),('points','points.txt'),('distances','distance.txt')]:
        require(scan[k]==digest(out/p),('changed results',k))
    require(scan['layout']==digest(links/'layout.txt') and scan['code']==code(),'scan inputs')
    parts=load(site/'campus.json')['parts']
    spec=load(out/'report.json')
    require(spec['samples']==scan['points'] and spec['graph']==digest(out/'paths.json') and
            spec['model']==graph['model'] and spec['scene']==graph['scene'] and
            spec['mode'] in ('links','matrix'),'replay identity')
    lengths,complete=adjacency(graph)
    direct=spec['mode']=='links'
    pairs=lengths if direct else complete
    require([(v['a'],v['b']) for v in spec['rows']]==sorted(pairs),'pair coverage')
    measurements=np.loadtxt(out/'distance.txt',ndmin=2)
    offset=0
    rows=[]
    samples=[]
    with (out/'points.txt').open('rb') as f:
        for item in spec['rows']:
            a,b=item['a'],item['b']
            ids=item['ids']
            d=sum(lengths[p,q] for p,q in zip(ids,ids[1:]))
            require(ids[0]==a and ids[-1]==b and len(ids)==len(set(ids)) and
                    abs(item['metres']-pairs[a,b])<.00001 and abs(item['metres']-d)<.00001,
                    ('route length',a,b))
            require(item['error'] is None,('trip stopped',a,b,item['error']))
            count=item['count']
            raw=b''.join(f.readline() for i in range(count+1))
            batch=measurements[offset:offset+count]
            result,pts=contacts(graph,item,raw,batch,parts)
            rows.append(result)
            samples.append(pts)
            offset+=count
        require(offset==len(measurements)==scan['stats']['segments'] and f.read()==b'','stride count')
    # Independent XY pose envelopes include feet and hands at all heights
    # overlapping the traveller, even outside the triangle scan's Z slab.
    trace=np.vstack(samples)
    figure=swept(site,trace[:,2:],trace[:,1]==0)
    require(figure['segments']==offset,'figure trace')
    nearest=min((p['m'] for p in figure['nearest']),default=1.)
    closest=min(rows,key=lambda v:v['minimum_m'])
    for k in ('a','b','hit','minimum_m'):
        print(k,closest[k])
    print('figure',nearest,'steps',offset)
    require(nearest>=.385 and closest['minimum_m']>=.3851,'insufficient clearance')
    report=dict(graph=spec['graph'],model=graph['model'],scene=graph['scene'],mode=spec['mode'],
                samples=spec['samples'],distances=scan['distances'],replay=scan['report'],
                layout=scan['layout'],sweep=scan['stats'],radius_m=.385,guard_m=.0001,
                figure_min_m=nearest,minimum_m=closest['minimum_m'],stride_count=offset,
                peak_up_m=max(r['max_up_m'] for r in rows),peak_down_m=max(r['max_down_m'] for r in rows),
                metres=sum(r['metres'] for r in rows),figures=figure['figures'],pairs=len(rows),
                stations=sorted({a for a,b in pairs}),rows=rows)
    return report

def publish(site,links,tool,base,out):
    data=load(base)
    original_data=original(site,links)
    graph=assemble(original_data,data['origin'],data['edges'])
    require(set(data)=={'origin','edges'},'unexpected graph fields')
    out.mkdir(exist_ok=True)
    record=dict(schema='SZ01-level/1',source=digest(base),network=graph['origin'],
                model=graph['model'],scene=graph['scene'],contacts=digest(links/'contacts.bin'),
                binary=digest(tool),code=code())
    if not (out/'inputs.json').exists():
        require(not list(out.iterdir()), 'use a new output folder')
        write(out/'inputs.json',record)
    require(load(out/'inputs.json')==record,'run changed')
    results={}
    for mode in ('links','matrix'):
        for i in range(1,100):
            folder=out/f'{mode}_{i:02d}'
            if (folder/'scan.json').is_file():
                break
            if not folder.exists():
                replay(site,links,tool,graph,folder,mode=='matrix')
                break
        require(load(folder/'paths.json')==graph,'edition mismatch')
        result=audit(site,links,folder)
        require(result['mode']==mode,'mode')
        results[mode]=result
        print(mode,result['pairs'],result['metres'],result['minimum_m'])
    require(results['links']['graph']==results['matrix']['graph'],'different stops')
    target=out/'verified.json'
    summary=dict(record=record,**results)
    if target.exists():
        require(load(target)==summary,'report change')
    else:
        write(target,summary)
    return graph,summary


if __name__=='__main__':
    app=ArgumentParser(description=__doc__)
    app.add_argument('action',choices=['probe','seek','screen','publish'])
    app.add_argument('site',type=Path)
    app.add_argument('links',type=Path)
    app.add_argument('out',type=Path)
    app.add_argument('--input',type=Path)
    app.add_argument('--tool',type=Path)
    a=app.parse_args()
    source=original(a.site,a.links)
    if a.action=='probe':
        call(a.links/'contacts.bin','level_probe',[a.links/'direct1',a.out])
    elif a.action=='seek':
        seek(a.links,a.input,a.out)
    elif a.action=='screen':
        data=load(a.input)
        plan=assemble(source,data['origin'],data['edges'])
        replay(a.site,a.links,a.tool,plan,a.out)
    else:
        publish(a.site,a.links,a.tool,a.input,a.out)
