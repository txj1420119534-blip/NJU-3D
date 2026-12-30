"""Sequential shot renderer. Reuse completed, verified shots on interruption.

Run with the exact same model, rendering binary, scripts, width and samples
to continue after a resource interruption. Partial takes are retained for audit.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verify(path,n,width,height):
    proc=subprocess.run(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=nb_frames,r_frame_rate,width,height,duration,pix_fmt',
        '-of','json',path],check=True,capture_output=True)
    info=json.loads(proc.stdout)['streams'][0]
    if (int(info['nb_frames'])!=n or info['width']!=width or info['height']!=height
            or info['r_frame_rate']!='24/1' or info['pix_fmt']!='yuv420p'
            or abs(float(info['duration'])-n/24)>.005):
        raise ValueError((str(path),info))
    return dict(sha256=digest(path),bytes=path.stat().st_size,**info)


def jsonfile(path,value):
    with path.open('x') as f:
        json.dump(value,f,ensure_ascii=False,indent=2)
        f.write('\n')


def render(args,script,folder,start,end):
    """Keep single-take and checkpoint encoding settings identical."""
    cmd=[sys.executable,'-I',script,args.tool,args.model,folder,f'{start}-{end}',
         '-w',str(args.width),'-s',str(args.samples),'-j',str(args.threads),
         '--crf',str(args.crf),'--motion','--movie']
    if args.preview_jpeg:cmd.append('--preview-jpeg')
    subprocess.run(cmd,check=True)


def split_render(args,script,first,last,prefix,take,width,height):
    """Store verified ranges separately, preserving partial attempts on disk.

    Camera rays and sampling depend only on the original scene, frame camera
    and pixel. A short closed GOP at each part adds a new codec boundary.
    """
    root=args.out/'parts'/prefix
    root.mkdir(parents=True,exist_ok=True)
    records=[]
    for start in range(first,last+1,args.checkpoint):
        end=min(start+args.checkpoint-1,last)
        label=f'{start:05}_{end:05}'
        for trial in range(1,100):
            folder=root/f'{label}_{trial:02}'
            status=folder/'verified.json'
            if folder.exists():
                if not status.exists():continue
                report=verify(folder/'shot.mp4',end-start+1,width,height)
                if report!=json.loads(status.read_text()):raise ValueError(folder)
            else:
                render(args,script,folder,start,end)
                report=verify(folder/'shot.mp4',end-start+1,width,height)
                jsonfile(status,report)
            run=json.loads((folder/'run.json').read_text())
            if (run['frames']!=[str(i) for i in range(start,end+1)] or
                    run['source_sha256']!=digest(args.model/'campus.json') or
                    not run['motion'] or run['spp']!=args.samples or
                    run['threads']!=args.threads or run['crf']!=args.crf):
                raise ValueError(('stale range',folder))
            print(prefix,'verified range',start,end,flush=True)
            records.append(dict(file=str(folder.relative_to(args.out))+'/shot.mp4',
                                first=start,last=end,**report))
            break
        else:raise RuntimeError('too many partial ranges')
    take.mkdir(exist_ok=False)
    jsonfile(take/'parts.json',records)
    listing=take/'ranges.txt'
    with listing.open('x') as dst:
        for row in records:print("file '../"+row['file']+"'",file=dst)
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-n','-threads','1',
                    '-f','concat','-safe','0','-i',listing,'-map','0:v:0','-c','copy',
                    '-movflags','+faststart',take/'shot.mp4'],check=True)
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1',
                    '-i',take/'shot.mp4','-f','null','-'],check=True)


def main(args):
    model=args.model
    out=args.out
    width=args.width
    height=round(width*9/16)
    height+=height%2
    if args.checkpoint<0:raise ValueError('negative checkpoint size')
    if args.threads<1 or not 0<=args.crf<=51:raise ValueError('invalid thread count or CRF')
    if width%2 or width<320 or args.samples<=0:raise ValueError('invalid dimensions or sample count')
    scene=model/'campus.json'
    data=json.loads(scene.read_text())
    script=Path(__file__).with_name('frame.py')
    ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]
    config=dict(renderer=digest(args.tool),script=digest(script),mesh=digest(model/'mesh.bin'),
                job=digest(Path(__file__)),encoder=ffmpeg,threads=args.threads,crf=args.crf,
                checkpoint=args.checkpoint,preview_jpeg=args.preview_jpeg,
                scene=digest(scene),width=width,height=height,samples=args.samples,
                frames=len(data['route']),fps=data['meta']['fps'])
    if config['fps']!=24:raise ValueError('only 24 fps supported')
    chapters=len(data['meta']['chapters'])
    finish=chapters if args.until is None else args.until
    if not 1<=args.first_chapter<=finish<=chapters:
        raise ValueError('invalid chapter range')
    if args.first_chapter>1 and args.until is None:
        raise ValueError('--first-chapter after 1 requires an explicit inclusive --until')
    out.mkdir(parents=True,exist_ok=args.resume)
    if (out/'source.json').exists():
        if json.loads((out/'source.json').read_text())!=config:
            raise ValueError('source or parameters changed. Use a fresh directory')
    else:
        jsonfile(out/'source.json',config)
    start=time.monotonic()
    entries=[]
    title=data['meta'].get('film_title','南京大学苏州校区 ｜ 初访')
    if not re.fullmatch(r'[\w ｜·-]+',title):raise ValueError('invalid film title')
    metadata=[';FFMETADATA1','title='+title,
        'artist=NJU-3D · Suzhou 01',
        'comment=Estimate based on 2023–26 references. Map data © OpenStreetMap contributors. ODbL 1.0. https://www.openstreetmap.org/copyright']
    prev=0
    for i,chapter in enumerate(data['meta']['chapters']):
        first,last=chapter['first'],chapter['last']
        if first!=prev+1 or last<first:raise ValueError(chapter)
        prev=last
        if i+1<args.first_chapter:continue
        key=chapter['key']
        if not re.fullmatch(r'[a-z_]+',key):raise ValueError(key)
        prefix=f'{i+1:02}_{key}'
        take=None
        for k in range(1,100):
            path=out/f'{prefix}_{k:02}'
            if path.exists():
                if not (path/'verified.json').exists():continue
                details=json.loads((path/'verified.json').read_text())
                if verify(path/'shot.mp4',last-first+1,width,height)!=details:raise ValueError(path)
            else:
                print(datetime.now(timezone.utc).isoformat(),path.name,first,last,flush=True)
                if 0<args.checkpoint<last-first+1:
                    split_render(args,script,first,last,prefix,path,width,height)
                else:
                    render(args,script,path,first,last)
                details=verify(path/'shot.mp4',last-first+1,width,height)
                jsonfile(path/'verified.json',details)
            take=path
            break
        if take is None:raise RuntimeError('too many incomplete takes')
        entries.append(dict(file=take.name+'/shot.mp4',**chapter,**details))
        metadata.extend(['[CHAPTER]','TIMEBASE=1/24',f'START={first-1}',f'END={last}','title='+chapter['title']])
        print(prefix,'verified',last,'of',config['frames'],'elapsed',round(time.monotonic()-start,1),flush=True)
        if args.until==i+1:return
    if prev!=config['frames']:raise ValueError('unrendered frames')
    for n in range(1,100):
        final=out/f'cut_{n:02}'
        if final.exists():
            if (final/'verified.json').exists():
                result=verify(final/'Suzhou.mp4',prev,width,height)
                if result!=json.loads((final/'verified.json').read_text()):raise ValueError(final)
                print('already verified',final,flush=True)
                return
            continue
        final.mkdir()
        listing=final/'shots.txt'
        listing.write_text(''.join("file '../"+v['file']+"'\n" for v in entries))
        chapters=final/'titles.txt'
        chapters.write_text('\n'.join(metadata)+'\n')
        jsonfile(final/'shots.json',entries)
        dst=final/'Suzhou.mp4'
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-n','-threads','1','-f','concat',
                        '-safe','0','-i',listing,'-i',chapters,'-map','0:v:0','-map_metadata','1',
                        '-map_chapters','1','-c','copy','-movflags','+faststart',dst],check=True)
        result=verify(dst,prev,width,height)
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1',
                        '-i',dst,'-f','null','-'],check=True)
        jsonfile(final/'verified.json',result)
        print('assembled',dst,result,flush=True)
        return
    raise RuntimeError('too many incomplete edits')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tool',type=Path)
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('-w','--width',type=int,default=960)
    ap.add_argument('-s','--samples',type=int,default=2)
    ap.add_argument('-j','--threads',type=int,default=1,help='CPU ray tracing threads per shot')
    ap.add_argument('--crf',type=int,default=16,help='x264 constant rate factor')
    ap.add_argument('--preview-jpeg',action='store_true',help='Compress only the saved sample stills')
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--checkpoint',type=int,default=0,metavar='FRAMES',
                    help='Also close and verify smaller frame ranges inside each chapter')
    ap.add_argument('--first-chapter',type=int,default=1)
    ap.add_argument('--until',type=int)
    main(ap.parse_args())
