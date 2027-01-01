"""Store a small addendum to a verified update without duplicating its chunks."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import extend
import export
import reopen
from installed import read,save,digest,check
from pack_views import write_entry


NAME='Suzhou-Screen.pyz'
BASE=export.OUTPUT


def ranges(path):
    # Each part includes its local file header. The central directory has
    # offsets and is normally different, so treat it as a final block.
    with ZipFile(path) as z:
        starts=sorted(e.header_offset for e in z.infolist())+[z.start_dir,path.stat().st_size]
        check(starts[0]==0 and starts[-1]<=extend.LIMIT,'extension layout')
    with path.open('rb') as f:
        for a,b in zip(starts,starts[1:]):
            block=f.read(b-a)
            check(0<len(block)==b-a,'missing block')
            yield a,sha256(block).digest(),block


def pack(old,new,out):
    positions={key:p for p,key,buf in ranges(old)}
    tail=bytearray()
    runs=[]
    for start,key,buf in ranges(new):
        if key in positions:part,i=0,positions[key]
        else:
            part,i=1,len(tail)
            tail.extend(buf)
        if runs and runs[-1][0]==part and runs[-1][1]+runs[-1][2]==i:
            runs[-1][2]+=len(buf)
        else:runs.append([part,i,len(buf)])
    recipe={'format':extend.FORMAT,'from':digest(old),'from_bytes':old.stat().st_size,
            'sha256':digest(new),'bytes':new.stat().st_size,'ranges':runs}
    with ZipFile(out,'x') as z,ZipFile(new) as program:
        check(program.read('__main__.py')==(HERE/'restore.py').read_bytes(),'restore code')
        write_entry(z,'__main__.py',(HERE/'extend.py').read_bytes())
        write_entry(z,'restore.py',program.read('__main__.py'))
        write_entry(z,'NOTICE.txt',program.read('NOTICE.txt'))
        write_entry(z,'recipe.json',json.dumps(recipe,separators=(',',':')).encode())
        write_entry(z,'tail.bin',tail)
    with extend.compose(out,old) as data:
        check(data.read()==new.read_bytes(),'full program recovery')
    return dict(reused=new.stat().st_size-len(tail),added=len(tail),runs=len(runs),
                previous=digest(old),joined=digest(new),program=digest(out),bytes=out.stat().st_size)


@contextmanager
def joined(folder,prior,scratch):
    doc=read(folder/'supplement.json')
    old,app=prior/BASE,folder/NAME
    check(digest(old)==doc['previous'] and digest(app)==doc['program'] and
          digest(folder/'export.json')==doc['export'],'recovery inputs')
    with TemporaryDirectory(dir=scratch,prefix='sz-joined-') as name:
        d=Path(name)
        subprocess.run([sys.executable,'-I','-B',app,'--previous',old,'--join',d/BASE],
                       check=True)
        check(digest(d/BASE)==doc['joined']==read(folder/'export.json')['patch'],'joined program')
        for item in ('export.json','manifest.json'):copyfile(folder/item,d/item)
        yield d


def build(site,delta,base,prior,out,scratch):
    old=read(prior/'export.json')
    check(digest(prior/BASE)==old['patch'] and digest(base)==old['base'],'prior export')
    out.mkdir()
    if not scratch:scratch=out
    with TemporaryDirectory(dir=scratch,prefix='sz-repack-') as name:
        latest=Path(name)/'packet'
        export.run(site,delta,base,latest,scratch,False)
        rec=read(latest/'export.json')
        changed={k for k,v in rec['content'].items() if v!=old['content'][k]}
        check(new_files(rec,old) and changed=={'Suzhou.glb','suzhou_bld_gym_01.glb','manifest.json'},
              ('changed assets',changed))
        for item in ('export.json','manifest.json'):copyfile(latest/item,out/item)
        log=pack(prior/BASE,latest/BASE,out/NAME)
        log.update(export=digest(out/'export.json'),changed=sorted(changed),
                   code={f.name:digest(f) for f in (Path(__file__),HERE/'extend.py')})
        save(out/'supplement.json',log)
        print('supplement',log,flush=True)
        with joined(out,prior,scratch) as test:
            check(digest(test/BASE)==digest(latest/BASE),'joined on disk')


def new_files(rec,old):
    return (set(rec['content'])==set(old['content']) and len(rec['content'])==80 and
            rec['changed']==dict(old['changed'],gym='suzhou_bld_gym_01.glb'))


def audit(site,delta,base,prior,out,scratch,packet,bpy,node,scope):
    with joined(packet,prior,scratch) as temp:
        reopen.audit(site,delta,base,temp,out,bpy,node,scope,scratch,None)
    check(read(out/'audit.json')['packet']==read(packet/'supplement.json')['joined'],'audit')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='job',required=True)
    for mode in ('build','audit'):
        cmd=sub.add_parser(mode)
        for k in ('site','delta','base','prior','out'):cmd.add_argument(k,type=Path)
        cmd.add_argument('--scratch',type=Path)
        if mode=='audit':
            cmd.add_argument('packet',type=Path)
            cmd.add_argument('--bpy',type=Path)
            cmd.add_argument('--node',type=Path)
            cmd.add_argument('--scope',choices=reopen.MODES,default='all')
    args=vars(cli.parse_args())
    (build if args.pop('job')=='build' else audit)(**args)
