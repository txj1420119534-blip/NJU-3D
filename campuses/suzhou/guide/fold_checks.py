"""Replay recorded N8 movement against all geometry of the south return.

Separate truth sources: the original browser supplies positions and 100 lift
transforms; new broad phase and ray queries inspect the revised scene. Keep
both sets of hashes. No edited trace may be substituted for a failed path.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from high_proof import (MODEL,SCENE,walking,sweep,motion,coverage,digest,
                        conflicts,swept,require,read,write)
from levelcheck import partition
from band_render import TRIAL
import crown_site
import stair_flight
from frame import prepare

INPUTS={
    'links/contacts.bin':'ccced230bf978ae9556c4bbd630af6afe3a1d552c4100ca3a578a25624ce545e',
    'links/direct1/verify.txt':'1693a325b7506fa92f2f559e889a139ff18aaab05f0ac95a7d1e158ef98c4916',
    'levelgroup3/links_01/points.txt':'bfa777117c427f6251bd2ba78ba46039ed8937eacd92d4d488dc06ff433abcb3',
    'recheck1/poses.txt':'7f8535931b5706136e17725398f9a1af4e55c3b104ad360cf0b7fc61b485c2d4',
    'recheck1/dense.txt':'b56fc08df0aee72b019278cea95912e0a9e67d751d6412bc47f88bc4ce445446',
    'inside1/poses.txt':'6f48c7301b28576205444d968685c98ed97fb394409dcecfbfae4b514e6a6355',
    'high3/poses.txt':'1c7e62c072b4f96624b6ef960326825931ce065525cbef577b0a9743654f0e29'
}
PLAYBACK={'recheck1':(7,10686),'inside1':(8,77381),'high3':(2,13506)}


def cast(args,src,rows):
    with src.open('rb') as f:
        proc=subprocess.run(args,stdin=f,capture_output=True,check=True)
    table=np.loadtxt(StringIO(proc.stdout.decode('ascii')),skiprows=1,delimiter=',')
    require(table.shape==(rows,12) and np.isfinite(table).all(),'ray count')
    bad=conflicts(table)
    require(not bad.any(),('obstruction',src,int(bad.sum()),table[bad][:3]))
    stat=coverage(table)
    stat.update(rays=62*rows,source=digest(src),response=sha256(proc.stdout).hexdigest())
    print(src.parent.name,stat['samples'],stat['side_min_m'],stat['above_min_m'],flush=True)
    return table,stat


def streets(mesh,layout,root,tool):
    results={}
    for key,src,rows,paths in [('streets',root/'links/direct1/verify.txt',426180,204),
                               ('entry',root/'recheck1/dense.txt',74744,7)]:
        table,stat=cast([tool,mesh,layout],src,rows)
        points=np.loadtxt(src)
        require(points.shape==(rows,6) and np.array_equal(points[:,:3],table[:,:3])
                and np.abs(points[:,3:]-table[:,3:6]).max()<.0001,'ray origins')
        if key=='entry':
            routes=read(src.parent/'routes.json')
            require(len(routes)==paths and set(table[:,0])==set(range(1,8)),'entries')
            for i,item in enumerate(routes,1):
                side=.18 if item['stairs'] else .385
                require(table[table[:,0]==i,6].min()>=side,item['key'])
        else:
            pairs={tuple(v) for v in table[table[:,2]==1,:2]}
            require(len(pairs)==paths and {(b,a) for a,b in pairs}==pairs,'missing direction')
        stat['paths']=paths
        results[key]=stat
    return results


def journeys(site,root,tmp,tool,strip):
    result={}
    keys=[]
    mesh=site/'mesh.bin'
    for k,(num,rows) in PLAYBACK.items():
        src=root/k
        links=read(src/'routes.json')
        record=read(src/'check.json')
        require(record['model']==MODEL and not record['failed'] and len(links)==num
                and len(record['results'])==2*num,'playback')
        require([(r['rate'],r['name']) for r in record['results']]==
                [(rate,p['key']) for rate in (1,8) for p in links],'orders')
        keys.extend(item['key'] for item in links)
        table,stats=cast([tool,mesh,tmp/'static.txt',tmp/'moving.txt'],src/'poses.txt',rows)
        folder=tmp/k
        folder.mkdir()
        (folder/'poses.txt').symlink_to((src/'poses.txt').resolve())
        (folder/'moving.txt').symlink_to((tmp/'moving.txt').resolve())
        poses,totals=motion(folder,table)
        require(table[:,6].min()>=.385,'indoor lateral')
        heads=np.r_[True,np.diff(poses[:,0]%100)!=0]
        figures=swept(site,poses[:,3:],heads)
        require(heads.sum()==num*2 and min((v['m'] for v in figures['nearest']),default=1.)>=.385,
                'pedestrian conflict')
        stats.update(figure=figures,movers=totals['movers'],updates=totals['updates'],
                     rates=[1,8],routes=[p['key'] for p in links],moves=totals['poses'])
        if k=='high3':
            dots,stops=walking(poses)
            test=sweep(strip,mesh,tmp/'static.txt',dots,None)
            require(test['legs']==6 and test['tested']==12436,'gallery strip')
            stats.update(strip=test,windows=stops)
        result[k]=stats
    require(len(set(keys))==len(keys)==17,'indoor route set')
    return result


def check(site,delta,root,out,clearance,inside,strip):
    require(digest(site/'mesh.bin')==MODEL and digest(site/'campus.json')==SCENE,'source N8')
    require({k:digest(root/k) for k in INPUTS}==INPUTS,'recorded traces')
    out.mkdir()
    with TemporaryDirectory(dir=out,prefix='composite-') as d:
        tmp=Path(d)
        full=tmp/'site'
        info=crown_site.expand(site,delta,full)
        mesh=full/'mesh.bin'
        require(digest(mesh)==TRIAL,'different composite')
        layout=tmp/'layout.txt'
        prepare(full,layout,info)
        with (root/'links/contacts.bin').open('rb') as f:
            meta=json.loads(f.read(int.from_bytes(f.read(4),'little')))['meta']
        require(meta['model']==MODEL,'contact source')
        partition(meta,layout,tmp)
        hashes={p:digest(tmp/(p+'.txt')) for p in ['layout','static','moving']}
        doc=dict(model=TRIAL,base=MODEL,inputs=INPUTS,layout=hashes,
                 delta=digest(delta/'campus.json'),scene=digest(full/'campus.json'),
                 tools={p.name:digest(p) for p in (clearance,inside,strip,Path(__file__))})
        doc['flight']=stair_flight.audit(full,stair_flight.positions())
        # The SAT tester identifies each triangle with a tuple. Save
        # that identity as a JSON array to allow a strict read-back.
        for item in doc['flight']['witness'].values():
            require(len(item[1])==4,'flight witness')
            item[1]=list(item[1])
        require(doc['flight']['guaranteed_m']>=.4,'flight clearance')
        print('flight',doc['flight']['guaranteed_m'],flush=True)
        doc['indoor']=journeys(full,root,tmp,inside,strip)
        doc['outdoor']=streets(mesh,layout,root,clearance)
        points=np.loadtxt(root/'levelgroup3/links_01/points.txt')
        starts=points[:,1]==0
        require(starts.sum()==86 and len(points)==115846 and
                len(np.unique(points[starts,0]))==86,'level routes')
        check=sweep(strip,mesh,layout,points,None)
        check['legs']=int(starts.sum())
        require(check['tested']==115760,'level strip')
        doc['level']=check
        require({k:digest(root/k) for k in INPUTS}==INPUTS and digest(mesh)==TRIAL,'input drift')
        doc['rays']=sum(int(i['rays']) for key in ('outdoor','indoor') for i in doc[key].values())
        require(doc['rays']==37354814 and check['minimum_capped_m']>=.385,'ray totals')
    save=out/'report.json'
    write(save,doc)
    require(read(save)==doc,'receipt')
    print('verified',doc['rays'],digest(save),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('site','delta','root','out','clearance','inside','strip'):
        cli.add_argument(arg,type=Path)
    check(**vars(cli.parse_args()))
