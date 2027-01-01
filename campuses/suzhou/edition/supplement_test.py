"""Test exact byte recovery, isolated CLI launch and failures on copies."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from installed import check,digest
import supplement as addon
import extend


def packet(path,key):
    with ZipFile(path,'x') as z:
        for name,source in (('__main__.py',(HERE/'restore.py').read_bytes()),
                            ('NOTICE.txt',b'test'),('a',bytes(range(256))*9),
                            ('b',key),('c',bytes(range(179)))):
            addon.write_entry(z,name,source)


def reject(func,kind=ValueError):
    try:func()
    except kind:return
    raise AssertionError('invalid input passed')


def test(scratch):
    with TemporaryDirectory(dir=scratch,prefix='sz-check-') as tmp:
        root=Path(tmp)
        before=root/addon.BASE
        after=root/'New.pyz'
        out=root/'Result.pyz'
        packet(before,b'south')
        packet(after,b'south and west')
        app=root/addon.NAME
        report=addon.pack(before,after,app)
        check(report['reused']>report['added']>0 and report['runs']>=4,'disjoint pieces')
        reject(lambda:addon.pack(before,after,app),FileExistsError)
        reject(lambda:extend.compose(app,after))
        reject(lambda:extend.compose(app,root/'absent'))
        cmd=[sys.executable,'-I','-B',app,'--join',out]
        subprocess.run(cmd,check=True,cwd=tmp)
        verified=digest(out)
        check(verified==digest(after),'CLI bytes')
        check(subprocess.run(cmd,cwd=tmp,stderr=subprocess.DEVNULL).returncode!=0 and
              digest(out)==verified,'overwrite')
        damaged=root/'partial.pyz'
        with ZipFile(app) as r,ZipFile(damaged,'x') as z:
            for name in r.namelist():
                buf=r.read(name)
                addon.write_entry(z,name,buf[:-1] if name=='tail.bin' else buf)
        reject(lambda:extend.compose(damaged,before))
        check(digest(after)==verified and digest(before)==report['previous'],'inputs')
        print('verified extension, five refusals',report,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--scratch',type=Path)
    test(**vars(cli.parse_args()))
