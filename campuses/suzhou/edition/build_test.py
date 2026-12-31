"""Cross-read a real build, then try damaged copies in temporary storage."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build
from installed import MASTER,SCENE,check,digest,edition,read


def rejected(fn,fragment):
    try:
        fn()
    except ValueError as error:
        check(fragment in str(error),('unexpected refusal',str(error)))
    else:
        raise AssertionError('accepted '+fragment)


def test(site,delta,output,scratch):
    recipe=build.verify_source(site)
    log=output/'logs'
    receipt=read(output/'build.json')
    check(receipt['model']==MASTER and receipt['scene']==SCENE
          and receipt['recipe']==build.VERSION and receipt['script']==digest(HERE/'build.py')
          and list(receipt['stages'])==build.ORDER and
          digest(log/'solid.json')==recipe['fold']['solid'],'source or report')
    checked=0
    for key,entry in receipt['stages'].items():
        check(read(log/(key+'.json'))==entry and (log/(key+'.log')).stat().st_size
              and entry['files']==recipe[key]['files'],'report '+key)
        check((output/key).exists()==entry['retained'],'keep '+key)
        if entry['retained']:build.inspect(output/key,entry['files'],key)
        checked+=len(entry['files'])
    check(checked==81 and build.verify(site,delta)==receipt['assembly'],'overall result')
    rejected(lambda:build.build(site,output,None,None,False),'new output')
    rejected(lambda:build.build(site,output,output,None,True),'scratch or keep')
    with TemporaryDirectory(dir=scratch,prefix='sz-copy-') as td:
        bad=Path(td)
        expected=recipe['yong']['files']
        for name in expected:copyfile(delta/name,bad/name)
        check(edition(site,bad)[-1]==receipt['assembly'],'independent read')
        for name in expected:
            with (bad/name).open('r+b') as dst:dst.truncate(7)
            rejected(lambda:build.verify(site,bad),name)
            copyfile(delta/name,bad/name)
        with (bad/'mesh.bin').open('r+b') as dst:dst.write(b'!')
        rejected(lambda:edition(site,bad),'revision changed')
    check(build.verify(site,delta)==receipt['assembly'],'input unchanged')
    print('checked',checked,'entries and solid, refused',len(expected)+3,'negative controls')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('site','delta','output'):cli.add_argument(name,type=Path)
    cli.add_argument('--scratch',type=Path)
    test(**vars(cli.parse_args()))
