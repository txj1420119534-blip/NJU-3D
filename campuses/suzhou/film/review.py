"""Read decoded film frames, sample strips and flag abrupt local changes for review."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movie import verify,digest

W,H=320,180
BUF=W*H*3


def decode(src,count):
    args=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',src,
          '-filter_threads','1','-vf',f'scale={W}:{H}:flags=area',
          '-pix_fmt','rgb24','-an','-threads','1','-f','rawvideo','-']
    with subprocess.Popen(args,stdout=subprocess.PIPE) as pipe:
        try:
            for i in range(count):
                raw=pipe.stdout.read(BUF)
                if len(raw)!=BUF:raise ValueError((str(src),'missing frame',i+1))
                yield np.frombuffer(raw,np.uint8).reshape(H,W,3)
            if pipe.stdout.read(1) or pipe.wait()!=0:raise ValueError('decode length')
        finally:
            if pipe.poll() is None:pipe.kill()


def review(src,chapter,frames,out):
    first,last=chapter['first'],chapter['last']
    target=[round(x) for x in np.linspace(first,last,5)]
    picks={}
    prev=None
    diffs=[];means=[];contrast=[]
    for i in range(first,last+1):
        img=next(frames)
        if i in target:picks[i]=img
        y=img[:,:,0]*.213+img[:,:,1]*.715+img[:,:,2]*.072
        if prev is not None:diffs.append(float(np.abs(y-prev).mean()))
        means.append(float(y.mean()));contrast.append(float(y.std()))
        prev=y
    jump=int(np.argmax(diffs))
    abrupt=diffs[jump]>max(8.,4*np.median(diffs))
    strip=Image.new('RGB',(5*W,H+29),'#f7f4ed')
    font=ImageFont.load_default(size=15)
    d=ImageDraw.Draw(strip)
    for i,n in enumerate(target):
        strip.paste(Image.fromarray(picks[n]),(W*i,0))
        label=f"{n:04d}    {(n-1)/24:5.2f}s     {chapter['key']}"
        d.text((W*i+8,H+6),label,font=font,fill='#3b3938')
    strip.save(out/f"{first:04}_{chapter['key']}.jpg",quality=92)
    return dict(file=src.name,shot=chapter['key'],first=first,last=last,frames=len(means),
                sample_frames=target,luma_range=[min(means),max(means)],min_contrast=min(contrast),
                exact_repeats=diffs.count(0.),delta_mean=float(np.mean(diffs)),
                delta_max=max(diffs),inspect_pair=[first+jump,first+jump+1],flagged=bool(abrupt))


def main(args):
    out=args.output;movie=args.movie
    site=args.site
    data=json.loads((site/'campus.json').read_text())
    config=json.loads((movie/'source.json').read_text())
    if digest(site/'mesh.bin')!=config['mesh'] or digest(site/'campus.json')!=config['scene']:
        raise ValueError('different edits')
    if args.only and (args.final or len(set(args.only))!=len(args.only) or
                      any(n<1 or n>len(data['meta']['chapters']) for n in args.only)):
        raise ValueError('--only takes unique one-based shots before assembly')
    out.mkdir(parents=True)
    report=[]
    if args.final:
        src=args.final/'Suzhou.mp4'
        checks=verify(src,config['frames'],config['width'],config['height'])
        if checks!=json.loads((args.final/'verified.json').read_text()):raise ValueError(src)
        stream=decode(src,config['frames'])
    for i,chapter in enumerate(data['meta']['chapters']):
        if not args.final:
            if args.only and i+1 not in args.only:continue
            marks=sorted(movie.glob(f"{i+1:02}_{chapter['key']}_*/verified.json"))
            if not marks and args.only:raise ValueError(('shot not yet verified',i+1))
            if not marks:continue
            src=marks[0].parent/'shot.mp4'
            count=chapter['last']+1-chapter['first']
            checks=verify(src,count,config['width'],config['height'])
            if checks!=json.loads(marks[0].read_text()):raise ValueError(src)
            stream=decode(src,count)
        metrics=review(src,chapter,stream,out)
        if not args.final:assert next(stream,None) is None
        print(metrics['shot'],metrics['frames'],metrics['inspect_pair'],metrics['flagged'],flush=True)
        report.append(metrics)
    if args.final:assert next(stream,None) is None
    if not report:raise ValueError('no verified chapters')
    result=dict(assembled=bool(args.final),total=sum(r['frames'] for r in report),shots=report)
    (out/'decoded.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('site',type=Path)
    ap.add_argument('movie',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--final',type=Path)
    ap.add_argument('--only',type=int,nargs='+',help='Review these verified clips, one-based')
    main(ap.parse_args())
