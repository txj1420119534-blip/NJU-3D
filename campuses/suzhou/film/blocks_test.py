"""Validate the first complete seconds of an interrupted chapter before import.

Use actual accepted per-second renders. Keep the renders and unfinished
takes untouched. A scratch stream-copy tests PTS, order and decoded frames.
"""
import argparse
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'atlas')]
from blocks import settings,numbered,require,read,audit_run,same_frames
from movie import verify,digest,jsonfile
from sight import rows


def exercise(home,chapter,count,report):
    source=settings(home)
    scene=read(home/'site/campus.json')
    layout,lines=rows(scene)
    ch=scene['meta']['chapters'][chapter-1]
    require(digest(home/'site/mesh.bin')==source['mesh'] and
            digest(home/'site/campus.json')==source['scene'],'source')
    key=f"{chapter:02}_{ch['key']}"
    start=ch['first']
    require(count>=2 and start+count*24<=ch['last']+1 and not report.exists(),key)
    pieces=[]
    shots=[]
    invalid=0
    def reject(fn,label):
        nonlocal invalid
        try:fn()
        except ValueError:invalid+=1
        else:raise ValueError(('accepted',label))
    for a in range(start,start+24*count,24):
        b=a+23
        folder=numbered(home/'film-blocks/parts'/key,f'{a:05}_{b:05}')
        clip=folder/'shot.mp4'
        require(not clip.is_symlink() and
                verify(clip,24,1920,1080)==read(folder/'verified.json'),'verified segment')
        run=read(folder/'run.json')
        audit_run(run,source,a,b)
        require((folder/'layout.txt').read_text()==layout and
                (folder/'camera.txt').read_text()==''.join(lines[a-1:b]),'camera sequence')
        reject(lambda:audit_run(run,source,a+1,b+1),'shifted poses')
        for field,bad in [('source_sha256','different'),('motion',False),('width',1010),
                          ('height',1010),('spp',1),('threads',0),('crf',1),('stills','png'),
                          ('sun',.99),('exposure',1.1),('ambient',.999),
                          ('rgb24_sha256',{}),('frames',list(reversed(run['frames'])))]:
            reject(lambda:audit_run({**run,field:bad},source,a,b),field)
        pieces.append(clip)
        shots.append(dict(first=a,last=b,video=digest(clip),run=digest(folder/'run.json'),
                          first_jpg=digest(folder/f'{a}.jpg'),last_jpg=digest(folder/f'{b}.jpg')))
    attempts=[]
    for folder in sorted((home/'film').glob(key+'_??')):
        jpg=folder/f'{start}.jpg'
        if not jpg.is_file() or (folder/'verified.json').exists():continue
        require(not folder.is_symlink() and not jpg.is_symlink() and
                digest(jpg)==shots[0]['first_jpg'] and
                (folder/'camera.txt').read_text()==''.join(lines[start-1:ch['last']]) and
                (folder/'layout.txt').read_text()==layout,('interrupted input',folder))
        attempts.append(folder.name)
    with TemporaryDirectory(dir=report.parent) as temp:
        local=Path(temp)
        with (local/'list.txt').open('x') as dst:
            for i,p in enumerate(pieces):
                os.link(p,local/f'p{i}.mp4')
                print(f"file 'p{i}.mp4'",file=dst)
        merged=local/'sample.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-threads','1','-f','concat',
                        '-i',local/'list.txt','-map','0:v:0','-c','copy','-movflags',
                        '+faststart',merged],check=True)
        n=count*24
        stream=verify(merged,n,1920,1080)
        decoded=same_frames(pieces,merged,n)
        reject(lambda:same_frames(pieces[::-1],merged,n),'reordered')
        reject(lambda:same_frames(pieces[:-1],merged,n),'omitted')
        reject(lambda:same_frames([pieces[0]]*count,merged,n),'duplicated')
    result=dict(scene=source['scene'],mesh=source['mesh'],chapter=key,attempts=attempts,
                frames=n,segments=shots,stream=stream,decoded_sha256=decoded,rejected=invalid)
    jsonfile(report,result)
    print(key,attempts,n,decoded,'negatives',invalid,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('home',type=Path)
    parser.add_argument('chapter',type=int,choices=range(1,60))
    parser.add_argument('count',type=int)
    parser.add_argument('report',type=Path)
    exercise(**vars(parser.parse_args()))
