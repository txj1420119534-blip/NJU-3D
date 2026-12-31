"""Replay each verified journey through the actual planner UI classes in Node."""
from argparse import ArgumentParser
import mmap
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from level_pack import WEB,require,digest,load,write,info,scene,EDITION
from level import code,assemble,original


def replay(site,links,routes,proof,viewer,out,base):
    verified=load(proof/'verified.json')
    require(verified['record']['code']==code() and verified['record']['source']==digest(routes)
            and verified['record']['contacts']==digest(links/'contacts.bin'),'input mismatch')
    require(digest(viewer)==base,'base mismatch')
    data=load(routes)
    original_data=original(site,links)
    graph=assemble(original_data,data['origin'],data['edges'])
    screened=info(graph,verified)
    folder=next(p.parent for p in sorted(proof.glob('matrix_??/scan.json'))
                if digest(p.parent/'report.json')==verified['matrix']['replay'])
    require(graph==load(folder/'paths.json') and digest(folder/'paths.json')==verified['matrix']['graph'],
            'different model')
    with viewer.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as html:
        meta=scene(html,original_data[0])
    source=lambda names:'\n'.join((WEB/(key+'.js')).read_text() for key in names.split())
    base_code=source('reflection draw walk path test_stream')
    classes=source('levelwalk floorplan links levelui guide bearing levelguide')
    harness=(HERE/'level_controls.js').read_text().replace('/* INSERT_CLASSES */',classes)
    steps=verified['matrix']['stride_count']
    with TemporaryDirectory(dir=out.parent) as temp:
        folder2=Path(temp)
        script=folder2/'validate.cjs'
        # Keep process.argv identical to the existing stdin test stream.
        script.write_text('process.argv.splice(1,1);\n'+base_code+'\n'+harness)
        plan=folder2/'plan.json'
        write(plan,dict(base=base,proof=digest(proof/'verified.json'),screened=screened,
                        review=load(folder/'report.json'),viewer={k:meta[k] for k in
                            ('map','marks','guide','cameras','indoor','cutmap')}))
        require(not out.exists(),'new report required')
        with (links/'contacts.bin').open('rb') as stream:
            subprocess.run(['node','--max-old-space-size=1800',script,plan,out],
                           check=True,stdin=stream)
        result=load(out)
        require(result['strides']==steps and result['count']==len(screened['rows'])
                and result['screened']==digest(proof/'verified.json')
                and result['graph']==verified['matrix']['graph'] and result['viewer']==base,
                'different UI run')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('site','links','routes','proof','viewer','out'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--base',default=EDITION)
    replay(**vars(cli.parse_args()))
