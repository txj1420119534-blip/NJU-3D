"""Can the sandbox walker retrace both directions of every walking take?"""
import argparse,json,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE.parent/'web'))
from pack import BASE,pack_assets,terse


def checks(data,keys=None):
    groups=[]
    for scene in data['meta']['chapters']:
        k=scene['key']
        if scene['kind']!='步行' or (keys and k not in keys):continue
        route=data['route'][scene['first']-1:scene['last']]
        poses=[[round(x,5) for x in row['eye']] for row in route]
        # The camera glides above the step nosings while the avatar rises
        # one step at a time. Keep the height test tighter on even ground.
        steps=k in {'seating','bends','ridge','garden'}
        groups.append(dict(**scene,poses=poses,tolerance=.21 if steps else .105))
    if not groups or (keys and {q['key'] for q in groups}!=set(keys)):
        raise ValueError(('unknown walk',keys))
    return groups


def inspect(data,meta,raw,keys=None):
    tests=checks(data,keys)
    spec=terse(dict(meta=meta,tests=tests)).encode()
    source='\n'.join((BASE/(n+'.js')).read_text() for n in ('reflection','draw','walk','test_stream'))
    source+='\n'+(HERE/'walktest.js').read_text()
    out=subprocess.run(['node','-e',source],input=len(spec).to_bytes(4,'little')+spec+raw,
                       stdout=subprocess.PIPE,check=True)
    results=json.loads(out.stdout)
    if [(q['key'],q['reverse']) for q in results]!=[(t['key'],r) for t in tests for r in [False,True]]:
        raise ValueError('truncated or reordered walk results')
    return dict(takes=len(tests),frames=sum(len(t['poses']) for t in tests),
                metres=sum(q['metres'] for q in results if not q['reverse']),
                failures=sum(not q['ok'] for q in results),checks=results)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('model',type=Path)
    cli.add_argument('report',type=Path)
    cli.add_argument('--keys',nargs='+')
    args=cli.parse_args()
    scene=json.loads((args.model/'campus.json').read_text())
    result=inspect(scene,*pack_assets(args.model,contacts_only=True),args.keys)
    with args.report.open('x') as f:
        json.dump(result,f,ensure_ascii=False,indent=1)
        f.write('\n')
    print({k:v for k,v in result.items() if k!='checks'})
    if result['failures']:
        for row in result['checks']:
            if not row['ok']:print(row)
        raise RuntimeError('blocked camera walk')
