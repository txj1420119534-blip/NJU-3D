"""Compare a moved VSE recut against independent FFmpeg playback at every edit.

Reference frames use video-level BT.709 and full-range RGB. Minor differences
between Blender and FFmpeg chroma resampling are expected. Test the decoded
mixdown against the uncompressed 48 kHz samples of the score, not its AAC copy.
"""
from pathlib import Path
import argparse,json,subprocess as sp,sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import rd,digest,SIZE,CARD


def sync(path,ref,expected):
    def wave(name):
        prob=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-of','json',
            '-show_entries','stream=sample_rate,duration_ts,time_base,channels,codec_name',name]))
        stream,=prob['streams']
        if (stream['channels']!=2 or stream['time_base']!='1/48000' or
            stream['sample_rate']!='48000'):raise ValueError(stream)
        src=sp.check_output(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1',
             '-i',name,'-f','f32le','-'])
        return np.frombuffer(src,dtype='<f4').reshape(-1,2)
    a,b=wave(path),wave(ref)
    # Blender 4.5's WAV writer here repeats its last incomplete 256-sample
    # block once after the requested timeline. Accept only that *exact*
    # suffix in the diagnostic mixdown. Neither media input is modified.
    extra=len(a)-expected
    if len(b)!=expected or extra<0:raise ValueError(('Audio samples',expected,len(a),len(b)))
    if extra and (extra!=expected%256 or not np.array_equal(a[expected-extra:expected],a[expected:])):
        raise ValueError(('Unexpected diagnostic WAV suffix',extra))
    d=a[:expected]-b
    rms=float(np.sqrt(np.mean(d*d,dtype='f8')))
    peak=float(np.max(np.abs(d)))
    print('Timeline vs FLAC',peak,rms,expected,'writer repeats',extra,flush=True)
    if not np.isfinite(d).all() or rms>3e-6 or peak>8e-5:raise ValueError(('Sound delta',rms,peak))
    return dict(samples=expected,diagnostic_wav_repeated_tail=extra,peak=peak,rms=rms)


def pictures(root,doc,movie,release):
    w,h=SIZE
    marks=[]
    for row in doc['shots']:
        marks.append(row['first'])
        if row['name']=='end':marks.append(row['first']+CARD//2)
        marks.append(row['stop']-1)
    have=[int(f.stem[1:]) for f in sorted(root.glob('F*.png'))]
    if have!=marks:raise ValueError('Wrong frames')
    # Joining all 107 marks with '+' makes a left-deep tree. libavutil
    # rejects that depth even with plenty of memory. Keep the same frame
    # set in a logarithmic-depth expression; never subsample the check.
    terms=[f'eq(n\\,{i})' for i in marks]
    while len(terms)>1:
        terms=['('+'+'.join(terms[i:i+2])+')' for i in range(0,len(terms),2)]
    expr,=terms
    vf='select='+expr+',scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24'
    cmd=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',movie,'-map','0:v:0',
         '-filter_threads','1','-vf',vf,'-fps_mode:v','passthrough','-threads','1','-f','rawvideo','-']
    proof=[]
    sheet=Image.new('RGB',(5*328,(len(marks)+4)//5*143),'#181714')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for i,mark in enumerate(marks):
            data=proc.stdout.read(w*h*3)
            if len(data)!=w*h*3:raise ValueError(('Missing decoded frame',mark,proc.wait()))
            full=np.frombuffer(data,dtype='u1').reshape(h,w,3)
            f=root/f'F{mark:04}.png'
            with Image.open(f) as im:
                if im.size!=(w,h) or im.mode!='RGB':raise ValueError(f)
                sheet.paste(im.resize((324,137),Image.Resampling.LANCZOS),(i%5*328,i//5*143))
                diff=np.asarray(im,dtype='f')-full
            av=float(np.mean(np.abs(diff)))
            std=float(np.sqrt(np.mean(diff*diff)))
            proof.append(dict(frame=mark,average=av,rms=std,peak=float(np.max(np.abs(diff))),check=digest(f)))
            if av>.92:print('Inspect',mark,round(av,3),round(std,3),flush=True)
        if proc.stdout.read(1) or proc.wait():raise ValueError('Unexpected frame count')
    with release.with_suffix('.jpg').open('xb') as fd:sheet.save(fd,format='JPEG',quality=94,subsampling=0)
    print(len(marks),'frames, worst mean absolute',max(r['average'] for r in proof),
          'worst RMS',max(r['rms'] for r in proof),flush=True)
    if any(r['average']>2.7 or r['rms']>5.1 for r in proof):raise ValueError('Different picture')
    return proof


def check(o):
    info=rd(o.root/'checked.json')
    doc=info['timeline']
    if (digest(o.movie)!=doc['file_hash'] or digest(o.sound)!=doc['tracks']['mix']
        or digest(o.file)!=info['sha256'] or info['frames']!=doc['frames'] or
        o.out.exists() or o.out.with_suffix('.jpg').exists()):raise ValueError('Inputs or output name')
    picture=pictures(o.root,doc,o.movie,o.out)
    sound=sync(o.root/'mix.wav',o.sound,doc['frames']*2000)
    result=dict(sha256=info['sha256'],bytes=o.file.stat().st_size,name=o.file.name,
                paired_movie=doc['movie'],picture_sha256=doc['file_hash'],sound_sha256=doc['tracks']['mix'],
                timing=doc['edition'],version=info['version'],frames=doc['frames'],audit=picture,audio=sound)
    with o.out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=1,allow_nan=False)
    print('Checked',o.file.name,info['sha256'],o.file.stat().st_size,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','movie','sound','file','out'):p.add_argument(k,type=Path)
    check(p.parse_args())
