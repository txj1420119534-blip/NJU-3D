"""Render the alternative landing camera in 23 independently verified seconds.

Only an accepted path or a new survey can seed the work. An interrupted
whole-take encoding, including any partial video in that directory, is never
used. Completed seconds are checked on resume. The final cut is a stream
copy. Its decoded YUV samples must agree with every input frame in order.
"""
from argparse import ArgumentParser
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from landing import (FIRST,LAST,N,PICKS,SIZE,check_survey,compress,digest,jsonfile,
                     read,require,survey,track,verify,audit)
from blocks import decoded,same_frames

MOVIE='Suzhou-Landing.mp4'
PATH=('cameras.json','layout.txt','probe.csv','camera.txt','path.json')


def file(path):
    require(path.is_file() and not path.is_symlink(),path)
    return path


def link(src,dst):
    require(not dst.is_symlink(),dst)
    file(src)
    if not dst.exists():os.link(src,dst)
    require(digest(file(dst))==digest(src),('different file',dst))


def attempt(parent,tag):
    for i in range(1,100):
        where=parent/f'{tag}_{i:02}'
        if not where.exists() and not where.is_symlink():
            where.mkdir()
            return where
    raise ValueError(('no take available',tag))


def setup(root,renderer,out,previous,check):
    if check:require(out.is_dir() and (out/'path.json').is_file(),out)
    else:out.mkdir(exist_ok=True)
    require(not out.is_symlink() and (previous is None or out.resolve()!=previous.resolve()),
            'separate landing path')
    if not (out/'path.json').exists():
        if previous is None:
            # survey() creates the directory itself.
            previous=attempt(out,'survey')/'input'
            survey(root,renderer,previous)
        check_survey(root,renderer,previous)
        for name in PATH:link(previous/name,out/name)
    for name in PATH:file(out/name)
    if previous is not None:
        require(all(digest(file(previous/k))==digest(out/k) for k in PATH),'survey edits')
    return check_survey(root,renderer,out)


def edition(out,threads):
    scripts=['preview.cpp','frame.py','movie.py','landing.py','blocks.py',Path(__file__).name]
    return dict(sources={k:digest(file(HERE/k)) for k in scripts},
                path=digest(file(out/'path.json')),threads=threads,
                ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0])


def inspect(where,out,start,end,poses,rgb):
    total=end-start+1
    require(len(poses)==total and track(poses)==file(where/'camera.txt').read_text() and
            digest(file(where/'layout.txt'))==digest(out/'layout.txt'),'view change')
    require(len(set(rgb))==len(rgb)==total and
            all(re.fullmatch('[a-f0-9]{64}',v) for v in rgb),'RGB24 hashes')
    movie=file(where/MOVIE)
    summary=verify(movie,total,*SIZE)
    stamps=decoded(movie)
    require(len(stamps)==len(set(stamps))==total,'lost or repeated video frame')
    samples={}
    for frame in PICKS:
        if not start<=frame<=end:continue
        name=f'{frame}.png'
        png=file(where/'frames'/name)
        with Image.open(png) as image:
            require(image.mode=='RGB' and image.size==SIZE and
                    hashlib.sha256(image.tobytes()).hexdigest()==rgb[frame-start],frame)
        samples[name]=digest(png)
    return dict(take=where.name,first=start,last=end,rgb24=rgb,movie=summary,samples=samples,
                camera=digest(where/'camera.txt'),decoded=hashlib.sha256(''.join(stamps).encode()).hexdigest())


def part(root,renderer,out,threads,record,poses,start,end,check):
    name=f'second_{start:04}_{end:04}'
    token=out/(name+'.json')
    if token.exists() or check:
        got=read(file(token))
        require(re.fullmatch(name+r'_[0-9]{2}',got['take']),'take ID')
        folder=out/got['take']
        require(not folder.is_symlink() and got==read(file(folder/'checked.json')) and
                got==inspect(folder,out,start,end,poses,got['rgb24']),('stale second',start))
    else:
        folder=attempt(out,name)
        link(out/'layout.txt',folder/'layout.txt')
        with (folder/'camera.txt').open('x') as f:f.write(track(poses))
        print('start',folder.name,flush=True)
        rgb,info=compress(renderer,root/'site',folder,record,threads,start,end)
        got=inspect(folder,out,start,end,poses,rgb)
        require(got['movie']==info,'video changed')
        jsonfile(folder/'checked.json',got)
        link(folder/'checked.json',token)
    print('verified',start,end,got['movie']['bytes'],flush=True)
    return got


def joins(out,parts):
    require(len(parts)==23 and [v['first'] for v in parts]==list(range(FIRST,LAST+1,24))
            and all(v['last']==v['first']+23 for v in parts) and parts[-1]['last']==LAST,
            'missing or repeated interval')
    clips=[file(out/v['take']/MOVIE) for v in parts]
    text=''.join("file '../"+v['take']+'/'+MOVIE+"'\n" for v in parts)
    return clips,text


def publish(root,renderer,out,parts,record,check):
    marker=out/'parts.json'
    if check or marker.exists():
        manifest=read(file(marker))
        require(re.fullmatch(r'join_[0-9]{2}',manifest['take']),'join ID')
        folder=out/manifest['take']
        require(folder.is_dir() and not folder.is_symlink(),'join directory')
        check=True
    else:
        folder=attempt(out,'join')
        for k in PATH:link(out/k,folder/k)
        (folder/'frames').mkdir()
        for row in parts:
            for sample in row['samples']:
                link(out/row['take']/'frames'/sample,folder/'frames'/sample)
    clips,text=joins(out,parts)
    listing=folder/'ranges.txt'
    if not check:
        with listing.open('x') as f:f.write(text)
        subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-threads','1','-f','concat',
                        '-safe','0','-i',listing,'-map','0:v:0','-c','copy','-movflags',
                        '+faststart',folder/MOVIE],check=True)
    require(file(listing).read_text()==text,'incorrect join list')
    video=file(folder/MOVIE)
    proof=dict(take=folder.name,decoded_sha256=same_frames(clips,video,N),
               setup=digest(file(out/'edition.json')),
               receipts=[digest(out/v['take']/'checked.json') for v in parts])
    summary=dict(record,movie=verify(video,N,*SIZE),rgb24=[x for v in parts for x in v['rgb24']])
    if not check:
        jsonfile(folder/'verified.json',summary)
        jsonfile(folder/'parts.json',proof)
        jsonfile(folder/'decoded.json',audit(root,renderer,folder))
        (out/'frames').mkdir(exist_ok=True)
        for i in PICKS:link(folder/'frames'/f'{i}.png',out/'frames'/f'{i}.png')
        # Write the publication receipt last, after complete source decoding.
        for k in [MOVIE,'decoded.json','verified.json','parts.json']:link(folder/k,out/k)
    require(proof==read(file(marker))==read(file(folder/'parts.json')) and
            summary==read(file(out/'verified.json'))==read(file(folder/'verified.json')) and
            read(file(out/'decoded.json'))==read(file(folder/'decoded.json')) and
            digest(file(out/MOVIE))==summary['movie']['sha256'],'publication')
    if check:require(audit(root,renderer,out)==read(out/'decoded.json'),'reopen')
    print('complete',N,summary['movie'],proof['decoded_sha256'],flush=True)


def run(root,renderer,out,previous,threads,stop,check):
    cams,record=setup(root,renderer,out,previous,check)
    current=edition(out,threads)
    config=out/'edition.json'
    if not check and not config.exists():jsonfile(config,current)
    require(read(file(config))==current,'changed sources or settings')
    require(0<=stop<=23 and (not check or stop==23),'partial check')
    parts=[]
    for i in range(stop):
        start=FIRST+i*24
        parts.append(part(root,renderer,out,threads,record,cams[24*i:24*(i+1)],start,start+23,check))
    require(current==edition(out,threads) and digest(root/'site/mesh.bin')==record['model'] and
            digest(root/'site/campus.json')==record['scene'] and digest(renderer)==record['renderer'],
            'modified input')
    if stop==23:publish(root,renderer,out,parts,record,check)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for k in ('root','renderer','out'):parser.add_argument(k,type=Path)
    parser.add_argument('--previous',type=Path)
    parser.add_argument('-j','--threads',choices=range(1,5),type=int,default=2)
    parser.add_argument('--stop',type=int,default=23,help='Verify or render the first N seconds')
    parser.add_argument('--check',action='store_true')
    run(**vars(parser.parse_args()))
