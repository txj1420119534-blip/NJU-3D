"""Audit the entire swept walking profile between browser contacts.

The .316 m allowance belongs to the ordinary walker on stairs. A result
from this file never qualifies a link for the step-free routing layer.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import gzip
import subprocess
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from approaches import slice_hull,read_model,apply,write,digest,load,require
from figures_check import streets as figures
from frame import prepare
from proof import proof
from recenter import MODEL,NETWORK


def eyes(folder):
    graph=load(folder/'pathways.json')
    replay=load(folder/'verify.json')
    require(digest(folder/'pathways.json')==replay['graph'] and graph['model']==MODEL
            and digest(folder/'verify.txt')==replay['samples'],'unbound walk')
    points=np.loadtxt(folder/'verify.txt')
    off=0
    seen=set()
    for j,row in enumerate(replay['results'],1):
        a,b=row['a'],row['b']
        count=row['count']
        sub=points[off:off+count]
        require((a,b) not in seen and row['ok'] and (sub[:,:2]==[a,b]).all()
                and np.array_equal(sub[:,2],np.arange(1,count+1)),'contact sequence')
        seen.add((a,b))
        off+=count
        yield j,(a,b),np.vstack([graph['stops'][str(a)],sub[:,3:]])
    require(len(seen)==204 and len(points)==off,'extra points')


def capture(mesh,layout,folder,tool):
    src=BytesIO()
    total=0
    for i,_,pts in eyes(folder):
        total+=len(pts)-1
        for j,(x,y,z) in enumerate(pts):
            src.write(f'{i} {j} {x:.17g} {y:.17g} {z:.17g}\n'.encode('ascii'))
    out=subprocess.run([tool,mesh,layout],input=src.getvalue(),stdout=subprocess.PIPE,check=True)
    require(out.stdout.count(b'\n')==total,'scanner truncated')
    return out.stdout


def closest(points,rows,parts,read):
    i=int(rows[:,2].argmin())
    d=float(rows[i,2])
    k,j,f=map(int,rows[i,3:])
    if d==.5:
        require(k==j==f==-1,'cap marker')
        return dict(m=d,step=None)
    require(0<=k<len(parts),'object index')
    v,faces,_,poses=read(parts[k])
    require(0<=j<len(poses) and 0<=f<len(faces),'instance or face index')
    world=apply(v[faces[f].astype(int)].astype(float),poses[j])
    a,b=points[i:i+2]
    lo=min(a[2],b[2])-1.63+.316
    hi=max(a[2],b[2])+.084
    line=sh.LineString([a[:2],b[:2]])
    hits=[]
    for tri in (world[:3],world[[0,2,3]]):
        hull=slice_hull(tri,lo,hi)
        if hull is None:continue
        ray=sh.shortest_line(line,hull)
        hits.append((float(ray.length),sh.get_coordinates(ray).tolist()))
    require(hits,'empty clipped hull')
    gap,xy=min(hits)
    require(abs(gap-d)<.000002,'independent clearance')
    return dict(m=d,step=i+1,object=parts[k]['key'],instance=j,face=f,
                independent=gap,xy=xy,z=[lo,hi],eye=points[i+1].tolist())


def check_segments(folder,buf,parts,read):
    rows=np.loadtxt(BytesIO(buf))
    require(rows.ndim==2 and rows.shape[1]==6 and np.isfinite(rows).all()
            and np.array_equal(rows[:,3:],rows[:,3:].astype(int)),'distances')
    require(rows[:,2].min()>=0 and rows[:,2].max()<=.5,'limits')
    off=0
    traces={}
    for j,key,pts in eyes(folder):
        k=len(pts)-1
        sub=rows[off:off+k]
        require((sub[:,0]==j).all() and np.array_equal(sub[:,1],np.arange(1,k+1)),'steps')
        check=closest(pts,sub,parts,read)
        traces[key]=dict(a=key[0],b=key[1],steps=k,below=int((sub[:,2]<.18).sum()),
                         closest=check,raw=sha256(pts.tobytes()).hexdigest())
        off+=k
    require(off==len(rows),'leftover')
    index=int(rows[:,2].argmin())
    pair=list(traces)[int(rows[index,0])-1]
    low=traces[pair]
    return dict(steps=off,minimum=low,below=int((rows[:,2]<.18).sum()),
                affected=sum(v['below']>0 for v in traces.values()),
                verified=sum(v['closest']['step'] is not None for v in traces.values()),
                digest=sha256(buf).hexdigest(),paths=list(traces.values()))


def run(site,folder,tool,out,mode):
    # A pass over the recorded eyes is useful only for the exact
    # floor, height, route and ray file to which those eyes belong.
    proof(SimpleNamespace(folder=folder,model=site,links_only=True))
    data,read=read_model(site)
    graph=digest(folder/'pathways.json')
    require(digest(site/'mesh.bin')==MODEL and ((graph==NETWORK)==(mode=='source')),'edition')
    out.mkdir()
    layout=out/'layout.txt'
    prepare(site,layout,data)
    raw=capture(site/'mesh.bin',layout,folder,tool)
    (out/'segments.gz').write_bytes(gzip.compress(raw,compresslevel=1,mtime=0))
    require(gzip.decompress((out/'segments.gz').read_bytes())==raw,'compression')
    doc=check_segments(folder,raw,data['parts'],read)
    doc.update(graph=graph,model=MODEL,mode=mode,layout=digest(layout),
               samples=digest(folder/'verify.txt'),scanner=digest(tool),
               code={p:digest(HERE/p) for p in ('walking_scan.py','walking_strip.cpp',
                     'strip.cpp','approaches.py','figures_check.py','proof.py','../web/walk.js')})
    print(mode,doc['steps'],doc['below'],doc['verified'],doc['minimum'],flush=True)
    if mode=='source':
        require((doc['steps'],doc['below'],doc['affected'])==(426180,66,24),'reference changed')
    elif mode=='interim':
        require(doc['affected'] and doc['below']>0,'negative control should fail')
    else:
        require(doc['below']==0 and doc['minimum']['closest']['m']>=.18,'walk blocked')
        check=figures(site,folder)
        require(check['segments']==doc['steps'] and check['figures']==559,'human figures')
        doc['figures']=check
        print('figure',check['nearest'][0],flush=True)
    path=out/'receipt.json'
    write(path,doc)
    require(load(path)==doc,'readback')
    print(digest(path),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','folder','tool','out'):cli.add_argument(key,type=Path)
    cli.add_argument('mode',choices=('source','interim','accepted'))
    run(**vars(cli.parse_args()))
