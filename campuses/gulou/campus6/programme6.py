"""Assemble the Gulou cinema index from verified viewing copies and masters.

The small document uses relative MP4 links. A standalone edition may be
made from the small document and the four viewing copies, with packshow6.py.
"""
from pathlib import Path
import argparse,base64,hashlib,io,json,math,re,subprocess as sp,sys
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from screen6 import labels
from develop6 import digest,store

SET=Path(__file__).resolve().parent
PROGRAMME=[
    ('North','Gulou-North','北园初灯','北大楼南草坪',240,106,
     '从松梢下出发。两盏庭灯亮起，镜头循着爬山虎向上，停在红星与飞檐之间。'),
    ('Ride','Gulou-Lane','骑过中大路','汉口路 · 中大路',648,192,
     '穿过校门，跟一辆蓝色单车同速前行。听链条转动，抬头看树梢间的北大楼。'),
    ('Gulou','Gulou-Cinema','梧桐深处','鼓楼校区全片',5868,742,
     '从一片爬山虎开始，沿中大路走向旧楼、宿舍和运动场，穿过礼堂，再回到北园。'),
    ('Dusk','Gulou-Rain','雨歇','雨后的鼓楼校区',990,54,
     '汉口路的灯光映在水面上。沿教学楼的台阶往上走，暮色已经漫过了大屋顶。')]


def media(path,frames):
    doc=json.loads(path.with_suffix('.json').read_bytes())
    if (doc['frames']!=frames or doc['bytes']!=path.stat().st_size or doc['sha256']!=digest(path)
        or doc.get('file')!=path.name):raise ValueError(('Print',path))
    task=['ffprobe','-v','error','-show_streams','-show_chapters','-show_format','-of','json',path]
    m=json.loads(sp.check_output(task))
    v,a=m['streams'][:2]
    if (v['codec_name']!='h264' or int(v['nb_frames'])!=frames or v['avg_frame_rate']!='24/1'
        or int(v['start_pts']) or v['pix_fmt']!='yuv420p' or a['codec_name']!='aac'
        or a['channels']!=2 or int(a['sample_rate'])!=48000 or int(a['start_pts'])
        or abs(float(v['duration'])-frames/24)>.0001 or abs(float(a['duration'])-frames/24)>.0001
        or v['width']!=doc['video']['width'] or v['height']!=doc['video']['height']
        or any(v[k]!='bt709' for k in ['color_transfer','color_primaries','color_space'])):
        raise ValueError(('Rate, size or colour',path))
    chapters=[[round(24*float(part['start_time'])),part['tags']['title']] for part in m['chapters']]
    sizes=[v['width'],v['height']]
    signs=[]
    with path.open('rb') as f:
        for j in range(17):
            index=(doc['bytes']-64)*j//16
            f.seek(index)
            signs.append([index,base64.b64encode(f.read(64)).decode()])
    return doc,chapters,dict(file=path.name,size=sizes,bytes=doc['bytes'],digest=doc['sha256'],signs=signs)


def pictures(src,at):
    """First picture is the selected frame at the native ratio. Crop thumbnails only."""
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1',
        '-ss',f'{at/24:.9f}','-i',src,'-an','-map','0:v:0','-frames:v','1','-filter_threads','1',
        '-vf','scale=in_color_matrix=bt709:flags=lanczos+accurate_rnd,format=rgb24',
        '-threads','1','-f','image2pipe','-c:v','png','-'])
    def compress(pic):
        with io.BytesIO() as out:
            pic.save(out,format='WEBP',quality=91,method=5)
            return 'data:image/webp;base64,'+base64.b64encode(out.getvalue()).decode()
    with Image.open(io.BytesIO(raw)) as src:
        pic=src.convert('RGB')
        pic.thumbnail((1920,1440),Image.Resampling.LANCZOS)
        poster=compress(pic)
        pic.thumbnail((448,284),Image.Resampling.LANCZOS)
        small=compress(pic)
    return poster,small


def build(o):
    if (o.out.suffix!='.html' or o.out.exists() or o.out.with_suffix('.json').exists()):
        raise FileExistsError(o.out)
    films=[]
    catalogue=[]
    for title,master,name,place,n,mark,caption in PROGRAMME:
        new=title in ('Ride','North')
        if o.preview and title=='Ride':continue
        root=o.new if new else o.established
        if o.preview and title=='North':
            title='FlightMobile'
            master='FlightTime'
            name='初灯试映'
        native=root/(master+'.mp4')
        small=root/(title+'.mp4')
        a,cuts,print1=media(native,n)
        b,shots,print2=media(small,n)
        if b['master']!=a['sha256'] or cuts!=shots:raise ValueError('Mismatched titles')
        if n==240:
            if a['source']!=b['source'] or a['level']['packets']!=b['level']['packets']:
                raise ValueError('Camera or score')
            if a['source']['cue']!=103 or cuts:raise ValueError('Single shot')
            cuts=[[0,'南草坪'],[103,'庭灯'],[179,'红星']]
        elif (not cuts or cuts[0][0] or cuts[-1][0]!=a['camera_frames'] or b['poses']!=a['poses']
              or print1['size'][0]*27!=print1['size'][1]*64):
            raise ValueError(('Cross check chapters',title,cuts))
        if title=='Gulou':guide=labels(o.established/'Gulou-06-Guide.zh.srt',0,n)
        else:guide=[[at,min(at+70,cuts[i+1][0] if i+1<len(cuts) else n),part]
                    for i,(at,part) in enumerate(cuts) if part!='片尾']
        poster,icon=pictures(native,mark)
        common=dict(key=title,name=name,place=place,frames=n,mark=mark,
                    cuts=cuts,caption=caption,master=print1,copy=print2)
        catalogue.append(common)
        films.append(dict(**common,guide=guide,poster=poster,icon=icon))
        print(name,print1['size'],print2['size'],len(cuts),'cues',flush=True)
    template=(SET/'programme6.html').read_text(encoding='utf8')
    brand=re.search(r'<svg id="tower".*?</svg>',(SET/'screen6.html').read_text(encoding='utf8'),re.DOTALL)
    if not brand:raise ValueError('Gulou emblem')
    payload=json.dumps(films,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    text=template.replace('@@NORTH@@',brand.group()).replace('@@FILMS@@',payload)
    if text.count('<!--GULOU:SCREEN-->')!=1 or '@@' in text:raise ValueError('Template mismatch')
    with o.out.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
    for item in catalogue:
        for k in ['master','copy']:del item[k]['signs']
    store(o.out.with_suffix('.json'),dict(sha256=digest(o.out),size=o.out.stat().st_size,films=catalogue))
    print('Screen',o.out.name,o.out.stat().st_size,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['established','new','out']:p.add_argument(k,type=Path)
    p.add_argument('--preview',action='store_true',help='Three-title check with the preflight sequence')
    build(p.parse_args())
