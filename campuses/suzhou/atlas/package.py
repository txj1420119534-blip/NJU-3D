"""Make a self-contained ZIP and re-read every member with CRC and SHA-256."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_STORED

from PIL import Image

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(HERE))
from records import digest,require,read
from stops import entries


def source(item):
    return io.BytesIO(item) if isinstance(item,bytes) else item.open('rb')


def checksum(item):
    with source(item) as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def safe(key):
    require(re.fullmatch(r'[a-zA-Z0-9_./-]+',key) and
            all(v and not v.startswith('.') for v in key.split('/')),key)
    return key


def archive(items,output):
    """Use only manifest-listed files. Payloads can be streamed above 2 GiB."""
    require(output.suffix=='.zip',output)
    prefix=safe(output.stem)+'/'
    require(len(set(k.casefold() for k in items))==len(items),'duplicate filename')
    checks={safe(k):checksum(v) for k,v in sorted(items.items())}
    table=''.join(v+'  '+k+'\n' for k,v in checks.items()).encode()
    if isinstance(items,Edition):
        require(table==(items.root/'SHA256SUMS').read_bytes(),'stale manifest')
    keys=list(checks)+['SHA256SUMS']
    checks['SHA256SUMS']=checksum(table)
    with ZipFile(output,'x',allowZip64=True) as z:
        for k in keys:
            file=items[k] if k!='SHA256SUMS' else table
            info=ZipInfo(prefix+k,date_time=(2026,12,30,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            info.file_size=len(file) if isinstance(file,bytes) else file.stat().st_size
            info.compress_type=(ZIP_STORED if Path(k).suffix.lower() in
                                ['.jpg','.mp4','.zip','.png','.blend'] else ZIP_DEFLATED)
            with source(file) as src,z.open(info,'w',force_zip64=info.file_size>=2**30) as dst:
                shutil.copyfileobj(src,dst,1024*1024)
    total=0
    with ZipFile(output) as z:
        require(z.namelist()==[prefix+k for k in keys],'archive inventory')
        for k in keys:
            with z.open(prefix+k) as src:
                require(hashlib.file_digest(src,'sha256').hexdigest()==checks[k],k)
            total+=z.getinfo(prefix+k).file_size
    report=dict(name=output.name,members=len(keys),verified=len(checks),bytes=output.stat().st_size,
                expanded_bytes=total,sha256=digest(output),table_sha256=checks['SHA256SUMS'])
    with output.with_suffix('.zip.json').open('x') as f:
        print(json.dumps(report,indent=2),file=f)
    print(report)


class Edition(dict):
    def __init__(self,root):
        super().__init__()
        self.root=root
        m=read(root/'edition.json')
        require(m['edition'] in ['visit','full'] and m['marks']==59 and m['assets']==76,'not a complete edition')
        for line in (root/'SHA256SUMS').read_text().splitlines():
            sha,key=line.split('  ',1)
            p=root/safe(key)
            require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),key)
            require(re.fullmatch('[a-f0-9]{64}',sha) and key not in self,key)
            self[key]=p
        require(set(self)|{'SHA256SUMS'}=={k.relative_to(root).as_posix()
                for k in root.rglob('*') if not k.is_dir()},'unlisted files')
        require(all(k in self for k in ['index.html','Suzhou.html','Suzhou.mp4','proof/final-guide.json']),
                'missing viewer or report')
        if m['edition']=='full':
            require(all(k in self for k in ['Blender/Suzhou.blend','GLB/Suzhou.glb','Suzhou-Source.zip']),
                    'incomplete project archive')


def views(root):
    model=root/'site/campus.json'
    run=read(root/'stills/run.json')
    rows=list(entries(read(model)))
    require(len(rows)==59 and [p['camera'] for p in rows]==run['frames'] and
            run['source_sha256']==digest(model),'render/scene mismatch')
    positions=root/'starts/positions.csv'
    with positions.open() as f:
        table=list(csv.DictReader(f))
    require(table==[{k:str(v) for k,v in p.items()} for p in rows],'outdated positions')
    items={'positions.csv':positions,'NOTICE.txt':BASE/'survey/NOTICE.txt','run.json':root/'stills/run.json'}
    for key in run['frames']:
        path=root/'stills'/(key+'.jpg')
        with Image.open(path) as im:
            require(im.size==(run['width'],run['height'])==(1280,720) and im.format=='JPEG',key)
            im.load()
        items['views/'+key+'.jpg']=path
    for i in range(1,5):
        name='starts-'+str(i)+'.jpg'
        items[name]=root/'starts'/name
    items['README.txt']=('南京大学苏州校区　01 / 59 处站位\n\n'
        '从 starts-1.jpg 至 starts-4.jpg 按校图编号查找，再打开 views 中的同名 At 机位。\n'
        '这些是三维模型渲染。校园底图和现场照片只用于比对。\n'
        'positions.csv 列出眼位、脚下网格、格网方位、校图标点与定位依据。\n'
        'X 东，Y 北，Z 上，单位为米，南雍楼北门门槛取零。地面加 1.63 m 得视点高程。\n'
        'At14 保留中庭草坪视角，两点带路改走北侧铺装。图内定位和通行不可用于实地导航。\n'
        'run.json 的原始像素哈希在 JPEG 编码前计算，成品文件哈希见 SHA256SUMS。\n'
        '请连同 NOTICE.txt 保留资料来源和许可。\n').encode()
    return items


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--views',action='store_true')
    args=p.parse_args()
    archive(views(args.source) if args.views else Edition(args.source),args.output)
