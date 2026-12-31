"""Recover the individual GLBs and audit each member of a Suzhou export."""
from contextlib import nullcontext
from hashlib import file_digest,sha256
from pathlib import Path
from zipfile import ZipFile
import argparse,json,re


def extract(src,out,metadata_only=False):
    with ZipFile(src,'r') as archive:
        wanted={'NOTICE.txt','manifest.json','catalog.json'}
        names=archive.namelist()
        if len(set(names))!=len(names):raise ValueError('duplicate member')
        index=json.loads(archive.read('manifest.json'))
        hashes={}
        for row in index['entries']:
            name=row['name']
            if not re.fullmatch(r'(Suzhou|suzhou_[a-z0-9_]+)\.glb',name) or name in hashes:
                raise ValueError(('invalid member',name))
            if row['bytes']!=archive.getinfo(name).file_size:raise ValueError(('size',name))
            hashes[name]=row['sha256']
        if 'catalog.json' not in names:wanted.remove('catalog.json')
        if set(names)!=(wanted|hashes.keys()):raise ValueError('unexpected archive content')
        out.mkdir(exist_ok=False,parents=True)
        total=0
        written=0
        for name in names:
            dest=out/name
            digest=sha256()
            save=not metadata_only or name in wanted
            with archive.open(name) as f, (dest.open('xb') if save else nullcontext()) as g:
                while block:=f.read(1024*1024):
                    total+=len(block)
                    digest.update(block)
                    if save:g.write(block)
            if name in hashes and digest.hexdigest()!=hashes[name]:
                raise ValueError(('manifest SHA-256',name))
            if save:
                with dest.open('rb') as f:
                    if file_digest(f,'sha256').digest()!=digest.digest():raise ValueError(('readback',name))
                written+=1
        print('verified',len(names),'files,',len(hashes),'GLBs,',total,'bytes, recovered',written)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('archive',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--metadata-only',action='store_true',
                    help='Verify every GLB inside the ZIP, extract only metadata and notice')
    args=ap.parse_args()
    extract(args.archive,args.out,args.metadata_only)
