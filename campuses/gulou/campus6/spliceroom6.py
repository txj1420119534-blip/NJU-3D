"""A Blender 4.5 VSE recut timeline. One local MP4 and three packed sound buses.

Run create and check in separate processes. Check renders the first frame of
each cut after relocation and mixes the packed audio to a fresh WAV.
No per-frame picture cache or embedded program is needed on the receiving end.
"""
from pathlib import Path
import sys,argparse,json,hashlib,os
import bpy

FPS=24
SIZE=(2048,864)
CARD=126
BOOK='Gulou shots.json'
TEXT='放映与剪辑.txt'


def rd(p):
    return json.loads(p.read_text('utf8'))


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def catalogue(o):
    film=rd(o.movie.with_suffix('.json'))
    camera=rd(o.take/'edit.json')
    tracks=rd(o.layers/'stems.json')
    if (film['sha256']!=digest(o.movie) or film['file']!=o.movie.name or film['poses']!=camera['hash']
        or film['poses']!=digest(o.take/'camera.txt') or film['score']!=tracks['mix']
        or tracks['edition']!=camera['hash'] or camera['fps']!=FPS or tracks['fps']!=FPS
        or tracks['rate']!=48000 or tracks['channels']!=2 or film['frames']*2000!=tracks['samples']
        or film['cadence']!={'drop_frames':0,'dup_frames':0} or film['title_frames']!=CARD
        or [r['name'] for r in tracks['tracks']]!=['air','foley','music']
        or tracks['trial']!=o.trial or not o.trial and len(film['clips'])!=len(camera['shots'])):
        raise ValueError('Picture, cues or sound')
    shots=[]
    end=0
    for k,unit in enumerate(film['clips']):
        shot=camera['shots'][k]
        if (shot!=unit['source']['shot'] or shot['first']!=end or
            shot['stop']-shot['first']!=shot['frames']):raise ValueError('Cut changed')
        shots.append(dict(first=end,stop=shot['stop'],title=shot['title'],name=shot['name'],
                          negative=unit['media']['sha256']))
        end=shot['stop']
    if end!=film['camera_frames'] or end+CARD!=film['frames']:raise ValueError('Title position')
    shots.append(dict(first=end,stop=film['frames'],title='片尾',name='end',negative=film['card']))
    for row in tracks['tracks']:
        if row['sha256']!=digest(o.layers/row['file']):raise ValueError(row['file'])
    return dict(title=tracks['title'],edition=film['poses'],movie=o.movie.name,file_hash=film['sha256'],
                frames=film['frames'],shots=shots,tracks=tracks)


def timecode(f):
    sec,tick=divmod(f,24)
    minutes,second=divmod(sec,60)
    return f'{minutes:02d}:{second:02d}:{tick:02d}'


def guide(doc):
    lines=[doc['title']+'　·　南京大学鼓楼校区','',
       '将 '+doc['movie']+' 放在此工程旁。图像取自这份原片，声音另有三条内嵌立体声轨。',
       '素材管理器里的时间从第 1 帧开始。下表的 F 和时间码从影片第 0 帧开始，每秒 24 帧。',
       '两条画面轨交替放置，方便按镜头剪切和替换。片尾的淡出已写入画面。',
       '从下往上依次为环境、动作与配乐。按 H 禁用所选片段，Alt H 恢复。请另存新工程和输出文件。',
       '这些画面来自三维摄影机。需要改变视角或重新布光时，另取校园总装与相应的补拍工程。',
       '校园地理数据 © OpenStreetMap contributors · ODbL 1.0',
       'https://www.openstreetmap.org/copyright','','原片 SHA-256',doc['file_hash'],'']
    for i,r in enumerate(doc['shots'],1):
        lines.append(f'{i:02d}　F{r["first"]:04d}　{timecode(r["first"])}　{r["title"]}')
    return '\n'.join(lines)+'\n'


def layout(s,doc):
    win=bpy.context.window
    board=win.screen
    win.workspace.name='剪辑 · '+doc['title']
    area=max(board.areas,key=lambda a:a.width*a.height)
    area.type='SEQUENCE_EDITOR'
    space=area.spaces.active
    space.view_type='SEQUENCER_PREVIEW'
    space.display_mode='IMAGE'
    space.show_region_ui=False
    space.show_region_toolbar=False
    space.show_markers=True
    space.show_seconds=True
    for area2 in board.areas:
        if area2.type=='PROPERTIES':
            area2.type='TEXT_EDITOR'
            a=area2.spaces.active
            a.text=bpy.data.texts[TEXT]
            a.show_word_wrap=True
            a.show_line_numbers=False
            a.font_size=13
            a.top=0
    for r in area.regions:
        if r.type=='WINDOW':
            with bpy.context.temp_override(window=win,area=area,region=r):
                if bpy.ops.sequencer.view_all.poll():bpy.ops.sequencer.view_all()
    s.sync_mode='AUDIO_SYNC'


def create(o):
    if o.file.suffix!='.blend' or o.file.exists():raise ValueError(o.file)
    doc=catalogue(o)
    o.file.parent.mkdir(exist_ok=True,parents=True)
    if o.movie.absolute().parent!=o.file.absolute().parent:raise ValueError('Movie must sit next to blend')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name=doc['title']
    r=s.render
    r.fps=FPS
    r.fps_base=1
    r.resolution_x,r.resolution_y=SIZE
    r.resolution_percentage=100
    r.use_sequencer=True
    r.use_overwrite=False
    r.use_file_extension=True
    r.image_settings.file_format='FFMPEG'
    r.ffmpeg.format='MPEG4'
    r.ffmpeg.codec='H264'
    r.ffmpeg.audio_codec='AAC'
    r.ffmpeg.audio_mixrate=48000
    r.ffmpeg.audio_channels='STEREO'
    r.ffmpeg.audio_bitrate=256
    r.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
    r.filepath='//Recut/'+o.file.stem+'-'
    s.view_settings.view_transform='Standard'
    s.view_settings.look='None'
    s.sequencer_colorspace_settings.name='sRGB'
    s.frame_start=1
    s.frame_end=doc['frames']
    ed=s.sequence_editor_create()
    ed.use_cache_raw=False
    ed.use_cache_final=True
    bpy.data.texts.new(BOOK).write(json.dumps(doc,ensure_ascii=False,indent=1,allow_nan=False))
    note=bpy.data.texts.new(TEXT)
    note.write(guide(doc))
    note.cursor_set(0)
    for k,row in enumerate(doc['tracks']['tracks'],1):
        v=ed.strips.new_sound(row['title'],str((o.layers/row['file']).absolute()),k,1)
        if v.frame_duration!=s.frame_end or v.sound.samplerate!=48000 or v.sound.channels!='STEREO':
            raise ValueError(('Sound',k,v.frame_duration))
        v.sound.pack()
        v.sound.filepath='//Sound/'+row['file']
        v.sound.name=row['name']
        v.color_tag=['COLOR_04','COLOR_03','COLOR_06'][k-1]
        v.show_waveform=True
        v.select=False
        ed.channels[k].name=row['title']
    for k,row in enumerate(doc['shots']):
        name=f'{k+1:02d}  {row["title"]}'
        chan=4+k%2
        a,b=row['first'],row['stop']
        v=ed.strips.new_movie(name,str(o.movie.absolute()),chan,1,fit_method='ORIGINAL')
        if (v.frame_duration!=s.frame_end or v.fps!=FPS or
            (v.elements[0].orig_width,v.elements[0].orig_height)!=SIZE):
            raise ValueError(('Resolution or duration',k,v.frame_duration))
        v.frame_start=1
        v.frame_offset_start=a
        v.frame_offset_end=doc['frames']-b
        if v.frame_final_start!=a+1 or v.frame_final_end!=b+1:raise ValueError(('Placement',k))
        v.filepath='//'+o.movie.name
        v.color_tag='COLOR_02' if row['name']=='end' else ('COLOR_05' if chan==4 else 'COLOR_07')
        v.select=False
        v['code']=row['name']
        v['sha256']=row['negative']
        s.timeline_markers.new(name,frame=a+1)
    ed.channels[4].name='镜头 A'
    ed.channels[5].name='镜头 B'
    ed.active_strip=next(v for v in ed.strips if v.type=='MOVIE' and v.frame_final_start==1)
    s.frame_set(1)
    layout(s,doc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(o.file.absolute()),compress=True,relative_remap=False)
    print('Saved',o.file,o.file.stat().st_size,digest(o.file),flush=True)


def audit(o):
    o.out.mkdir(exist_ok=False,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(o.file.absolute()),load_ui=True)
    s=bpy.context.scene
    doc=json.loads(bpy.data.texts[BOOK].as_string())
    ed=s.sequence_editor
    if (len(ed.strips)!=len(doc['shots'])+3 or s.frame_end!=doc['frames'] or
        s.frame_start!=1 or s.render.fps!=FPS or s.render.fps_base!=1 or
        not s.render.use_sequencer or s.view_settings.view_transform!='Standard' or
        len(s.timeline_markers)!=len(doc['shots'])):raise ValueError('Timeline')
    movie=Path(bpy.path.abspath('//'+doc['movie']))
    if digest(movie)!=doc['file_hash']:raise ValueError('Wrong local movie')
    for k,row in enumerate(doc['tracks']['tracks'],1):
        strip,=[v for v in ed.strips if v.channel==k]
        if (strip.frame_final_start!=1 or strip.frame_final_end!=s.frame_end+1 or strip.volume!=1 or
            strip.type!='SOUND' or strip.mute or not strip.sound.packed_file or
            hashlib.sha256(strip.sound.packed_file.data).hexdigest()!=row['sha256']):
            raise ValueError(('Audio',k))
    r=s.render
    r.threads_mode='FIXED'
    r.threads=1
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=13
    ed.use_cache_final=False
    shots=sorted((v for v in ed.strips if v.type=='MOVIE'),key=lambda v:v.frame_final_start)
    last=-1
    for row,v in zip(doc['shots'],shots,strict=True):
        if (v.mute or v.filepath!='//'+doc['movie'] or v['code']!=row['name'] or
            v['sha256']!=row['negative'] or v.frame_final_start!=row['first']+1 or
            v.frame_final_end!=row['stop']+1 or v.frame_start!=1 or
            not any(m.frame==v.frame_final_start for m in s.timeline_markers)):
            raise ValueError(('Cut',row['name']))
        # Read the first and last frame of every camera plus the middle of the card.
        for f in sorted({row['first'],row['stop']-1} if row['name']!='end'
                       else {row['first'],row['first']+CARD//2,row['stop']-1}):
            if f<=last:raise ValueError('Out of order')
            r.filepath=str((o.out/f'F{f:04d}.png').absolute())
            s.frame_set(f+1)
            result=bpy.ops.render.render(write_still=True)
            if 'FINISHED' not in result:raise RuntimeError(result)
            last=f
    bpy.ops.sound.mixdown(filepath=str((o.out/'mix.wav').absolute()),
        container='WAV',codec='PCM',format='F32',accuracy=256)
    with (o.out/'checked.json').open('x',encoding='utf8') as f:
        json.dump(dict(timeline=doc,sha256=digest(o.file),frames=last+1,movie=movie.name,
            version=bpy.app.version_string,images=len(list(o.out.glob('F*.png')))),f,
            ensure_ascii=False,indent=1,allow_nan=False)
    print('Reopened',len(shots),'cuts,',s.frame_end,'frames,',len(ed.strips)-len(shots),'packed stereo buses')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    jobs=parser.add_subparsers(dest='job',required=True)
    make=jobs.add_parser('create')
    for k in ['file','movie','take','layers']:make.add_argument(k,type=Path)
    make.add_argument('--trial',action='store_true')
    check=jobs.add_parser('check')
    for k in ['file','out']:check.add_argument(k,type=Path)
    args=parser.parse_args()
    (create if args.job=='create' else audit)(args)
