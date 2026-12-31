"""Repeat the F flight from the south apron through the roof garden.

First take an identical 76-frame flight in the old and revised campuses.
Then offer a longer, re-timed pass. Only the camera moves. Interpolation
is on the spatial path and lens, never between rendered images.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stair_flight as stairs
from stair_replay import shot,identity
from hill_views import samples,SHA,LIT
from revision import read,require,write,digest,expand
from pool_site import verify
from eave_render import tool
from frame import prepare

RATE={'match':25,'glide':24}
N={'match':76,'glide':217}
PAIR=('original','revised')


def distance(points):
    return np.linalg.norm(np.diff(points[:,:3],axis=0),axis=1)


def path(mode):
    raw=samples()
    if mode=='match':return raw
    # Fit all seven parameters against actual distance. The sharp change
    # of speed in the reference at the bridge is not kept for this pass.
    axis=np.r_[0.,np.cumsum(distance(raw))]
    tick=np.linspace(0.,axis[-1],1025)
    fine=CubicSpline(axis,raw,bc_type='natural')(tick)
    # Odd extension through each end avoids endpoint drift and a pause.
    reflect=np.vstack((2*raw[0]-fine[256:0:-1],fine,2*raw[-1]-fine[-2:-258:-1]))
    result=np.empty_like(fine)
    for j,sigma in enumerate((.48,.48,.48,1.12,1.12,1.32,1.42)):
        result[:,j]=gaussian_filter1d(reflect[:,j],sigma/(tick[1]-tick[0]))[256:-256]
    s=np.r_[0.,np.cumsum(distance(result))]
    cams=CubicSpline(s,result)(np.linspace(0.,s[-1],N[mode]))
    require(np.max(abs(cams[[0,-1]]-raw[[0,-1]]))<1.e-9,'end positions')
    require(np.max(np.abs(fine[:,:3]-result[:,:3]))<.06,'smoothed position')
    return cams


def flight(mode):
    rows=path(mode)
    poses={f'Garden{i:03}':shot(row) for i,row in enumerate(rows)}
    require(len(poses)==len(rows)==N[mode] and np.all(np.diff(rows[:,1])>0.)
            and np.isfinite(rows).all(),'frames')
    return rows,poses


def design(site,folder,mode):
    identity(site)
    data,get=verify(site,folder)
    rows,cams=flight(mode)
    rate=RATE[mode]
    speed=distance(rows)*rate
    accel=np.linalg.norm(np.diff(rows[:,:3],2,axis=0),axis=1)*rate**2
    desc=dict(metres=float(distance(rows).sum()),min_speed=float(min(speed)),
              max_speed=float(max(speed)),max_acceleration=float(max(accel)))
    print('path',mode,len(cams),desc,flush=True)
    if mode=='glide':
        require(desc['max_speed']<4.2 and desc['min_speed']>3.7 and
                desc['max_acceleration']<3.5,'smoothness')
    with patch.object(stairs,'read_model',lambda _:(data,lambda part:get(part['key']))):
        after=stairs.audit(None,rows)
    print('revised',after['guaranteed_m'],flush=True)
    before=stairs.audit(site,rows)
    print('original',before['guaranteed_m'],flush=True)
    require(min(before['guaranteed_m'],after['guaranteed_m'])>=.4,'clearance')
    return dict(scene=[digest(site/'campus.json'),digest(folder/'campus.json')],
                source=SHA,mode=mode,poses=cams,rate=rate,travel=desc,
                original=before,revised=after,code=digest(Path(__file__)))


def plan(site,folder,mode,out):
    out.mkdir()
    record=design(site,folder,mode)
    write(out/'flight.json',record)
    print('flight',digest(out/'flight.json'),flush=True)


def track(cameras):
    cc=[]
    for c in cameras.values():
        params=[*c['eye'],*c['target'],c['lens'],0]
        if c.get('roll'):params.extend([0.,0.,c['roll']])
        cc.append(' '.join(map(str,params))+'\n')
    return ''.join(cc)


def inspect(dst,count,rate,size):
    video=dst/'shot.mp4'
    head=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
             'stream=nb_frames,pix_fmt,codec_name,width,height,r_frame_rate,duration:frame=pts_time',
             '-of','json',video]))
    v,=head['streams']
    require(v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and
            [v['width'],v['height']]==list(size) and v['r_frame_rate']==f'{rate}/1' and
            int(v['nb_frames'])==count and abs(float(v['duration'])-count/rate)<1.e-4,'movie format')
    pts=[float(a['pts_time']) for a in head['frames']]
    require(len(pts)==count and np.max(abs(np.array(pts)-np.arange(count)/rate))<.000001,'frame times')
    result=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror',
                 '-threads','1','-i',video,'-f','framehash','-hash','sha256','-threads','1','-'])
    hashes=[s.split(',')[-1].strip() for s in result.decode().splitlines() if not s.startswith('#')]
    require(len(hashes)==len(set(hashes))==count and all(len(h)==64 for h in hashes),'decoded frames')
    return dict(stream=v,file=digest(video),bytes=video.stat().st_size,clock=pts,
                hashes=hashes,decoded=sha256(''.join(hashes).encode()).hexdigest())


def encode(model,dst,renderer,count,rate,size,spp,threads):
    w,h=size
    ff=['ffmpeg','-nostdin','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24',
        '-video_size',f'{w}x{h}','-framerate',str(rate),'-i','pipe:0','-an','-c:v','libx264',
        '-threads','1','-preset','medium','-crf','16','-pix_fmt','yuv420p',
        '-metadata','artist=NJU-3D · Suzhou 01','-metadata',
        'comment=Estimate. Map data © OpenStreetMap contributors. ODbL 1.0. https://www.openstreetmap.org/copyright',
        '-movflags','+faststart',dst/'shot.mp4']
    params=[renderer,model/'mesh.bin',dst/'layout.txt',dst/'camera.txt',
            str(w),str(h),str(spp),str(threads),*map(str,LIT)]
    hashes=[]
    with (dst/'renderer.log').open('x') as log,subprocess.Popen(ff,stdin=subprocess.PIPE) as encoder:
        with subprocess.Popen(params,stdout=subprocess.PIPE,stderr=log) as proc:
            try:
                for i in range(count):
                    frame=proc.stdout.read(w*h*3)
                    require(len(frame)==w*h*3,('truncated',i))
                    hashes.append(sha256(frame).hexdigest())
                    encoder.stdin.write(frame)
                    if (i+1)%12==0 or i+1==count:
                        print(dst.name,i+1,'of',count,flush=True)
                require(not proc.stdout.read(1) and proc.wait()==0,'renderer')
            finally:
                if proc.poll() is None:proc.kill()
        encoder.stdin.close()
        require(encoder.wait()==0,'video encoder')
    require(len(hashes)==len(set(hashes))==count,'repeated RGB')
    return hashes


@contextmanager
def resolved(site,packet,where,version):
    if version=='original':
        identity(site)
        yield site
    else:
        with TemporaryDirectory(prefix='assemble-',dir=where) as tmp:
            target=Path(tmp)/'campus'
            expand(site,packet,target)
            yield target


def take(site,folder,out,version,renderer,width,spp,threads,check):
    proof=read(out/'flight.json')
    mode=proof['mode']
    count,rate=N[mode],RATE[mode]
    _,cams=flight(mode)
    require(width%32==0 and 640<=width<=1920 and spp in (4,9,16),'raster')
    require(proof['source']==SHA and proof['poses']==readable(cams) and
            proof['rate']==rate and proof['code']==digest(Path(__file__)) and
            proof['scene']==[digest(site/'campus.json'),digest(folder/'campus.json')] and
            proof[version]['guaranteed_m']>=.4,'changed path')
    size=width,width*9//16
    dst=out/version
    engine=tool(renderer)
    if check:
        require((dst/'receipt.json').is_file(),'incomplete')
    else:dst.mkdir()
    with resolved(site,folder,out,version) as model:
        files=[model/'mesh.bin',model/'campus.json']
        inputs=[digest(p) for p in files]
        if not check:
            prepare(model,dst/'layout.txt',read(files[1]))
            with (dst/'camera.txt').open('x') as f:f.write(track(cams))
            hashes=encode(model,dst,renderer,count,rate,size,spp,threads)
        else:hashes=read(dst/'receipt.json')['rgb']
        require(tool(renderer)==engine and [digest(p) for p in files]==inputs and
                (dst/'camera.txt').read_text()==track(cams),'inputs changed')
        with TemporaryDirectory(dir=out) as tmp:
            layout=Path(tmp)/'layout'
            prepare(model,layout,read(files[1]))
            require(digest(layout)==digest(dst/'layout.txt'),'layout')
    result=inspect(dst,count,rate,size)
    rec=dict(video=result,inputs=inputs,tag=version,flight=digest(out/'flight.json'),
             camera=digest(dst/'camera.txt'),layout=digest(dst/'layout.txt'),
             renderer=engine,light=list(LIT),samples=spp,threads=threads,rgb=hashes)
    if not check:write(dst/'receipt.json',rec)
    require(read(dst/'receipt.json')==rec and len(hashes)==len(set(hashes))==count,'receipt')
    print('video',version,result['stream'],result['file'],result['bytes'],flush=True)


def readable(d):
    return json.loads(json.dumps(d,allow_nan=False))


def pair(site,folder,out,renderer,check):
    proof=read(out/'flight.json')
    require(readable(design(site,folder,proof['mode']))==proof,'clearance')
    first,second=[read(out/k/'receipt.json') for k in PAIR]
    for k,row in zip(PAIR,(first,second),strict=True):
        take(site,folder,out,k,renderer,row['video']['stream']['width'],row['samples'],row['threads'],True)
    require(all(first[k]==second[k] for k in ('camera','flight','light','renderer','samples'))
            and first['video']['stream']==second['video']['stream'] and
            all(a!=b for a,b in zip(first['video']['hashes'],second['video']['hashes'],strict=True)),
            'pairing')
    rec={k:digest(out/k/'receipt.json') for k in PAIR}
    if not check:write(out/'verified.json',rec)
    require(read(out/'verified.json')==rec,'pair receipt')
    print('verified',digest(out/'verified.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    choose=cli.add_subparsers(dest='job',required=True)
    for k in ('plan','take','pair'):
        sub=choose.add_parser(k)
        for arg in ('site','folder','out'):sub.add_argument(arg,type=Path)
        if k=='plan':sub.add_argument('mode',choices=tuple(RATE))
        else:
            sub.add_argument('renderer',type=Path)
            sub.add_argument('--check',action='store_true')
        if k=='take':
            sub.add_argument('version',choices=PAIR)
            sub.add_argument('--width',type=int,default=960)
            sub.add_argument('--spp',type=int,default=4)
            sub.add_argument('--threads',type=int,choices=range(1,5),default=1)
    args=vars(cli.parse_args())
    {'plan':plan,'take':take,'pair':pair}[args.pop('job')](**args)
