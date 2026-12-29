"""Decode, index and expose contact proofs from the original camera takes.

The small-frame statistics flag possible problems for inspection. Blank,
frozen or sudden cuts within a shot merit review. No frame is repaired or
retimed. Each strip is read left to right, top to bottom in equal steps.
"""
from pathlib import Path
import argparse,sys,json,subprocess,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,rd
from travelling6 import digest


def decode(clip,w=384,h=162):
    convert=f'scale={w}:{h}:in_color_matrix=bt709:in_range=tv:out_range=full:flags=lanczos+accurate_rnd,format=rgb24'
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(clip),
         '-filter_threads','1','-an','-vf',convert,'-fps_mode','passthrough',
         '-threads','1','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as src:
        try:
            while True:
                block=src.stdout.read(w*h*3)
                if not block:break
                yield np.frombuffer(block,np.uint8).reshape(h,w,3)
            if src.wait():raise RuntimeError(('Decode',clip))
        finally:
            src.stdout.close()


def still(clip,frame,dest,w,h):
    # Seek to exact time in the output, never to an approximate input keyframe.
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(clip),
         '-filter_threads','1','-an','-vf',f'select=eq(n\\,{frame}),scale=in_color_matrix=bt709:'
            'in_range=tv:out_range=full:flags=accurate_rnd+full_chroma_int,format=rgb24',
         '-frames:v','1','-threads','1','-f','rawvideo','-']
    data=subprocess.check_output(cmd)
    if len(data)!=3*w*h:raise ValueError('Missing native frame')
    im=Image.frombytes('RGB',(w,h),data)
    with dest.open('xb') as fd:im.save(fd,'JPEG',quality=94,subsampling=0,optimize=True)
    return digest(dest)


def rounded(values):
    return [round(float(x),4) for x in values]


def summarise(v):
    return dict(zip(('min','median','p95','max'),rounded(np.percentile(v,[0,50,95,100]))))


def printstrip(dest,samples):
    font=ImageFont.load_default()
    w,h=samples[0][1].size
    sheet=Image.new('RGB',((w+2)*3-2,(h+22)*(len(samples)//3)),(15,25,24))
    pen=ImageDraw.Draw(sheet)
    for i,(f,p) in enumerate(samples):
        x,y=(i%3)*(w+2),(i//3)*(h+22)
        sheet.paste(p,(x,y))
        pen.text((x+5,y+h+4),f'F {f:04}     {f//1440:02}:{f//24%60:02} + {f%24:02}',
                 fill=(239,218,178),font=font)
    with dest.open('xb') as fd:sheet.save(fd,'JPEG',quality=94,subsampling=0)
    return digest(dest)


def check(clip,meta,out):
    key=meta['media']['sha256']
    root=out/clip.stem
    info=root/'review.json'
    if info.is_file():
        record=rd(info)
        if (record['clip_sha256']!=key or digest(root/'strip.jpg')!=record['strip']
                or digest(root/'middle.jpg')!=record['still']):
            raise ValueError(('Proof changed',root))
        return record
    root.mkdir()
    shot=meta['source']['shot']
    n,start=shot['frames'],shot['first']
    want=set(np.rint(np.linspace(0,n-1,6 if n<180 else 18)).astype(int))
    frames=[]
    prev=None
    levels=[];low=[];high=[];step=[];fussy=[]
    for i,rgb in enumerate(decode(clip)):
        if i in want:frames.append((start+i,Image.fromarray(rgb)))
        y=(rgb[:,:,0]*np.float32(.2126)+rgb[:,:,1]*np.float32(.7152)+rgb[:,:,2]*np.float32(.0722))
        a=y.mean()
        levels.append(float(a));low.append(float((y<3).mean()));high.append(float((y>252).mean()))
        if prev is not None:step.append(float(np.abs(prev-y).mean()))
        prev=y
    if len(levels)!=n or len(frames)!=len(want):raise ValueError(('Frame count',clip,len(levels)))
    jump=max(22.0,5*np.median(step))
    for i,a in enumerate(levels):
        reasons=[]
        if a<8 or a>247:reasons.append('mean')
        if low[i]>.45 or high[i]>.40:reasons.append('clipping')
        if i and step[i-1]<.002:reasons.append('still')
        if i and step[i-1]>jump:reasons.append('jump')
        if i and abs(levels[i]-levels[i-1])>9:reasons.append('exposure')
        if reasons:fussy.append([i+start,*reasons])
    index=n//2
    strip=printstrip(root/'strip.jpg',frames)
    tag=still(clip,index,root/'middle.jpg',*meta['source']['settings']['size'])
    record=dict(title=shot['title'],clip=clip.name,clip_sha256=key,frames=n,first=start,stop=start+n,
        plate_frame=start+index,still=tag,strip=strip,samples=[f for f,p in frames],
        mean_y=summarise(levels),black_fraction=summarise(low),white_fraction=summarise(high),
        abs_delta_y=summarise(step),peak_delta_frame=start+1+int(np.argmax(step)),attention=fussy)
    with info.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2,allow_nan=False)
    return record


def run(opt):
    selection,edit,frames=gather(opt.folders,opt.cut,opt.count)
    opt.out.mkdir(exist_ok=True,parents=True)
    total=0
    for clip,meta in selection:
        m=check(clip,meta,opt.out)
        total+=m['frames']
        print(m['clip'],m['title'],m['frames'],'Y',m['mean_y']['median'],
              'mean motion max',m['abs_delta_y']['max'],'review',m['attention'][:6],flush=True)
    if total!=frames:raise ValueError('Edit')
    print('Decoded through',total-1,'of',edit['frames'],'frames')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cut',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('folders',type=Path,nargs='+')
    p.add_argument('--count',type=int,default=52)
    run(p.parse_args())
