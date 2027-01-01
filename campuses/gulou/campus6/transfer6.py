"""Measure the actual projection copy against the selected camera originals.

A new concat list comes from freshly verified camera files, including
substitutions. For the lower-resolution release compare the decoded master
after the same Lanczos reduction, keeping AAC and timing unchanged.
Every picture, fade and card frame is included. The numbers help choose
images to inspect; they cannot prove the reconstruction is accurate.
"""
import argparse,json,math,re,subprocess as sp,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,rd,digest,FPS
from printmovie6 import layout,cuts,sound


def audio(file):
    log=sp.run(['ffmpeg','-nostdin','-hide_banner','-v','info','-xerror','-threads','1','-i',file,
          '-map','0:a:0','-filter_threads','1','-af','ebur128=peak=true:framelog=verbose',
          '-f','null','-'],stdout=sp.DEVNULL,stderr=sp.PIPE,check=True,text=True).stderr
    tail=log.rsplit('Summary:',1)[-1]
    got=[float(re.search(pattern,tail)[1]) for pattern in
         (r'\bI:\s*([\-.\d]+) LUFS',r'LRA:\s*([\-.\d]+) LU',r'Peak:\s*([\-.\d]+) dBFS')]
    if not all(map(math.isfinite,got)):raise ValueError('Sound level')
    return dict(lufs=got[0],lra=got[1],true_peak_dbtp=got[2],packets=sound(file))


def reference(o,book,parts,end,size,scale,tail):
    cnv='scale=in_color_matrix=bt709:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p'
    tbase='setsar=1,settb=1/24,setpts=N'
    if o.proxy:
        medium=rd(o.proxy.with_suffix('.json'))
        if (medium['master']!=book['sha256'] or medium['sha256']!=digest(o.proxy) or
            medium['frames']!=book['frames'] or medium['poses']!=book['poses'] or
            [medium['video']['width'],medium['video']['height']]!=scale or
            sound(o.master)!=sound(o.proxy)):raise ValueError('Viewing copy')
        return (['-threads','1','-i',o.master],
                '[0:v]'+cnv.replace('scale=',f'scale={scale[0]}:{scale[1]}:')+','+tbase+'[ref];',
                medium,1,o.proxy)
    if not o.negative or not o.card or book['card']!=digest(o.card):raise ValueError('Card and camera files')
    selected,edit,n=gather(o.negative,o.take,len(parts),size=size)
    if n!=end or [m for f,m in selected]!=book['clips'] or edit['hash']!=book['poses']:
        raise ValueError('Original selection changed')
    cat=o.output/'reference.ffconcat'
    with cat.open('x',encoding='utf8') as f:
        f.write('ffconcat version 1.0\n')
        for path,m in selected:
            if any(c in str(path) for c in "\r\n'"):raise ValueError('Plain scratch name required')
            f.write(f"file '{path}'\nduration {m['source']['shot']['frames']/FPS:.9f}\n")
    ins=['-threads','1','-f','concat','-safe','0','-i',cat,
         '-threads','1','-loop','1','-framerate','24','-i',o.card]
    w,h=size
    graph=(f'[0:v]{cnv},{tbase},fade=t=out:s={n-10}:n=10[shot];'
           f'[1:v]trim=end_frame={tail},scale={w}:{h}:out_color_matrix=bt709:out_range=tv,'
           f'format=yuv420p,{tbase},fade=t=in:s=0:n=11,fade=t=out:s={tail-13}:n=12[card];'
           '[shot][card]concat=n=2:v=1:a=0,settb=1/24,setpts=N[ref];')
    return ins,graph,book,2,o.master


def scores(folder,n):
    def stats(name,key):
        vals=[]
        for line in (folder/(name+'.txt')).read_text().splitlines():
            row=dict(field.split(':',1) for field in line.split() if ':' in field)
            if int(row['n'])!=len(vals)+1:raise ValueError('Frame sequence')
            vals.append(float(row[key]))
        if len(vals)!=n or not np.all(np.isfinite(vals)):raise ValueError((name,len(vals),n))
        return np.asarray(vals)
    return stats('ssim','All'),stats('psnr','mse_avg')


def measure(sim,mse,a,b):
    v=sim[a:b]
    e=mse[a:b]
    mean=float(e.mean())
    return dict(first=a,stop=b,frames=len(v),ssim=round(float(v.mean()),7),
                worst_ssim=round(float(v.min()),7),worst_frame=a+int(v.argmin()),
                mse=round(mean,6),psnr_db=round(10*math.log10(255**2/mean),3) if mean>0 else None,
                peak_mse_frame=a+int(e.argmax()),peak_mse=round(float(e.max()),5))


def run(o):
    book,parts,markers,keys,start,end=cuts(o.master,o.take)
    size,scale,tail=layout(rd(o.take/'edit.json'))
    if start!=0 or book['title_frames']!=tail:raise ValueError('Expected full edition or prefix with card')
    o.output.mkdir(exist_ok=False,parents=True)
    ins,graph,medium,j,release=reference(o,book,parts,end,size,scale,tail)
    graph+=(f'[ref]split=2[r0][r1];[{j}:v]setsar=1,settb=1/24,setpts=N,split=2[c0][c1];'
            '[c0][r0]ssim=stats_file=ssim.txt:shortest=1:repeatlast=0[sim];'
            '[c1][r1]psnr=stats_file=psnr.txt:shortest=1:repeatlast=0[err]')
    cmd=['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror','-n',*ins,
         '-threads','1','-i',release,'-filter_complex_threads','1','-filter_complex',graph,
         '-map','[sim]','-map','[err]','-threads','1','-fps_mode','passthrough','-f','null','-']
    print('Match',release,len(parts),book['frames'],flush=True)
    sp.run(cmd,cwd=o.output,check=True)
    sim,mse=scores(o.output,book['frames'])
    values=[dict(**measure(sim,mse,k['first'],k['stop']),shot=k['name']) for k in parts]
    total=measure(sim,mse,0,len(sim))
    sample=audio(release)
    res=dict(file=release.name,sha256=medium['sha256'],master=book['sha256'],edition=book['poses'],
         reference=f'Decoded master, scaled to {scale[0]} x {scale[1]}' if o.proxy else 'Converted 4:4:4 camera clips and card',
         format='BT.709 8 bit 4:2:0',audio=sample,complete=total,camera=measure(sim,mse,0,end),
         card=measure(sim,mse,end,len(sim)),shots=values,
         review=[x['worst_frame'] for x in sorted(values,key=lambda v:v['worst_ssim'])[:6]])
    with (o.output/'transfer.json').open('x',encoding='utf8') as f:
        json.dump(res,f,ensure_ascii=False,indent=1,allow_nan=False)
    print(total,sample,res['review'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['master','take','output']:p.add_argument(name,type=Path)
    p.add_argument('--card',type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--negative',nargs='+',type=Path)
    g.add_argument('--proxy',type=Path)
    o=p.parse_args()
    for k in ('master','take','output','card','proxy'):
        if getattr(o,k):setattr(o,k,getattr(o,k).resolve())
    run(o)
