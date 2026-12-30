"""Measure photographed movement and light instability without altering a take.

The instrument reads triplets inside the shots at half delivery size. It
tracks local corners in both directions. A good round trip is required on
each side. Lights are measured at the corresponding centre and at the two
observed neighbours. Occlusions, focus changes, reflections and motion blur
also contribute. High scores locate frames for viewing, not a pass/fail
threshold. Never feeds retimed or resampled pixels back into the edit.
"""
from pathlib import Path
import argparse,sys,json,hashlib,subprocess
from collections import deque
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import rd,digest,FPS,SIZE

W,H=1024,432
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)


def images(path,size=(W,H)):
    w,h=size
    args=['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',path,'-map','0:v:0','-an',
        '-filter_threads','1','-vf',f'scale={w}:{h}:in_range=tv:out_range=full:flags=area,format=gray',
        '-threads','1','-f','rawvideo','-pix_fmt','gray','-']
    with subprocess.Popen(args,stdout=subprocess.PIPE) as stream:
        while raw:=stream.stdout.read(w*h):
            if len(raw)!=w*h:raise ValueError('Partial frame')
            yield np.frombuffer(raw,np.uint8).reshape(h,w)
        if stream.wait():raise RuntimeError('Decoder failed')


def neighbour(a,b,points):
    parms=dict(winSize=(17,17),maxLevel=3,minEigThreshold=.0001,
        criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,18,.02))
    q,good,_=cv2.calcOpticalFlowPyrLK(a,b,points,None,**parms)
    back,ok,_=cv2.calcOpticalFlowPyrLK(b,a,q,None,**parms)
    h,w=a.shape
    inside=((q>4)&(q<[w-5,h-5])).all(axis=1)
    valid=good[:,0].astype(bool)&ok[:,0].astype(bool)&inside&(np.linalg.norm(back-points,axis=1)<.55)
    return q,valid


def luminance(photo,p):
    # A small prefilter limits the contribution of moving, subpixel edges.
    g=cv2.GaussianBlur(photo,(7,7),1.05)
    return cv2.remap(g.astype('f'),p[:,None,:],None,cv2.INTER_LINEAR).ravel()


def stats(v):
    return np.round(np.quantile(v,[.5,.9,.95]),4).tolist()


def evaluate(a,b,c,index):
    corners=cv2.goodFeaturesToTrack(b,maxCorners=260,qualityLevel=.003,minDistance=13,blockSize=5)
    if corners is None or len(corners)<15:
        return dict(index=index,count=0,candidates=0 if corners is None else len(corners))
    pts=corners[:,0,:].copy()
    pre,u=neighbour(b,a,pts)
    post,v=neighbour(b,c,pts)
    h,w=b.shape
    ok=u&v&((pts>4)&(pts<[w-5,h-5])).all(1)
    result=dict(index=index,count=int(ok.sum()),candidates=len(pts))
    if result['count']<15:return result
    x,y,z=(p[ok] for p in (pre,pts,post))
    e=luminance(b,y)-.5*(luminance(a,x)+luminance(c,z))
    speed=np.linalg.norm(z-x,axis=1)*.5
    bend=np.linalg.norm((x-y)+(z-y),axis=1)
    centre=y[np.argmax(np.abs(e))]
    result.update(speed=stats(speed),second_difference=stats(bend),light=stats(np.abs(e)),
           signed=round(float(e.mean()),4),peak=round(float(np.max(np.abs(e))),4),
           coordinate=centre.tolist())
    return result


def pack(records,key):
    seq=[(r[key][2],r['index']) for r in records if key in r]
    if not seq:return None
    high,index=max(seq)
    return dict(median_p95=round(float(np.median([v for v,_ in seq])),4),
                max_p95=high,frame=index)


def audit(movie,metadata,output,expected=SIZE,track=(W,H)):
    m=rd(metadata)
    source=m['source']
    media=m['media']
    shot=source['shot']
    size=source['settings']['size']
    if (movie.name!=media['file'] or size!=expected or digest(movie)!=media['sha256'] or
        media['stream']['r_frame_rate']!=str(FPS)+'/1'):raise ValueError(('Input',movie))
    previous=None
    frames=deque(maxlen=3)
    records=[]
    repeats=[]
    n=0
    for i,img in enumerate(images(movie,track),shot['first']):
        n+=1
        if previous is not None and np.array_equal(img,previous):repeats.append(i)
        previous=img
        frames.append(img)
        if len(frames)==3:records.append(evaluate(*frames,i-1))
    if n!=shot['frames'] or len(records)!=n-2:raise ValueError('Wrong count')
    scene=dict(name=shot['name'],title=shot['title'],start=shot['first'],count=n,size=list(track),
               frames_sha256=media['sha256'],measurement='p50 p90 p95',rate=FPS,opencv=cv2.__version__,
               sparse=[r['index'] for r in records if 'light' not in r],repeats=repeats,
               points=sum(r['count'] for r in records if 'light' in r),
               light=pack(records,'light'),speed=pack(records,'speed'),
               second_difference=pack(records,'second_difference'),measurements=records)
    with output.open('x',encoding='utf8') as f:
        json.dump(scene,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    return scene


def run(o):
    o.out.mkdir(exist_ok=True,parents=True)
    files=sorted(o.roll.glob('[0-9][0-9]-*.mp4'))
    if o.only:
        files=[f for f in files if f.stem.split('-',1)[1] in o.only]
        if set(o.only)!={x.stem.split('-',1)[1] for x in files}:raise ValueError('Missing shots')
    if not files:raise ValueError('Empty roll')
    for movie in files:
        out=o.out/(movie.stem+'.json')
        if out.exists():
            scene=rd(out)
            if scene['frames_sha256']!=digest(movie):raise ValueError('New take requires new output')
        else:scene=audit(movie,movie.with_suffix('.json'),out,[3840,1620] if o.road else SIZE)
        msg=[movie.name,scene['points'],len(scene['sparse']),len(scene['repeats'])]
        for k in ['light','second_difference','speed']:
            v=scene[k]
            msg.append(f"{k} {v['median_p95']} / {v['max_p95']} f{v['frame']}" if v else k+' empty')
        print(*msg,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('roll',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--only',nargs='+')
    p.add_argument('--road',action='store_true',help='Inspect the native 3840 by 1620 camera roll')
    run(p.parse_args())
