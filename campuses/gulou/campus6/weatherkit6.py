"""Archive two optional Blender companions and seven native PNG exposures.

Extract beside campus.blend. There are no replacement files in this kit.
The 11 existing libraries must exactly match the checked assembly.
"""
from pathlib import Path
import argparse,hashlib,sys,json,zipfile
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))

STUDIES={'gate':'汉口路的门灯','film_librarydoor':'图书馆','steps':'郑钢楼台阶',
         'hall':'大礼堂','museum':'校史博物馆','north':'北大楼'}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def edition(o):
    desk=o.library
    log=desk/'SHA256SUMS.txt'
    base={line[66:]:line[:64] for line in log.read_text().splitlines()}
    if len(base)!=47:raise ValueError('Unexpected library kit, use the finished 06 release')
    refs={}
    files={}
    info={}
    for key in ('Summer','Rain'):
        path=desk/('Gulou-'+key+'.blend')
        audit=path.with_suffix('.audit.json')
        act=read(audit)
        if act['file']!=path.name or act['file_sha256']!=sha(path) or act['bytes']!=path.stat().st_size:
            raise ValueError('File changed since Blender reopen')
        if len(act['libraries'])!=11 or 'campus.blend' not in act['libraries']:raise ValueError('Link count')
        if info and act['libraries']!=info['Summer']['libraries']:raise ValueError('Different libraries')
        files[path.name]=path
        files['Gulou-Weather/'+audit.name]=audit
        info[key]=act
    for dest,sz in info['Rain']['libraries'].items():
        if (Path(dest).name!=dest or dest not in base or (desk/dest).stat().st_size!=sz
                or sha(desk/dest)!=base[dest]):raise ValueError(('Changed link',dest))
        refs[dest]=base[dest]
    summer=info['Summer']
    rain=info['Rain']
    edit=read(o.take/'edit.json')
    sweep=read(o.take/'sweep.json')
    layer=read(o.garden/'summer.json')
    lights=read(o.lights/'source.json')
    if (summer['sha256']!=layer['layer'] or summer['placements']!=layer['objects']
            or summer['forms']!=layer['forms'] or not summer['full_campus']
            or not layer['full'] or not summer['full'] or summer['proof'] or summer['campus']!=rain['campus']
            or layer['source']!=lights['source'] or lights['source']!=rain['geometry']
            or lights['panes']!=sha(o.lights/'panes.bin') or lights['fixtures']!=sha(o.lights/'lamps.txt')
            or layer['layer']!=sha(o.garden/'survey.geo') or layer['planting']!=sha(o.garden/'trees.txt')
            or layer['index']!=sha(o.garden/'survey.parts.json')):raise ValueError('Scenes')
    digest=sha(o.take/'camera.txt')
    if (rain['shot_count']!=9 or rain['frames']!=864 or rain['trajectory']!=digest
            or edit['hash']!=digest or sweep['poses_sha256']!=digest or sweep['failures']
            or sweep['geometry_sha256']!=rain['geometry'] or edit['fps']!=24
            or sweep['measurements_sha256']!=sha(o.take/'rays.csv')):raise ValueError('Camera poses')
    for key in ('camera.txt','sweep.json','edit.json','rays.csv'):
        files['Gulou-Weather/evening/'+key]=o.take/key
    for key in ('lamps.txt','source.json'):files['Gulou-Weather/evening/'+key]=o.lights/key
    for key in ('summer.json','trees.txt'):files['Gulou-Weather/lawn/'+key]=o.garden/key
    if 'underlay' in layer:
        import bed6
        expected={k:len(row[1]) for k,row in bed6.verify(o.garden,layer).items()}
        if summer['underlay']!=expected:raise ValueError('Pavement change lost')
        files['Gulou-Weather/lawn/bed.bin']=o.garden/'bed.bin'
    camera=None
    def image(file,prefix):
        data=read(file.with_suffix('.json'))
        if (file.name!=data['file'] or file.stat().st_size!=data['bytes']
                or sha(file)!=data['sha256']):raise ValueError(file)
        with Image.open(file) as im:
            if im.mode!='RGB' or im.size!=(data['width'],data['height']) or im.format!='PNG':
                raise ValueError('Sensor')
            if hashlib.sha256(im.tobytes()).hexdigest()!=data['pixel_sha256']:raise ValueError(file)
        stem='Gulou-Weather/'+prefix
        files[stem+'.png']=file
        files[stem+'.json']=file.with_suffix('.json')
        return data
    cover=image(o.plate,'01-summer')
    if (cover['view'].split()[:8]!=layer['pose'].split()[:8] or cover['proof']
            or cover['width']<3840 or cover['passes']<16 or cover['lights']!=summer['light']
            or cover['scene']['inputs']!=sha(o.garden/'summer.json')
            or cover['scene']['source']!=rain['geometry']):raise ValueError('Summer plate')
    for n,key in enumerate(STUDIES,2):
        row=image(o.dusk/(key+'.png'),f'{n:02}-{key}')
        if (row['name']!=key or row['width']<1920 or row['samples']<10
                or row['source']['plan']!=lights or row['source']['scene']!=rain['geometry']):
            raise ValueError('Evening plate')
        same=(row['source']['renderer'],row['source']['cameras'],row['source']['views'])
        if camera and same!=camera:raise ValueError('Evening rig changed')
        camera=same
    listing='\n'.join(f'{n:02}-{k}.png    {t}' for n,(k,t) in enumerate(STUDIES.items(),2))
    intro=f"""南京大学鼓楼校区  /  第六稿    夏末与雨歇

先解压 Gulou-06-Blender.zip。把本包解到同一个目录。
Gulou-Rain.blend、Gulou-Summer.blend 与 campus.blend 应当并排放置。
若软件提示覆盖已有文件，请换一个空目录重新解压两个包。
还需要保留同目录的另外十个建筑与环境文件。它们列在 GULOU-WEATHER-BASE.txt 中。
无需执行任何内嵌脚本。适用 Blender 4.5.16 LTS，米制坐标。

Gulou-Summer.blend    北大楼南草坪。按 W47 的单目视角复拍。
前景草坪、纵坡、路缘、行人和树位仅供取景。行人是虚构的静态人物。
实景照片为 Johnson0323 摄于 2017 年 9 月。本包没有嵌入照片。
https://commons.wikimedia.org/wiki/File:The_zhongshan_building_in_nanjing_university.jpg

Gulou-Rain.blend      独立雨后镜头。第 1 至 864 帧，24 帧每秒。
灯具、窗光、反射和天空为情境设计。沿时间轴可切换九台摄影机。
默认使用 Cycles。电影摄影程序单独计算空气、反射和摄影色彩，
所以 Blender 复拍的亮度和最终剧照会有差别。两者的取景与模型基于同一空间。

Gulou-Weather 文件夹内是无损输出和参数记录。每幅均保留原始像素。
01-summer.png    北大楼夏末
{listing}

底图和衍生数据来自 © OpenStreetMap contributors
https://www.openstreetmap.org/copyright    ODbL 1.0
"""
    def listing_for(d):
        return ''.join(f'{d[k]}  {k}\n' for k in sorted(d)).encode()
    files['GULOU-WEATHER.txt']=intro.encode()
    files['GULOU-WEATHER-BASE.txt']=listing_for(refs)
    hashes={k:sha(p) if isinstance(p,Path) else hashlib.sha256(p).hexdigest() for k,p in files.items()}
    files['GULOU-WEATHER-SHA256.txt']=listing_for(hashes)
    if (set(files)&set(base) or any(Path(k).is_absolute() or '..' in Path(k).parts for k in files)
            or o.out.suffix!='.zip' or o.out.with_suffix('.json').exists()):raise ValueError('Archive path')
    with zipfile.ZipFile(o.out,'x',compression=zipfile.ZIP_STORED) as dst:
        for name,value in files.items():
            if isinstance(value,Path):dst.write(value,name)
            else:dst.writestr(name,value)
    with zipfile.ZipFile(o.out) as src:
        if set(src.namelist())!=set(files) or len(src.infolist())!=len(files):raise ValueError('Contents')
        for key,d in hashes.items():
            with src.open(key) as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=d:raise ValueError(key)
        if src.read('GULOU-WEATHER-SHA256.txt')!=listing_for(hashes):raise ValueError('Digest table')
    summary=dict(file=o.out.name,bytes=o.out.stat().st_size,sha256=sha(o.out),base=sha(log),
                 members=len(files),lights=rain['lights'],campus_objects=rain['campus'],frames=rain['frames'],
                 lawn_instances=summer['placements'],linked=refs,geometry=rain['geometry'],files=hashes)
    with o.out.with_suffix('.json').open('x') as f:json.dump(summary,f,indent=2)
    print(o.out,summary['bytes'],summary['members'],summary['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('library','garden','plate','lights','dusk','take','out'):p.add_argument(k,type=Path)
    edition(p.parse_args())
