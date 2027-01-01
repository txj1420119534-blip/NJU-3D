"""A compact exhibition print with the original audio, PTS and chapter marks.

Use with the verified MP4 and its JSON from edit6, excerpt6 or laneprint6.
Two passes. Both keep the frame rate and place a seek point on every cut.
"""
from pathlib import Path
import argparse,subprocess as sp,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import digest,rd,review,FPS,SIZE,CARD

SCALE=[1024,432]


def layout(edit):
    """Validate the camera gate and credit duration together, not by filename."""
    size=edit.get('resolution',SIZE)
    if size==SIZE:return SIZE,SCALE,CARD
    if size==[3840,1620]:
        from lane6 import CUTS,FIRST
        from lanemix6 import STOP,TAIL
        if (edit['frames']!=STOP or edit.get('clock_start')!=FIRST or edit['fps']!=FPS
            or [(s['name'],s['title'],s['frames']) for s in edit['shots']]!=CUTS):
            raise ValueError('4K road edit')
        return size,[1920,810],TAIL
    raise ValueError('Unknown film gate')


def sound(file):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',file,'-map','0:a:0','-c:a','copy',
                            '-f','hash','-hash','sha256','pipe:1'],text=True).strip()


def cuts(master,take):
    book=rd(master.with_suffix('.json'))
    edit=rd(take/'edit.json')
    size,_,tail=layout(edit)
    if (book['file']!=master.name or book['sha256']!=digest(master) or
        [book['video']['width'],book['video']['height']]!=size or
        book['bytes']!=master.stat().st_size or book['cadence']!={'drop_frames':0,'dup_frames':0}):
        raise ValueError('Invalid projection copy')
    tag=book.get('camera',book.get('poses'))
    if tag!=digest(take/'camera.txt') or edit['hash']!=tag:raise ValueError('Wrong edit')
    head=book.get('start',0)
    foot=book.get('end',book.get('camera_frames'))
    card=book.get('title_frames',0)
    if card not in (0,tail) or foot-head+card!=book['frames']:raise ValueError('Length')
    selected=[dict(s,index=i+1) for i,s in enumerate(edit['shots'])
              if head<=s['first'] and s['stop']<=foot]
    if (selected[0]['first']!=head or selected[-1]['stop']!=foot or
            len(selected)!=len(book['clips'])):raise ValueError('Cut range')
    keys=[s['first']-head for s in selected]
    if card:keys.append(foot-head)
    chapters=[(round(float(ch['start_time'])*FPS),ch['tags']['title']) for ch in book['chapters']]
    if any(x not in keys for x,_ in chapters):raise ValueError('Wrong chapters')
    return book,selected,chapters,keys,head,foot


def make(o):
    if o.out.exists() or o.out.with_suffix('.json').exists():raise FileExistsError(o.out)
    report,selected,chapters,keys,head,foot=cuts(o.master,o.take)
    frames=report['frames']
    size,scale,_=layout(rd(o.take/'edit.json'))
    review(o.master,frames,chapters,size)
    n=[str(k/FPS) for k in keys]
    w,h=scale
    o.work.mkdir(parents=True,exist_ok=False)
    for phase in [1,2]:
        common=['ffmpeg','-nostdin','-hide_banner','-xerror','-n','-v','error','-stats_period','12',
            '-progress','pipe:1','-threads','1','-i',o.master,'-map','0:v:0','-filter_threads','1',
            '-vf',f'scale={w}:{h}:in_color_matrix=bt709:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1',
            '-c:v','libx264','-pix_fmt','yuv420p','-profile:v','high','-preset',o.preset,
            '-threads:v',str(o.threads),'-b:v',f'{o.rate}k','-pass:v',str(phase),
            '-passlogfile:v',o.work/'reduce','-enc_time_base:v','1/24','-fps_mode:v','passthrough',
            '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
            '-force_key_frames:v',','.join(n),'-g','48','-x264-params','open-gop=0:scenecut=0:colormatrix=bt709']
        tail=['-an','-map_chapters','-1','-f','null','-'] if phase==1 else [
            '-map','0:a:0','-c:a','copy','-map_metadata','0','-map_chapters','0','-video_track_timescale','24000',
            '-movflags','+faststart',o.out]
        log=o.work/f'pass-{phase}.txt'
        print('Exposure',phase,len(keys),'seek points',n[:2],flush=True)
        with log.open('x') as f:sp.run(common+tail,stdout=f,check=True)
        stamp=dict(i.split('=',1) for i in log.read_text().splitlines() if '=' in i)
        if stamp['progress']!='end' or int(stamp['frame'])!=frames or any(
            int(stamp[k]) for k in ('drop_frames','dup_frames')):raise ValueError(stamp)
    r=review(o.out,frames,chapters,scale)
    if r['bytes']>45_000_000:raise ValueError('Exhibition file too large')
    marks=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets',
            '-show_entries','packet=pts,flags','-of','json',o.out]))['packets']
    seeks={p['pts'] for p in marks if 'K' in p['flags']}
    if any(k*1000 not in seeks for k in keys):raise ValueError('Lost entrance')
    track=sound(o.master)
    if sound(o.out)!=track:raise ValueError('Audio packets changed')
    r.update(master=report['sha256'],poses=digest(o.take/'camera.txt'),start=head,end=foot,
             title_frames=report.get('title_frames',0),keyframes=keys,aac=track,rate=o.rate,preset=o.preset,
             cadence=dict(dup_frames=0,drop_frames=0))
    with o.out.with_suffix('.json').open('x') as f:json.dump(r,f,ensure_ascii=False,allow_nan=False,indent=2)
    print('Verified',o.out.name,r['bytes'],r['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('master','take','work','out'):p.add_argument(k,type=Path)
    p.add_argument('--threads',type=int,default=3)
    p.add_argument('--rate',type=int,default=1060)
    p.add_argument('--preset',default='slow')
    make(p.parse_args())
