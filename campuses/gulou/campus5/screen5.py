"""Attach chapters, create a shorter cut and verify decoded picture, audio and timing."""
import hashlib
import subprocess as sp
import sys,json
from pathlib import Path
import numpy as np

# Frame indices of the continuous shot, one-based for Blender.
STORY=(1,186,380,496,652,1040,1846,2398,3082,3841,4458,4750,5580,6110,6326,6490,6754,
       6982,7111,7211,7401,7541,7691,7923,8024,8090,8196,8330,8410,8464,8500,8571,
       8678,8712,8782,8863,8905)
CREDIT='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright ODbL 1.0. SRTM courtesy USGS. Synthetic stereo.'
# Half-open frame ranges. Cuts retain the original walking speed.
EDITS=((0,184),(240,630),(1128,1320),(3660,3828),(4800,4920),
       (6176,6440),(6816,7024),(7296,7616),(7896,8208),(8281,8905))

def ffmpeg(*args):
    sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-n',*args],check=True)

def stamp(video):
    with video.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def inspect(video,folder,name,n,size,story=False,chapters=0):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',video]))
    v,a=[k for k in info['streams'] if k['codec_type'] in ('video','audio')]
    if (v['width'],v['height'],v['codec_name'],v['avg_frame_rate'],a['codec_name'],a['channels'],a['sample_rate'])!=(*size,'h264','24/1','aac',2,'48000'):
        raise ValueError('Unexpected movie format')
    if len(info['chapters'])!=chapters:raise ValueError('Chapters')
    pts=json.loads(sp.check_output(['ffprobe','-v','error','-threads','3','-select_streams','v:0','-show_frames','-show_entries','frame=pts_time','-of','json',video]))
    times=np.array([float(f['pts_time']) for f in pts['frames']])
    if len(times)!=n or abs(times-np.arange(n)/24).max()>1e-5:raise ValueError('Frame spacing')
    # Stream measurements through a small downsample. Decode both streams to EOF.
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-threads','3','-i',video,'-map','0:v:0','-vf','scale=160:90:flags=area,format=gray','-f','rawvideo','-'])
    data=np.frombuffer(raw,dtype='u1').reshape((n,90,160))
    lum=data.mean(axis=(1,2))
    diff=np.abs(np.diff(data.astype(np.int16),axis=0)).mean(axis=(1,2))
    if min(lum)<5 or max(lum)>250:raise ValueError('Blank frame')
    quiet=sp.check_output(['ffmpeg','-v','error','-xerror','-i',video,'-map','0:a:0','-f','f32le','-'])
    snd=np.frombuffer(quiet,dtype='<f4').reshape(-1,2)
    if abs(len(snd)/48000-n/24)>.04 or abs(snd).max()>=1 or abs(snd).max()<.01:raise ValueError('Audio length or level')
    if story:
        contact=folder/'story'
        contact.mkdir()
        select='select='+'+'.join('eq(n'+chr(92)+','+str(k-1)+')'for k in STORY)
        ffmpeg('-threads','3','-i',video,'-vf',select,'-fps_mode','passthrough','-q:v','2','-threads','2',contact/'%03d.jpg')
        for i,k in enumerate(STORY,1):
            (contact/('%03d.jpg'%i)).rename(contact/('frame-%04d.jpg'%k))
    qa=dict(frames=n,fps=24,duration_s=n/24,size=list(size),stereo_peak=float(abs(snd).max()),chapters=chapters,
            frame_mean_y_range=[min(lum),max(lum)],zero_small_deltas=(np.where(diff==0)[0]+2).tolist(),
            frame_abs_delta_p50_p95_max=np.percentile(diff,[50,95,100]).tolist(),
            top_changes_to_frames=(np.argsort(diff)[::-1][:10]+2).tolist(),checked_frames=STORY if story else [],
            sha256=stamp(video),bytes=video.stat().st_size)
    with (folder/(name+'.json')).open('x')as f:json.dump(qa,f,indent=2)
    print(name,qa,flush=True)


def excerpt(master,output):
    txt=[]
    for i,(a,b) in enumerate(EDITS):
        # Fade only the audio at edits. Keep every video frame in each range.
        txt.append(f'[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]')
        txt.append(f'[0:a]atrim=start_sample={a*2000}:end_sample={b*2000},asetpts=PTS-STARTPTS,afade=t=in:d=0.11,afade=t=out:st={(b-a)/24-.11}:d=0.11[a{i}]')
    txt.append(''.join(f'[v{i}][a{i}]' for i in range(len(EDITS)))+f'concat=n={len(EDITS)}:v=1:a=1[v][a]')
    ffmpeg('-threads','3','-i',master,'-filter_complex_threads','2','-filter_complex',';'.join(txt),
           '-map','[v]','-map','[a]','-map_chapters','-1','-fps_mode','cfr','-r','24','-c:v','libx264','-preset','veryfast','-crf','17',
           '-pix_fmt','yuv420p','-threads','3','-c:a','aac','-b:a','160k','-movflags','+faststart',
           '-metadata','title=Gulou 05 | Selected passages','-metadata','comment='+CREDIT,output)


def main(folder,cache,out):
    out.mkdir(exist_ok=False)
    shot=json.loads((folder/'shot.json').read_text())
    n=len(shot['poses'])
    chapters=shot['chapters']
    meta=out/'places.ffmeta'
    with meta.open('x') as f:
        f.write(';FFMETADATA1\n')
        for (i,label),(end,_) in zip(chapters,chapters[1:]+[[n,'']]):
            f.write(f'[CHAPTER]\nTIMEBASE=1/24\nSTART={i}\nEND={end}\ntitle={label}\n')
    master=folder/'Gulou.mp4'
    ffmpeg('-i',cache/'video.mp4','-i',cache/'walk.wav','-f','ffmetadata','-i',meta,
           '-map','0:v:0','-map','1:a:0','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','160k',
           '-movflags','+faststart','-metadata','title=NJU-3D | Gulou 05 | Hankou Road to North Building',
           '-metadata','comment='+CREDIT,master)
    inspect(master,out,'movie',n,(1920,1080),True,len(chapters))
    short=folder/'Passages.mp4'
    excerpt(master,short)
    inspect(short,out,'short',sum(b-a for a,b in EDITS),(1920,1080))
    small=out/'Gulou.mp4'
    ffmpeg('-threads','3','-i',master,'-map','0:v:0','-map','0:a:0','-map_chapters','0',
           '-vf','scale=768:432:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-b:v','850k',
           '-maxrate','1040k','-bufsize','2080k','-preset','fast','-threads','3','-c:a','aac','-b:a','96k','-movflags','+faststart',small)
    inspect(small,out,'web',n,(768,432),False,len(chapters))
    if small.stat().st_size>48*1024**2:raise ValueError('Preview exceeds 48 MiB')

if __name__=='__main__':
    main(*(Path(s).resolve()for s in sys.argv[1:]))
