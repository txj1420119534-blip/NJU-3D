"""Check paired moving surfaces on exactly the same tracks.

Treat opacity, trajectories, camera motion and exposure strata as controls.
Screen-space brightness acceleration is diagnostic, not ground truth. It
also responds to disocclusion, real glints, filtering and codec noise.
"""
from pathlib import Path
from collections import deque
import argparse
import json
import sys
import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,digest
from cadence6 import neighbour,luminance,images,stats
from stockcheck6 import checklog
from stripe6 import checklog as paintlog

SIZE=[3840,1620]
PAIRS=('entrance','crank','ride','shoulder','leaving','leaf','spire')
STILLS=(42,120,198,276,363,447,528)


def matched(o):
    if not 1<=o.count<=len(PAIRS):raise ValueError('Shot count')
    src,edit,n=gather([o.old],o.roll,o.count,size=SIZE)
    dst,edit2,m=gather([o.new],o.roll,o.count,size=SIZE)
    if n!=m or edit!=edit2 or edit['frames']!=576 or edit['resolution']!=SIZE:
        raise ValueError('Different edits')
    if tuple(s['name'] for s in edit['shots'])!=PAIRS:raise ValueError('Use the seven-shot lane edit')
    common=None
    for j,((a,x),(b,y)) in enumerate(zip(src,dst,strict=True)):
        control=x['source']
        shot=control['shot']
        earlier=control['inputs']
        later=y['source']['inputs']
        if (any(y['source'][k]!=v for k,v in control.items() if k!='inputs') or
            x['media']['sha256']==y['media']['sha256'] or 'surface' in earlier or
            ('paint' in earlier)!=(j==0) or set(later)!=set(earlier)|{'surface'} or
            any(later[k]!=v for k,v in earlier.items() if k!='camera') or
            later['camera']==earlier['camera'] or control['shutter_degrees']!=136 or
            control['settings']['passes']<3 or not shot['first']<=STILLS[j]<shot['stop']):
            raise ValueError(('Different input, timing or repeated footage',shot['name']))
        for(clip,item) in ((a,x),(b,y)):
            inp=item['source']['inputs']
            if item['field_sha256']!=inp['field'] or inp['track']!=edit['hash']:
                raise ValueError('Different probes or track')
            log=clip.parent/item['log']
            checklog(log,inp)
            if not j:paintlog(log,inp['paint'])
        frozen={k:v for k,v in later.items() if k not in {'camera','paint'}}
        if common and frozen!=common:raise ValueError('Mixed inputs')
        common=frozen
    return src,dst,edit,n


def exposure(trio,index):
    # Use the mean only to choose and follow features. Evaluate the
    # brightness of each source separately at those same coordinates.
    a,b,c=[pair[-1] for pair in trio]
    k=cv2.goodFeaturesToTrack(b,maxCorners=420,qualityLevel=.0025,minDistance=13,blockSize=5)
    if k is None or len(k)<25:raise ValueError(('Too few candidates',index))
    p=k[:,0,:].copy()
    back,u=neighbour(b,a,p)
    forth,v=neighbour(b,c,p)
    h,w=b.shape
    valid=u&v&((p>5)&(p<[w-6,h-6])).all(axis=1)
    count=int(valid.sum())
    if count<15:raise ValueError(('Too few stable features',index))
    prev,mid,nxt=(q[valid] for q in (back,p,forth))
    def residual(side):
        x,y,z=[pair[side] for pair in trio]
        return luminance(y,mid)-.5*(luminance(x,prev)+luminance(z,nxt))
    old=residual(0);new=residual(1)
    delta=np.abs(new-old)
    i=delta.argmax()
    return dict(frame=index,tracks=count,candidates=len(p),old=stats(abs(old)),new=stats(abs(new)),
                change=stats(delta),bias=round(float((new-old).mean()),4),
                peak=round(float(delta[i]),4),where=mid[i].tolist())


def test(a,b,shot,size):
    start=shot['first']
    history=deque(maxlen=3)
    records=[]
    repeats=[[],[]]
    mean=[]
    for frame,pair in enumerate(zip(images(a,size),images(b,size),strict=True),start):
        if history:
            for i in (0,1):
                if np.array_equal(pair[i],history[-1][i]):repeats[i].append(frame)
        mean.append(float(cv2.absdiff(*pair).mean()))
        history.append((*pair,cv2.addWeighted(pair[0],.5,pair[1],.5,0)))
        if len(history)==3:records.append(exposure(history,frame-1))
    if len(records)!=shot['frames']-2 or any(repeats) or min(mean)<.00001:
        raise ValueError((shot['name'],len(records),repeats,min(mean)))
    def group(field):
        dat=[(r[field][2],r['frame']) for r in records]
        high,idx=max(dat)
        return dict(p50_of_p95=round(float(np.median([x[0] for x in dat])),4),
                    max_p95=high,frame=idx)
    return dict(triplets=len(records),points=sum(r['tracks'] for r in records),
                repeats=repeats,absolute_luma=stats(mean),old=group('old'),new=group('new'),
                change=group('change'),measurements=records)


def measure(o):
    if o.width%64 or not 640<=o.width<=3840:raise ValueError('Assessment width')
    if o.out.exists():raise FileExistsError(o.out)
    src,dst,edit,n=matched(o)
    size=[o.width,o.width*27//64]
    result=dict(track=edit['hash'],frames=n,original=SIZE,measurement=size,
                fps=24,percentiles=[50,90,95],opencv=cv2.__version__,shots=[],
                surface=dst[0][1]['source']['inputs']['surface'])
    for j,((a,x),(b,y)) in enumerate(zip(src,dst,strict=True)):
        source=x['source']
        shot=source['shot']
        statsheet=test(a,b,shot,size)
        record=dict(name=shot['name'],first=shot['first'],frames=shot['frames'],
                    passes=source['settings']['passes'],poses=source['poses'],
                    old_sha256=x['media']['sha256'],new_sha256=y['media']['sha256'],
                    inspection_frame=STILLS[j],**statsheet)
        result['shots'].append(record)
        print(shot['name'],record['triplets'],record['points'],
              *[record[k]['p50_of_p95'] for k in ['old','new','change']],
              'inspect',record['change']['frame'],flush=True)
    result.update(triplets=sum(x['triplets'] for x in result['shots']),
                  points=sum(x['points'] for x in result['shots']))
    with o.out.open('x') as f:json.dump(result,f,separators=(',',':'),allow_nan=False)
    print(result['triplets'],result['points'],digest(o.out),flush=True)


def arguments(p):
    for k in ('roll','old','new','out'):p.add_argument(k,type=Path)
    p.add_argument('--count',type=int,default=7,help='Use a prefix for a timing rehearsal')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    arguments(p)
    p.add_argument('--width',type=int,default=1536)
    measure(p.parse_args())
