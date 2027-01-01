"""Re-shoot chapter 48 on an isolated N8 copy, holding every other part fixed."""
from argparse import ArgumentParser,Namespace
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import veil_fix as fix
import veil_track as track
import movie
import frame
from veil_track import require,panels,read_model,read,digest,jsonfile,WIDTH,HEIGHT,FRAMES,FIRST,LAST

BASE='21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53'
SCENE='b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9'


def amend(site,tmp):
    require(digest(site/'mesh.bin')==BASE and digest(site/'campus.json')==SCENE,'N8 site')
    d,get=read_model(site)
    row,checks=fix.build(d,get)
    part=next(p for p in d['parts'] if p['key']==fix.KEY)
    tmp.mkdir()
    for name in ('mesh.bin','campus.json'):copyfile(site/name,tmp/name)
    with (tmp/'mesh.bin').open('r+b') as stream:
        stream.seek(part['offset'])
        stream.write(memoryview(row[0]))
    current,fetch=read_model(tmp)
    require(d==current and digest(tmp/'campus.json')==SCENE,'camera or material')
    for p in current['parts']:
        reference=row if p['key']==fix.KEY else get(p)
        require(all(np.array_equal(a,b) for a,b in zip(reference,fetch(p),strict=True)),p['key'])
    return dict(geometry=checks,mesh=digest(tmp/'mesh.bin'),base=BASE,scene=SCENE)


def compare(site,sample,reshoot,out,scratch,tool,threads):
    require(not out.exists() and not out.is_symlink(),'new folder')
    out.mkdir()
    before=out/'before.json'
    after=out/'after.json'
    track.trace(site,sample,before)
    run=read(sample/'run.json')
    require(run['spp']==4 and run['motion'] and run['crf']==17 and
            [run[k] for k in ('sun','ambient','exposure')]==[1.,1.,1.],'same settings')
    with TemporaryDirectory(dir=scratch or out,prefix='sz-veil-') as name:
        tmp=Path(name)/'site'
        report=amend(site,tmp)
        shot=out/'shot' if reshoot is None else reshoot
        if not reshoot:
            args=Namespace(tool=tool,model=tmp,width=WIDTH,samples=run['spp'],threads=threads,
                           crf=run['crf'],preview_jpeg=True)
            movie.render(args,Path(frame.__file__),shot,FIRST,LAST)
            jsonfile(shot/'verified.json',movie.verify(shot/'shot.mp4',FRAMES,WIDTH,HEIGHT))
        require(read(shot/'run.json')|{'threads':None,'rgb24_sha256':None}==
                run|{'threads':None,'rgb24_sha256':None},'render settings')
        for file in ('camera.txt','layout.txt'):
            require(digest(sample/file)==digest(shot/file),file)
        track.trace(tmp,shot,after)
        initial,final=read(before),read(after)
        require(initial['model']==BASE and final['model']==report['mesh'] and
                initial['shot']['sha256']!=final['shot']['sha256'] and
                initial['luma']!=final['luma'] and initial['field']==final['field'] and
                initial['drift']==final['drift'],'comparison')
        report.update(before=digest(before),after=digest(after),renderer=digest(tool),
                      code={Path(p).name:digest(Path(p)) for p in
                            (frame.__file__,movie.__file__,fix.__file__,track.__file__,__file__)})
    require(digest(site/'mesh.bin')==BASE and digest(site/'campus.json')==SCENE,'input changed')
    jsonfile(out/'study.json',report)
    require(read(out/'study.json')==report,'readback')
    print('accepted',report['mesh'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','sample','tool','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--scratch',type=Path)
    cli.add_argument('--reshoot',type=Path,help='read an existing revised take')
    cli.add_argument('-j','--threads',type=int,choices=range(1,33),default=2)
    compare(**vars(cli.parse_args()))
