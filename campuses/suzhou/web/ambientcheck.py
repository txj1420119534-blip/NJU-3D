"""Decode the packaged WebGL contact and MSAA comparisons independently.

The two near images share camera, geometry, resolution and reflection state.
The forecourt comparison uses the pre-occlusion renderbuffers so the only
difference tested there is raster sample count.
"""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np
from PIL import Image


DESKTOP=('TianshuRead','WenzhengHall','ArcSeats','TierTurn','BambooShade','PondG14','CourtG15')
TOUCH=('TianshuStair','GateInside','ArcSeats')


def require(cond,why):
    if not cond:raise ValueError(why)


def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def pixels(path,sha,size):
    require(digest(path)==sha,path)
    with Image.open(path) as im:
        require(im.format=='PNG' and im.size==size,path)
        return np.asarray(im.convert('RGBA'),dtype=np.int16)


def result(folder,sha):
    row=json.loads((folder/'proof.json').read_text())
    require(row['ok'] and row['sha256']==sha and row['part']==folder.name and
            row['screens'] and not row['issues'] and not row['network'],folder)
    for screen in row['screens']:
        p=folder/(screen['name']+'.png')
        with Image.open(p) as im:
            require(not screen['error'] and screen['software'] and im.format=='PNG' and
                    im.size==(screen['width'],screen['height']),p)
            im.verify()
    return row


def ambient(folder,sha):
    row=result(folder,sha)
    mode=folder.name=='ambient-touch'
    names=TOUCH if mode else DESKTOP
    require([s['name'] for s in row['screens']]==['near','disabled','restored'],folder)
    samples=row['lighting']
    expected=[(key,True) for key in (*names,'HallFace','All')]+[(names[0],False)]
    require([(r['name'],r['settled']) for r in samples]==expected,folder)
    out=[]
    for r in samples:
        k=r['name']
        still=r['settled']
        a,b=r['states']
        covered=still and k in names
        require(not a['applied'] and b['applied']==covered and a['triangles']>0 and
                all(a[t]==b[t] for t in ('w','h','mat','mirror','triangles')),k)
        require(a['w']*a['h']==r['pixels'] and len(r['images'])==(2 if still else 0),k)
        if still:
            data=[]
            for i,file in enumerate(r['images']):
                require(file['file']==k+'-'+str(i)+'.png',k)
                data.append(pixels(folder/'buffers'/file['file'],file['sha256'],(a['w'],a['h'])))
            p,q=data
            delta=p-q
            d=delta[:,:,:3].sum(2)/3.
            require(np.all(p[:,:,3]==q[:,:,3]) and
                    np.count_nonzero(np.any(delta,2))==r['changed'] and
                    np.count_nonzero(d>=3.)==r['dark'] and np.count_nonzero(d<=-3.)==r['light']
                    and abs(float(d.mean())-r['mean'])<1.e-7 and
                    abs(float(d.max())-r['peak'])<1.e-7,('decode',k))
        if covered:
            require(r['dark']>25 and r['mean']>0. and not r['light'],('occlusion',k))
        else:require(not r['changed'],('bypass',k))
        out.append(dict(name=k,steady=still,covered=covered,readback='PNG' if still else 'GPU',
                        triangles=a['triangles'],**{t:r[t] for t in
                        ('pixels','mean','peak','dark','light','changed','images')}))
    return dict(sha256=digest(folder/'proof.json'),browser=row['browser'],rows=out)


def paving(folder,sha):
    row=result(folder,sha)
    require([(r['name'],r['detail']) for r in row['screens']]==
            [('forecourt',False),('detailed',True),('restored',False)],folder)
    data=row['paving']
    x,y,w,h=data['roi']
    scale=data['scale']
    require((x,y,w,h,scale)==(284,449,62,34,8) and data['error']<1.e-6,'projection')
    ref=pixels(folder/'reference.png',data['reference'],(w*scale,h*scale))
    target=ref[:,:,:3].reshape(h,scale,w,scale,3).mean((1,3))
    a,b=data['records']
    require(a['n']==0 and b['n']==4 and a['mat']==b['mat'] and
            a['triangles']==b['triangles']>0,'pose')
    rows=[]
    for sample,metrics in zip(data['records'],data['metrics'],strict=True):
        stem='paving-'+str(sample['n'])
        pixels(folder/(stem+'.png'),sample['sha256'],(390,813))
        source=folder/(stem+'.rgba')
        require(digest(source)==sample['input'],stem)
        rgba=np.fromfile(source,dtype=np.uint8).reshape(h,w,4)[::-1]
        diff=rgba[:,:,:3]-target
        d=np.abs(diff.mean(axis=2))
        measured=dict(mean=float(np.abs(diff).mean()),rms=float(np.sqrt(np.square(diff).mean())),
                      peak=float(d.max()),spikes=int(np.count_nonzero(d>60)),n=int(diff.size))
        require(all(abs(metrics[k]-v)<1.e-7 for k,v in measured.items()),stem)
        rows.append(dict(n=sample['n'],input=sample['input'],image=sample['sha256'],errors=measured))
    require(rows[0]['errors']['spikes']>rows[1]['errors']['spikes'] and
            rows[0]['errors']['rms']>rows[1]['errors']['rms'],'no MSAA gain')
    return dict(sha256=digest(folder/'proof.json'),browser=row['browser'],roi=data['roi'],
                scale=scale,reference=data['reference'],error=data['error'],rows=rows)


def audit(html,suite):
    sig=digest(html)
    reports={k:ambient(suite/k,sig) for k in ('ambient','ambient-touch')}
    active=[r for d in reports.values() for r in d['rows'] if r['covered']]
    bypass=[r for d in reports.values() for r in d['rows'] if not r['covered']]
    require(len(active)==10 and len(bypass)==6,'coverage')
    stats={s:sum(r[s] for r in active) for s in ('pixels','changed','dark','light')}
    return dict(sha256=sig,ambient=reports,near=stats,paving=paving(suite/'paving-touch',sig))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('html','suite','out'):ap.add_argument(name,type=Path)
    a=ap.parse_args()
    report=audit(a.html,a.suite)
    with a.out.open('x') as dst:json.dump(report,dst,indent=1,allow_nan=False)
    print(report['near'],[r['errors'] for r in report['paving']['rows']])
