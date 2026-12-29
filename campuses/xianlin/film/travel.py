"""Conform a short, chronological cut directly from verified full-length footage.

Keep the same source frame rate, actual lenses and exact camera poses. A
range is a pair of start offset and duration in seconds within one shot.
The new edit can be passed back through cues.py, chapters.py and screen.py.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

SELECTION=[
    ('RailAbove',1,4),
    ('RailFly',1,3),
    ('JinDaWalk',1,4),
    ('Inscription',1.5,5),
    ('Gold2',1,3),
    ('AxisToLibrary',23,4),
    ('AxisToLibrary',68,4),
    ('AxisToLibrary',98,5),
    ('du_scroll',1,4),
    ('du_mahogany',.75,4),
    ('du_fins',.5,4),
    ('Teach_S1',.5,4),
    ('StairsToLecture',12,3.5),
    ('StairsToLecture',45,4.5),
    ('Athletics',0,3),
    ('Gym2025',.5,3.5),
    ('JingwenRise',1,3.5),
    ('Xingyun2025',.5,3.5),
    ('Life_Cheng',.5,3),
    ('Astro',1.5,4),
    ('XXH_Quay',.5,4),
    ('LotusBank',.5,4),
    ('Afterglow',6,6),
    ('FountainHigh',2.5,4),
    ('FountainShore',2,5),
    ('XianlinNight',4.5,4.5)
]


CHAPTERS = [
    ('RailAbove', '南京大学仙林校区 · 轨道与街道'),
    ('JinDaWalk', '金大路 · 南门题名石'),
    ('AxisToLibrary', '沿中轴进入杜厦图书馆'),
    ('du_scroll', '题壁、书架与临湖幕墙'),
    ('Teach_S1', '公共教学楼 · 从楼梯到教室'),
    ('Athletics', '田径场与方肇周体育馆'),
    ('JingwenRise', '敬文中心与星云楼'),
    ('Life_Cheng', '诚园与天文台'),
    ('XXH_Quay', '香雪海与藜照湖'),
    ('Afterglow', '湖边候暮'),
    ('FountainHigh', '水舞与灯光'),
    ('XianlinNight', '夜归仙林'),
]


def conform(edit,spec):
    frames=[]
    cuts=[]
    blocks=[]
    names={shot['name']:shot for shot in edit['cuts']}
    fps=int(edit['fps'])
    for i,(name,at,length) in enumerate(spec):
        if name=='Gym2025' and name not in names:
            name='GymVR'
        shot=names[name]
        src=shot['start']-1
        low=src+round(at*fps)
        high=low+round(length*fps)
        if (low<src or high<=low or high>shot['end'] or
                (blocks and blocks[-1][1]>low)):
            raise ValueError('Choose an ordered sequence within the edit at '+name)
        blocks.append((low,high))
        start=len(frames)+1
        for j,f in enumerate(edit['frames'][low:high],low):
            frames.append(dict(f,cut=i,source_frame=j+1,source_shot_seconds=(j-src)/fps))
        cuts.append(dict(start=start,end=len(frames),name=name,source_start=low+1,source_end=high))
    return dict(fps=fps,cuts=cuts,frames=frames),blocks


def entrance(edit):
    """Keep the whole approach, including the quiet turn inside the entrance."""
    key='AxisToLibrary'
    source=[c for c in edit['cuts'] if c['name']==key]
    if (edit['fps']!=24 or len(source)!=1 or
            source[0]['end']-source[0]['start']+1!=3600):
        raise ValueError('Use the single 150-second AxisToLibrary shot in the full tour')
    return conform(edit,[(key,0,150)])


def entrance_titles(cut,folder):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import chapters
    titles=json.loads(Path(__file__).with_name('titles.json').read_text(encoding='utf8'))
    names=[(key,label) for key,label in titles if key.partition('+')[0]=='AxisToLibrary']
    chapters.generate(cut,names,folder,comment='沿中轴进入杜厦图书馆 · 连续步行 150 秒')


def check_edit(movie,edit):
    raw=subprocess.check_output(['ffprobe','-hide_banner','-v','error',
        '-of','json','-select_streams','v:0','-show_streams',str(movie)])
    stream=json.loads(raw)['streams'][0]
    rate=str(edit['fps'])+'/1'
    if (stream['avg_frame_rate']!=rate or stream['r_frame_rate']!=rate
            or int(stream['nb_frames'])!=len(edit['frames'])):
        raise ValueError('Source footage and editorial timing disagree')
    return stream


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('edit',type=Path)
    p.add_argument('output',type=Path)
    selection=p.add_mutually_exclusive_group()
    selection.add_argument('--list',type=Path,help='JSON list of name, start, length rows')
    selection.add_argument('--axis',action='store_true',help='Extract the continuous 150 s walk instead')
    p.add_argument('--width',type=int,help='Optional smaller delivery width')
    p.add_argument('--crf',type=int,default=15)
    p.add_argument('--chapters', action='store_true', help='Write place names for the digest or walk')
    a=p.parse_args()
    if a.chapters and a.list:
        p.error('For a custom edit, pass its own chapter list to chapters.py')
    edit=json.loads(a.edit.read_text())
    spec=json.loads(a.list.read_text()) if a.list else SELECTION
    stream=check_edit(a.movie,edit)
    short,blocks=entrance(edit) if a.axis else conform(edit,spec)
    dest=a.output
    dest.mkdir(exist_ok=False,parents=True)
    fps=short['fps']
    path=dest/'digest.mp4'
    (dest/'digest.json').write_text(json.dumps(short,ensure_ascii=False,allow_nan=False))
    # Decode the long master once. Select before scaling and reset the
    # timestamps to the new exact frame numbers. No interpolation.
    filt="select='"+'+'.join(f'between(n,{start},{stop-1})' for start,stop in blocks)+"'"
    filt+=f',setpts=N/({fps}*TB)'
    if a.width:
        if a.width<=0 or a.width%2 or a.width>stream['width']:
            raise ValueError('Use an even width no larger than the source')
        filt+=f',scale={a.width}:-2:flags=lanczos+accurate_rnd'
    cmd=['ffmpeg','-hide_banner','-nostdin','-v','warning','-xerror','-n','-threads','2',
         '-i',str(a.movie),'-map','0:v:0','-map_chapters','-1','-map_metadata','-1',
         '-vf',filt,'-an','-c:v','libx264','-crf',str(a.crf),'-preset','slow',
         '-pix_fmt','yuv420p','-g',str(2*fps),'-fps_mode','cfr','-r',str(fps),
         '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
         '-threads','3','-movflags','+faststart',str(path)]
    subprocess.run(cmd,check=True)
    check_edit(path,short)
    if a.chapters and a.axis:
        entrance_titles(short,dest/'chapters')
    elif a.chapters:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        import chapters
        chapters.generate(short,CHAPTERS,dest/'chapters',comment='仙林选段 · 三维重建研究影像')
    print('Finished',len(short['frames'])/fps,'seconds with',len(blocks),'cuts')


if __name__=='__main__':
    main()
