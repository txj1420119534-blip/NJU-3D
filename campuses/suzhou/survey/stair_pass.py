"""Use the web viewer's actual movement code on both arrangements.

The 2023 layout crosses the old centreline. Check an alternating route, its
reverse and lateral perturbations, as well as expected stops in both models.
"""
import argparse
import hashlib
import json
from math import hypot
from pathlib import Path
import subprocess
import sys

import numpy as np
from shapely.geometry import box,LineString

HERE=Path(__file__).resolve().parent
WEB=HERE.parent/'web'
sys.path.insert(0,str(HERE))
from stair_replay import point,variant,write,digest
from stair_frame import BEFORE,AFTER,base,require
sys.path.append(str(WEB))
from pack import pack_assets,terse

PATH=[(0,166.2),(.46,162.),(1.54,159.8),(1.54,157.12),
      (-.04,155.37),(-.04,151.23),(-1.26,148.79),(-1.26,145.98),
      (0.,142.),(0.,130.3)]
JS=('reflection','draw','walk','test_stream')


def course(line,offset=0.):
    xy=[]
    for (u,d),(v,e) in zip(line,line[1:]):
        count=int(hypot(u-v,d-e)/.083)+1
        for i in range(count):
            t=i/count
            xy.append([u+(v-u)*t+offset,d+(e-d)*t])
    xy.append([line[-1][0]+offset,line[-1][1]])
    return [[*point(x,-d,base(d)+1.63)] for x,d in xy]


def minimum(line,boards,offset):
    rope=LineString([(x+offset,d) for x,d in line])
    return [rope.distance(box(x-w/2,d-.231,x+w/2,d+.231)) for x,d,w,z in boards]


def routes(boards):
    tests=[]
    for dx in (0.,-.18,.18):
        separation=minimum(PATH,boards,dx)
        require(min(separation)>=.385,'panel corridor')
        for way in ['up','down']:
            path=course(PATH,dx)
            if way=='down':
                path.reverse()
            tests.append(dict(name=f'{way}{dx:+.2f}',points=path,separation=separation))
    tests.append(dict(name='axis',points=course([(0.,166.2),(0.,130.3)])))
    tests.append(dict(name='no_stairs',level=True,points=course(PATH)))
    for i,(x,d,w,h) in enumerate(boards):
        approach=min(PATH,key=lambda row:abs(row[1]-d))[0]
        if x-w*.5-.4<approach<x+w*.5+.4:
            approach=0.
        require(abs(approach-x)>w*.5+.385,('rail start',i))
        tests.append(dict(name=f'cross_{i}',points=course([(approach,d),(x,d)]),
                          edge=abs(x-approach)-w*.5))
    return tests


def exercise(path,boards):
    tests=routes(boards)
    meta,raw=pack_assets(path,contacts_only=True)
    spec=terse(dict(meta=meta,tests=tests)).encode('utf8')
    source='\n'.join((WEB/(k+'.js')).read_text() for k in JS)
    source+='\n'+(HERE/'stair_pass.js').read_text()
    proc=subprocess.run(['node','-e',source],input=len(spec).to_bytes(4,'little')+spec+raw,
                        stdout=subprocess.PIPE,check=True)
    rows=json.loads(proc.stdout)
    require([r['name'] for r in rows]==[r['name'] for r in tests],'movement row order')
    print('stream',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
    for test,row in zip(tests,rows):
        name=row['name']
        if 'separation' in test:
            row['minimum']=min(test['separation'])
        if 'edge' in test:
            row['edge']=float(test['edge'])
        row['total']=len(test['points'])-1
        print(name,row['count'],row['total'],row['distance'],row.get('minimum'),row.get('edge'),flush=True)
    return dict(input=hashlib.sha256(spec).hexdigest(),stream=hashlib.sha256(raw).hexdigest(),rows=rows)


def check(report):
    for mode in ('before','after'):
        rows=report[mode]['rows']
        for row in rows:
            k=row['name']
            require(row['snapped'],(mode,k,'start'))
            if k=='axis' and mode=='after':
                require(row['count']<row['total'] and 7.3<row['distance']<8.5,'temporary stop')
            elif k=='no_stairs':
                require(row['count']<row['total'] and 2.<row['distance']<3.5,'step-free stop')
            elif k.startswith('cross_'):
                require(row['count']<row['total'] and -.2<row['edge']-row['distance']<.65,
                        (mode,k,'expected obstacle near edge'))
            else:
                require(row['count']==row['total'] and row['peak']<.262 and
                        row['maxZ']<.235 and row['finalZ']<.006,(mode,k,'incomplete'))
        for a,b in zip(rows[:6:2],rows[1:6:2]):
            require(abs(a['distance']-b['distance'])<1e-6,'different return travel')


def main(a):
    a.out.mkdir()
    with variant(a.site,a.out,{}) as (study,design):
        report=dict(path=PATH,design=design,before=exercise(a.site,BEFORE),
                    after=exercise(study,AFTER),scripts={p.name:digest(p)
                      for p in [*(WEB/(k+'.js') for k in JS),WEB/'pack.py',
                                HERE/'stair_pass.js',HERE/'stair_pass.py']})
    write(a.out/'trial.json',report)
    check(report)
    write(a.out/'walk.json',dict(verified=digest(a.out/'trial.json'),cases=24))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    main(p.parse_args())
