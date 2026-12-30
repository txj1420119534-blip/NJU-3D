"""Assemble candidate links. Node must replay the result before publishing."""
import argparse
import hashlib
import json
from math import dist,isfinite
from pathlib import Path

# 14 is a raised turf viewpoint. The path on its north side is at grade.
DECK=[-403.5141,-609.1648,.046]


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def stop(n):
    if type(n) is int and 1<=n<=59:
        return n
    if n==DECK:
        return 14
    raise ValueError(n)


def compile_graph(model,folders,ignore,output,base=None):
    scene=json.loads((model/'campus.json').read_text())
    mesh=digest(model/'mesh.bin');source=digest(model/'campus.json')
    nodes={}
    candidates={}
    protected=set()
    if base:
        prior=json.loads((base/'pathways.json').read_text())
        if (prior['version'],prior['model'],prior['scene'])!=(1,mesh,source):
            raise ValueError('Base graph does not correspond to this scene')
        nodes={stop(int(i)):p for i,p in prior['stops'].items()}
        for i,p in nodes.items():
            ref=(DECK[:2]+[DECK[2]+1.63] if i==14 else scene['cameras'][f'At{i:02}']['eye'])
            if not dist(p,ref)<=.001:
                raise ValueError((i,p,ref))
        for row in prior['edges']:
            a,b=row['a'],row['b']
            key=(a,b)
            if key in candidates or not a<b:
                raise ValueError(key)
            line=[nodes[a],*row['via'],nodes[b]]
            distance=sum(dist(p[:2],q[:2]) for p,q in zip(line,line[1:]))
            if not all(len(p)==3 and all(map(isfinite,p)) for p in line) or not 0<distance<5000:
                raise ValueError('Malformed base path')
            protected.add(key)
            candidates[key]=(distance,row['via'],None)
    for folder in folders:
        for path in sorted(folder.glob('*.json')):
            if path.stem in ignore:
                continue
            row=json.loads(path.read_text())
            if row['model']!=mesh:
                raise ValueError(f'Stale path {path}')
            if not row['reached']:
                continue
            ask=row['request']
            a,b=stop(ask['a']),stop(ask['b'])
            key=tuple(sorted([a,b]))
            if a==b:
                raise ValueError(key)
            if key in protected:
                continue
            points=[[round(v,6) for v in p] for p in row['points']]
            for i,target in [(a,points[0]),(b,points[-1])]:
                ref=(DECK[:2]+[DECK[2]+1.63] if i==14 else scene['cameras'][f'At{i:02}']['eye'])
                if dist(ref,target)>.001 or nodes.setdefault(i,target)!=target:
                    raise ValueError((path,i,ref,nodes.get(i),target))
            if key in candidates and candidates[key][0]<=row['length']:
                continue
            if b<a:
                points.reverse()
            candidates[key]=(row['length'],points[1:-1],ask)
    if set(nodes)!=set(range(1,60)):
        raise ValueError('Missing points '+str(set(range(1,60))-nodes.keys()))
    visited={1}
    for _ in range(58):
        for a,b in candidates:
            if a in visited or b in visited:
                visited.update((a,b))
    if len(visited)!=59:
        raise ValueError('Disconnected '+str(nodes.keys()-visited))
    output.mkdir()
    data={'version':1,'model':mesh,'scene':source,
          'stops':{k:nodes[k] for k in sorted(nodes)},
          'edges':[dict(a=a,b=b,via=candidates[a,b][1]) for a,b in sorted(candidates)]}
    requests=[candidates[k][2] for k in sorted(candidates) if k not in protected]
    for name,body in [('pathways',data),('requests',requests)]:
        with (output/(name+'.json')).open('x') as f:
            head=body if name=='requests' else body.pop('edges')
            if name=='pathways':
                f.write(json.dumps(body,separators=(',',':'))[:-1]+',\n"edges":')
            f.write('[\n'+',\n'.join(json.dumps(row,separators=(',',':')) for row in head)+'\n]')
            f.write(('}' if name=='pathways' else '')+'\n')
    print(len(nodes),'stops',len(candidates),'links',round(sum(c[0] for c in candidates.values()),3),'m')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('folders',nargs='+',type=Path)
    parser.add_argument('--ignore',nargs='*',default=[])
    parser.add_argument('--base',type=Path,help='Preserve all edges in this directory and add new ones')
    config=parser.parse_args()
    compile_graph(config.model,config.folders,config.ignore,config.output,config.base)
