"""Produce three independently editable stereo FLAC strips from a verified score.

Re-synthesize with the original seeds, levels and linear filters. Confirm both
the full cue and the *decoded* three-track sum against the published PCM.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess as sp,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score6 import RATE,StageMix,frames,axis,step,fade,smooth
from rainmusic6 import Shower
from edit6 import rd,digest,FPS,CARD


def decode(p,n):
    ff=['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',p,
        '-ar',str(RATE),'-ac','2','-f','f32le','pipe:1']
    return np.frombuffer(sp.check_output(ff),dtype='<f4').reshape(n,2)


def stats(x):
    return dict(peak=float(np.max(np.abs(x))),rms=float(np.sqrt(np.mean(x*x,dtype='f8'))))


def write(file,x):
    if not np.isfinite(x).all() or np.max(np.abs(x))>=1:raise ValueError('Clipping')
    ff=['ffmpeg','-nostdin','-loglevel','error','-xerror','-n','-f','f32le','-ar',str(RATE),
        '-ac','2','-i','-','-threads','1','-c:a','flac','-sample_fmt','s32','-compression_level','6',file]
    sp.run(ff,input=memoryview(np.ascontiguousarray(x,dtype='<f4')).cast('B'),check=True)
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
      'stream=sample_rate,duration_ts,time_base,channels,bits_per_raw_sample','-of','json',file]))['streams'][0]
    if (probe['duration_ts']!=len(x) or probe['time_base']!='1/48000' or probe['channels']!=2
        or probe['bits_per_raw_sample']!='24' or probe['sample_rate']!='48000'):raise ValueError(probe)
    return dict(file=file.name,sha256=digest(file),bytes=file.stat().st_size,signal=stats(x),stream=probe)


def split(o):
    take=rd(o.take/'edit.json')
    score=rd(o.score.with_suffix('.json'))
    if len(take['shots']) not in (9,52) or take['fps']!=FPS:raise ValueError('Edition')
    seconds=score['duration']
    n=frames(seconds)
    rain=len(take['shots'])==9
    if (score['hash']!=digest(o.score) or take['hash']!=score['edit']
        or digest(o.take/'camera.txt')!=take['hash'] or score['stream']['duration_ts']!=n
        or not o.trial and n!=2000*(take['frames']+CARD)):raise ValueError('Score or timing')
    o.out.mkdir(parents=True,exist_ok=False)
    stage=Shower(take,seconds,score['keys'],score['bell']) if rain else StageMix(take,seconds)
    level=np.float32(10**(.05*score['gain']))
    x,meters=stage.master()
    print('Before mix',meters,score['pre_mix_rms_dbfs'],flush=True)
    if len(stage.events)!=len(score['events']):
        raise ValueError('Different sources')
    x*=level
    base=decode(o.score,n)
    printed=stats(x-base)
    if printed['peak']>2.5e-7 or score['pre_mix_rms_dbfs']!=meters:
        raise ValueError(('Original mix',printed))
    del x
    full=np.zeros_like(base)
    layers=[]
    for key,title,a,gain in [('air','环境',stage.air,.895),('foley','动作',stage.fx,.942),
                              ('music','配乐',stage.music,1.)]:
        # All mastering on this cue is linear. Apply it to each bus separately.
        y=smooth(a*gain,32,None)
        y[:frames(.563)]*=step(axis(frames(.563))/.563)[:,None]
        fade(y,2.517 if seconds>40 else 1.294)
        y*=level
        f=o.out/(key+'.flac')
        meta=write(f,y)
        v=decode(f,n)
        meta.update(name=key,title=title,roundtrip=stats(y-v))
        if meta['roundtrip']['peak']>2.5e-7:raise ValueError(('Stem PCM',key))
        print(key,meta['bytes'],meta['signal'],flush=True)
        full+=v
        layers.append(meta)
        del y,v
    null=stats(full-base)
    if null['peak']>1.1e-6:raise ValueError(('Decoded sum',null))
    out=dict(title=score['title'],edition=take['hash'],mix=score['hash'],seconds=seconds,
             fps=FPS,rate=RATE,channels=2,samples=n,trial=o.trial,cue='rain' if rain else 'autumn',
             tracks=layers,reprint=printed,decoded_sum=null,events=len(stage.events))
    with (o.out/'stems.json').open('x',encoding='utf8') as f:
        json.dump(out,f,indent=1,ensure_ascii=False,allow_nan=False)
    print('Decoded PCM sum vs master',null,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('take','score','out'):p.add_argument(k,type=Path)
    p.add_argument('--trial',action='store_true')
    split(p.parse_args())
