"""Release the uninterrupted 10 s 4:3 take. No tail, time remap or crop.

The only overlay is a small OpenStreetMap attribution over the last part
of the shot. Generate the viewing copy from the same 4:4:4 camera file.
"""
from pathlib import Path
import argparse,sys,subprocess as sp,json,math
from fractions import Fraction
from PIL import Image,ImageDraw
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,CREDITS,rd,FPS,digest
from credits6 import face
from firstlight6 import timing
from develop6 import store
from transfer6 import audio,scores,measure
import cadence6

TITLE='北园初灯 · 南京大学鼓楼校区'
FRAME_COUNT=240
NOTE='三维复建与原创合成音乐，暮色、照明和建筑细部含推定。'
START=148
LABEL='© OpenStreetMap contributors   ·   openstreetmap.org/copyright   ·   ODbL 1.0'
FF=['ffmpeg','-nostdin','-v','error','-xerror','-n']
PROBE=['ffprobe','-v','error','-of','json']


def verify(o):
    doc,camera,cue=timing(o.cut)
    score=rd(o.score.with_suffix('.json'))
    if (doc['aspect']!=[4,3] or doc['frames']!=FRAME_COUNT or doc['finish']!='drift'
        or score['camera']!=doc['hash'] or score['half_light_frame']!=cue
        or score['edit']!=digest(o.cut/'edit.json') or score['hash']!=digest(o.score)
        or score['stream']['duration_ts']!=480000):
        raise ValueError('The camera and the score must agree')
    meta=rd(o.roll/'01-northlight.json')
    inputs=meta['source']['inputs']
    settings=meta['source']['settings']
    if (inputs!=dict(**doc['source'],camera=doc['hash'],check=score['edit'])
        or meta['field_sha256']!=inputs['field'] or settings['format']!='yuv444p'
        or settings['passes']<2 or not settings['bounded']):
        raise ValueError('Camera inputs changed')
    w,h=settings['size']
    if w*3!=h*4 or w%16 or w<320:raise ValueError('Source format')
    clips,edit,n=gather([o.roll],o.cut,1,size=[w,h])
    if n!=FRAME_COUNT or doc!=edit:raise ValueError('Timing')
    film=clips[0][0]
    log=o.roll/meta['log']
    rows=[row.split() for row in log.read_text().splitlines() if row.startswith('Frame ')]
    if (len(rows)!=n or any([int(row[1]),int(row[3])]!=[i,0] for i,row in enumerate(rows))):
        raise ValueError('Single camera required')
    a=np.array([[float(row[4][:-1]),*map(float,row[5:])] for row in rows])
    if (not np.isfinite(a).all() or np.min(np.diff(a[:,1]))<0 or np.max(np.diff(a[:,2]))>1.e-4
        or np.min(np.diff(a[:,3:5],axis=0))<0 or a[0,3]!=0 or a[-1,3]!=1
        or int(np.where(a[:,3]>=.5)[0][0])!=cue):
        raise ValueError('Unexpected sunset or lamp timing')
    width=o.width or w
    if width%16 or width>w or width<320:raise ValueError('No upscaling')
    audit=dict(negative=meta['media']['sha256'],rgb=meta['media']['source_rgb24_sha256'],
               source_size=[w,h],samples=settings['passes'],camera=doc['hash'],name=doc['title'],
               eye=[camera[0,:3].tolist(),camera[-1,:3].tolist()],score=score['hash'],cue=cue,
               log=digest(log),check=score['edit'],seconds_spent=meta['seconds_spent'],
               light=[a[0,1:].tolist(),a[-1,1:].tolist()])
    return film,width,width*3//4,audit


def attribution(w,dest):
    # Work at twice the pixel pitch. Only the text line needs an alpha plane.
    size=max(7,min(w//43,9),round(w*.0119))
    font=face(size)
    margin=round(w*.022)*2
    txt=round(font.getlength(LABEL))
    if txt+2*margin>=w*2:raise ValueError('Check the attribution width')
    h=4*size
    im=Image.new('RGBA',(w*2,h*2))
    draw=ImageDraw.Draw(im)
    draw.text((margin,h*2-margin),LABEL,font=font,anchor='ls',
              fill=(251,245,226,221),stroke_width=max(1,size//11),stroke_fill=(12,22,33,147))
    with dest.open('xb') as fd:
        im.resize((w,h),Image.Resampling.LANCZOS).save(fd,format='PNG')


def inputs(movie,ink,w,h):
    ins=['-threads','1','-i',movie,'-loop','1','-threads','1','-framerate','24','-i',ink]
    graph=(f'[0:v]scale={w}:{h}:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt709,'
           'format=yuv444p,setsar=1,settb=1/24,setpts=N[m];'
           '[1:v]format=rgba,trim=end_frame=240,settb=1/24,setpts=N,'
           f'fade=t=in:s={START}:n=16:alpha=1,scale=out_color_matrix=bt709,format=yuva444p[text];'
           '[m][text]overlay=0:main_h-overlay_h:shortest=1:format=yuv444,'
           'scale=in_color_matrix=bt709:out_color_matrix=bt709:flags=lanczos+accurate_rnd,'
           'format=yuv420p,setsar=1,settb=1/24,setpts=N[ref]')
    return ins,graph


def information(path,w,h):
    info=json.loads(sp.check_output([*PROBE,'-count_frames','-show_streams','-show_format',path]))
    video,sound=info['streams']
    props=dict(width=w,height=h,codec_name='h264',pix_fmt='yuv420p',sample_aspect_ratio='1:1',
               color_transfer='bt709',color_space='bt709',color_primaries='bt709',color_range='tv',
               time_base='1/24000',r_frame_rate='24/1',avg_frame_rate='24/1',nb_read_frames='240',
               start_pts=0,duration_ts=240000)
    audio_props=dict(codec_name='aac',channels=2,sample_rate='48000',time_base='1/48000',
                     start_pts=0,duration_ts=480000)
    if any(video.get(k)!=v for k,v in props.items()):raise ValueError(('Video',video))
    if any(sound.get(k)!=v for k,v in audio_props.items()):raise ValueError(('Audio',sound))
    tags=info['format']['tags']
    if (tags['title']!=TITLE or tags['copyright']!=CREDITS or
            Fraction(info['format']['duration'])!=10):raise ValueError('Film metadata')
    frame_pts=json.loads(sp.check_output([*PROBE,'-select_streams','v:0','-show_entries',
                        'packet=pts,duration','-show_packets',path]))['packets']
    if sorted((r['pts'],r['duration']) for r in frame_pts)!=[(i*1000,1000) for i in range(240)]:
        raise ValueError('Check cadence and presentation times')
    return props,audio_props


def contact(path,review,focus,small):
    # Each frame is decoded. Compare neighbouring pictures and retain
    # independent evidence of the most difficult transitions.
    keys=sorted({0,24,40,64,80,91,97,102,103,108,120,139,151,168,191,207,221,239,*focus})
    w=384 if not small else 288
    h=w*3//4
    height=h+21
    plate=Image.new('RGB',(w*4+6,math.ceil(len(keys)/4)*(height+2)),(13,21,29))
    draw=ImageDraw.Draw(plate)
    args=[*FF,'-threads','1','-i',path,'-an','-filter_threads','1',
          '-vf',f'scale={w}:{h}:in_color_matrix=bt709:flags=area,format=rgb24',
          '-threads','1','-f','rawvideo','-']
    previous=None
    means=[]
    with sp.Popen(args,stdout=sp.PIPE) as p:
        for i in range(FRAME_COUNT):
            raw=p.stdout.read(w*h*3)
            if len(raw)!=w*h*3 or raw==previous:raise ValueError(('Repeat or truncated',i))
            previous=raw
            img=Image.frombytes('RGB',(w,h),raw)
            means.append(round(float(np.mean(img.convert('L'))),4))
            if i in keys:
                j=keys.index(i)
                x=j%4*(w+2)
                y=j//4*(height+2)
                plate.paste(img,(x,y))
                draw.text((x+6,y+h+3),f'F{i:03d}   /   {i//24:02d} + {i%24:02d}',fill=(242,218,163))
        if p.stdout.read(1) or p.wait():raise ValueError('Decode failure')
    with review.open('xb') as fd:plate.save(fd,format='JPEG',quality=93,subsampling=0)
    return dict(review=digest(review),keys=keys,mean_luma=means,
                peak_frame_change=round(float(np.max(abs(np.diff(means)))),5))


def release(o):
    path=o.out
    work=path.with_suffix('.work')
    if path.exists() or path.with_suffix('.json').exists() or path.suffix!='.mp4':
        raise FileExistsError('Use a new destination')
    movie,w,h,source=verify(o)
    work.mkdir(parents=True)
    ink=work/'attribution.png'
    attribution(w,ink)
    ins,graph=inputs(movie,ink,w,h)
    score=o.score
    audio_opts=['-c:a','aac','-b:a','256k','-ar','48000','-ac','2']
    if o.master:
        info=rd(o.master.with_suffix('.json'))
        if (digest(o.master)!=info['sha256'] or info['source']!=source
            or info['video']['width']<=w or info.get('master')):
            raise ValueError('Need matching native master')
        score=o.master
        audio_opts=['-c:a','copy']
    cmd=[*FF,*ins,'-threads','1','-i',score,'-filter_complex_threads','1','-filter_complex',graph,
         '-map','[ref]','-map','2:a:0','-map_metadata','-1','-map_chapters','-1',
         '-fps_mode:v','cfr','-r:v','24','-enc_time_base:v','1/24',
         '-c:v','libx264','-threads',str(o.threads),'-crf',str(o.crf),'-preset',o.preset,'-pix_fmt','yuv420p',
         '-g','48','-x264-params','open-gop=0:scenecut=0:force-cfr=1:rc-lookahead=18:sync-lookahead=2',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
         *audio_opts,'-metadata','title='+TITLE,'-metadata','comment='+NOTE,'-metadata','copyright='+CREDITS,
         '-movflags','faststart','-video_track_timescale','24000',path]
    print('Print',path,w,h,flush=True)
    with (work/'out.txt').open('x') as log:
        sp.run([*cmd[:-1],'-progress','pipe:1',cmd[-1]],stdout=log,check=True)
    counts=dict(row.split('=',1) for row in (work/'out.txt').read_text().splitlines() if '=' in row)
    if (counts.get('progress')!='end' or int(counts['frame'])!=FRAME_COUNT
        or int(counts['dup_frames']) or int(counts['drop_frames'])):
        raise ValueError(('Changed frame count',counts))
    v,a=information(path,w,h)
    level=audio(path)
    if (level['true_peak_dbtp']>-1. or abs(level['lufs']+18.5)>1.3
        or o.master and level['packets']!=info['level']['packets']):raise ValueError(level)
    print('Compare',level,flush=True)
    graph+=(';[ref]split=2[r][s];[2:v]settb=1/24,setpts=N,split=2[c][d];'
            '[c][r]ssim=stats_file=ssim.txt:shortest=1:repeatlast=0[out];'
            '[d][s]psnr=stats_file=psnr.txt:shortest=1:repeatlast=0[err]')
    sp.run([*FF,*ins,'-threads','1','-i',path,'-filter_complex_threads','1','-filter_complex',graph,
         '-map','[out]','-map','[err]','-threads','1','-fps_mode','passthrough','-f','null','-'],
         cwd=work,check=True)
    sim,mse=scores(work,FRAME_COUNT)
    fidelity=measure(sim,mse,0,FRAME_COUNT)
    print('Measure',fidelity,flush=True)
    focus=[fidelity['worst_frame'],fidelity['peak_mse_frame']]
    report=dict(file=path.name,source=source,video=v,audio=a,level=level,transfer=fidelity,
                sha256=digest(path),bytes=path.stat().st_size,frames=FRAME_COUNT,fps=FPS,
                crf=o.crf,preset=o.preset,attribution=LABEL,attribution_start=START)
    if o.master:
        report['master']=info['sha256']
        focus.extend(info['motion'][k]['frame'] for k in ['light','speed','second_difference'])
    else:
        sw=min(960,w)
        audit=cadence6.audit(movie,movie.with_suffix('.json'),work/'cadence.json',[w,h],(sw,sw*3//4))
        del audit['measurements']
        if audit['sparse'] or audit['repeats']:raise ValueError('Inspect cadence.json')
        report['motion']=audit
        focus.extend(audit[k]['frame'] for k in ['light','speed','second_difference'])
        print('Motion',audit['points'],audit['light'],audit['speed'],flush=True)
    report.update(contact(path,work/'contact.jpg',focus,w<768))
    store(path.with_suffix('.json'),report)
    print('Final',report['sha256'],report['bytes'],report['peak_frame_change'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('cut','roll','score','out'):parser.add_argument(k,type=Path)
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--preset',default='slow')
    parser.add_argument('--crf',type=float,default=16.)
    parser.add_argument('--width',type=int)
    parser.add_argument('--master',type=Path)
    o=parser.parse_args()
    if bool(o.master)!=bool(o.width):parser.error('A viewing copy needs --master and --width')
    for k in ('cut','roll','score','out','master'):
        if getattr(o,k):setattr(o,k,getattr(o,k).resolve())
    release(o)
