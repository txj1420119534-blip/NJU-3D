"""Insert a responsive active label. Identity of all scene bytes is required."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import mmap
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from high_pack import NAME,digest,read,require,write

WEB=HERE.parent/'web'
TITLE=b"  $('title').textContent=title;"
START=b'function setTitle(title){'
STYLE=b'</style>'


def once(m,tag):
    p=m.find(tag)
    require(p>=0 and m.find(tag,p+1)<0,'missing or repeated anchor')
    return p


def edit(blob):
    a,b,c=[once(blob,tag) for tag in (STYLE,START,TITLE)]
    require(a<blob.find(b'<script id="data"')<blob.find(b'<script id="buffer"')<b<c,
            'unexpected application')
    css=(WEB/'route_caption.css').read_bytes()
    js=(WEB/'route_caption.js').read_bytes()
    require(all(blob.find(s)<0 for s in (css,js)),'previous edit')
    return [(a,0,css),(b,0,js),(c,len(TITLE),b'  writeWalkTitle(title);')]


def patch(blob,out,changes,check):
    if not check:
        with out.open('xb') as f:
            start=0
            for pos,count,insert in changes:
                f.write(blob[start:pos])
                f.write(insert)
                start=pos+count
            f.write(blob[start:])
    with out.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as page:
        start=offset=0
        for pos,count,insert in changes:
            i=pos+offset
            require(page[start+offset:i]==blob[start:pos] and page[i:i+len(insert)]==insert,'difference')
            start=pos+count
            offset+=len(insert)-count
        require(page[start+offset:]==blob[start:] and len(page)==len(blob)+offset,'unexpected tail')
        return dict(viewer=sha256(page).hexdigest(),bytes=len(page),extra=offset,
                    parent=sha256(blob).hexdigest())


def build(parent,out,check=False):
    original=read(parent/'checked.json')
    require(original['indoor']==17 and original['outdoor']==360,'walk edition')
    if not check:out.mkdir()
    with (parent/NAME).open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as blob:
        stamp=patch(blob,out/NAME,edit(blob),check)
    require(original['viewer']==stamp['parent'],'different parent')
    stamp.update(files={p.name:digest(p) for p in (WEB/'route_caption.js',WEB/'route_caption.css',
                                                  Path(__file__))})
    doc=dict(original,caption=stamp,viewer=stamp['viewer'],bytes=stamp['bytes'])
    file=out/'checked.json'
    if not check:write(file,doc)
    require(read(file)==doc,'caption receipt')
    print(doc['viewer'],stamp['extra'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('parent','out'):cli.add_argument(k,type=Path)
    mx=cli.add_mutually_exclusive_group()
    mx.add_argument('--verify',action='store_true')
    mx.add_argument('--test',choices=['labels','walk'])
    a=cli.parse_args()
    if a.test:
        with TemporaryDirectory(dir=a.out.parent,prefix='title-') as tmp:
            folder=Path(tmp)/'walk'
            build(a.parent,folder)
            build(a.parent,folder,True)
            subprocess.run(['node',WEB/'route_titles.js',folder,a.out,a.test],check=True)
    else:build(a.parent,a.out,a.verify)
