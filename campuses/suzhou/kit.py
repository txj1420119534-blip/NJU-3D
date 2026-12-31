"""Package only tracked school geometry sources, inputs, notices and exporters.

Read the chosen commit with git archive. An exercise only runs files that first
match the local commit byte for byte. It does not check out or change any ref.
"""
from argparse import ArgumentParser
import hashlib
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from rebuild import EXPECTED,digest,require,write_json,read_json,inspect

SCOPE='campuses/suzhou'
PREFIX='Suzhou-Rebuild/'
INCLUDE={'campus':{'.py','.json'},'porch':{'.py','.json'},'survey':{'.json','.csv','.py'},
         'exchange':{'.py'},'film':{'.cpp','.py'},'atlas':{'.py'}}
SINGLE={'rebuild.py','REBUILD.md','survey/NOTICE.txt'}


def git(*args):
    return subprocess.check_output(['git',*args],cwd=BASE.parents[1])


def select(name):
    p=Path(name)
    return name in SINGLE or (len(p.parts)==2 and p.suffix in INCLUDE.get(p.parts[0],()))


def inputs(revision):
    require(re.fullmatch('[a-f0-9]{40}',revision),'full revision required')
    require((BASE.parents[1]/SCOPE).resolve()==BASE,'source directory')
    branch=git('branch','--show-current').decode().strip()
    require(branch=='dev/suzhou/campus-01','use the Suzhou branch')
    git('merge-base','--is-ancestor',revision,'HEAD')
    paths=[]
    for line in git('ls-tree','-r','-z',revision,'--',SCOPE).decode().split('\0'):
        if not line:continue
        header,name=line.split('\t',1)
        mode,kind,_=header.split()
        require(name.startswith(SCOPE+'/'),name)
        rel=name[len(SCOPE)+1:]
        if select(rel):
            require(mode in ('100644','100755') and kind=='blob' and
                    re.fullmatch('[a-zA-Z0-9_./-]+',rel) and
                    all(c and not c.startswith('.') for c in rel.split('/')),rel)
            paths.append(name)
    files={}
    with ZipFile(BytesIO(git('archive','--format=zip',revision,'--',*paths))) as src:
        require(src.comment.decode('ascii')==revision,'source revision')
        for name in paths:
            rel=name[len(SCOPE)+1:]
            meta=src.getinfo(name)
            require(meta.file_size<8<<20,('unexpected source entry',name))
            data=src.read(name)
            data.decode('utf-8')
            require(rel not in files and b'\x00' not in data,rel)
            files[rel]=data
    require(SINGLE<=files.keys() and len(files)==len(set(k.casefold() for k in files)),'inventory')
    files['REVISION.txt']=(revision+'\nhttps://github.com/txj1420119534-blip/NJU-3D/tree/'+
                           revision+'/'+SCOPE+'\n').encode()
    files['SHA256SUMS']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n'
                                for k,v in sorted(files.items())).encode()
    return files


def pack(path,files):
    with ZipFile(path,'x') as archive:
        for key,data in sorted(files.items()):
            entry=ZipInfo(PREFIX+key,date_time=(2026,12,31,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            entry.compress_type=ZIP_DEFLATED
            archive.writestr(entry,data)


def verify(path,files,out=None):
    if out is not None:out.mkdir()
    with ZipFile(path,'r') as src:
        require(src.namelist()==[PREFIX+k for k in sorted(files)],'archive entries')
        for key,expected in files.items():
            meta=src.getinfo(PREFIX+key)
            require(meta.file_size==len(expected) and src.read(meta)==expected,
                    ('archive differs from commit',key))
            if out is not None:
                p=out/key
                p.parent.mkdir(exist_ok=True)
                with p.open('xb') as f:f.write(expected)
    return dict(sha256=digest(path),members=len(files),bytes=path.stat().st_size,
                data_bytes=sum(map(len,files.values())),source=files['REVISION.txt'].decode().splitlines()[0],
                manifest=hashlib.sha256(files['SHA256SUMS']).hexdigest())


def exercise(path,files,out):
    out.mkdir()
    with TemporaryDirectory(dir=out,prefix='trial-') as d:
        temp=Path(d).resolve()
        root=temp/'code'
        result=verify(path,files,root)
        def run(entry,args,label):
            command=[sys.executable,'-I','-B','-u',root/entry,*args]
            with (out/(label+'.log')).open('xb') as stream:
                proc=subprocess.run(command,cwd=temp,stdout=stream,stderr=subprocess.STDOUT)
            if proc.returncode:
                # Keep the diagnosis if an inner modelling step failed.
                for p in sorted((temp/'test/logs').glob('*.log')):
                    with (out/p.name).open('xb') as f:f.write(p.read_bytes())
                raise RuntimeError(('rebuild step',entry,label,proc.returncode))
        run('rebuild.py',['test'],'fresh')
        site=temp/'test/north8/site'
        check=inspect(site)
        run('rebuild.py',['test/north8/site','--check'],'inspect')
        require(read_json(out/'inspect.log')==check,'packed inspection')
        proof=read_json(temp/'test/rebuild.json')
        require(proof['entry']==digest(root/'rebuild.py') and
                [r['stage'] for r in proof['steps']]==list(EXPECTED) and
                all(r['origin']=='generated' and
                    (r['files']['mesh.bin'],r['files']['campus.json'])==EXPECTED[r['stage']]
                    for r in proof['steps']),'wrong assembly')
        geometry=temp/'test/geometry.json'
        require(proof['geometry']==digest(geometry) and
                read_json(geometry)['summary']==check['summary'],'mesh check')
        with (out/'geometry.json').open('xb') as f:f.write(geometry.read_bytes())
        require(digest(path)==result['sha256'],'source archive changed')
        result.update(reproduction=proof,assembly=check)
        write_json(out/'verified.json',result)
    print('reproduced',check['summary'],result['sha256'],flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--revision',help='Full ancestor commit, defaults to HEAD')
    parser.add_argument('--exercise',type=Path,help='Rebuild an existing archive under a new test directory')
    parser.add_argument('--check',action='store_true',help='Verify the archive against the commit')
    args=parser.parse_args()
    rev=args.revision or git('rev-parse','HEAD').decode().strip()
    files=inputs(rev)
    if args.exercise:
        exercise(args.archive,files,args.exercise)
    else:
        if not args.check:pack(args.archive,files)
        print(verify(args.archive,files))
