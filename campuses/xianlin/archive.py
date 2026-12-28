"""Archive a curated Xianlin release. Reject absolute paths and shared cache trees.

Only stage approved materials in the release directory. The tool verifies hashes
while streaming and never deletes the directory, old archives or failed outputs.
The file-type test is not a licence check.
"""
import argparse
from hashlib import sha256
from pathlib import Path,PurePosixPath
from shutil import disk_usage
import zipfile
import json


TYPES = ('.blend','.txt','.md','.html','.csv','.pdf','.json','.png','.jpg','.webp','.mp4','.srt','.vtt')
DIGEST = 'SHA256SUMS.txt'
GEO = {'Xianlin.gpkg','Ground.tif','Xianlin.qgz'}
GIS_FILES = GEO | {'NOTICE.txt','GIS.md','check.json','Preview.png'}


def update(stream,dst=None):
    h=sha256()
    while block:=stream.read(4<<20):
        h.update(block)
        if dst is not None:
            dst.write(block)
    return h.hexdigest()


def file_hash(source):
    with source.open('rb') as f:
        return update(f)


def validate(name):
    path=PurePosixPath(name)
    if not path.parts or not path.name or name.startswith('/') or path.is_absolute() or '..' in path.parts:
        raise ValueError('Unsafe path '+name)
    if any(k in name for k in (':','\\','\r','\n','\0')) or any(p.startswith('.') for p in path.parts):
        raise ValueError('Invalid character '+name)
    if any(p.lower() in {'refs','reference','private','temp','tmp','__pycache__','build','cache','ref','inbox','frames'} for p in path.parts):
        raise ValueError('Reference, raw or temporary directory in release '+name)
    if path.suffix.lower() not in TYPES and path.name not in GEO:
        raise ValueError('Unexpected extension '+name)


def inspect_zip(result,folder=None):
    with zipfile.ZipFile(result,'r') as z:
        names=z.namelist()
        roots={PurePosixPath(n).parts[0] for n in names}
        if len(roots)!=1 or len(set(n.casefold() for n in names))!=len(names):
            raise ValueError('Expected exactly one root and no case collisions')
        prefix=next(iter(roots))+'/'
        checks=z.read(prefix+DIGEST).decode().splitlines()
        expected={}
        for row in checks:
            val,name=row.split('  ',1)
            validate(name)
            expected[prefix+name]=val
        if set(names)-{prefix+DIGEST}!=set(expected) or len(checks)!=len(expected):
            raise ValueError('Manifest differs from archive')
        if folder:
            folder.mkdir(exist_ok=False)
        for name in names:
            validate(name)
            if folder:
                dst=folder/name
                dst.parent.mkdir(parents=True,exist_ok=True)
                with dst.open('xb') as out,z.open(name) as src:
                    val=update(src,out)
            else:
                with z.open(name) as src:
                    val=update(src)
            if name!=prefix+DIGEST and val!=expected[name]:
                raise ValueError('SHA-256 mismatch '+name)
    return len(expected)


def create(root,target,*,gis=False):
    if target.is_relative_to(root):
        raise ValueError('Archive must be outside the input folder')
    if target.exists() or (root/DIGEST).exists():
        raise FileExistsError('Use a new release folder and archive name')
    ledger={}
    files=[]
    size=0
    for p in sorted(root.rglob('*')):
        if p.is_symlink():
            raise ValueError('No symlinks '+str(p))
        if p.is_file():
            name=p.relative_to(root).as_posix()
            validate(name)
            n=p.stat().st_size
            if not n:
                raise ValueError('Empty '+name)
            size+=n
            ledger[name]=file_hash(p)
            files.append(p)
    if len(set(n.casefold() for n in ledger))!=len(ledger):
        raise ValueError('Case collision')
    if gis:
        if set(ledger)!=GIS_FILES:
            raise ValueError('Expected only the reviewed GIS files: '+str(sorted(GIS_FILES)))
    elif any(p.name in GEO for p in files):
        raise ValueError('Use --gis with a separate spatial dataset directory')
    elif not any(p.suffix=='.blend' for p in files) or not any(p.name=='NOTICE.txt' for p in files):
        raise ValueError('Missing scene or attribution')
    if disk_usage(target.parent).free<size*1.012+1.2*(1<<30):
        raise RuntimeError('Insufficient headroom for archive')
    sums=root/DIGEST
    with sums.open('x',encoding='utf8',newline='\n') as fh:
        for n,h in ledger.items():
            fh.write(h+'  '+n+'\n')
    with zipfile.ZipFile(target,'x',allowZip64=True) as z:
        for p in [*files,sums]:
            method=zipfile.ZIP_DEFLATED if p.suffix in ('.html','.txt','.json','.csv','.md','.gpkg') else zipfile.ZIP_STORED
            z.write(p,p.relative_to(root.parent).as_posix(),compress_type=method)
    return size


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--gis',action='store_true',help='Pack just the seven files of the reviewed QGIS dataset')
    p.add_argument('--create',type=Path)
    p.add_argument('--extract',type=Path)
    q=p.parse_args()
    target=q.archive.resolve()
    if q.gis and not q.create:
        p.error('--gis requires --create')
    if q.create:
        create(q.create.resolve(),target,gis=q.gis)
    n=inspect_zip(target,q.extract)
    print(json.dumps(dict(archive=target.name,files=n,bytes=target.stat().st_size,sha256=file_hash(target))))
