"""Validate the restored files with Blender and the independent glTF tools.

Use a fresh process per Blender read. Read only one archive member into an
anonymous file at a time. The intermediate restored ZIP may live in scratch.
"""
from argparse import ArgumentParser,Namespace
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import restore
from installed import ROOT,check,digest,read,save,edition,exchange8

MODES=['individual','campus','all']
TOOLS=ROOT/'exchange'


def validate_input(site,delta,base,packet):
    receipt=read(packet/'export.json')
    check(receipt['base']==digest(base) and
          receipt['patch']==digest(packet/'Suzhou-Edition.pyz') and
          receipt['assembly']==read(delta/'assembly.json'),'package check')
    manifest=read(packet/'manifest.json')['entries']
    glbs={e['name']:e['sha256'] for e in manifest}
    check(len(manifest)==len(glbs)==77 and
          glbs=={k:v for k,v in receipt['content'].items() if k.endswith('.glb')},
          'GLB list')
    check(edition(site,delta)[-1]==receipt['assembly'],'model identity')
    return receipt


@contextmanager
def source(base,packet,expected,scratch,archive):
    if archive:
        with ZipFile(archive) as pack:
            check(set(pack.namelist())==set(expected) and len(pack.infolist())==len(expected),
                  'full archive')
        restore.output_check(archive,True,[dict(name=k,hash=v) for k,v in expected.items()])
        yield archive
        return
    with TemporaryDirectory(dir=scratch,prefix='sz-exchange-') as td:
        src=Path(td)/'Suzhou-Edition.zip'
        hashes=restore.restore(packet/'Suzhou-Edition.pyz',base,src,True)
        check(hashes==expected,'restored content')
        yield src


def blender(site,delta,src,out,scope):
    # This entry point is also usable directly on a restored ZIP. Member
    # SHA-256 values and topology are checked again inside exchange.verify.
    import verify
    data,streams,_,_=edition(site,delta)
    check(scope in MODES[:2] and verify.bpy.app.version[:3]==(4,5,16),'reader scope or version')
    with (exchange8.settings(site,use_bpy=True),
          patch.object(verify,'read_model',lambda model:(data,streams))):
        verify.main(Namespace(model=site,out=out,src=src,keys=['campus'] if scope=='campus'
                              else None,blend=False,relight=False))


def audit(site,delta,base,packet,out,bpy,node,scope,scratch,archive):
    check(bpy or node,'give --bpy path/to/python, --node path/to/node, or both')
    check(not out.exists() and not out.is_symlink(),'use new directory')
    receipt=validate_input(site,delta,base,packet)
    out.mkdir()
    if not scratch:scratch=out
    proofs={}
    with source(base,packet,receipt['content'],scratch,archive) as src:
        full_hash=digest(src)
        selected=[k for k in MODES[:2] if scope in ('all',k)]
        codes=[Path(__file__),HERE/'installed.py',HERE/'restore.py']
        if node:
            script=TOOLS/'khronos.js'
            uv=TOOLS/'uvcheck.py'
            codes.extend((script,uv))
            subprocess.run([node,'--max-old-space-size=8192',script,src,
                            out/'validator',scope],check=True)
            subprocess.run([sys.executable,'-I','-B',uv,src,out/'validator',out/'uv.json'],
                           check=True)
            proofs['validator']=digest(out/'validator/summary.json')
            proofs['uv']=digest(out/'uv.json')
        if bpy:
            codes.append(TOOLS/'verify.py')
            for part in selected:
                subprocess.run([bpy,'-I','-B','-u',Path(__file__),'reader',site,delta,src,
                                out/part,part],check=True)
                doc=read(out/part/'checks.json')
                files={k:v for k,v in receipt['content'].items()
                       if k.endswith('.glb') and (part=='campus')==(k=='Suzhou.glb')}
                check(len(doc['items'])==len(files) and
                      {x['filename']:x['sha256'] for x in doc['items']}==files and
                      all(x['max_world_error_bound']<.001 and not x['missing']
                          for x in doc['items']),'read back '+part)
                proofs[part]=digest(out/part/'checks.json')
        check(full_hash==digest(src) and validate_input(site,delta,base,packet)==receipt,
              'source changed during audit')
    doc=dict(scope=scope,archive=full_hash,restored=not archive,export=digest(packet/'export.json'),
             packet=receipt['patch'],base=receipt['base'],proofs=proofs,
             code={file.name:digest(file) for file in codes})
    save(out/'audit.json',doc)
    check(read(out/'audit.json')==doc,'audit check')
    print('audit',digest(out/'audit.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('audit')
    for key in ('site','delta','base','packet','out'):a.add_argument(key,type=Path)
    a.add_argument('--scope',choices=MODES,default='all')
    for k in ('bpy','node','scratch','archive'):a.add_argument('--'+k,type=Path)
    r=sub.add_parser('reader')
    for key in ('site','delta','src','out'):r.add_argument(key,type=Path)
    r.add_argument('scope',choices=MODES[:2])
    args=vars(cli.parse_args())
    (blender if args.pop('mode')=='reader' else audit)(**args)
