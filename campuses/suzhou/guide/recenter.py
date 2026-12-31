"""Local alternatives to the 59-stop walk, without editing the placed objects.

These are proposals only. A successful candidate must also be traversed by
GroundTrip, in both directions, and swept again along its actual eye path.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip
import json
import math
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from level import write,load,require,digest

MODEL='21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53'
NETWORK='64dc22ea3d4d58e103e6673fe2dbd91fb757a5312fb3ecb93fd47f2d1ff79457'


def inputs(d):
    record=load(d/'verify.json')
    graph=load(d/'pathways.json')
    require(digest(d/'pathways.json')==record['graph']==NETWORK and
            digest(d/'verify.txt')==record['samples'] and graph['model']==MODEL,'recorded movement')
    points=np.loadtxt(d/'verify.txt')
    base={}
    first=0
    for j,item in enumerate(record['results'],1):
        key=(item['a'],item['b'])
        count=item['count']
        chunk=points[first:first+count]
        require((chunk[:,:2]==key).all() and np.array_equal(chunk[:,2],np.arange(1,count+1)),
                'step keys')
        first+=count
        base[key]=j,np.vstack([graph['stops'][str(key[0])],chunk[:,3:]])
    require(len(base)==204 and len(points)==first==426180,'trace count')
    return graph,base


def xyz(d,t,p):
    return np.stack([np.interp(d,t,x) for x in p.T],axis=-1)


def stride(points):
    return np.r_[0,np.cumsum(np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1))]


def line(g,a,b):
    choices=[e for e in g['edges'] if {a,b}=={e['a'],e['b']}]
    require(len(choices)==1,'edge')
    e=choices[0]
    middle=e['via'] if e['a']==a else e['via'][::-1]
    return np.array([g['stops'][str(a)],*middle,g['stops'][str(b)]])


def regions(g,base,table,limit):
    require(table.shape==(426180,6) and np.isfinite(table).all(),'strip shape')
    cuts=np.searchsorted(table[:,0],np.arange(1,206))
    result=[]
    for (a,b),(j,poses) in base.items():
        data=table[cuts[j-1]:cuts[j]]
        require(np.array_equal(data[:,1],np.arange(1,len(poses))) and
                np.all(data[:,0]==j) and data[:,2].min()>=0,'strip ids')
        if a>b:continue
        bad=np.flatnonzero(data[:,2]<limit)
        if not len(bad):continue
        d=stride(poses)
        edges=stride(line(g,a,b))
        require(abs(d[-1]-edges[-1])<1.e-6,'line length')
        for block in np.split(bad,np.flatnonzero(np.diff(d[bad])>6.6)+1):
            head=d[block[0]]
            tail=d[block[-1]+1]
            row=data[block[data[block,2].argmin()]]
            result.append(dict(a=a,b=b,head=float(head),tail=float(tail),step=int(row[1]),
                               old=float(row[2]),part=list(map(int,row[3:]))))
    return result


def candidates(region,graph,base):
    a,b=region['a'],region['b']
    poses=base[a,b][1]
    d=stride(poses)
    edges=stride(line(graph,a,b))
    head=region['head']
    tail=region['tail']
    start=xyz(max(0,head-.42),d,poses)
    end=xyz(min(d[-1],tail+.42),d,poses)
    angle=math.atan2(end[1]-start[1],end[0]-start[0])
    ix=0
    for ramp in (2.65,1.47):
        turns=[max(0.,head-ramp),max(0.,head-.3),min(d[-1],tail+.3),min(d[-1],tail+ramp)]
        if min(np.diff(turns))<.05:continue
        interior=edges[(edges>turns[0]+.08)&(edges<turns[-1]-.08)]
        knots=np.unique(np.r_[turns,interior])
        knots=np.r_[knots[0],knots[1:][np.diff(knots)>.015]]
        track=xyz(knots,d,poses)
        weights=np.interp(knots,turns,[0,1,1,0])
        for phi in (90,-90,56,-56,124,-124):
            theta=angle+math.radians(phi)
            orientation=np.array([math.cos(theta),math.sin(theta)])
            for dist in (.035,.075,.115,.16,.23,.34,.5,.78,1.15):
                # First and last points remain fixed. Interpolate the old
                # height only for evaluating a possible lateral correction.
                row=track.copy()
                row[:,:2]+=np.outer(weights,orientation*dist)
                w=stride(row)
                if np.min(np.diff(w))<.01 or np.any(np.diff(w)<.55*np.diff(knots)):continue
                trial=np.linspace(w[0],w[-1],1+math.ceil(w[-1]/.093))
                at=np.unique(np.r_[trial,w])
                c=xyz(at,w,row)
                c[:,2]=np.interp(np.interp(at,w,knots),d,poses[:,2])
                if np.abs(np.diff(c[:,2])).max()>.229:continue
                ix+=1
                info=dict(curve=ix,dist=dist,angle=phi,ramp=ramp,ends=[turns[0],turns[-1]],
                          vertices=row.round(7).tolist(),extra=float(w[-1]-turns[-1]+turns[0]))
                yield info,c


def scan(mesh,layout,tool,streams):
    buf=BytesIO()
    total=0
    for j,arr in enumerate(streams,1):
        total+=len(arr)-1
        for k,(x,y,z) in enumerate(arr):
            buf.write(f'{j} {k} {x:.12f} {y:.12f} {z:.12f}\n'.encode('ascii'))
    reply=subprocess.run([tool,mesh,layout],input=buf.getvalue(),stdout=subprocess.PIPE,check=True)
    table=np.loadtxt(BytesIO(reply.stdout))
    require(table.shape==(total,6) and np.isfinite(table).all(),'segment count')
    require((table[:,2]>=0).all() and (table[:,2]<=.5).all(),'distance')
    return table


def search(site,links,tool,prev,out,limit):
    require(digest(site/'mesh.bin')==MODEL and .18<=limit<=.25,'N8')
    out.mkdir()
    graph,base=inputs(links/'direct1')
    table=np.loadtxt(prev)
    jobs=regions(graph,base,table,limit)
    candidates_by_id=[]
    streams=[]
    for i,job in enumerate(jobs):
        values=list(candidates(job,graph,base))
        for info,stream in values:
            candidates_by_id.append((i,info))
            streams.append(stream)
    print('regions',len(jobs),'candidates',len(streams),flush=True)
    hits=scan(site/'mesh.bin',links/'layout.txt',tool,streams)
    cuts=np.searchsorted(hits[:,0],np.arange(1,len(streams)+2))
    for j,(i,info) in enumerate(candidates_by_id,1):
        chunk=hits[cuts[j-1]:cuts[j]]
        require((chunk[:,0]==j).all() and np.array_equal(chunk[:,1],np.arange(1,len(streams[j-1]))),
                'candidate id')
        info['gap']=float(chunk[:,2].min())
        if info['gap']>=min(.181,jobs[i]['old']+.005):
            jobs[i].setdefault('trials',[]).append(info)
    for job in jobs:
        tests=job.setdefault('trials',[])
        def rank(t):
            return (-min(t['gap'],.267),t['dist']+.21*max(t['extra'],0),abs(90-abs(t['angle'])))
        tests.sort(key=rank)
        print(job['a'],job['b'],job['step'],round(job['old'],4),len(tests),
              [round(tests[0][k],4) for k in ('gap','dist','angle')] if tests else [],flush=True)
    doc=dict(source=NETWORK,model=MODEL,tool=digest(tool),distances=digest(prev),limit=limit,jobs=jobs)
    write(out/'alternatives.json',doc)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','links','tool','prev','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--limit',type=float,default=.185)
    search(**vars(cli.parse_args()))
