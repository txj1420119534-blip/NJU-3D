"""Exercise an interrupted Cycles run without touching original shots."""
from pathlib import Path
import argparse
import json
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from continuation import manifest,prefix
from gallery import SETS,series,verify_source
from records import require,digest


def run(root):
    group='air'
    source,meta=verify_source(root)
    original=series(root,group,source)
    batch=SETS[group]
    expected=batch.names()
    require(len(original)==len(expected)==6,'expected complete air group')
    base=root/'cycles'/group
    with TemporaryDirectory() as work:
        dst=Path(work)
        part=dst/'cycles'/group
        rest=part/'take_02'
        rest.mkdir(parents=True)
        # Only read-only model inputs and rendered PNGs are linked.
        for name in ['blend/Suzhou.blend','site/campus.json']:
            (dst/name).parent.mkdir()
            (dst/name).symlink_to((root/name).resolve())
        rows=[a['capture'] for a in original]
        for folder,pictures in [(part,rows[:3]),(rest,rows[3:])]:
            with (folder/'renders.jsonl').open('x') as f:
                for row in pictures:
                    print(json.dumps(row),file=f)
                    name=row['view']+'.png'
                    # Copy small pictures for cross-filesystem /tmp.
                    with (folder/name).open('xb') as out:out.write((base/name).read_bytes())
        def rejects(fn):
            try:fn()
            except (ValueError,FileNotFoundError):return
            raise AssertionError('invalid continuation accepted')
        for fake in [[],rows,rows[1:],rows[:2]*2]:
            rejects(lambda:prefix(part,expected,fake))
        rejects(lambda:series(dst,group,source))
        require(series(dst,group,source,expected[:3])==original[:3],'valid subset')
        proof,_=manifest(dst,group,expected,rows[:3],rest.name)
        require(proof['project']==meta['project'] and proof['scene']==meta['scene'],'identity')
        for name in ('take_00','../air','/','take_02/..'):
            rejects(lambda:manifest(dst,group,expected,rows[:3],name))
        for i,key in enumerate(proof):
            p=part/f'test_{i}.json'
            with p.open('x') as out:json.dump(dict(proof,**{key:'changed'}),out)
            rejects(lambda:series(dst,group,source,trial=p))
        with (part/'continued.json').open('x') as out:json.dump(proof,out)
        got=series(dst,group,source)
        for k,v in enumerate(got):
            if k>=3:
                require(v.pop('resumed')==digest(part/'continued.json') and
                        v.pop('continuation')=='take_02','provenance')
            require(v==original[k],'changed original')
        print('same',len(got),'valid images, rejected',9+len(proof),'invalid batches')
    require(series(root,group,source)==original,'input changed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    run(**vars(p.parse_args()))
