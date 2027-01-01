"""Deliver a portable, frame-locked material comparison of the lane edit.

The upper and lower halves of each video frame share a single presentation
time. High resolution pairs come directly from the original negatives.
"""
from contextlib import contextmanager
from pathlib import Path
import argparse
import base64
import hashlib
import io
import json
import os
import subprocess as sp
import sys
from PIL import Image,ImageCms
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from matchfinish6 import SIZE,STILLS,arguments,matched
from edit6 import rd,digest

NOTES=[
    ('校门','汉口路入口','看字下的横梁、两根门柱和校名下方的投影。两版标线都落在同一片路面上。',.497,.34),
    ('脚踏','齿盘与鞋面','跟着踏板转一圈。留意金属齿沿、鞋面的亮斑，以及车轮下方的路面颗粒。',.5,.53),
    ('迎面','林荫下的骑手','看树干、夹克和轮胎。向阳的一侧，路面高光会随视角移动。',.42,.58),
    ('越肩','从肩后看去','沿衣料和背包看向林荫道。把分界线移到日光掠过的树皮上。',.43,.5),
    ('远送','沿中大路远去','先看道旁最近的一棵树，再看骑手身后远处的树列和地面。',.31,.54),
    ('叶脉','北大楼的爬山虎','把分界线放在叶子中间。叶片由多个面组成，叶脉应从同一个叶柄向外延伸。',.55,.54),
    ('塔尖','琉璃瓦与红星','掠过屋脊时，比较瓦面、挑出的檐口和红星的受光。',.523,.5)
]


def slate(rolls,path):
    lines=['ffconcat version 1.0']
    for file,_ in rolls:
        if "'" in str(file) or '\n' in str(file):raise ValueError('Use simple local input paths')
        lines.append("file '"+str(file)+"'")
    with path.open('x',encoding='utf8') as f:f.write('\n'.join(lines)+'\n')
    return ['-threads','1','-f','concat','-safe','0','-i',str(path)]


@contextmanager
def anonymous():
    """Seekable Linux output for faststart, with no duplicate .mp4 on disk.

    Use only a fresh descriptor owned by this process. FFmpeg and FFprobe
    reopen this handle separately, including the second faststart pass.
    """
    if not hasattr(os,'memfd_create'):
        raise RuntimeError('Use the normal two-file workflow on this system')
    with os.fdopen(os.memfd_create('Gulou-paired-print'),'wb') as handle:
        path=Path('/proc')/str(os.getpid())/'fd'/str(handle.fileno())
        if not os.path.samestat(path.stat(),os.fstat(handle.fileno())) or path.stat().st_size:
            raise RuntimeError('Expected a new anonymous buffer')
        yield path


def encode(o,src,dst,n,work,path,*,buffer=None):
    w=o.width;h=w*27//64
    if w%128 or not 512<=w<=1920 or not 10<=o.crf<=28 or o.threads<1:raise ValueError('Atlas settings')
    if buffer is None:
        if path.exists():raise FileExistsError(path)
    elif path!=buffer or path.stat().st_size:
        raise ValueError('Unexpected paired print buffer')
    resize=(f'scale={w}:{h}:in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv'
             ':flags=lanczos+accurate_rnd+full_chroma_inp,format=yuv420p,setsar=1,settb=1/24,setpts=N')
    stack='[0:v:0]'+resize+'[a];[1:v:0]'+resize+'[b];[a][b]vstack=inputs=2:shortest=1[v]'
    cuts=','.join(str(x[1]['source']['shot']['first']/24) for x in src)
    command=['ffmpeg','-nostdin','-hide_banner','-n' if buffer is None else '-y','-xerror','-v','error',
             '-filter_complex_threads','1',*slate(src,work/'earlier.txt'),*slate(dst,work/'later.txt'),
             '-filter_complex',stack,'-map','[v]','-an','-sn','-dn','-map_metadata','-1',
             '-r','24','-fps_mode','cfr',
             '-c:v','libx264','-threads',str(o.threads),'-crf',str(o.crf),'-preset',o.preset,
             '-g','24','-force_key_frames',cuts,'-pix_fmt','yuv420p','-colorspace','bt709',
             '-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
             '-x264-params','open-gop=0:scenecut=0:force-cfr=1:colorprim=bt709:transfer=bt709:colormatrix=bt709:rc-lookahead=12:sync-lookahead=2',
             '-movflags','+faststart','-video_track_timescale','24000',
             '-metadata','title=骑过中大路 · 同帧材质对照',
             '-metadata','copyright=© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0',
             '-f','mp4',str(path)]
    sp.run(command,check=True)
    print('Comparison',path.name,path.stat().st_size,flush=True)


def verify(path,n,w,src):
    report=json.loads(sp.check_output(['ffprobe','-v','error','-threads','1','-show_streams',
                                   '-show_frames','-show_entries','frame=pts,key_frame',
                                   '-of','json',str(path)]))
    stream,=report['streams']
    frames=report['frames']
    h=w*27//64
    if ([stream['width'],stream['height']]!=[w,h*2] or stream['codec_name']!='h264' or
        stream['time_base']!='1/24000' or stream['pix_fmt']!='yuv420p' or
        stream['r_frame_rate']!='24/1' or stream['avg_frame_rate']!='24/1' or stream['color_space']!='bt709' or
        abs(float(stream['duration'])-n/24)>.000001 or
        [r['pts'] for r in frames]!=list(range(0,1000*n,1000))):
        raise ValueError('Presentation times')
    ids=[i for i,item in enumerate(frames) if item['key_frame']]
    if not all(info['source']['shot']['first'] in ids for _,info in src):
        raise ValueError('Missing IDR')
    return dict(width=w,height=h,double_height=h*2,bytes=path.stat().st_size,
                frames=n,rate=24,intra=ids,sha256=digest(path))


def fetch(path,index,size):
    # Decode from the preceding keyframe to the intended PTS.
    buf=sp.check_output(['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror',
        '-threads','1','-ss','%.9f'%(max(0,index-.12)/24.),'-i',str(path),'-map','0:v:0','-frames:v','1',
        '-filter_threads','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=accurate_rnd+full_chroma_int,format=rgb24',
        '-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    if len(buf)!=size[0]*size[1]*3:raise ValueError(('Missing frame',index))
    return Image.frombytes('RGB',size,buf)


def plate(image,width,profile):
    if image.width>width:image=image.resize((width,27*width//64),Image.Resampling.LANCZOS)
    if image.width!=width:raise ValueError('No upscaling')
    stream=io.BytesIO()
    image.save(stream,'JPEG',subsampling=0,quality=94 if width>=1920 else 88,
               optimize=True,icc_profile=profile)
    b=stream.getvalue()
    return dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),size=list(image.size)),b


def difference(pair,picture):
    # Check registrations in the actual encoded file. In a difficult
    # case (nearly identical images), preserve both matching costs.
    values=[]
    for im in pair:
        check=np.asarray(im.resize(picture.size,Image.Resampling.LANCZOS),dtype=np.float32)
        cand=np.asarray(picture,dtype=np.float32)
        mae=np.abs(check-cand).mean()
        values.append(round(float(mae),5))
    return values


def compress_image(img,w):
    tiny=img.resize((w,27*w//64),Image.Resampling.LANCZOS)
    f=io.BytesIO()
    tiny.save(f,'JPEG',quality=87,subsampling=0,optimize=True)
    return str64(f.getvalue())


def str64(b):return base64.b64encode(b).decode('ascii')


def compose(o,buffer=None):
    if o.out.suffix!='.html' or o.out.exists() or o.out.with_suffix('.json').exists():
        raise FileExistsError(o.out)
    if o.plate%128 or not 512<=o.plate<=3840:raise ValueError('Plate size')
    src,dst,edit,n=matched(o)
    timing=rd(o.audit)
    if timing['track']!=edit['hash'] or timing['frames']!=n or timing['triplets']!=n-2*o.count:
        raise ValueError('Run matchfinish6 first')
    for j,((file,x),(other,y)) in enumerate(zip(src,dst,strict=True)):
        check=timing['shots'][j]
        if (check['old_sha256']!=digest(file) or check['new_sha256']!=digest(other)
            or check['poses']!=x['source']['poses'] or check['inspection_frame']!=STILLS[j]
            or timing['surface']!=y['source']['inputs']['surface']):raise ValueError('Re-check motion')
    atlas=o.atlas or buffer or o.out.with_suffix('.mp4')
    if not o.atlas:
        work=o.out.with_suffix('.work')
        work.mkdir()
        encode(o,src,dst,n,work,atlas,buffer=buffer)
    record=verify(atlas,n,o.width,src)
    w=record['width'];h=record['height']
    result=dict(atlas=record,audit=digest(o.audit),camera=edit['hash'],bank=timing['surface'],
                frames=n,rate=24,shots=[])
    srgb=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    slides=[]
    for j,((file,x),(other,y)) in enumerate(zip(src,dst,strict=True)):
        info=timing['shots'][j]
        shot=x['source']['shot'];frame=STILLS[j]
        local=frame-shot['first']
        full=[fetch(f,local,SIZE) for f in [file,other]]
        proof=fetch(atlas,frame,(w,2*h))
        check=[difference(full,proof.crop((0,i*h,w,(i+1)*h))) for i in range(2)]
        if check[0][0]+check[1][1]>=check[1][0]+check[0][1]:
            raise ValueError(('Inverted or ambiguous comparison',j,check))
        label,title,caption,fx,fy=NOTES[j]
        data=[plate(img,o.plate,srgb) for img in full]
        result['shots'].append(dict(name=shot['name'],frames=shot['frames'],first=shot['first'],
                    key=frame,cost=check,sources=[info[k+'_sha256'] for k in ('old','new')],
                    pictures=[d for d,b in data]))
        slides.append(dict(short=label,title=title,caption=caption,fx=fx,fy=fy,
                    key=frame,first=shot['first'],stop=shot['stop'],name=shot['name'],
                    passes=info['passes'],thumb=compress_image(full[1],256),
                    pictures=[str64(b) for d,b in data]))
        print('Matched',shot['name'],frame,check,flush=True)
        del full
    page=(HERE/'duet6.html').read_text(encoding='utf8')
    p,sep,q=page.partition('/*SPOOL*/')
    if not sep or '/*SPOOL*/' in q:raise ValueError('Incomplete page')
    with o.out.open('xb') as output:
        output.write(p.encode())
        # The printable HTML has no paths to either negative.
        header=dict(w=w,h=h,n=n,plate=o.plate,shots=slides)
        output.write(json.dumps(header,separators=(',',':'),ensure_ascii=False,
                           allow_nan=False).replace('</','<\\/').encode()[:-1])
        output.write(b',"roll":"')
        with atlas.open('rb') as stream:
            while b:=stream.read(768*1024):output.write(base64.b64encode(b))
        output.write(b'"}')
        output.write(q.encode())
    result.update(file=o.out.name,bytes=o.out.stat().st_size,sha256=digest(o.out))
    with o.out.with_suffix('.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(o.out.name,result['bytes'],result['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    arguments(p)
    p.add_argument('audit',type=Path)
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--plate',type=int,default=3840)
    p.add_argument('--preset',default='medium')
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--crf',type=float,default=16)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--atlas',type=Path,help='Reuse an already encoded atlas for this edit')
    mode.add_argument('--memory',action='store_true',help='Linux only. Keep the video solely inside the page')
    o=p.parse_args()
    if o.memory:
        with anonymous() as stream:compose(o,stream)
    else:compose(o)
