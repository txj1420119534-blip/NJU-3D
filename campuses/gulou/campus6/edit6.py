"""Make a 24 fps Gulou projection copy from separately verified negatives.

For a timing rehearsal, set --count to a prefix and use a matching short
score. No resampling, repeated or interpolated frames in the picture track.
The typographic card stays after all the actual camera frames.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess as sp,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest

FPS=24
CARD=126
SIZE=[2048,864]
CREDITS='© OpenStreetMap contributors • https://www.openstreetmap.org/copyright • ODbL 1.0'
CHAPTERS={'sprig':'一叶知秋','gate':'汉口路入校','lineage':'金陵旧址','meng':'南园与陶园',
    'stadium':'运动场边','dorm':'旧舍与教室','east':'东西大楼','memorial':'纪念碑前',
    'hall':'礼堂放映','date':'一九一九','threshold':'走进北大楼','reading':'灯下与回望'}


def rd(path):return json.loads(path.read_text(encoding='utf8'))


def gather(negative,cut,count,*,size=SIZE):
    edit=rd(cut/'edit.json')
    poses=cut/'camera.txt'
    if digest(poses)!=edit['hash'] or edit['fps']!=FPS:raise ValueError('Edit')
    lines=poses.read_bytes().splitlines(keepends=True)
    if count<1 or count>len(edit['shots']):raise ValueError('Count')
    total=0
    selection=[]
    for idx,shot in enumerate(edit['shots'][:count]):
        title=shot['name']
        name=f'{idx+1:02}-{title}'
        # Ambiguity after a retake must be resolved by choosing input folders.
        candidates=[folder/(name+'.json') for folder in negative if (folder/(name+'.json')).is_file()]
        if len(candidates)!=1:raise ValueError(('Need exactly one negative',name,candidates))
        path=candidates[0]
        meta=rd(path)
        source=meta['source']
        if source['shot']!=shot or shot['first']!=total:raise ValueError(('Changed take',name))
        if shot['stop']!=total+shot['frames']:raise ValueError('Discontinuous edit')
        key=hashlib.sha256(b''.join(lines[total:shot['stop']])).hexdigest()
        if key!=source['poses']:raise ValueError(('Different poses',name))
        media=meta['media']
        clip=path.with_suffix('.mp4')
        if (source['clip']!=clip.name or media['file']!=clip.name or clip.stat().st_size!=media['bytes']
                or digest(clip)!=media['sha256']):
            raise ValueError(('Changed media',name))
        stream=media['stream']
        if ([stream['width'],stream['height']]!=size or int(stream['nb_read_frames'])!=shot['frames']
              or stream['color_space']!='bt709' or stream['r_frame_rate']!='24/1' or stream['pix_fmt']!='yuv444p'):
            raise ValueError(('Unexpected format',name))
        if title in {'arch','canopy','avenue'} and 'leaves' not in source['inputs']:
            raise ValueError(('Missing leaf pass',name))
        if title in {'arch','canopy','avenue'}:
            if 'rider' not in source['inputs']:raise ValueError(('Missing cyclist',name))
            if title!='arch' and any(source['inputs'][k]!=selection[-1][1]['source']['inputs'][k]
                                     for k in ('leaves','rider')):
                raise ValueError(('Discontinuous avenue',name))
        if title in {'foyer','stalls','lectern','balcony'} and 'slides' not in source['inputs']:
            raise ValueError(('Missing projection',name))
        selection.append((clip.resolve(),meta))
        total+=shot['frames']
    if count==len(edit['shots']) and total!=edit['frames']:raise ValueError('Short film')
    return selection,edit,total


def timeline(selection,total,work,*,tail=CARD,chapters=CHAPTERS,title='梧桐深处 · 南京大学鼓楼校区',
             introduction='三维场景与原创合成声音。建筑细节与内装含推定。'):
    markers=[(t['first'],chapters[t['name']]) for f,d in selection
             if (t:=d['source']['shot'])['name'] in chapters]
    if not markers or markers[0][0]!=0:raise ValueError('No opening chapter')
    markers.append((total,'片尾'))
    with (work/'chapters.ffmeta').open('x',encoding='utf8') as f:
        f.write(';FFMETADATA1\n')
        f.write('title='+title+'\nalbum=NJU-3D    /    Gulou VI\n')
        f.write('comment='+introduction+' '+CREDITS+'\n')
        for i,(start,title) in enumerate(markers):
            stop=markers[i+1][0] if i+1<len(markers) else total+tail
            f.write(f'[CHAPTER]\nTIMEBASE=1/24\nSTART={start}\nEND={stop}\ntitle={title}\n')
    with (work/'index.ffconcat').open('x',encoding='utf8') as f:
        f.write('ffconcat version 1.0\n')
        for clip,meta in selection:
            if any(v in str(clip) for v in "\r\n'"):raise ValueError('Please use a plain scratch path')
            f.write("file '"+str(clip)+"'\n")
            f.write("duration %.9f\n"%(meta['source']['shot']['frames']/FPS))
    return markers


def project(opt,selection,edit,total,work,*,size=SIZE,tail=CARD,**headings):
    markers=timeline(selection,total,work,tail=tail,**headings)
    sound=rd(opt.score.with_suffix('.json'))
    if (sound['hash']!=digest(opt.score) or sound['edit']!=edit['hash']
            or sound['stream']['duration_ts']!=2000*(total+tail)):
        raise ValueError(('Sound or duration',sound['stream'],total))
    n=total+tail
    w,h=size
    profile=[]
    if size==[3840,1620]:
        profile=['-level:v','5.1','-maxrate:v','56M','-bufsize:v','84M','-refs:v','4']
    convert='scale=in_color_matrix=bt709:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p'
    common='setsar=1,settb=1/24,setpts=N'
    graph=(f'[0:v]{convert},{common},fade=t=out:s={total-10}:n=10[picture];'
        f'[2:v]trim=end_frame={tail},scale={w}:{h}:out_color_matrix=bt709:out_range=tv,format=yuv420p,'
        f'{common},fade=t=in:s=0:n=11,fade=t=out:s={tail-13}:n=12[card];'
        '[picture][card]concat=n=2:v=1:a=0,settb=1/24,setpts=N[v]')
    cmd=['ffmpeg','-nostdin','-hide_banner','-xerror','-n','-v','error','-stats_period','10','-progress','pipe:1',
        '-threads','1','-f','concat','-safe','0','-i',work/'index.ffconcat',
        '-threads','1','-i',opt.score,'-threads','1','-loop','1','-framerate','24','-i',opt.card,
        '-f','ffmetadata','-i',work/'chapters.ffmeta','-filter_complex_threads','1','-filter_complex',graph,
        # Concat reports a variable nominal rate. Declare the actual 24 Hz
        # duration so MP4 preserves the final end-card frame's duration.
        '-map','[v]','-map','1:a:0','-map_metadata','3','-map_chapters','3','-fps_mode:v','cfr','-r:v','24',
        '-c:v','libx264','-pix_fmt','yuv420p','-profile:v','high','-preset',opt.preset,*profile,
        '-threads:v',str(opt.threads),'-crf',str(opt.crf),'-enc_time_base:v','1/24',
        '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
        '-force_key_frames',','.join(str(start/24) for start,title in markers[1:]),'-g','48',
        '-video_track_timescale','24000','-x264-params','open-gop=0:scenecut=0:colormatrix=bt709',
        '-c:a','aac','-threads:a','1','-b:a','256k','-ar','48000','-ac','2','-movflags','+faststart',opt.out]
    print('Writing',opt.out,total,'camera frames, plus',tail,'end card frames',flush=True)
    with (work/'progress.txt').open('x') as f:
        sp.run(cmd,stdout=f,check=True)
    changes={k:int(v) for line in (work/'progress.txt').read_text().splitlines()
             for k,v in [line.split('=',1)] if k in {'dup_frames','drop_frames'}}
    if changes!={'dup_frames':0,'drop_frames':0}:raise ValueError(('Cadence',changes))
    report=review(opt.out,n,markers,size)
    report.update(poses=edit['hash'],score=sound['hash'],card=digest(opt.card),
        title_frames=tail,camera_frames=total,cadence=changes,setting=dict(crf=opt.crf,preset=opt.preset),
        clips=[m for _,m in selection])
    with opt.out.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,allow_nan=False,indent=1)
    print('Verified',opt.out,report['bytes'],report['seconds'],report['sha256'],flush=True)


def review(file,n,markers,size=SIZE):
    # Decode in playback order and check every presentation timestamp.
    f=sp.check_output(['ffprobe','-v','error','-threads','1','-select_streams','v:0','-show_frames',
        '-show_entries','frame=best_effort_timestamp,key_frame','-of','json',file])
    frames=json.loads(f)['frames']
    if len(frames)!=n or any(v['best_effort_timestamp']!=i*1000 for i,v in enumerate(frames)):
        raise ValueError(('Presentation timestamps',len(frames),n))
    if any(not frames[i]['key_frame'] for i,title in markers):raise ValueError('Chapter seek')
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',file]))
    video,=filter(lambda x:x['codec_type']=='video',stream['streams'])
    audio,=filter(lambda x:x['codec_type']=='audio',stream['streams'])
    if (video['codec_name']!='h264' or video['pix_fmt']!='yuv420p' or video['color_space']!='bt709'
        or video['time_base']!='1/24000' or video['r_frame_rate']!='24/1'
        or video['avg_frame_rate']!='24/1'
        or video['duration_ts']!=1000*n or [video['width'],video['height']]!=size
        or audio['channels']!=2 or audio['sample_rate']!='48000' or audio['duration_ts']!=2000*n
        or audio['codec_name']!='aac'):
        raise ValueError(('Incorrect video/audio format or timing',video,audio))
    if len(stream['chapters'])!=len(markers):raise ValueError('Chapter count')
    for (start,title),saved in zip(markers,stream['chapters']):
        if saved['tags']['title']!=title or abs(float(saved['start_time'])-start/FPS)>.00055:
            raise ValueError('Chapter')
    sp.run(['ffmpeg','-nostdin','-xerror','-v','error','-threads','1','-i',file,
            '-map','0:a:0','-f','null','-'],check=True)
    return dict(file=file.name,bytes=file.stat().st_size,sha256=digest(file),
                seconds=n/FPS,frames=n,chapters=stream['chapters'],audio=audio,video=video)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for i in ('cut','score','card','out'):p.add_argument(i,type=Path)
    p.add_argument('folders',type=Path,nargs='+')
    p.add_argument('--crf',type=float,default=17)
    p.add_argument('--threads',type=int,default=3)
    p.add_argument('--preset',default='slow')
    p.add_argument('--count',type=int,default=52,help='prefix length in cuts for a rehearsal')
    x=p.parse_args()
    if x.out.exists() or x.out.with_suffix('.json').exists():raise FileExistsError(x.out)
    sel,ed,num=gather(x.folders,x.cut,x.count)
    scratch=x.out.with_suffix('.work')
    scratch.mkdir(parents=True,exist_ok=False)
    project(x,sel,ed,num,scratch)
