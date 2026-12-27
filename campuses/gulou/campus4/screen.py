"""Mux sound and inspect actual decoded movie, including frame timestamps and late poses."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
FRAMES=(1,25,49,79,123,156,217,274,346,408,480,539,601,646,682,691,705,721,729,751,799,819,847,884,912)
def digest(path):
    with path.open('rb')as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def inspect(video,output,size=(1920,1080)):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',video]))
    v,a=info['streams']
    if (v['width'],v['height'],v['codec_name'],v['avg_frame_rate'],a['codec_name'],a['channels'])!=(*size,'h264','24/1','aac',2):
        raise ValueError('Unexpected format')
    pts=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=pts_time','-of','json',video]))
    times=np.array([float(frame['pts_time'])for frame in pts['frames']])
    if len(times)!=912 or abs(times-np.arange(912)/24).max()>1e-5: raise ValueError('Frame spacing')
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-threads','2','-i',video,'-map','0:v','-vf','scale=192:108:flags=area,format=gray','-f','rawvideo','-'])
    data=np.frombuffer(raw,dtype='u1').reshape((912,108,192))
    lum=data.mean(axis=(1,2))
    diff=np.abs(np.diff(data.astype(np.int16),axis=0)).mean(axis=(1,2))
    if min(lum)<5 or max(lum)>250:raise ValueError('Clipping or blank frame')
    quiet=sp.check_output(['ffmpeg','-v','error','-xerror','-i',video,'-map','0:a','-f','f32le','-'])
    snd=np.frombuffer(quiet,dtype='<f4').reshape(-1,2)
    if abs(len(snd)/48000-38)>.04 or abs(snd).max()>=1:raise ValueError('Audio length or clipping')
    contact=output/'story'
    contact.mkdir()
    select='select='+'+'.join('eq(n'+chr(92)+','+str(n-1)+')'for n in FRAMES)
    sp.run(['ffmpeg','-v','error','-xerror','-threads','2','-i',video,'-vf',select,'-fps_mode','passthrough','-q:v','2','-threads','2',contact/'%03d.jpg'],check=True)
    for i,f in enumerate(FRAMES,1):
        (contact/('%03d.jpg'%i)).rename(contact/('frame-%04d.jpg'%f))
    qa=dict(frames=len(times),fps=24,duration_s=38,size=list(size),stereo_peak=float(abs(snd).max()),
            frame_mean_y_range=[min(lum),max(lum)],zero_small_deltas=(np.where(diff==0)[0]+2).tolist(),
            frame_abs_delta_p50_p95_max=np.percentile(diff,[50,95,100]).tolist(),
            top_changes_to_frames=(np.argsort(diff)[::-1][:10]+2).tolist(),checked_frames=FRAMES,
            sha256=digest(video),bytes=video.stat().st_size)
    with (output/'movie.json').open('x')as f:
        json.dump(qa,f,indent=2)
        f.write('\n')
    print(qa)

def main(folder,output,sound):
    output.mkdir(parents=True,exist_ok=True)
    if sound is None:
        sound=output/'wind.wav'
        sp.run([sys.executable,'-I',HERE/'sound.py',sound],check=True)
    out=output/'Gulou.mp4'
    sp.run(['ffmpeg','-v','error','-n','-i',folder/'Gulou.mp4','-i',sound,'-map','0:v:0','-map','1:a:0',
            '-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',
            '-metadata','title=NJU-3D | Gulou 04 | Hankou Road to North Building',
            '-metadata','comment=Map data © OpenStreetMap contributors, https://www.openstreetmap.org/copyright ODbL 1.0. SRTM data courtesy of the U.S. Geological Survey. Synthesized ambience.',out],check=True)
    inspect(out,output)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--sound',type=Path)
    main(**vars(ap.parse_args()))
