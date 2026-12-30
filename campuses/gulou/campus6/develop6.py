"""Trace full-resolution camera takes. Restart only at a cut boundary.

Each rotating shutter has its own camera time. The encoder receives one
frame per actual optical exposure, in order, and has no rate converter.
A checked and decoded clip becomes immutable. Interrupted work is left
in the output folder with a leading dot. No file is silently replaced.
"""
from pathlib import Path
import argparse,hashlib,json,os,shlex,subprocess as sp,time,uuid,sys
from itertools import groupby
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest


def garden(root,scene,route):
    """Bind the additional courtyard to the exact checked ground and camera."""
    path=root/'courtyard.json'
    info=json.loads(path.read_text())
    shot=info['route']
    mask=root/'replace.txt'
    if info.get('replacement') or mask.exists():
        if (info['replacement']['rows']!=[24,25] or mask.read_bytes()!=b'24 25\n' or
                digest(mask)!=info['replacement']['sha256']):
            raise ValueError('Rabe replacement')
    if (scene!=info['scene'] or route!=shot['sweep'] or shot['frames']!=90 or
            shot['clearance']<.52 or info['layer']!=digest(root/'survey.geo') or
            info['index']!=digest(root/'survey.parts.json') or
            info['planting']!=digest(root/'trees.txt') or info['trees'] or
            (root/'trees.txt').stat().st_size):raise ValueError('Courtyard layer')
    return digest(path)


def museum(root,scene,route):
    """The replacement title cards sit on the original door frame."""
    path=root/'brass.json'
    info=json.loads(path.read_text())
    if (info['base']!=scene or info['edit']!=route or info['bounds_m']<.42 or
            info['objects']!=22 or info['forms']!=22 or len(info['text'])!=5 or
            info['shot']!=['lion','lintel'] or info['layer']!=digest(root/'survey.geo') or
            info['index']!=digest(root/'survey.parts.json') or
            info['planting']!=digest(root/'trees.txt') or info['trees'] or
            (root/'trees.txt').stat().st_size or (root/'replace.txt').exists()):
        raise ValueError('Museum layer')
    return digest(path)


def arts(root,scene,route):
    """Lock the photograph-only door state to the east exterior pair."""
    from arts6 import SITE,IDS,WORDS,NAMES
    path=root/'arts.json'
    m=json.loads(path.read_text())
    if (m['site']!=SITE or m['omit']!=IDS or m['originals']!=['gulou_bld_east_'+t for t in NAMES]
            or m['base']!=scene or m['edit']!=route or m['bounds_m']<.5
            or m['shot']!=['east','inscription'] or m['caption']!=WORDS
            or m['objects']!=8 or m['forms']!=8 or m['rotation_deg']!=-86
            or sum(m['moved'].values())!=264 or m['reverse_error_m']>1.e-6
            or m['layer']!=digest(root/'survey.geo') or m['index']!=digest(root/'survey.parts.json')
            or m['planting']!=digest(root/'trees.txt') or m['trees'] or (root/'trees.txt').stat().st_size
            or (root/'replace.txt').exists()):raise ValueError('Arts door layer')
    return digest(path)


def inspect(file):
    probe=['ffprobe','-v','error','-threads','1','-count_frames','-select_streams','v:0',
           '-show_entries','stream=width,height,nb_read_frames,r_frame_rate,codec_name,'
           'pix_fmt,color_space,duration,color_range,color_transfer,color_primaries','-of','json',str(file)]
    return json.loads(sp.check_output(probe))['streams'][0]


def verify(file,t,settings):
    info=inspect(file)
    w,h=settings['size']
    required={'width':w,'height':h,'r_frame_rate':'24/1','codec_name':'h264',
              'nb_read_frames':str(t['frames']),'pix_fmt':settings['format'],
              'color_space':'bt709','color_range':'tv',
              'color_transfer':'bt709','color_primaries':'bt709'}
    if any(info.get(k)!=v for k,v in required.items()) or abs(float(info['duration'])-t['frames']/24)>.00001:
        raise ValueError((file,info,required))
    sp.run(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',str(file),
            '-map','0:v:0','-f','null','-'],check=True)
    return dict(file=file.name,bytes=file.stat().st_size,sha256=digest(file),stream=info)


def encode(settings,temp):
    w,h=settings['size']
    # The 4:4:4 UHD insert has a larger working set. Limit the encoder
    # lookahead there while two frames of geometric radiance are live.
    bounded=(w==3840 and h==1620) or settings.get('bounded',False)
    flow=':rc-lookahead=12:sync-lookahead=2' if bounded else ''
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-n','-f','rawvideo','-pix_fmt','rgb24',
         '-video_size',f'{w}x{h}','-framerate','24','-i','-','-an','-filter_threads','1',
         '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format='+settings['format'],
         '-c:v','libx264','-threads','2','-preset',settings['preset'],'-crf',str(settings['crf']),
         '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
         '-g','48','-x264-params','open-gop=0:scenecut=0:force-cfr=1:colorprim=bt709:transfer=bt709:colormatrix=bt709'+flow,
         '-movflags','faststart',
         '-video_track_timescale','24000',str(temp)]
    return sp.Popen(cmd,stdin=sp.PIPE)


def store(file,data):
    tmp=file.with_name('.'+file.name+'.'+uuid.uuid4().hex)
    with tmp.open('x') as fd:
        json.dump(data,fd,ensure_ascii=False,indent=2,allow_nan=False)
        fd.write('\n')
        fd.flush()
        os.fsync(fd.fileno())
    os.link(tmp,file)
    tmp.unlink()


def report(folder,records):
    for i in records:
        name=records[i]['clip']
        file=folder/name
        info=file.with_suffix('.json')
        if info.exists():
            check=json.loads(info.read_text())
            if check['source']!=records[i] or not file.is_file() or check['media']['sha256']!=digest(file):
                raise ValueError(f'Clip differs from its source or settings. Use a new output directory for {name}.')
            print('verified',file,flush=True)
        elif file.exists():
            raise FileExistsError(f'Keep unregistered {file} apart from the negative')
        else:
            yield i


def capture(cmd,folder,table,settings,field):
    run=uuid.uuid4().hex[:12]
    log=folder/f'camera-{run}.log'
    cmd=list(map(str,cmd))
    print('recording',log,shlex.join(cmd),flush=True)
    w,h=settings['size']
    size=w*h*3
    env=dict(os.environ,NJU_PASSES=str(settings['passes']),OMP_WAIT_POLICY='PASSIVE')
    with log.open('xb') as events,sp.Popen(cmd,stdout=sp.PIPE,stderr=events,env=env) as camera:
        try:
            for idx,source in table.items():
                shot=source['shot']
                file=folder/source['clip']
                temp=folder/f'.{file.stem}.{run}.mp4'
                start=time.monotonic()
                pixels=hashlib.sha256()
                with encode(settings,temp) as encoder:
                    for j in range(shot['frames']):
                        b=camera.stdout.read(size)
                        if len(b)!=size:raise EOFError((file,shot['first']+j,len(b),'see',log))
                        pixels.update(b)
                        encoder.stdin.write(b)
                    encoder.stdin.close()
                    if encoder.wait():raise RuntimeError(f'Failed encoding {file}')
                media=verify(temp,shot,settings)
                media['file']=file.name
                media['source_rgb24_sha256']=pixels.hexdigest()
                timing=round(time.monotonic()-start,3)
                os.link(temp,file)
                temp.unlink()
                store(file.with_suffix('.json'),dict(source=source,media=media,log=log.name,
                  field_sha256=digest(field),seconds_spent=timing))
                print('decoded',idx,shot['name'],shot['frames'],'frames',timing,'s',media['bytes'],'bytes',flush=True)
            if camera.stdout.read(1) or camera.wait():raise RuntimeError(f'Camera error, see {log}')
        except BaseException:
            if camera.poll() is None:camera.terminate()
            raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('scene',type=Path)
    p.add_argument('cut',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('--exe',type=Path)
    p.add_argument('--maps',type=Path)
    p.add_argument('--field',type=Path)
    p.add_argument('--lights',type=Path)
    p.add_argument('--leaves',type=Path)
    p.add_argument('--projection',type=Path)
    p.add_argument('--rider',type=Path)
    p.add_argument('--courtyard',type=Path)
    p.add_argument('--brass',type=Path)
    p.add_argument('--arts',type=Path)
    p.add_argument('--size',type=int,nargs=2,default=[2048,864])
    p.add_argument('--passes',type=int,choices=range(1,17),default=2)
    p.add_argument('--format',choices=['yuv444p','yuv420p'],default='yuv444p')
    p.add_argument('--preset',default='medium')
    p.add_argument('--crf',type=int,choices=range(0,31),default=12)
    p.add_argument('--only',nargs='+')
    options=p.parse_args()
    work=options.scene
    cut=options.cut
    exe=(options.exe or work/'film6').resolve()
    maps=options.maps or work/'maps.bin'
    field=options.field or work/'light.field'
    lights=options.lights or work/'interior.light'
    output=options.folder
    output.mkdir(parents=True,exist_ok=True)
    spec=cut/'camera.txt'
    edit=json.loads((cut/'edit.json').read_text())
    if digest(spec)!=edit['hash'] or digest(work/'rig.json')!=edit['rig'] or edit['fps']!=24:
        raise ValueError('Edit or camera rig changed')
    if not field.is_file() or not field.stat().st_size:
        raise ValueError('Bake the matching light field during still review before recording')
    inputs=dict(camera=digest(exe),maps=digest(maps),field=digest(field),rig=edit['rig'],
        geometry=digest(work/'survey.geo'),emulsion=digest(work/'film.bin'),lighting=digest(lights))
    os.environ.pop('NJU_LEAVES',None)
    os.environ.pop('NJU_PROJECTION',None)
    os.environ.pop('NJU_RIDER',None)
    if options.courtyard:
        if options.only!=['rabe']:raise ValueError('Use the garden layer only on the Rabe take')
        inputs['courtyard']=garden(options.courtyard,inputs['geometry'],edit['hash'])
    if options.brass:
        if not options.only or not set(options.only)<={'lion','lintel'}:
            raise ValueError('Use the brass layer on the two museum inserts')
        inputs['brass']=museum(options.brass,inputs['geometry'],edit['hash'])
    if options.arts:
        if not options.only or not set(options.only)<={'east','inscription'}:
            raise ValueError('Use the arts layer for the east exterior only')
        inputs['arts']=arts(options.arts,inputs['geometry'],edit['hash'])
    if options.rider:
        data=json.loads(options.rider.with_suffix('.json').read_text())
        inputs['rider']=digest(options.rider)
        if data['rider']!=inputs['rider'] or data['track']!=edit['hash']:
            raise ValueError('Rider belongs to a different camera route')
        os.environ['NJU_RIDER']=str(options.rider.resolve())
    if options.projection:
        data=json.loads(options.projection.with_name('projection.json').read_text())
        inputs['slides']=digest(options.projection)
        if data['projection']!=inputs['slides'] or data['track']!=edit['hash']:
            raise ValueError('Check the timing and source of the slides')
        os.environ['NJU_PROJECTION']=str(options.projection.resolve())
    if options.leaves:
        inputs['leaves']=digest(options.leaves)
        os.environ['NJU_LEAVES']=str(options.leaves.resolve())
    settings=dict(size=options.size,passes=options.passes,format=options.format,preset=options.preset,crf=options.crf)
    w,h=options.size
    if w%2 or h%2 or not 32<=min(w,h)<=max(w,h)<=12288:raise ValueError('Film size')
    frames=spec.read_bytes().splitlines(keepends=True)
    table={}
    pos=0
    for idx,t in enumerate(edit['shots']):
        stop=pos+t['frames']
        if pos!=t['first'] or t['stop']!=stop or not t['name'].replace('-','').replace('_','').isalnum():
            raise ValueError(t)
        rows=frames[pos:stop]
        pos=stop
        if len(rows)!=t['frames'] or any(len(r.split())!=16 or int(r.split()[-1])!=idx for r in rows):
            raise ValueError(t)
        if options.only and t['name'] not in options.only:continue
        clip=f"{idx+1:02}-{t['name']}.mp4"
        table[idx]=dict(clip=clip,shot=t,settings=settings,inputs=inputs,poses=hashlib.sha256(b''.join(rows)).hexdigest())
    if len(frames)!=pos or not table or (options.only and len(table)!=len(set(options.only))):
        raise ValueError('Unknown shot or inconsistent frame count')
    todo=list(report(output,table))
    for _,items in groupby(enumerate(todo),lambda v:v[1]-v[0]):
        keys=[i for j,i in items]
        first=table[keys[0]]['shot']['first']
        stop=table[keys[-1]]['shot']['stop']
        cmd=[exe,work/'survey.geo',maps,spec,w,h,0,field,lights,first,stop-first,8]
        if options.courtyard:cmd.append(options.courtyard)
        if options.brass:cmd.append(options.brass)
        if options.arts:cmd.append(options.arts)
        capture(cmd,output,{i:table[i] for i in keys},settings,field)
    print('completed',len(table),'checked cuts',flush=True)


if __name__=='__main__':main()
