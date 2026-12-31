"""Cross-check the two lift journeys at two speeds and on the full triangle stream."""
from argparse import ArgumentParser
from io import StringIO
from pathlib import Path
from hashlib import sha256
import json
import math
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from high_tours import galleries,require,WEB,NORTH_END,SOUTH_END,MODEL
from levelreport import motion,profile,coverage,digest,read,load_hits,swept,conflicts
from stair_frame import SCENE
from geometry import AXIS
from stair_replay import write

RATES=(1,8)


def walking(poses):
    """Keep every ground contact. Split at car travel, not at thresholds."""
    rows=[]
    number=0
    checkpoints=[]
    for track in (1,2):
        trip=poses[poses[:,0]==track,3:6]
        require(len(trip)>2 and np.isfinite(trip).all(),'empty trip')
        cut=np.flatnonzero(abs(np.diff(trip[:,2]))>.02601)+1
        require(len(cut)==2,'two lifts per journey')
        for i,p in enumerate(np.split(trip,cut)):
            number+=1
            part=[p[0]]
            for a,b in zip(p,p[1:]):
                # The original driver can take a 13.5 cm stride. Split
                # linearly so that the general continuous tester can run.
                n=math.ceil(math.dist(a,b)/.10)
                require(1<=n<=2,'excessive stride')
                if n==2:
                    part.append((a+b)/2.)
                part.append(b)
            rows.extend((number,j,*v) for j,v in enumerate(part))
            if i!=1:
                continue
            c,s=math.cos(AXIS),math.sin(AXIS)
            local=p@np.array([[c,-s,0],[s,c,0],[0,0,1.]])
            edge=local[(local[:,0]>14.)&(local[:,0]<17.)]
            low,high=edge[:,1].min(),edge[:,1].max()
            require(abs(low-SOUTH_END)<.001 and abs(high-NORTH_END)<.001,'missed window')
            checkpoints.append(dict(key=track,low=float(low),high=float(high),
                                    height_m=[float(edge[:,2].min()),float(edge[:,2].max())]))
    return np.array(rows),checkpoints


def sweep(tool,mesh,layout,points,out):
    route=StringIO()
    np.savetxt(route,points,fmt='%d %d %.15g %.15g %.15g')
    data=route.getvalue().encode('ascii')
    reply=subprocess.run([tool,mesh,layout],input=data,capture_output=True,check=True)
    dist=np.loadtxt(StringIO(reply.stdout.decode('ascii')))
    steps=points[points[:,1]>0]
    require(dist.shape==(len(steps),6) and np.array_equal(dist[:,:2],steps[:,:2])
            and np.isfinite(dist).all(),'strip result')
    ids=np.nonzero(dist[:,2]<.5)[0]
    names=[line.split()[0] for line in layout.read_text().splitlines()]
    count=int(layout.read_text().splitlines()[0].split()[2])
    keys=names[-count:]
    require(count>1000 and len(keys)==count and len(set(keys))==count,'part order')
    nearest=[]
    for j in sorted(ids,key=lambda j:dist[j,2])[:4]:
        k,i,d,part,instance,f=dist[j]
        require(0<=int(part)<count and instance>=0 and f>=0,'strip index')
        nearest.append(dict(leg=int(k),step=int(i),m=float(d),key=keys[int(part)],
                            instance=int(instance),face=int(f),eye=steps[j,2:].tolist()))
    result=dict(legs=int(dist[-1,0]),tested=len(dist),below_half_m=len(ids),
                source=sha256(data).hexdigest(),response=sha256(reply.stdout).hexdigest(),
                minimum_capped_m=float(dist[:,2].min()),witness=nearest,
                coverage=reply.stderr.decode('ascii').strip())
    print('continuous',result['tested'],result['minimum_capped_m'],nearest[:1],flush=True)
    require(result['minimum_capped_m']>=.385,'insufficient lateral gap')
    if out:
        with out.open('xb') as f:f.write(reply.stdout)
    return result


def verify(site,links,out,tool):
    mesh=site/'mesh.bin'
    require(digest(mesh)==MODEL and digest(site/'campus.json')==SCENE,'N8 scene')
    with (links/'contacts.bin').open('rb') as f:
        n=int.from_bytes(f.read(4),'little')
        contact=json.loads(f.read(n))['meta']
    lines=read(out/'routes.json')
    require(lines==json.loads(json.dumps(galleries(contact),allow_nan=False)),'route transcript')
    run=read(out/'check.json')
    require(not run['failed'] and len(run['results'])==4 and run['model']==MODEL,'playback')
    table=load_hits(out/'verify.csv')
    poses,totals=motion(out,table)
    require(not conflicts(table).any() and table[:,6].min()>=.385,'point collision')
    require(np.abs(table[:,9]-1.63).max()<=.002,'lost floor')
    totals['directions']=coverage(table)
    heads=np.r_[True,np.diff(poses[:,0]%100)!=0]
    people=swept(site,poses[:,3:],heads)
    require(heads.sum()==4 and min((g['m'] for g in people['nearest']),default=1.)>=.385,'figure')
    expected=set()
    reference={}
    for j,r in enumerate(run['results']):
        rate,index=RATES[j//2],j%2
        item=lines[index]
        track=index+1+(1000 if rate==8 else 0)
        require(r['name']==item['key'] and r['rate']==rate and r['rides']==len(item['events'])==2
                and r['drift']<.004 and r['peak']<=.02601 and r['ride_floor']<.001
                and abs(r['walk']-item['metres'])<.001,'journey')
        for extra,total in ((0,r['contacts']+1),(100,r['aboard']),(200,r['waiting'])):
            expected.add(track+extra)
            s=table[table[:,0]==track+extra]
            require(len(s)==total and (np.diff(s[:,2])>0).all(),'sample sequence')
            if not extra:
                require(np.array_equal(s[:,2],np.arange(total)),'missing stride')
        key=item['key']
        trace=profile(poses,track,item)
        if rate==1:
            reference[key]=trace
        else:
            require(reference[key]==trace,'speed dependent path')
    require(set(table[:,0])==expected,'unknown track')
    dots,turns=walking(poses)
    swept_static=sweep(tool,mesh,out/'static.txt',dots,None)
    require(swept_static['legs']==6,'walk spans')
    totals['figure']=people
    return dict(model=MODEL,scene=SCENE,packed=digest(links/'contacts.bin'),rates=run['results'],
                checks=totals,windows=turns,strip=swept_static,
                results={k:digest(out/k) for k in ('check.json','verify.csv','routes.json',
                         'samples.txt','poses.txt','static.txt','moving.txt')},
                tools={p.name:digest(p) for p in [HERE/k for k in
                        ('high_tours.py','high_proof.py','strip.cpp','inside.cpp','figures_check.py')]
                      +[WEB/k for k in ('level.test.js','levelwalk.js','levelcheck.py','levelreport.py',
                                        'lifts.js','walk.js')]})


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','links','out','tool','record'):
        cli.add_argument(k,type=Path)
    args=cli.parse_args()
    report=verify(args.site,args.links,args.out,args.tool)
    write(args.record,report)
    require(read(args.record)==report,'round trip')
    print('poses',report['checks']['poses'],'sha256',digest(args.record))
