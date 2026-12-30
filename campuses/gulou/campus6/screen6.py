"""Assemble a local film player with the actual map, lens table and shot list.

Use --embed for a single file. The smaller edition expects its MP4 next to
it. Both editions can optionally play the full-size projection master from
a local file chosen by the viewer. No camera movement is generated here.
"""
from pathlib import Path
import argparse,base64,io,json,re,sys,subprocess
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from printmovie6 import cuts
from edit6 import digest,rd,FPS,CHAPTERS


def thumbnail(src,width):
    with Image.open(src) as im:
        if im.size!=(2048,864):raise ValueError('Dailies must match film')
        r=im.resize((width,width*27//64),Image.Resampling.LANCZOS)
        buf=io.BytesIO()
        r.save(buf,format='JPEG',optimize=True,quality=86)
        return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()


def poster(movie):
    """The first exposed frame, exactly at the map's starting position."""
    img=subprocess.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-threads','1',
        '-i',movie,'-map','0:v:0','-frames:v','1','-threads','1','-f','image2pipe','-c:v','png','-'])
    return thumbnail(io.BytesIO(img),1280)


def labels(file,first,stop):
    def frame(t):
        h,m,s,ms=map(int,re.split('[:,]',t))
        return round((((h*60+m)*60+s)*1000+ms)*FPS/1000)
    items=[]
    end=0
    for idx,block in enumerate(file.read_text('utf-8-sig').strip().split('\n\n')):
        n,line,msg=block.splitlines()
        start,tail=map(frame,line.split(' --> '))
        if int(n)!=idx+1 or not msg or not end<=start<tail:raise ValueError('Caption')
        if start<stop and tail>first:items.append([max(start,first),min(tail,stop),msg])
        end=tail
    if len(items)<1 or idx!=54:raise ValueError('Expected the complete film SRT')
    return items


def describe(o):
    master,shots,markers,positions,first,stop=cuts(o.master,o.take)
    data=rd(o.plan)
    skim=rd(o.print.with_suffix('.json'))
    if (data['edition']!=skim['poses'] or len(data['cameras'])!=5742 or len(data['buildings'])!=131 or
            digest(o.print)!=skim['sha256'] or skim['master']!=master['sha256'] or
            skim['frames']!=master['frames'] or skim['keyframes']!=positions or
            o.print.stat().st_size!=skim['bytes'] or o.print.name!=skim['file']):
        raise ValueError('Unverified exhibition print')
    group=''
    for shot,clip in zip(shots,master['clips']):
        i=shot['index']
        raw=data['shots'][i-1]
        if dict(raw,index=i)!=shot:raise ValueError('Map and film differ')
        stem=f"{i:02d}-{shot['name']}"
        record=rd(o.proofs/stem/'review.json')
        still=o.proofs/stem/'middle.jpg'
        key=clip if isinstance(clip,str) else clip['media']['sha256']
        if (key!=record['clip_sha256'] or digest(still)!=record['still'] or
                record['clip']!=stem+'.mp4' or record['first']!=shot['first'] or record['stop']!=shot['stop']):
            raise ValueError(('Wrong daily',stem))
        shot['thumb']=thumbnail(still,320)
        shot['group']=group=CHAPTERS.get(shot['name'],group or shot['title'])
    data.update(shots=shots,cameras=data['cameras'][first:stop],fps=FPS,start=first,stop=stop,
                duration=skim['frames'],rawFrames=len(data['cameras']),marks=markers,
                poster=poster(o.master),
                subs=labels(o.guide,first,stop),file=o.print.name,master=master['file'],size=master['bytes'],
                full=master['sha256'],reduced=skim['sha256'])
    # Seek samples reject a wrong recording even on file:// pages lacking
    # full-window crypto. Hashing the whole master in a JS buffer is costly.
    blocks=[]
    with o.master.open('rb') as f:
        for x in range(13):
            at=(master['bytes']-2048)*x//12
            f.seek(at)
            blocks.append([at,base64.b64encode(f.read(2048)).decode('ascii')])
    data['signatures']=blocks
    if o.steps and any(s['name']=='threshold' for s in shots):
        from footfalls6 import passage
        data['walk']=passage(o.take,o.steps,master['score'])
    return data


def assemble(o):
    data=describe(o)
    if not re.fullmatch(r'[\w.-]+\.mp4',o.print.name):raise ValueError('Plain MP4 name required')
    if not o.embed and o.out.parent.resolve()!=o.print.parent.resolve():
        raise ValueError('Keep the MP4 and companion in the same folder')
    template=Path(__file__).with_suffix('.html').read_text('utf8')
    walk=Path(__file__).with_name('footfalls6.js').read_text('utf8')
    if template.count('/*SECTION*/')!=1:raise ValueError('Missing section')
    template=template.replace('/*SECTION*/',walk)
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    key='__PRINT__'
    a,b=template.replace('__METADATA__',payload).split(key)
    with o.out.open('xb') as f:
        f.write(a.encode())
        if o.embed:
            with o.print.open('rb') as src:
                while block:=src.read(3*65536):f.write(base64.b64encode(block))
        f.write(b.encode())
    print('Exhibition',len(data['shots']),'shots',len(data['subs']),'labels',o.out.stat().st_size,
          'bytes',digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('take','plan','master','print','guide','proofs','out'):p.add_argument(k,type=Path)
    p.add_argument('--embed',action='store_true')
    p.add_argument('--steps',type=Path,help='Matching stereo FLAC and its cue JSON for the walk section')
    assemble(p.parse_args())
