"""Inspect the least similar release frames at actual pixel size.

Find the highest-error 320 by 160 area on a grid and show a one-to-one
crop in the source and release. The right tile amplifies absolute RGB
residuals by six. The small view at the left identifies the same crop.
All measurements in transfer6.py use native YUV and the complete frame.
"""
from pathlib import Path
import argparse,sys,subprocess as sp,json
import numpy as np
from PIL import Image,ImageFont,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,rd,digest
from printmovie6 import layout


def fetch(media,idx,dim,degrade,fade=None):
    w,h=dim
    # Seek two frames before the target and keep all frames in a fade.
    # A one-eighth frame margin absorbs timestamp quantisation at 24 fps.
    start=max(0,min(idx-2,fade if fade is not None else idx))
    seek=[] if not start else ['-ss','%.8f'%((start-.125)/24)]
    ops=[]
    if degrade:
        ops.append(f'scale={w}:{h}:in_color_matrix=bt709:out_color_matrix=bt709:flags=lanczos+accurate_rnd')
        ops.append('format=yuv420p')
    if fade is not None:ops.append(f'fade=t=out:s={fade-start}:n=10')
    ops.extend([f'select=eq(n\\,{idx-start})','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','format=rgb24'])
    v=sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-threads','1',*seek,'-i',media,
        '-map','0:v:0','-an','-filter_threads','1','-vf',','.join(ops),'-frames:v','1',
        '-threads','1','-pixel_format','rgb24','-f','rawvideo','pipe:1'])
    if len(v)!=w*h*3:raise ValueError(('Missing frame',idx,len(v)))
    return np.frombuffer(v,np.uint8).reshape(h,w,3)


def inspect(o):
    res=rd(o.record)
    release=rd(o.movie.with_suffix('.json'))
    small=o.master is not None
    size,scale,_=layout(rd(o.take/'edit.json'))
    sz=scale if small else size
    if (release['sha256']!=digest(o.movie) or res['sha256']!=release['sha256']
        or [release['video']['width'],release['video']['height']]!=sz
        or res['edition']!=digest(o.take/'camera.txt')):raise ValueError('Different test')
    if small:
        if res['master']!=digest(o.master) or res['master']!=release['master']:raise ValueError('Wrong master')
    else:
        sel,cut,n=gather(o.negative,o.take,len(res['shots']),size=size)
        if [r for f,r in sel]!=release['clips']:raise ValueError('Negative changed')
    targets=sorted(res['review'][:o.count])
    if not targets:raise ValueError('No frames')
    w,h=sz
    cw,ch=320,160
    u=2
    step=cw+u
    ink='#ddd7c7'
    out=Image.new('RGB',(step*4+22,41+(ch+25)*len(targets)),'#151719')
    font=ImageFont.truetype('DejaVuSans.ttf',12)
    draw=ImageDraw.Draw(out)
    for k,label in enumerate(('FRAME   /   24 fps','REFERENCE   /   1:1','PROJECTION   /   1:1','ABS. RGB DIFFERENCE   x6')):
        draw.text((12+step*k,12),label,font=font,fill=ink)
    records=[]
    for row,f in enumerate(targets):
        shot,=[i for i,r in enumerate(res['shots']) if r['first']<=f<r['stop']]
        r=res['shots'][shot]
        if small:
            src=fetch(o.master,f,sz,True)
        else:
            fade=n-r['first']-10 if f>=n-10 else None
            src=fetch(sel[shot][0],f-r['first'],sz,True,fade)
        test=fetch(o.movie,f,sz,False)
        diff=np.abs(src.astype(np.int16)-test)
        score=np.pad(np.square(diff.astype(np.float32)).mean(-1),((1,0),(1,0))).cumsum(0).cumsum(1)
        windows=score[ch:,cw:]-score[:-ch,cw:]-score[ch:,:-cw]+score[:-ch,:-cw]
        shift=np.unravel_index(np.argmax(windows),windows.shape)
        y,x=map(int,shift)
        box=(x,y,x+cw,y+ch)
        err=diff[y:y+ch,x:x+cw]
        records.append(dict(index=f,shot=r['shot'],region=box,rgb_mae=float(err.mean()),max=int(err.max())))
        thumb=Image.fromarray(test)
        thumb.thumbnail((cw,ch),Image.Resampling.LANCZOS)
        sx,sy=thumb.width/w,thumb.height/h
        ImageDraw.Draw(thumb).rectangle((x*sx,y*sy,(x+cw)*sx,(y+ch)*sy),outline='#ffcc75',width=1)
        top=row*(ch+25)+35
        out.paste(thumb,(12,top+(ch-thumb.height)//2))
        for i,a in enumerate((src,test),1):
            out.paste(Image.fromarray(a[y:y+ch,x:x+cw]),(12+step*i,top))
        out.paste(Image.fromarray(np.minimum(err*6,255).astype(np.uint8)),(12+step*3,top))
        draw.text((12,top+ch+1),f"F{f:04}    {r['shot']}   /   {w} x {h}     ·     SSIM {r['worst_ssim']:.5f}"
                 f"     ·     x {x}    y {y}    320 x 160     ·     crop RGB MAE {err.mean():.3f}",font=font,fill=ink)
    with o.output.open('xb') as fp:out.save(fp,format='JPEG',quality=97,subsampling=0)
    with o.output.with_suffix('.json').open('x') as fp:
        json.dump(dict(movie=res['sha256'],sample=records,file=digest(o.output)),fp,indent=2,allow_nan=False)
    print(o.output,len(targets),records[0])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('record','movie','take','output'):p.add_argument(key,type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--master',type=Path)
    g.add_argument('--negative',nargs='+',type=Path)
    p.add_argument('--count',type=int,choices=range(1,7),default=6)
    inspect(p.parse_args())
