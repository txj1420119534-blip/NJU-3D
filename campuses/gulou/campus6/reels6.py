"""Package the four 3D retakes beside an unchanged, independently checked base.

Use --sample to rehearse with just the small East and Road files. No .blend
is modified here. The four audits come from separate Blender reopen tests.
"""
import argparse,hashlib,json,zipfile
from pathlib import Path


def digest(source):
    if isinstance(source,bytes):
        return hashlib.sha256(source).hexdigest()
    with source.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def load(p):
    return json.loads(p.read_text(encoding='utf8'))


def table(data):
    return ''.join(f'{data[key]}  {key}\n' for key in sorted(data)).encode('utf8')


def original(path,root):
    """Check the zip itself and compare each of its 47 uncompressed files."""
    with zipfile.ZipFile(path) as z:
        seal=z.read('SHA256SUMS.txt')
        sums={s[66:]:s[:64] for s in seal.decode().splitlines()}
        if (len(sums)!=47 or len(z.infolist())!=48 or
                set(z.namelist())!=set(sums)|{'SHA256SUMS.txt'} or
                (root/'SHA256SUMS.txt').read_bytes()!=seal):
            raise ValueError('Check the original volume and extraction')
        for key,d in sums.items():
            p=root/key
            if (not p.resolve().is_relative_to(root.resolve()) or p.is_symlink() or
                p.stat().st_size!=z.getinfo(key).file_size or digest(p)!=d):
                raise ValueError(('Different extraction',key))
            with z.open(key) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=d:
                    raise ValueError(('Original member',key))
    sizes={key:(root/key).stat().st_size for key in sums
           if key.endswith('.blend') and key!='Gulou-Film.blend'}
    take=load(root/'数据/edit.json')
    if (len(sizes)!=11 or take['frames']!=5742 or len(take['shots'])!=52 or
        take['hash']!=sums['数据/camera.txt'] or take['fps']!=24):
        raise ValueError('Unexpected base libraries or edition')
    return take,sizes,sums


def check_live(m,take,h,e,c):
    if (m['frames']!=5742 or len(m['live'])!=52 or m['track']!=take['hash']
            or m['base']!=h['Gulou-Film.blend'] or m['court']!=c['garden']
            or m['packed_images']<38 or len(m['image_sha256'])!=m['packed_images']
            or m['arts']['faces']!=e['faces']
            or m['arts']['readings']!=e['readings']
            or set(m['rooms'])!={'bottle','office'} or not m['door_plates']):
        raise ValueError('Reopen the three-dimensional cut')
    for n,(a,b) in enumerate(zip(m['live'],take['shots']),1):
        local=1 if b['name'] in m['rooms'] else b['first']+1
        if (a['first']!=b['first']+1 or a['last']!=b['stop'] or a['shot']!=n or
                a['local']!=local or not a['camera'] or not a['scene']):
            raise ValueError(('Scene strip at',n))


def notes(edition,items,short):
    title='试装包 · 两个场景' if short else '可重渲的三维底片 · 四个场景'
    brief={
        'Live':"""Gulou-Live.blend    梧桐深处   1–5742
打开后，拖动时间线，按 F12 渲染所选帧。界面内附五十二镜的场次表。
用场景菜单切换校园、旧舍和办公室。可在建模工作区修改摄像机、网格及材质。
校史馆门额、拉贝故居院落、两处窗边布景和东大楼的内门都在这条时间线上。
主场景按剪辑逐帧补偿曝光。挪动片段时，需同步移动主场景的曝光关键帧。
""",
        'Road':"""Gulou-Road.blend    骑过中大路   1–576
七个机位，3840 × 1620。局部第 85–414 帧有骑行入镜的完整动作。
车轮、链节和脚踏单独建模。人物为虚构。""",
        'Court':"""Gulou-Court.blend   拉贝故居   1–90
与正片三维底片的第 1921–2010 帧同机位。老住宅实例已在此文件内隐藏。
旧图尺寸和位置含估算，入口、院墙和绿植可独立调整。""",
        'East':"""Gulou-East.blend    东大楼   1–180
取正片第 34、35 镜。两扇有字的内门可绕各自铰链转动。
只需要与基包的 east.blend 放在同一目录。门扇开合和用字为照片复原。"""}
    body='\n\n'.join(brief[k].strip() for k in items)
    return f"""南京大学鼓楼校区   /   第六稿    {title}

本包与 Gulou-06-Blender.zip 配合使用。先将基包解压到新目录，再把本包解压到同一处。
如有文件重名，停止并换一个空目录。不要覆盖自己的精修文件。
打开 .blend 前，确认它与 campus.blend 在同一级。保留原先的 11 个库和数据目录。
两份校验表分别为基包 SHA256SUMS.txt、本包 REELS-SHA256.txt。
基包 SHA-256  {edition}

{body}

使用 Blender 4.5.16 LTS。单位为米，24 帧每秒。含三维场景，不含混音、片尾或视频依赖。
用 Cycles 复拍，建议先降低采样和画幅。实渲会与正片的光照、动态模糊及颜色有差别。
基包的 Gulou-Film.blend 保留初版布景，适合核对。所有 .audit.json 均为重开记录。
© OpenStreetMap contributors   https://www.openstreetmap.org/copyright   ODbL 1.0
""".encode('utf8')


def release(o):
    target=o.out
    index=target.with_suffix('.json')
    if target.suffix!='.zip' or index.exists() or target.exists():raise FileExistsError(target)
    take,sizes,sums=original(o.base,o.library)
    lane=load(o.lane/'edit.json')
    items=['Road','East'] if o.sample else ['Live','Road','Court','East']
    audit={}
    contents={}
    for name in items:
        path=o.library/f'Gulou-{name}.blend'
        src=path.with_suffix('.audit.json')
        m=audit[name]=load(src)
        if (m.get('file_sha256',m.get('sha256'))!=digest(path) or m.get('file',path.name)!=path.name or
                m.get('bytes',path.stat().st_size)!=path.stat().st_size):
            raise ValueError(('Blend mismatch',path))
        if name!='East' and sizes!=m['libraries']:raise ValueError(('Linked libraries',name))
        contents[path.name]=path
        contents[src.name]=src
    r=audit['Road']
    if (r['timeline']!=digest(o.lane/'camera.txt') or r['timeline']!=lane['hash'] or
        r['frames']!=576 or r['switches']!=7 or r['rider']['components']!=121 or
        r['resolution']!=[3840,1620] or r['rider']['axles']['max_mm']>.1):
        raise ValueError('Riding action')
    e=audit['East']
    if (e['frames']!=180 or e['base']!=sums['east.blend'] or e['track']!=take['hash']
        or e['joints']!=2 or e['turn_mm']>.01):raise ValueError('Door hinges')
    if not o.sample:
        c=audit['Court']
        if c['frames']!=90 or c['camera_file']!=take['hash']:raise ValueError('Garden track')
        check_live(audit['Live'],take,sums,e,c)
    base=digest(o.base)
    contents['REELS.txt']=notes(base,items,o.sample)
    contents['REELS-BASE.txt']=table({k:sums[k] for k in sizes})
    hashes={k:digest(v) for k,v in contents.items()}
    contents['REELS-SHA256.txt']=table(hashes)
    if set(contents)&(set(sums)|{'SHA256SUMS.txt'}):raise ValueError('Overwrites original')
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_STORED) as z:
        for name,value in contents.items():
            if isinstance(value,Path):z.write(value,name)
            else:z.writestr(name,value)
    with zipfile.ZipFile(target) as z:
        if (len(z.infolist())!=len(contents) or set(z.namelist())!=set(contents)
                or z.read('REELS-SHA256.txt')!=table(hashes)):raise ValueError('Index')
        for name,d in hashes.items():
            with z.open(name) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=d:raise ValueError(name)
    record=dict(file=target.name,sha256=digest(target),bytes=target.stat().st_size,sample=o.sample,
                base=base,files=hashes,camera=take['hash'],road=lane['hash'],frames={k:audit[k]['frames'] for k in items})
    with index.open('x',encoding='utf8') as f:json.dump(record,f,indent=2,ensure_ascii=False)
    if load(index)!=record:raise ValueError('Check receipt')
    print(target,len(contents),record['bytes'],record['frames'],record['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','library','lane','out'):p.add_argument(k,type=Path)
    p.add_argument('--sample',action='store_true')
    release(p.parse_args())
