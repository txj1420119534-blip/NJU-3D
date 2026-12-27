"""Mux the rendered video, one original stereo mix and optional chapters.

Keep the decoded image stream intact. Text is an optional subtitle track in
the MP4, not burnt into pixels. The numbered edit starts at frame one.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess as sp


def details(path):
    return json.loads(sp.check_output([
        'ffprobe','-v','error','-of','json','-show_streams','-show_chapters',str(path)]))


def pick(d,kind):
    found=[o for o in d['streams'] if o['codec_type']==kind]
    if len(found)!=1:
        raise ValueError('Expected one '+kind+' stream')
    return found[0]


def match(stream,n,fps,video=False):
    if abs(float(stream['duration'])-n/fps)>.8/fps:
        raise ValueError('Duration mismatch on '+str(stream.get('codec_name')))
    if video and (int(stream['nb_frames'])!=n
                  or Fraction(stream['avg_frame_rate'])!=fps
                  or Fraction(stream['r_frame_rate'])!=fps):
        raise ValueError('Frame number mismatch')


def payloads(path):
    return sp.check_output(['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror',
                            '-i',str(path),'-map','0:v:0','-c','copy','-f','streamhash',
                            '-hash','SHA256','-']).decode().strip()


def atoms(stream,lo,hi):
    # ISO/IEC 14496-12 box framing. This file was just authored by FFmpeg.
    import struct
    while lo<hi:
        stream.seek(lo)
        size,kind=struct.unpack('>I4s',stream.read(8))
        if size==1:
            size=struct.unpack('>Q',stream.read(8))[0]
        elif size==0:
            size=hi-lo
        first=stream.tell()
        if not first<=lo+size<=hi:
            raise ValueError('Invalid MP4 atom size')
        yield kind,first,lo+size
        lo+=size


def optional_text(path,subtitle):
    # FFmpeg 7.1's mov muxer sets track_enabled for a lone timed text
    # track even with -disposition:s:0 0. Clear only that bit by track ID.
    # Never touch the picture, the chapter track or any input movie.
    if not subtitle['disposition']['default']:
        return
    identity=int(subtitle['id'],0)
    with path.open('r+b') as handle:
        matches=[]
        for key,a,b in atoms(handle,0,path.stat().st_size):
            if key!=b'moov':
                continue
            for kind,c,d in atoms(handle,a,b):
                if kind!=b'trak':
                    continue
                for typ,e,h in atoms(handle,c,d):
                    if typ!=b'tkhd':
                        continue
                    handle.seek(e)
                    version,*flags=handle.read(4)
                    if version not in (0,1) or h-e<24:
                        raise ValueError('Unknown MP4 track header')
                    handle.seek(e+(20 if version else 12))
                    if int.from_bytes(handle.read(4),'big')==identity:
                        matches.append((e+3,flags[2]))
        if len(matches)!=1 or not (matches[0][1]&1):
            raise ValueError('Timed text header mismatch')
        pos,flag=matches[0]
        handle.seek(pos)
        handle.write(bytes([flag & 254]))


def finish(video,edit,audio,chapters,dest):
    fps=edit['fps']
    count=len(edit['frames'])
    if edit['cuts'][-1]['end']!=count:
        raise ValueError('Cannot combine a partial edit')
    if dest.exists() or dest.suffix.lower()!='.mp4':
        raise ValueError('Expected a fresh MP4 path')
    src=pick(details(video),'video')
    match(src,count,fps,True)
    sound=pick(details(audio),'audio')
    match(sound,count,fps)
    if sound['sample_rate']!='48000' or sound['channels']!=2:
        raise ValueError('Use a 48 kHz stereo mix')
    cmd=['ffmpeg','-nostdin','-hide_banner','-v','warning','-n','-xerror',
         '-i',str(video),'-i',str(audio)]
    if chapters:
        names=json.loads((chapters/'chapters.json').read_text())
        cmd+=['-f','ffmetadata','-i',str(chapters/'chapters.ffmeta'),
              '-f','srt','-i',str(chapters/'Xianlin.srt')]
    cmd+=['-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k',
          '-metadata:s:a:0','language=und','-metadata:s:a:0','handler_name=校园声景']
    if chapters:
        cmd+=['-map','3:s:0','-map_chapters','2','-map_metadata','2','-c:s','mov_text',
              '-metadata:s:s:0','language=zho','-metadata:s:s:0','handler_name=地点 / 简体中文',
              '-disposition:s:0','0']
    else:
        cmd+=['-map_chapters','-1','-map_metadata','-1','-metadata','title=仙林 · 光影选段',
              '-metadata','artist=NJU-3D']
    temp=dest.with_suffix('.partial.mp4')
    dest.parent.mkdir(exist_ok=True,parents=True)
    sp.run(cmd+['-movflags','+faststart',str(temp)],check=True)
    out=details(temp)
    if chapters:
        optional_text(temp,pick(out,'subtitle'))
        out=details(temp)
    video_stream=pick(out,'video')
    match(video_stream,count,fps,True)
    match(pick(out,'audio'),count,fps)
    if payloads(video)!=payloads(temp):
        raise ValueError('Encoded video changed during delivery')
    if chapters:
        chapts=out['chapters']
        if len(chapts)!=len(names):
            raise ValueError('Chapter count changed')
        for va,vb in zip(names,chapts):
            if (abs(float(vb['start_time'])-va['seconds'])>.0011 or
                    vb.get('tags',{}).get('title')!=va['name']):
                raise ValueError('Chapter marker mismatch '+str(va))
        sub=pick(out,'subtitle')
        if (sub['codec_name']!='mov_text' or sub['tags']['language']!='zho'
                or sub['disposition']['default']):
            raise ValueError('Expected optional Chinese subtitles')
    with temp.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    temp.rename(dest)
    print(json.dumps(dict(file=dest.name,bytes=dest.stat().st_size,
        frames=count,chapters=len(out['chapters']),sha256=digest)))


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    for name in ('video','edit','audio','dest'):
        args.add_argument(name,type=Path)
    args.add_argument('--chapters',type=Path)
    opt=args.parse_args()
    finish(opt.video,json.loads(opt.edit.read_text()),opt.audio,opt.chapters,opt.dest)
