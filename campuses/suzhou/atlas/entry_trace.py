"""Read the tested entry walks, including true stair contacts, for the plan."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'web'))
from entryproof import tracks,digest,read,need


def split_levels(tour,slices,xyz):
    """New stages share one contact. Never splice a chord across a stairwell."""
    levels=np.array([s['z'] for s in slices])
    labels=[s['label'] for s in slices]
    need(len(levels)>0 and (np.diff(levels)>0).all(),'wrong layer order')
    need(len(xyz)>1 and xyz.shape[1:]==(3,) and np.isfinite(xyz).all(),'non-finite path')
    order=np.argmin(np.abs(xyz[:,2,None]-levels[None,:]),axis=1)
    cuts=np.flatnonzero(np.r_[True,np.diff(order)!=0]).tolist()
    floors=[order[j] for j in cuts]
    need([labels[f] for f in floors]==[f'{f}F' for f in tour['levels']] and
         (len(cuts)>1)==tour['stairs'] and all(abs(a-b)==1 for a,b in zip(floors,floors[1:])),
         (tour['key'],'unexpected floor sequence'))
    stops=[dict(first=i,last=j,label=labels[f]) for i,j,f in
           zip(cuts,cuts[1:]+[len(xyz)-1],floors,strict=True)]
    need(all(s['last']>s['first'] for s in stops),'degenerate stair leg')
    delta=np.diff(xyz,axis=0)
    length=np.linalg.norm(delta[:,:2],axis=1)
    need((length>0).all() and length.max()<=.135001 and abs(length.sum()-tour['metres'])<.01
         and np.abs(delta[:,2]).max()<=(.181 if tour['stairs'] else .02601),'stride')
    trace=np.c_[np.r_[0.,np.cumsum(length)],xyz].round(8).tolist()
    return dict(trace=trace,stops=[],sections=stops)


def entrance(root,web,scene,files):
    folder=root/'qa/recheck1'
    report=read(folder/'entrance.json')
    names={'routes.json','check.json','poses.txt','samples.txt','verify.csv','dense.txt','dense.csv'}
    need(report['model']==web['model'] and report['scene']==scene and
         report['files'].keys()==names and
         all(digest(folder/k)==v for k,v in report['files'].items()),'entrance proof')
    doc,tours,groups=tracks(root/'site',folder)
    need(tours==web['indoor'][8:] and report['rates']==[1,8] and
         report['samples']==report['overall']['samples']==74744 and
         report['rays']==62*report['samples'] and report['max_xyz_step_m']<=.010001 and
         report['contacts_per_rate']==sum(len(g)-1 for g in groups)==5336,'entrance sampling')
    paths={}
    for tour,poses,result in zip(tours,groups,report['results'],strict=True):
        key=tour['key']
        need(key==result['key'] and key not in paths and
             result['contacts']['samples']==len(poses) and result['step_free']!=tour['stairs'] and
             result['all']['side_min_m']>=(.18 if tour['stairs'] else .385) and
             result['all']['above_min_m']>=.1 and
             abs(result['walk']-tour['metres'])<.01,key)
        layers=web['cutmap']['buildings'][tour['building']]
        paths[key]=split_levels(tour,layers,poses[:,3:6]-np.array([.0,.0,1.63]))
    need(sum(len(p['sections']) for p in paths.values())==15 and len(paths)==7 and
         len(doc['results'])==14,'entrance coverage')
    files.add(folder/'entrance.json','proof/entrance.json')
    return paths
