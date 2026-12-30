"""Measure every camera in the common mesh with upward and frustum probes."""
from pathlib import Path
import sys
import argparse,csv,json,subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import prepare


def dynamics(cameras,fps):
    """No stationary substitutes and no in-take jumps. Units are m and s."""
    pos=np.array([c['eye'] for c in cameras])
    gaze=np.array([c['target'] for c in cameras])-pos
    gaze/=np.linalg.norm(gaze,axis=1)[:,None]
    dots=np.einsum('ij,ij->i',gaze[1:],gaze[:-1])
    sweep=np.degrees(np.arccos(np.clip(dots,-1.,1.)))*fps
    speed=np.linalg.norm(np.diff(pos,axis=0),axis=1)*fps
    focus=np.asarray([c['lens'] for c in cameras])
    if not (np.isfinite(speed).all() and np.isfinite(sweep).all()
            and np.isfinite(focus).all() and min(speed)>0 and min(focus)>0):
        raise ValueError('stationary frame, invalid lens or sightline')
    return dict(speed_m_s=float(speed.max()),turn_deg_s=float(sweep.max()),
                length_m=float(speed.sum()/fps),zoom_mm_s=float(np.max(abs(np.diff(focus)))*fps))


def movement(data):
    fps=data['meta']['fps']
    cc=data['route']
    stats={}
    prev=None
    cursor=1
    for chapter in data['meta']['chapters']:
        i,j=chapter['first'],chapter['last']
        k=chapter['key']
        if k in stats or i!=cursor or not i<j<=len(cc) or cc[i-1].get('title')!=chapter['title']:
            raise ValueError(('chapter range',chapter))
        start=i-1
        if (prev,k) in [('seating','turn'),('turn','bends')]:
            start-=1  # also check both continuous joins on the platform
        d=dynamics(cc[start:j],fps)
        if d['turn_deg_s']>25 or (chapter['kind']=='步行' and d['speed_m_s']>2.25):
            raise ValueError(('fast camera',k,d))
        stats[k]=d
        cursor=j+1
        prev=k
    if cursor!=len(cc)+1 or not stats:raise ValueError('missing chapters')
    return stats


def inspect(args):
    model,out=args.model,args.out
    out.mkdir(parents=True,exist_ok=False)
    data=json.loads((model/'campus.json').read_text())
    motion=movement(data)
    job=out/'layout.txt'
    prepare(model,job,data)
    cc=data['route']
    chapters=data['meta']['chapters']
    with (out/'cam.txt').open('x') as target:
        for camera in cc:
            print(*camera['eye'],*camera['target'],camera['lens'],0,file=target)
    with (out/'probe.csv').open('x') as log:
        subprocess.run([args.tool,'--inspect',model/'mesh.bin',job,out/'cam.txt'],stdout=log,check=True)
    vals=[{k:float(v) for k,v in row.items()} for row in csv.DictReader((out/'probe.csv').open())]
    assert len(vals)==len(cc)
    report=[]
    samples=[]
    for shot in chapters:
        first=shot['first'];end=shot['last']
        frames=vals[first-1:end]
        samples.extend([first,round((first+end)/2),end])
        nearest=min(frames,key=lambda f:f['near'])
        cls=int(nearest['closest_material'])
        a={k:round(min(x[k] for x in frames),3) for k in ['front','front_min','near','down','up']}
        a['where']=int(nearest['frame']);a['material']=data['materials'][cls][0] if cls>=0 else None
        # A near crown can fill the middle of the shot without any
        # collision. Track the peak separately from clearance distances.
        for k in ('leaves','focus_leaves'):
            high=max(frames,key=lambda f:f[k])
            a[k]=round(high[k],4)
            a[k+'_at']=int(high['frame'])
        print(shot['key'],a)
        report.append(dict(key=shot['key'],first=first,last=end,results=a,motion=motion[shot['key']]))
    (out/'summary.json').write_text(json.dumps(report,indent=2))
    (out/'samples.txt').write_text(' '.join(map(str,samples))+'\n')
    if not args.explore:
        for v in vals:
            if v['near']<.29 or v['front_min']<.59 or v['front']<2.25:
                raise RuntimeError(('blocked shot',v))
            if v['leaves']>.5 or v['focus_leaves']>.33334:
                raise RuntimeError(('foreground foliage',v))
    print('frames',len(vals),'shots',len(chapters))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tool',type=Path);ap.add_argument('model',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--explore',action='store_true')
    inspect(ap.parse_args())
