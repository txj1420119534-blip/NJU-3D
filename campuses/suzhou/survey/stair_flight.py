"""A 3 s continuous, banked camera move through the N8 south stair study.

Seven photographic controls, portable cubic interpolation and full 3D rays.
No source video, texture reprojection or warped in-between frames.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cheek import study,require,write,digest,identity,read_model
from cheek_check import neighbours,hits_box
from stair_replay import run,shot
from stair_frame import TIMES,CAMERAS,MODEL,SCENE

FPS=24
LIGHT=(.32,1.62,1.18)


def interpolate(t):
    """C1 cubic, with limited slopes where a camera component reverses."""
    require(TIMES[0]<=t<=TIMES[-1],'time outside F')
    dt=np.diff(TIMES)
    v=np.diff(CAMERAS,axis=0)/dt[:,None]
    m=np.zeros_like(CAMERAS)
    m[0]=v[0]
    m[-1]=v[-1]
    for i in range(1,len(TIMES)-1):
        s=(v[i-1]*v[i])>0
        a=2*dt[i]+dt[i-1]
        b=2*dt[i-1]+dt[i]
        m[i,s]=(a+b)/(a/v[i-1,s]+b/v[i,s])
    i=max(0,np.searchsorted(TIMES,t)-1)
    x=(t-TIMES[i])/dt[i]
    return ((1+2*x)*(1-x)**2*CAMERAS[i]+x*(1-x)**2*dt[i]*m[i]+
            x*x*(3-2*x)*CAMERAS[i+1]+x*x*(x-1)*dt[i]*m[i+1])


def positions():
    require(np.allclose([interpolate(t) for t in TIMES],CAMERAS,atol=1e-10,rtol=0.),'station recovery')
    ticks=np.arange(3*FPS+1)
    c=np.array([interpolate(TIMES[0]+k/FPS) for k in ticks])
    require(len(c)==73 and np.isfinite(c).all() and np.all(np.diff(c[:,1])>0),'forward progression')
    return c


def flight():
    return {f'South{i+1:03}':shot(v) for i,v in enumerate(positions())}


def audit(model,samples):
    # Every render segment lies in its own axis-aligned box. Intersections
    # are tested against actual, scaled, rotated scene triangles in east axes.
    poses=samples[:,:3]
    low,high=np.minimum(poses[:-1],poses[1:]),np.maximum(poses[:-1],poses[1:])
    margins=(.0,.04,.075,.1,.12,.15,.2,.25,.3,.4,.5,.6,.8,1.)
    counts={str(r):0 for r in margins}
    centre=(low+high)*.5
    half=(high-low)*.5
    info,streams=read_model(model)
    candidates=0
    first={}
    for feature,tri in neighbours(info,streams,low,high,1.):
        candidates+=1
        ids=np.where(((low-1<=tri.max(0))&(high+1>=tri.min(0))).all(1))[0]
        for r in margins[::-1]:
            hit=ids[hits_box(tri,centre[ids],half[ids]+r)]
            if not len(hit):
                break
            counts[str(r)]+=len(hit)
            if str(r) not in first:
                first[str(r)]=[int(hit[0])+1,feature]
    require(candidates>0 and counts['0.1']==0,('flight obstruction',counts,first))
    return dict(triangles=candidates,checks=counts,witness=first,
                guaranteed_m=max(r for r in margins if counts[str(r)]==0))


def check_video(p,poses,size,spp):
    raw=json.loads((p/'run.json').read_bytes())
    require(raw['frames']==list(poses) and raw['spp']==spp and not raw['motion']
            and tuple(raw[k] for k in ['sun','ambient','exposure'])==LIGHT,'take parameters')
    video=p/'shot.mp4'
    head=subprocess.run(['ffprobe','-v','error','-show_entries',
         'stream=nb_frames,pix_fmt,codec_name,width,height,r_frame_rate,duration',
         '-of','json',video],check=True,stdout=subprocess.PIPE)
    streams=json.loads(head.stdout)['streams']
    require(len(streams)==1,'expected silent mp4')
    v=streams[0]
    require(v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and
            [v['width'],v['height']]==list(size) and v['r_frame_rate']=='24/1' and
            int(v['nb_frames'])==len(poses) and abs(float(v['duration'])-len(poses)/FPS)<1e-4,'format')
    proc=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1',
        '-i',video,'-f','framemd5','-threads','1','-'],check=True,stdout=subprocess.PIPE)
    checks=[line.split(',')[-1].strip() for line in proc.stdout.decode().splitlines()
            if not line.startswith('#') and line]
    require(len(checks)==len(poses)==len(set(checks)),'frozen or missing frames')
    return dict(stream=v,film=digest(video),bytes=video.stat().st_size,run=digest(p/'run.json'),
                checks=hashlib.sha256((' '.join(checks)).encode()).hexdigest(),frames=len(checks))


def main(a):
    require(1<=a.spp<=32 and 480<=a.width<=1920 and a.width%32==0,'frame settings')
    samples=positions()
    poses=flight()
    size=(a.width,a.width*9//16)
    speed=np.linalg.norm(np.diff(samples[:,:3],axis=0),axis=1)*FPS
    require(speed.min()>2 and speed.max()<6,'speed out of range')
    a.out.mkdir()
    report=dict(model=MODEL,scene=SCENE,start_s=69,end_s=72,fps=FPS,frames=len(samples),
                metres=speed.sum()/FPS,speed_m_s=[speed.min(),speed.max()],
                width=size[0],height=size[1],spp=a.spp,light=LIGHT,renderer=digest(a.tool))
    identity(a.site)
    with study(a.site,a.out,poses,True,True) as (new,doc):
        before=a.out/'base'
        before.mkdir()
        (before/'mesh.bin').symlink_to((a.site/'mesh.bin').resolve())
        initial=json.loads((a.site/'campus.json').read_bytes())
        initial['cameras'].update(poses)
        write(before/'campus.json',initial)
        report['study']=doc['study']
        report['views']=poses
        report['base_clearance']=audit(a.site,samples)
        report['trial_clearance']=audit(new,samples)
        print('clearance',*(report[k]['guaranteed_m'] for k in ('base_clearance','trial_clearance')),flush=True)
        write(a.out/'flight.json',report)
        if a.audit_only:
            return
        receipt=dict(flight=digest(a.out/'flight.json'))
        for k,model in [('after',new),('before',before)]:
            dest=a.out/k
            run(SimpleNamespace(model=model,out=dest,tool=a.tool,cameras=list(poses),
                width=size[0],height=size[1],samples=a.spp,motion=False,threads=1,
                movie=True,preview_jpeg=True,crf=16,sun=LIGHT[0],ambient=LIGHT[1],exposure=LIGHT[2]))
            receipt[k]=check_video(dest,poses,size,a.spp)
            print(k,receipt[k],flush=True)
        require(digest(a.out/'after/camera.txt')==digest(a.out/'before/camera.txt')
                and receipt['before']['film']!=receipt['after']['film'],'pair')
        write(a.out/'clips.json',receipt)
    identity(a.site)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('site','tool','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--width',type=int,default=960)
    p.add_argument('--spp',type=int,default=4)
    p.add_argument('--audit-only',action='store_true')
    main(p.parse_args())
