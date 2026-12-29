"""Decode every frame and flag unmarked cuts, hidden stalls and exposure jumps."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import time

import cv2
import numpy as np


def video(path, width, height):
    ffmpeg = ['ffmpeg', '-nostdin', '-hide_banner', '-v', 'error', '-threads', '2',
               '-xerror', '-i', str(path), '-map', '0:v:0', '-vsync', '0',
               '-vf', f'scale={width}:{height}:flags=area:out_range=full', '-pix_fmt',
               'rgb24', '-f', 'rawvideo', '-']
    with subprocess.Popen(ffmpeg,stdout=subprocess.PIPE) as proc:
        try:
            while True:
                rgb = proc.stdout.read(width*height*3)
                if not rgb:
                    break
                yield np.frombuffer(rgb,dtype=np.uint8).reshape(height,width,3)
            if proc.wait():
                raise ValueError(f'Decoder failed: {path}')
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()


def ranges(events, margin):
    out = []
    for frame in events:
        if not out or frame>out[-1][1]+margin:
            out.append([int(frame),int(frame)])
        else:
            out[-1][1] = int(frame)
    return out


def write_sheet(frames, folder, idx):
    ncol = 5
    h,w = frames[0][1].shape[:2]
    nrow = (len(frames)+ncol-1)//ncol
    sheet = np.full((nrow*(h+26),ncol*w,3),21,dtype=np.uint8)
    for j,(frame,rgb) in enumerate(frames):
        col,row = j%ncol,j//ncol
        x,y = col*w,row*(h+26)
        sheet[y:y+h,x:x+w] = rgb[:,:,::-1]
        cv2.putText(sheet,str(frame),(x+5,y+h+18),cv2.FONT_HERSHEY_SIMPLEX,
                    .49,(202,218,215),1,cv2.LINE_AA)
    path = folder/f'sheet{idx:03d}.jpg'
    if not cv2.imwrite(str(path),sheet,[cv2.IMWRITE_JPEG_QUALITY,95]):
        raise OSError(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path)
    p.add_argument('manifest',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--stride',type=int,default=24)
    p.add_argument('--fps',type=int,default=24)
    a=p.parse_args()
    a.output.mkdir(exist_ok=False,parents=True)
    cv2.setNumThreads(1)
    start=time.monotonic()
    metadata=json.loads(subprocess.check_output([
        'ffprobe','-v','error','-of','json','-show_streams','-show_format',str(a.video)
    ]))
    main_track=next(v for v in metadata['streams'] if v['codec_type']=='video')
    audio=[{k:v.get(k) for k in ('codec_name','sample_rate','channels','duration')}
           for v in metadata['streams'] if v['codec_type']=='audio']
    cuts=json.loads(a.manifest.read_text())['cuts']
    starts=set(row['start'] for row in cuts)
    ends=set(row['end'] for row in cuts)
    sheet=[]
    page=0
    last=None
    measures=[]
    # Preserve the wider cinema frame in the sheets and image statistics.
    height = round(256 * main_track['height'] / main_track['width'])
    for i,rgb in enumerate(video(a.video,256,height),1):
        gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        step=None if i in starts else float(cv2.absdiff(gray,last).mean())
        exposure=None if i in starts else float(gray.mean()-last.mean())
        contrast=float(gray.std())
        edge=float(cv2.Laplacian(gray,cv2.CV_16S).std())
        measures.append((i,gray.mean(),contrast,edge,(gray<4).mean(),(gray>251).mean(),step,exposure))
        if (i-1)%a.stride==0 or i in starts or i in ends:
            sheet.append((i,rgb))
            if len(sheet)>=25:
                write_sheet(sheet,a.output,page)
                page+=1
                sheet=[]
        last=gray
    if sheet:
        write_sheet(sheet,a.output,page)
    with (a.output/'frames.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(('frame','luminance','contrast','edge_rms','black','white','absdiff','exposure_change'))
        writer.writerows(measures)
    rows=np.array(measures,dtype=float)
    flags={
        'dark_or_bright': (rows[:,1]<15)|(rows[:,1]>238),
        'flat': rows[:,2]<6,
        'clipped': (rows[:,4]>.48)|(rows[:,5]>.48),
        'repeat':rows[:,6]<.018,
        'step':rows[:,6]>36,
        'brightness_jump':np.abs(rows[:,7])>12,
    }
    data=dict(frames=len(rows),width=main_track['width'],height=main_track['height'],
              fps=main_track['avg_frame_rate'], seconds=float(main_track['duration']),
              audio=audio, codec=main_track['codec_name'], review_seconds=time.monotonic()-start,
              events={k:ranges(rows[v,0],1) for k,v in flags.items()},
              cuts=[], expected_frames=cuts[-1]['end'])
    for cut in cuts:
        c=rows[cut['start']-1:cut['end']]
        if len(c)>1:
            data['cuts'].append(dict(name=cut['name'],luma_min=float(c[:,1].min()),
                                     luma_max=float(c[:,1].max()),max_step=float(np.nanmax(c[:,6])),
                                     max_exposure=float(np.nanmax(np.abs(c[:,7])))))
    (a.output/'screen.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(len(rows),'frames. Review these events after excluding marked cuts:')
    print({k:len(v) for k,v in data['events'].items()})
    if len(rows)!=cuts[-1]['end'] or main_track['avg_frame_rate']!=f'{a.fps}/1':
        raise ValueError('Decoded length or frame rate does not match edit')
    if any(abs(float(s['duration'])-data['seconds'])>2/a.fps for s in audio):
        raise ValueError('Audio/video duration mismatch')


if __name__=='__main__':
    main()
