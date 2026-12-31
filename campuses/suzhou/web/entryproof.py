"""Replay the seven entrance walks with a second, full-detail ray engine.

Check the entire original trace at both rates, then both the foot contacts
and interpolated stations with 3D spacing at most one centimetre.
Both rates traverse precisely the same polyline so cast the dense set once.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from levelreport import (need,digest,read,load_hits,swept,coverage,conflicts,write,GUIDE)
from entry_walk import itineraries


def tracks(model,folder):
    d=read(folder/'check.json')
    items=read(folder/'routes.json')
    need(d['model']==digest(model/'mesh.bin') and not d['failed'],'wrong scene or contact')
    need(len(items)==7 and len(d['results'])==14 and
         items==json.loads(json.dumps(itineraries(read(model/'campus.json')))),'review route source')
    with (folder/'poses.txt').open() as f:
        lines=[row.split() for row in f]
    need(all(row[0]=='D' for row in lines[:100]) and
         all(row[0]=='P' for row in lines[100:]),'lift moved')
    poses=np.array([row[1:] for row in lines[100:]],dtype=float)
    need(poses.shape[1:]==(6,) and np.isfinite(poses).all(),'bad position')
    pos=0
    parts=[]
    for i,test in enumerate(d['results']):
        rate=1 if i<7 else 8
        route=items[i%7]
        k=route['key']
        ident=i%7+1+1000*(rate==8)
        size=test['contacts']+1
        pts=poses[pos:pos+size]
        pos+=size
        need(test['name']==k and test['rate']==rate and test['rides']==test['calls']==0 and
             not route['events'] and not test['carriers'],(k,rate))
        need(len(pts)==size and np.all(pts[:,0]==ident) and
             np.array_equal(pts[:,2],np.arange(size)),(k,'order'))
        # The callback occurs just before FloorJourney advances to its
        # next leg. Verify each leg index and the terminal XY it denotes.
        legs=pts[1:,1]
        ends=np.flatnonzero(np.r_[np.diff(legs)!=0,True])
        targets=np.asarray(route['route'][1:])
        need(np.array_equal(legs[ends],np.arange(len(targets))) and
             np.linalg.norm(pts[ends+1,3:5]-targets,axis=1).max()<=.002,
             (k,'wrong leg or missed waypoint'))
        delta=np.diff(pts[:,3:],axis=0)
        step=np.linalg.norm(delta[:,:2],axis=1)
        peak=float(max(abs(delta[:,2])))
        need(step.min()>0 and step.max()<=.135001 and abs(step.sum()-test['walk'])<1.e-6
             and abs(test['walk']-route['metres'])<.01 and test['drift']<.004
             and abs(test['peak']-peak)<1.e-6 and peak<=(.181 if route['stairs'] else .02601),
             (k,'walk'))
        for j,z in [(0,route['start']),(-1,route['end'])]:
            need(np.linalg.norm(pts[j,3:5]-route['route'][j])<.001 and
                 abs(pts[j,5]-z-1.63)<.004,(k,'endpoint'))
        if rate==1:parts.append(pts)
        else:need(np.array_equal(pts[:,1:],parts[i%7][:,1:]),(k,'different playback'))
    need(pos==len(poses),'unrecognised steps')
    steps=np.loadtxt(folder/'samples.txt')
    need(np.array_equal(steps,np.vstack([p[1:] for p in parts])),'trace')
    return d,items,parts


def stations(parts):
    groups=[]
    for p in parts:
        delta=np.diff(p[:,3:],axis=0)
        # Include the vertical part of each riser in the sample density.
        count=np.ceil(np.linalg.norm(delta,axis=1)*100).astype(int)
        spans=np.repeat(np.arange(len(count)),count)
        q=np.cumsum(count)
        r=(1+np.arange(len(spans))-np.r_[0,q[:-1]][spans])/count[spans]
        xyz=np.vstack((p[0,3:],p[spans,3:]+r[:,None]*delta[spans]))
        need(np.max(np.linalg.norm(np.diff(xyz,axis=0),axis=1))<.010001,'spacing')
        need(np.allclose(xyz[q],p[1:,3:],atol=1.e-9,rtol=0.),'omitted contact')
        # First number = programme. Second = original contact when the
        # sample coincides with one, otherwise -1. Third = dense index.
        marks=np.full(len(xyz),-1)
        marks[np.r_[0,q]]=np.arange(len(p))
        groups.append(np.c_[np.full(len(xyz),p[0,0]),marks,np.arange(len(xyz)),xyz])
    return np.vstack(groups)


def compare_hits(raw,tab,parts):
    # Original columns are (itinerary, leg, stride). Dense columns
    # are (itinerary, stride or -1, dense index). Compare both to the
    # source pose trace before comparing all coordinates and ray results.
    common=tab[tab[:,1]>0]
    ids=np.vstack([p[1:,:3] for p in parts])
    need(raw.shape==common.shape and np.array_equal(raw[:,:3],ids)
         and np.array_equal(raw[:,[0,2]],common[:,[0,1]])
         and np.array_equal(raw[:,3:],common[:,3:]),'original stride ray mismatch')


def run(model,folder,step):
    d,items,parts=tracks(model,folder)
    path=stations(parts)
    target=folder/'dense.txt'
    if step=='prepare':
        with target.open('x') as f:np.savetxt(f,path,fmt=['%d']*3+['%.15g']*3)
        print('stations',len(path),'walked poses',sum(len(p) for p in parts)*2)
        return
    need(np.allclose(np.loadtxt(target),path,atol=1.e-8,rtol=0.),'changed poses')
    tab=load_hits(folder/'dense.csv')
    need(tab.shape==(len(path),12) and np.isfinite(tab).all()
         and np.array_equal(path[:,:3],tab[:,:3])
         and np.max(abs(path[:,3:]-tab[:,3:6]))<.0001,'bad read-back')
    raw=load_hits(folder/'verify.csv')
    compare_hits(raw,tab,parts)
    heads=path[:,2]==0
    people=swept(model,path[:,3:6],heads)
    need(min((q['m'] for q in people['nearest']),default=1.)>=.385,'near a figure')
    results=[]
    for i,spec in enumerate(items,1):
        k=spec['key']
        p=tab[tab[:,0]==i]
        side=.18 if spec['stairs'] else .385
        bad=conflicts(p)|(p[:,6]<side)
        need(not bad.any(),(k,'obstruction',int(bad.sum()),p[bad][:4]))
        contacts=p[p[:,1]>=0]
        need(np.array_equal(contacts[:,1],np.arange(len(parts[i-1]))),(k,'contact keys'))
        results.append(dict(key=k,contacts=coverage(contacts),all=coverage(p),
                            step_free=not spec['stairs'],peak=d['results'][i-1]['peak'],
                            walk=d['results'][i-1]['walk']))
    need(int(heads.sum())==7 and people['figures']==559,'sweep')
    hashes={k:digest(folder/k) for k in ('routes.json','check.json','poses.txt','samples.txt',
                                        'verify.csv','dense.txt','dense.csv')}
    code={p.name:digest(p) for p in [HERE/k for k in
        ('entryproof.py','entry_walk.py','forum.py','gateway.py','levelwalk.js',
         'level.test.js','levelcheck.py','levelreport.py','test_stream.js','walk.js')]
         +[GUIDE/'figures_check.py',GUIDE/'refine.py',GUIDE/'clearance.cpp',HERE.parent/'film/preview.cpp']}
    pitch=np.linalg.norm(np.diff(path[:,3:],axis=0)[~heads[1:]],axis=1)
    doc=dict(model=d['model'],scene=digest(model/'campus.json'),files=hashes,code=code,
             max_xyz_step_m=float(pitch.max()),eye_path_m=float(pitch.sum()),
             rates=[1,8],contacts_per_rate=sum(len(p)-1 for p in parts),spacing_limit_m=.01,
             horizontal_m=sum(q['walk'] for q in results),samples=len(path),rays=len(path)*62,
             figures=people,overall=coverage(tab),results=results)
    print(doc['overall'],doc['horizontal_m'],doc['rays'],people['nearest'][:1])
    write(folder/'entrance.json',doc,True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('step',choices=('prepare','report'))
    p.add_argument('model',type=Path)
    p.add_argument('folder',type=Path)
    run(**vars(p.parse_args()))
