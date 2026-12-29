"""An audible excerpt of contiguous, verified cuts. Zero-based timeline."""
from pathlib import Path
import argparse,sys,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,review,digest,rd,CREDITS,FPS


def make(o):
    clips,edit,_=gather(o.folders,o.cut,o.last)
    subset=clips[o.first-1:o.last]
    if o.first<1 or len(subset)!=o.last-o.first+1 or not subset:
        raise ValueError('Invalid first or last shot')
    if o.output.exists() or o.output.with_suffix('.json').exists():raise FileExistsError(o.output)
    cue=rd(o.music.with_suffix('.json'))
    if digest(o.music)!=cue['hash'] or cue['edit']!=edit['hash']:raise ValueError('Wrong cue')
    shots=[meta['source']['shot'] for _,meta in subset]
    start=shots[0]['first'];end=shots[-1]['stop'];n=end-start
    markers=[(row['first']-start,row['title']) for row in shots]
    folder=o.output.parent/(o.output.stem+'.edl')
    folder.mkdir(parents=True)
    playlist=folder/'index.ffconcat'
    with playlist.open('x') as f:
        f.write('ffconcat version 1.0\n')
        for path,meta in subset:
            if any(k in str(path) for k in "\r\n'"):raise ValueError('Please use a plain scratch path')
            f.write("file '"+str(path)+"'\n")
            f.write("duration %.9f\n"%(meta['source']['shot']['frames']/FPS))
    chapters=folder/'chapters.ffmeta'
    with chapters.open('x',encoding='utf8') as f:
        f.write(';FFMETADATA1\ntitle=梧桐深处 · 南京大学鼓楼校区 · 节选\ncomment='+CREDITS+'\n')
        for (k,name),shot in zip(markers,shots):
            f.write(f"[CHAPTER]\nTIMEBASE=1/{FPS}\nSTART={k}\nEND={k+shot['frames']}\ntitle={name}\n")
    convert='scale=in_color_matrix=bt709:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p'
    sound=(f'atrim=start_sample={start*2000}:end_sample={end*2000},asetpts=N/SR/TB,'
           f'afade=t=in:start_sample=0:nb_samples=5800,afade=t=out:start_sample={n*2000-28800}:nb_samples=28800')
    video=f'{convert},setsar=1,settb=1/24,setpts=N,fade=t=out:s={n-9}:n=8'
    cmd=['ffmpeg','-nostdin','-hide_banner','-n','-v','error','-xerror','-stats_period','10','-progress','pipe:1',
         '-threads','1','-f','concat','-safe','0','-i',playlist,'-threads','1','-i',o.music,
         '-f','ffmetadata','-i',chapters,'-filter_threads','1','-vf',video,'-af',sound,
         '-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2',
         '-fps_mode:v','cfr','-r:v','24','-c:v','libx264','-threads:v',str(o.threads),
         '-pix_fmt','yuv420p','-profile:v','high','-preset',o.preset,'-crf',str(o.crf),
         '-enc_time_base:v','1/24','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
         '-color_range','tv','-g','48','-force_key_frames',','.join(str(k/FPS) for k,_ in markers),
         '-video_track_timescale','24000','-x264-params','open-gop=0:scenecut=0:colormatrix=bt709',
         '-c:a','aac','-threads:a','1','-b:a','256k','-ar','48000','-ac','2','-movflags','+faststart',o.output]
    progress=folder/'progress.txt'
    with progress.open('x') as f:subprocess.run(cmd,stdout=f,check=True)
    changes={k:int(v) for line in progress.read_text().splitlines() for k,v in [line.split('=',1)]
             if k in {'dup_frames','drop_frames'}}
    if changes!={'dup_frames':0,'drop_frames':0}:raise ValueError('Cadence')
    result=review(o.output,n,markers)
    result.update(start=start,end=end,score=cue['hash'],camera=edit['hash'],cadence=changes,
                  clips=[meta['media']['sha256'] for _,meta in subset])
    with o.output.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Verified',o.output,n,'frames,',result['seconds'],'seconds,',result['bytes'],'bytes,',result['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('cut','music','output'):p.add_argument(name,type=Path)
    p.add_argument('folders',nargs='+',type=Path)
    p.add_argument('--first',type=int,default=5)
    p.add_argument('--last',type=int,default=8)
    p.add_argument('--crf',type=float,default=17.0)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--preset',default='veryfast')
    make(p.parse_args())
