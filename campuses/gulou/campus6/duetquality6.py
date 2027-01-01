"""Cross-check EVERY stacked comparison frame against both source films.

Verify the embedded video against the decoded file and compare small luminance
reductions. Temporal matches are restricted to the same shot. The
costs measure delivery fidelity, not physical material accuracy.
"""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import sys
import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from matchfinish6 import matched,arguments
from edit6 import rd,digest
from cadence6 import images,stats


def check_blob(page,record,atlas,restore=False):
    if page.name!=record['file'] or digest(page)!=record['sha256']:
        raise ValueError('Page fingerprint')
    # The spool is a single JSON object. Read it back from the installed HTML.
    with page.open('rb') as stream:
        line=next(l for l in stream if l.startswith(b'const film='))
    obj=json.loads(line[len(b'const film='):-2])
    raw=base64.b64decode(obj.pop('roll'),validate=True)
    if hashlib.sha256(raw).hexdigest()!=record['atlas']['sha256']:
        raise ValueError('Different video')
    if restore:
        if atlas.stat().st_size:raise FileExistsError(atlas)
        with atlas.open('ab') as f:f.write(raw)
    if digest(atlas)!=record['atlas']['sha256']:raise ValueError('Video fingerprint')
    for item,shot in zip(obj['shots'],record['shots'],strict=True):
        if item['key']!=shot['key'] or item['name']!=shot['name'] or item['first']!=shot['first']:
            raise ValueError('Changed page edit')
        for src,meta in zip(item['pictures'],shot['pictures'],strict=True):
            img=base64.b64decode(src,validate=True)
            if len(img)!=meta['bytes'] or hashlib.sha256(img).hexdigest()!=meta['sha256']:
                raise ValueError('Different photograph')


def compare(o,restore=False):
    if o.out.exists():raise FileExistsError(o.out)
    book=rd(o.page.with_suffix('.json'))
    check_blob(o.page,book,o.atlas,restore)
    src,dst,edit,n=matched(o)
    if book['frames']!=n or book['camera']!=edit['hash']:raise ValueError('Edit')
    w,h=512,216
    stacked=images(o.atlas,(w,h*2))
    result=dict(sha256=digest(o.page),atlas=digest(o.atlas),size=[w,h],fps=24,frames=n,
                range='full 8-bit luma',percentiles=[50,90,95],shots=[])
    seen=0
    for j,((a,info),(b,_)) in enumerate(zip(src,dst,strict=True)):
        shot=info['source']['shot']
        if book['shots'][j]['sources']!=[digest(a),digest(b)]:raise ValueError('Source files')
        old,new=[],[]
        for x,y in zip(images(a,(w,h)),images(b,(w,h)),strict=True):
            old.append(x);new.append(y)
        if len(old)!=shot['frames']:raise ValueError('Frame count')
        costs=[[],[]];ambiguous=[[],[]];crossed=[];repeats=[[],[]]
        last=[None,None]
        for k in range(len(old)):
            x=next(stacked)
            faces=[x[:h],x[h:]]
            err=np.array([[cv2.norm(p,q[k],cv2.NORM_L1)/(w*h) for q in (old,new)] for p in faces])
            if np.trace(err)>=err[0,1]+err[1,0]:crossed.append(seen)
            for i,(photo,stock) in enumerate(zip(faces,(old,new))):
                if k and np.array_equal(photo,last[i]):repeats[i].append(seen)
                last[i]=photo
                costs[i].append(float(err[i,i]))
                neighbours=[m for m in (k-1,k+1) if 0<=m<len(old)]
                best=min(cv2.norm(photo,stock[m],cv2.NORM_L1)/(w*h) for m in neighbours)
                if best<=err[i,i]:ambiguous[i].append(seen)
            seen+=1
        summary=dict(name=shot['name'],first=shot['first'],frames=len(old),
            absolute_L=[stats(c) for c in costs],wrong_order=crossed,repeats=repeats,
            another_frame_as_close=ambiguous)
        print(shot['name'],summary['absolute_L'],len(crossed),[len(s) for s in ambiguous],flush=True)
        result['shots'].append(summary)
        del old,new
    if next(stacked,None) is not None or seen!=n:raise ValueError('Unexpected length')
    with o.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    if any(e['wrong_order'] or any(e['repeats']) or any(e['another_frame_as_close']) for e in result['shots']):
        raise ValueError('Inspect matched frames before delivery')
    print('Frame alignment confirmed',seen,seen*2,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    arguments(p)
    p.add_argument('page',type=Path)
    p.add_argument('atlas',type=Path,nargs='?',help='If omitted, read back embedded MP4 in memory on Linux')
    o=p.parse_args()
    if o.atlas is None:
        from duet6 import anonymous
        with anonymous() as video:
            o.atlas=video
            compare(o,restore=True)
    else:compare(o)
