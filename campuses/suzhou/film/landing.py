"""A continuous, forward-facing alternative to chapters 18–20.

Keep every eye, step and focal length. Only the aim on the landing changes.
The authoritative full-campus camera track and project are never overwritten.
"""
from pathlib import Path
import sys
from math import pi,sin,cos,atan2,radians,degrees,hypot,dist,isfinite
import json
import argparse
import csv
import hashlib
import subprocess
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from frame import prepare
from movie import digest,verify,jsonfile
from probe import movement

FIRST,LAST=1777,2328
LOCK,JOIN=1857,2119
LIFT=34.
N=LAST+1-FIRST
SIZE=(1280,720)
PICKS=(1777,1812,1857,1893,1926,1947,1967,1987,2007,2027,2044,2067,
       2087,2107,2119,2154,2195,2248,2286,2328)
CHAPTERS=('seating','turn','bends')


def read(path):
    return json.loads(path.read_text())


def require(ok,what):
    if not ok:raise ValueError(what)


def ease(t,rise,fall):
    """Integrated half-cosine velocity ramps with a constant middle speed."""
    if t<=0:return 0.
    if t>=1:return 1.
    width=1.-(rise+fall)*.5
    if t<rise:return (t-rise*sin(pi*t/rise)/pi)/2/width
    if t>1-fall:return 1-ease(1-t,fall,rise)
    return (t-.5*rise)/width


def angles(cam):
    e=cam['eye']
    x,y,z=(t-u for t,u in zip(cam['target'],e,strict=True))
    return degrees(atan2(y,x)),degrees(atan2(z,hypot(x,y))),dist(e,cam['target'])


def landing(scene):
    raw=scene['route']
    require(scene['meta']['fps']==24 and len(raw)==6330 and 'horizon' in scene['meta'] and
            'workset' not in scene['meta'],'N8 motion source')
    require([(ch['key'],ch['first'],ch['last']) for ch in scene['meta']['chapters'][17:20]]==
            [('seating',1777,1926),('turn',1927,2118),('bends',2119,2328)],'chapter bounds')
    a0=angles(raw[LOCK-1])[0]
    a1=angles(raw[JOIN-1])[0]
    require(-82<a0<-81 and 119<a1<120,'wrong original gaze')
    alt=raw.copy()
    for i in range(LOCK-23,JOIN):
        if i==LOCK:continue
        cam=raw[i-1]
        yaw,elev,d=angles(cam)
        x,y,z=cam['eye']
        if i<LOCK:
            t=(i-LOCK+24)/24.
            yaw+=(a0-yaw)*(t*t*(3-2*t))
        else:
            yaw=a0+(a1-a0)*ease((i-LOCK)/(JOIN-LOCK),.29,.14)
            elev+=(LIFT-elev)*min(ease((i-LOCK)/(1941.-LOCK),.26,.25),
                                  ease((JOIN-i)/108,.21,.23))
        a,b=radians(yaw),radians(elev)
        aim=[x+cos(a)*cos(b)*d,y+sin(a)*cos(b)*d,z+sin(b)*d]
        alt[i-1]=dict(cam,target=aim)
    return alt


def bias(route):
    """Horizontal angle from the actual direction of the next step."""
    result={}
    for i in range(FIRST,LAST):
        a,b=route[i-1],route[i]
        dx,dy=(u-v for u,v in zip(b['eye'][:2],a['eye'][:2]))
        require(hypot(dx,dy)>.0001,i)
        heading=degrees(atan2(dy,dx))
        result[i]=(angles(a)[0]-heading+180)%360-180
    worst=max(result,key=lambda i:abs(result[i]))
    return dict(worst=worst,peak_deg=abs(result[worst]),above_90_frames=sum(
        abs(v)>90 for v in result.values()),at_2007=result[2007])


def matches(scene,alt):
    raw=scene['route']
    require(len(raw)==len(alt)==6330 and alt[:LOCK-24]==raw[:LOCK-24] and
            alt[LOCK-1]==raw[LOCK-1] and raw[JOIN-1:]==alt[JOIN-1:],'endpoints and lock')
    changed=[]
    for n,(a,b) in enumerate(zip(raw,alt,strict=True),1):
        if a==b:continue
        require(dict(b,target=a['target'])==a and
                abs(dist(a['eye'],a['target'])-dist(b['eye'],b['target']))<1.e-8,n)
        changed.append(n)
    require(changed==[n for n in range(LOCK-23,JOIN) if n!=LOCK],'aim changes')
    motion=movement(dict(scene,route=alt))
    maximum=max(motion[k]['turn_deg_s'] for k in CHAPTERS)
    before=bias(raw);after=bias(alt)
    require(before['peak_deg']>175 and after['peak_deg']<26 and maximum<24,'turn limits')
    return dict(first=FIRST,last=LAST,changed=len(changed),fixed=LOCK,rejoin=JOIN,
                original=before,corrected=after,maximum_deg_s=maximum,
                steps={k:motion[k] for k in CHAPTERS})


def track(cams):
    return ''.join(' '.join(map(str,(*v['eye'],*v['target'],v['lens'],0)))+'\n' for v in cams)


def check_depth(path):
    with path.open() as f:
        data=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    require(len(data)==N,'probe coverage')
    for i,v in enumerate(data):
        require(v['frame']==i+1 and all(isfinite(x) for x in v.values()) and
                v['near']>=.29 and v['front_min']>=.59 and v['front']>=2.25 and
                0<=v['leaves']<=.5 and 0<=v['focus_leaves']<=.33334,('probe',i+FIRST,v))
    limits={}
    for k in ['near','front_min','front','leaves','focus_leaves']:
        i=(max if 'leaves' in k else min)(range(len(data)),key=lambda a:data[a][k])
        limits[k]=dict(frame=FIRST+i,value=data[i][k])
    return limits


def source(root,renderer,scene):
    site=root/'site'
    base=read(root/'film/source.json')
    require(base['scene']==digest(site/'campus.json') and base['mesh']==digest(site/'mesh.bin')
            and base['renderer']==digest(renderer) and base['samples']==4,'source geometry')
    corrected=landing(scene)
    result=matches(scene,corrected)
    result.update(model=base['mesh'],scene=base['scene'],renderer=base['renderer'],
                  width=SIZE[0],height=SIZE[1],fps=24,spp=4,crf=17)
    return corrected[FIRST-1:LAST],result


def compress(renderer,site,out,record,threads,first=FIRST,last=LAST):
    """Trace each pose and feed uncompressed RGB24 directly to the video encoder."""
    require(FIRST<=first<=last<=LAST,'landing range')
    count=last-first+1
    width,height=SIZE
    path=out/'Suzhou-Landing.mp4'
    video=['ffmpeg','-nostdin','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24',
           '-video_size',f'{width}x{height}','-framerate','24','-i','pipe:0','-an',
           '-c:v','libx264','-threads','1','-preset','medium','-crf',str(record['crf']),
           '-pix_fmt','yuv420p','-movflags','+faststart',path]
    ray=[renderer,site/'mesh.bin',out/'layout.txt',out/'camera.txt',
         str(width),str(height),str(record['spp']),str(threads),'1','1','1','motion']
    before=out/'frames'
    before.mkdir()
    checks=[]
    with (out/'renderer.log').open('x') as log:
        with subprocess.Popen(video,stdin=subprocess.PIPE) as encoder:
            with subprocess.Popen(ray,stdout=subprocess.PIPE,stderr=log) as proc:
                try:
                    for i in range(first,last+1):
                        raw=proc.stdout.read(3*width*height)
                        require(len(raw)==3*width*height,('truncated image',i))
                        encoder.stdin.write(raw)
                        checks.append(hashlib.sha256(raw).hexdigest())
                        if i in PICKS:
                            im=Image.frombytes('RGB',SIZE,raw)
                            with (before/f'{i}.png').open('xb') as fp:
                                im.save(fp,format='PNG',compress_level=3)
                            print(i,i-FIRST+1,'of',N,flush=True)
                    require(not proc.stdout.read(1) and proc.wait()==0,'incomplete ray trace')
                finally:
                    if proc.poll() is None:proc.kill()
            encoder.stdin.close()
            require(encoder.wait()==0,'encoder')
    require(len(set(checks))==count,'identical images')
    return checks,verify(path,count,width,height)


def decode(out,record):
    """Read all 552 encoded frames. Compare 20 critical RGB buffers in luminance."""
    path=out/'Suzhou-Landing.mp4'
    w,h=SIZE
    require(verify(path,N,w,h)==record['movie'],'stream or file hash')
    hashes=record['rgb24']
    require(len(hashes)==len(set(hashes))==N,'raw frame hashes')
    args=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',path,
          '-filter_threads','1','-pix_fmt','rgb24','-an','-threads','1','-f','rawvideo','-']
    checks={}
    previous=None
    diffs=[]
    def luma(buf):
        a=np.frombuffer(buf,np.uint8).reshape(h,w,3).astype('f4')
        return a[:,:,0]*.299+a[:,:,1]*.587+a[:,:,2]*.114
    with subprocess.Popen(args,stdout=subprocess.PIPE) as pipe:
        try:
            for i in range(FIRST,LAST+1):
                rgb=pipe.stdout.read(3*w*h)
                require(len(rgb)==3*w*h,('missing frame',i))
                y=luma(rgb)
                if previous is not None:diffs.append(float(np.abs(y-previous).mean()))
                previous=y
                if i in PICKS:
                    with Image.open(out/'frames'/f'{i}.png') as im:
                        require(im.mode=='RGB' and im.size==SIZE,'raw buffer size')
                        pixels=im.tobytes()
                    require(hashlib.sha256(pixels).hexdigest()==hashes[i-FIRST],i)
                    error=np.abs(y-luma(pixels))
                    checks[str(i)]=dict(mean=float(np.mean(error)),p99=float(np.percentile(error,99)))
                    require(checks[str(i)]['mean']<5 and checks[str(i)]['p99']<24,('luma error',i))
            require(not pipe.stdout.read(1) and pipe.wait()==0,'decode')
        finally:
            if pipe.poll() is None:pipe.kill()
    require(len(checks)==len(PICKS) and min(diffs)>0,'repeated frames')
    peak=int(np.argmax(diffs))
    return dict(frames=N,luma=checks,max_delta=max(diffs),median_delta=float(np.median(diffs)),
                max_pair=[FIRST+peak,FIRST+peak+1],repeated=diffs.count(0.))


def survey(root,renderer,out):
    site=root/'site'
    scene=read(site/'campus.json')
    cams,record=source(root,renderer,scene)
    out.mkdir()
    prepare(site,out/'layout.txt',scene)
    with (out/'camera.txt').open('x') as f:f.write(track(cams))
    jsonfile(out/'cameras.json',cams)
    with (out/'probe.csv').open('x') as f:
        subprocess.run([renderer,'--inspect',site/'mesh.bin',out/'layout.txt',out/'camera.txt'],
                       stdout=f,check=True)
    record['limits']=check_depth(out/'probe.csv')
    record['inputs']={k:digest(out/k) for k in ['layout.txt','probe.csv','camera.txt','cameras.json']}
    jsonfile(out/'path.json',record)
    print('survey',record['limits'],flush=True)
    return record


def run(root,renderer,out,threads):
    site=root/'site'
    record=survey(root,renderer,out)
    checksum,info=compress(renderer,site,out,record,threads)
    require(record['scene']==digest(site/'campus.json') and record['model']==digest(site/'mesh.bin')
            and record['renderer']==digest(renderer),'modified during take')
    print('encoded',info,flush=True)
    jsonfile(out/'verified.json',dict(**record,movie=info,rgb24=checksum))
    result=audit(root,renderer,out)
    jsonfile(out/'decoded.json',result)
    print('reopened',result,flush=True)


def check_survey(root,renderer,out):
    from tempfile import TemporaryDirectory
    site=root/'site'
    scene=read(site/'campus.json')
    cams,record=source(root,renderer,scene)
    require(cams==read(out/'cameras.json') and track(cams)==(out/'camera.txt').read_text(),
            'different camera track')
    with TemporaryDirectory() as d:
        layout=Path(d)/'layout.txt'
        prepare(site,layout,scene)
        require(digest(layout)==digest(out/'layout.txt'),'different scene layout')
    record['limits']=check_depth(out/'probe.csv')
    record['inputs']={k:digest(out/k) for k in ['layout.txt','probe.csv','camera.txt','cameras.json']}
    require(record==read(out/'path.json'),'different source')
    return cams,record


def audit(root,renderer,out):
    cams,record=check_survey(root,renderer,out)
    summary=read(out/'verified.json')
    require(record=={k:v for k,v in summary.items() if k not in ('rgb24','movie')},'different source')
    return decode(out,summary)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('renderer',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--check',action='store_true')
    cli.add_argument('-j',type=int,choices=[1,2,3,4],default=2)
    a=cli.parse_args()
    if a.check:
        report=audit(a.root,a.renderer,a.out)
        require(report==read(a.out/'decoded.json'),'decoded frames changed')
        print('verified',report['frames'],'frames',digest(a.out/'Suzhou-Landing.mp4'))
    else:run(a.root,a.renderer,a.out,a.j)
