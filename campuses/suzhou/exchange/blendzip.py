"""Collect only re-opened, matched Blender files. Never crawl the build tree."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_STORED
import shutil

NOTICE=Path(__file__).resolve().parents[1]/'survey'/'NOTICE.txt'
INFO="""南京大学苏州校区 · 第一轮整校和分栋
建议使用 Blender 4.5.16 LTS，按原结构解压。进入 Suzhou.blend，选摄像机视图后播放时间轴。
整校摄影机 Suzhou_Walk 和固定相机在 90_views。渲染为 Cycles，先从小分辨率单帧开始。
整校原点取南雍楼北门，米制 X 格网东，Y 格网北，Z 相对上。
分栋文件用局部轴。在 catalog.json 的 bundles 中按 id 查文件名、map_id、title 及 anchor。
移到整校坐标时对单体根对象设置 XYZ 平移和绕 Z 的弧度值，勿重复变换子对象。
整校已含这些建筑。alternate_of 标记的单栋与列出的组团重复，二者选其一。
相机、标高、部分平面和室内为模型推定。外部参照与许可见 NOTICE.txt 及苏州源码说明。
本包不含实景原片。独立分发时保留署名、来源和对照说明。
https://github.com/txj1420119534-blip/NJU-3D/tree/dev/suzhou/campus-01/campuses/suzhou
"""


def hashes(file):
    return hashlib.file_digest(file,'sha256').hexdigest()


def inspect(root,combined,parts):
    tests=[json.loads((d/'checks.json').read_text()) for d in (combined,parts)]
    if tests[0]['blender']!=tests[1]['blender']:
        raise ValueError('different Blender versions')
    records=[a for batch in tests for a in batch['items']]
    catalog=json.loads((root/'catalog.json').read_text())
    expected={'Suzhou.blend',*(v['id']+'.blend' for v in catalog['bundles'].values())}
    if (len(records)!=len(expected) or len(expected)!=77 or
            {a['filename'] for a in records}!=expected or
            len(tests[0]['items'])!=1 or records[0]['filename']!='Suzhou.blend'):
        raise ValueError('incomplete or duplicate assembly')
    if not records[0]['motion'] or not records[0]['framing']:
        raise ValueError('camera checks missing')
    entries=[]
    for record in records:
        name=record['filename']
        path=root/name
        if path.name!=name or path.is_symlink():
            raise ValueError(('unexpected path',name))
        with path.open('rb') as f:
            if record['missing'] or hashes(f)!=record['sha256']:
                raise ValueError(('stale or external references',name))
        entries.append(dict(name=name,bytes=path.stat().st_size,**{
            k:record[k] for k in ('sha256','instances','meshes','materials','triangles',
                                   'interior_lights','max_world_error_bound')}))
    return dict(blender=tests[0]['blender'],entries=entries,unit=catalog['unit'],
                fixed=records[0]['framing'],animation=records[0]['motion'],counts=catalog['counts'])


def package(root,combined,parts,out):
    manifest=inspect(root,combined,parts)
    docs={'catalog.json':(root/'catalog.json').read_bytes(),
          'manifest.json':json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8'),
          'README.txt':INFO.encode('utf-8'),'NOTICE.txt':NOTICE.read_bytes()}
    sums={v['name']:v['sha256'] for v in manifest['entries']}
    sums.update({n:hashlib.sha256(s).hexdigest() for n,s in docs.items()})
    index=''.join(v+'  '+n+'\n' for n,v in sorted(sums.items())).encode('utf-8')
    docs['SHA256SUMS']=index
    sums['SHA256SUMS']=hashlib.sha256(index).hexdigest()
    # The original Blender files are already zstd compressed. Store their
    # exact bytes and only deflate text, with deterministic ZIP timestamps.
    with ZipFile(out,'x') as archive:
        for a in manifest['entries']:
            name=a['name']
            info=ZipInfo(name)
            info.compress_type=ZIP_STORED
            with (root/name).open('rb') as f,archive.open(info,'w') as dst:
                shutil.copyfileobj(f,dst,1024*1024)
        for name,payload in docs.items():
            archive.writestr(ZipInfo(name),payload,compress_type=ZIP_DEFLATED)
    with ZipFile(out) as archive:
        if sorted(archive.namelist())!=sorted(sums):
            raise ValueError('archive members')
        for name,digest in sums.items():
            with archive.open(name) as f:
                if hashes(f)!=digest:raise ValueError(('archive read-back',name))
    with out.open('rb') as f:
        print(out,hashes(f),out.stat().st_size,'bytes',len(sums),'verified members')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for field in ('input','campus_checks','asset_checks','output'):
        ap.add_argument(field,type=Path)
    args=ap.parse_args()
    package(args.input,args.campus_checks,args.asset_checks,args.output)
