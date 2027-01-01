"""Conform two shots of the same roof at 1:1 and 1:200.

Read the original 4:4:4 outdoor roll and the native RGB plates. Twelve
aligned exposures overlap. No image registration, retiming or generated
in-between frames. The last 48 exposures are the end card. Run the same
colour conversion twice and compare every encoded frame to its source.
"""
import argparse,sys,json,subprocess as sp,hashlib,math
from pathlib import Path
from collections import deque
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sundown6 import verify,FF,PROBE
from transfer6 import audio,scores,measure
from develop6 import store
from edit6 import FPS,CREDITS,rd,digest
from matchscore6 import cue
from credits6 import face
import cadence6

TITLE='同一颗星 · 南京大学鼓楼校区'
NOTE='3D / 1∶1 → 1∶200。微缩模型与陈列为艺术创作。NJU-3D / Gulou VI.'
N=432
GATE=('scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,'
      'format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
COLOR=['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']


def audit(o,buffers=None):
    m=rd(o.score.with_suffix('.json'))
    if (m.get('insert')!=cue(o.parts[0]/'take.json') or m['stream']['duration_ts']!=864000
        or m['hash']!=digest(o.score) or m['edit']!=digest(o.cut/'edit.json')):
        raise ValueError('Check the full mix and camera identity')
    shots={}
    ref=None
    for path in o.parts:
        take=rd(path/'take.json')
        check={k:v for k,v in take.items() if k not in ['records','peak_mib']}
        if ref is None:ref=check
        if (check!=ref or ref['sha256']!=m['insert']['match_camera']
                or not take['records'] or take['samples']<2):
            raise ValueError('Use the same camera, lens, lights and sampling throughout')
        for rec in take['records']:
            k=rec['frame']
            file=buffers[k] if buffers else path/('F%04d.png'%k)
            if k in shots or rec['sha256']!=digest(file):raise ValueError(('Plate',k))
            with Image.open(file) as im:
                if (im.size!=(ref['width'],ref['width']*3//4) or int(im.info['Frame'])!=k
                    or int(im.info['cycles.ViewLayer.samples'])!=ref['samples']):
                    raise ValueError(('Wrong time or sampling',k))
            shots[k]=file
    if sorted(shots)!=list(range(229,385)):raise ValueError('Need 156 original exposures')
    w=o.width or ref['width']
    if w>ref['width'] or w%16 or w<320:raise ValueError('No upscaling')
    movie,w,h,src=verify(SimpleNamespace(cut=o.cut,score=o.north,roll=o.roll,width=w))
    if src['camera']!=m['camera']:raise ValueError('Different camera')
    src.update(insert=ref['sha256'],library=ref['links'],alignment_px=ref['alignment_px'],
        indoor_width=ref['width'],cycles=ref['samples'],shutter=ref['shutter'],
        plate_reports=[digest(x/'take.json') for x in o.parts],track=m['insert'],mix=m['hash'])
    return movie,w,h,src,shots


def lettering(w,h):
    # Work in a fixed vector layout independent of the small preview.
    im=Image.new('RGB',(2400,1800),'#101b24')
    g=ImageDraw.Draw(im)
    def write(line,y,size,ink,spaced=0,serif=False,bold=False):
        font=face(size,serif,bold)
        if not spaced:g.text((1200,2*y),line,font=font,fill=ink,anchor='mm')
        else:
            advance=[font.getlength(ch)+2*spaced for ch in line]
            x=1200-(sum(advance)-2*spaced)/2
            for ch,dx in zip(line,advance):
                g.text((x,2*y),ch,font=font,fill=ink,anchor='lm')
                x+=dx
    warm='#e3b779'
    ash='#cad5d4'
    write('南京大学   鼓楼校区',178,30,ash,7,True)
    g.line([(720,538),(1094,538)],fill='#977a52',width=3)
    g.line([(1306,538),(1680,538)],fill='#977a52',width=3)
    q=[]
    for i in range(10):
        t=math.pi*i/5
        r=37 if i%2 else 78
        q.append((1200+r*math.sin(t),538-r*math.cos(t)))
    for i in range(10):
        g.polygon([(1200,538),q[i-1],q[i]],fill=('#f2ad54','#b63e30')[i%2])
    write('同一颗星',407,103,'#fff2d9',18,True)
    write('北大楼   ·   1∶1     /     1∶200',543,35,warm,2,True)
    write('微缩展品及陈列为三维创作',665,28,ash,3)
    write('NJU-3D     /     GULOU      VI',729,20,warm,2)
    write('© OpenStreetMap contributors    ·    openstreetmap.org/copyright    ·    ODbL 1.0',836,24,ash)
    return im.resize((w,h),Image.Resampling.LANCZOS)


def read_outside(movie,w,h):
    cmd=[*FF,'-threads','1','-i',movie,'-an','-filter_threads','1','-vf',
         f'scale={w}:{h}:in_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=rgb24',
         '-threads','1','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for i in range(240):
            b=proc.stdout.read(w*h*3)
            if len(b)!=w*h*3:raise ValueError('Incomplete outdoor frame')
            yield np.frombuffer(b,dtype=np.uint8).reshape(h,w,3)
        if proc.stdout.read(1) or proc.wait():raise ValueError('Exterior duration')


def read_inside(path,w,h):
    with Image.open(path) as im:
        a,b=im.size
        # Blender adds 72 dpi X/Y resolution to PNG. Only RGB samples leave
        # this function. Neither metadata nor source filenames are passed on.
        if (im.format!='PNG' or im.mode!='RGB' or a*3!=b*4 or a<w
                or set(im.getexif())-{282,283} or getattr(im,'n_frames',1)!=1):
            raise ValueError(('Use native RGB',path,im.size))
        if a!=w:im=im.resize((w,h),Image.Resampling.LANCZOS)
        return np.asarray(im)


def sequence(movie,w,h,shots,title):
    # Smooth optical transition in linear sRGB across actual frame pairs.
    code=np.arange(256,dtype='f')/255
    light=np.where(code<.04045,code/12.92,((code+.055)/1.055)**2.4)
    for i,rgb in enumerate(read_outside(movie,w,h)):
        if i<228:
            yield rgb
            continue
        other=read_inside(shots[i+1],w,h)
        x=(i-227.5)/12
        u=x*x*(3.-2.*x)
        z=light[rgb]*(1.-u)+light[other]*u
        out=np.where(z<.0031308,z*12.92,1.055*z**(1./2.4)-.055)
        yield np.rint(out*255.).clip(0,255).astype('uint8')
    for k in range(241,385):yield read_inside(shots[k],w,h)
    plate=np.asarray(title)
    for j in range(48):
        # A still credit with a short rise and fall, kept out of motion tests.
        u=min(1.,(j+4)/11.,(48-j)/13.)
        yield np.rint(plate*(u*u*(3.-2.*u))).astype('uint8')


def feed(frames,cmd,work):
    roll=hashlib.sha256()
    with sp.Popen(cmd,stdin=sp.PIPE,cwd=work) as proc:
        n=0
        for item in frames:
            data=memoryview(np.ascontiguousarray(item)).cast('B')
            proc.stdin.write(data)
            n+=1
            roll.update(data)
        proc.stdin.close()
        if proc.wait() or n!=N:raise ValueError(('Encoding',n))
    return roll.hexdigest()


def contact(path,w,h,work,focus):
    ww=min(w,768)
    size=(ww,ww*3//4)
    tests=[]
    q=deque(maxlen=3)
    dup=[]
    count=0
    for i,a in enumerate(cadence6.images(path,size)):
        count+=1
        if i>=384:continue
        if q and np.array_equal(a,q[-1]):dup.append(i)
        q.append(a)
        if len(q)==3:tests.append(cadence6.evaluate(*q,i-1))
    if count!=N or len(tests)!=382:raise ValueError('Shot length')
    groups={}
    for section,lo,hi in [('lawn',1,227),('overlap',227,241),('museum',241,383)]:
        records=[rec for rec in tests if lo<=rec['index']<hi]
        stat=dict(points=sum(rec['count'] for rec in records),triplets=len(records),
                  sparse=[r['index'] for r in records if 'light' not in r])
        for key in ['light','speed','second_difference']:
            stat[key]=cadence6.pack(records,key)
            if stat[key] is not None:focus.add(stat[key]['frame'])
        groups[section]=stat
    store(work/'track.json',dict(triplets=tests,sz=size,duplicates=dup))
    focus.update([0,103,196,227,231,234,237,239,240,251,269,294,306,336,352,383,409,431])
    picks=sorted(focus)
    ww=min(352,w)
    hh=ww*3//4
    card=Image.new('RGB',(ww*4,(hh+25)*math.ceil(len(picks)/4)),(15,24,28))
    g=ImageDraw.Draw(card)
    cmd=[*FF,'-threads','1','-i',path,'-an','-filter_threads','1','-vf',
        f'scale={ww}:{hh}:in_color_matrix=bt709:flags=area,format=rgb24',
        '-threads','1','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for i in range(N):
            b=proc.stdout.read(ww*hh*3)
            if len(b)!=ww*hh*3:raise ValueError('Broken review frame')
            if i not in focus:continue
            k=picks.index(i)
            x=k%4*ww
            y=k//4*(hh+25)
            card.paste(Image.frombytes('RGB',(ww,hh),b),(x,y))
            g.text((x+7,y+hh+4),f'F {i:03d}',font=face(7),fill='#e4c799')
        if proc.stdout.read(1) or proc.wait():raise ValueError('Review length')
    card.save(work/'contact.jpg',quality=95,subsampling=0)
    return dict(groups=groups,duplicates=dup,inspected_frames=picks,sheet=digest(work/'contact.jpg'))


def release(o,buffers=None):
    path=o.out
    work=path.with_suffix('.work')
    if path.exists() or path.with_suffix('.json').exists() or path.suffix!='.mp4':
        raise FileExistsError(path)
    movie,w,h,src,parts=audit(o,buffers)
    work.mkdir(parents=True)
    title=lettering(w,h)
    title.save(work/'credit.png')
    pre=[*FF,'-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{w}x{h}','-framerate','24','-i','-']
    cmd=[*pre,'-threads','1','-i',o.score,'-map','0:v','-map','1:a','-map_metadata','-1',
        '-filter_threads','1','-vf',GATE,'-fps_mode:v','cfr','-r:v','24','-enc_time_base:v','1/24',
        '-c:v','libx264','-threads',str(o.threads),'-crf',str(o.crf),'-preset',o.preset,
        '-g','48','-x264-params','open-gop=0:scenecut=0:force-cfr=1:rc-lookahead=16:sync-lookahead=2:'
                                 'colorprim=bt709:transfer=bt709:colormatrix=bt709',
        *COLOR,'-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-metadata','title='+TITLE,
        '-metadata','comment='+NOTE,'-metadata','copyright='+CREDITS,
        '-movflags','faststart','-video_track_timescale','24000','-progress','out.txt',path]
    print('Print',w,h,path,flush=True)
    source=feed(sequence(movie,w,h,parts,title),cmd,work)
    stats=dict(line.split('=',1) for line in (work/'out.txt').read_text().splitlines() if '=' in line)
    if (stats.get('progress')!='end' or int(stats['frame'])!=N
        or int(stats['dup_frames']) or int(stats['drop_frames'])):raise ValueError('Frame count drift')
    ref=(f'[0:v]{GATE},settb=1/24,setpts=N,split=2[r][s];'
        '[1:v]settb=1/24,setpts=N,split=2[c][d];'
        '[c][r]ssim=stats_file=ssim.txt:shortest=1:repeatlast=0[out];'
        '[d][s]psnr=stats_file=psnr.txt:shortest=1:repeatlast=0[diff]')
    cmd=[*pre,'-threads','1','-i',path,'-filter_complex_threads','1','-filter_complex',ref,
         '-map','[out]','-map','[diff]','-threads','1','-fps_mode','passthrough','-f','null','-']
    if source!=feed(sequence(movie,w,h,parts,title),cmd,work):raise ValueError('Different input pixels')
    info=json.loads(sp.check_output([*PROBE,'-show_format','-show_streams',path]))
    v,a=info['streams']
    tags=info['format']['tags']
    if (int(v['nb_frames'])!=N or v['r_frame_rate']!='24/1' or v['avg_frame_rate']!='24/1' or
        (v['width'],v['height'],v['pix_fmt'],v['codec_name'],v['color_range'])!=(w,h,'yuv420p','h264','tv')
        or any(v[k]!='bt709' for k in ['color_space','color_transfer','color_primaries']) or
        a['time_base']!='1/48000' or a['duration_ts']!=N*2000 or a['codec_name']!='aac' or a['channels']!=2
        or tags['title']!=TITLE or tags['copyright']!=CREDITS):raise ValueError('Container')
    sim,mse=scores(work,N)
    comp=[measure(sim,mse,i,j) for i,j in [(0,228),(228,240),(240,384),(384,N)]]
    sound=audio(path)
    if sound['true_peak_dbtp']>-1. or abs(sound['lufs']+18.5)>1.35:raise ValueError('Levels')
    focus={frame[k] for frame in comp for k in ['worst_frame','peak_mse_frame']}
    motion=contact(path,w,h,work,focus)
    report=dict(file=path.name,sha256=digest(path),bytes=path.stat().st_size,source=src,
        title=TITLE,frames=N,fps=FPS,size=[w,h],format='H.264 / 4:2:0 / BT.709 / AAC stereo',
        credit=CREDITS,credit_sha256=digest(work/'credit.png'),samples=a['duration_ts'],
        rgb24_sha256=source,crf=o.crf,preset=o.preset,level=sound,motion=motion,transfer=comp)
    store(path.with_suffix('.json'),report)
    print('Take',w,h,report['bytes'],report['sha256'],sound['lufs'],flush=True)
    print('Tracking',motion['duplicates'],sum(g['points'] for g in motion['groups'].values()),
          [r['ssim'] for r in comp],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['cut','roll','north','score','out']:p.add_argument(k,type=lambda s:Path(s).resolve())
    p.add_argument('parts',nargs='+',type=lambda s:Path(s).resolve())
    p.add_argument('--width',type=int)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--crf',type=float,default=16)
    p.add_argument('--preset',default='slow')
    release(p.parse_args())
