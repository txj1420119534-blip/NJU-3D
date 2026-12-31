"""Reconstruct the complete Suzhou N8 geometry, without private photo files.

Use the GIS interpreter. `--check` accepts an existing final site directory
and does not write there. For a new build, pass a NEW output directory.
Only the stages named below belong to this edition. Optional --keep retains
all regenerated intermediates for editing or for H/N8 comparisons.
"""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

BASE=Path(__file__).resolve().parent
STAGES=[
    ('H','campus/build.py',[]),
    ('N1','porch/assemble.py',['--garden']),
    ('N2','porch/wood.py',[]),
    ('N4','porch/threshold.py',['--landing']),
    ('N6','porch/stage.py',[]),
    ('N8','porch/horizon.py',['--town'])]
EXPECTED={
    'H': ('37c0e9ee3c25122fabf761545efb10bc9766256ace99202a8217973ad245c96b',
          '2f40a9fe866da3baced332353870b8e82b4be4502dd668d297802b8205892c5f'),
    'N1':('2b3f1579e05109baf59a5cdd9c7f9e109478fc253fdf69dc50de16dd54e95089',
          '327a8002143cd47c70f4a66de25c934b6928cdeb89b02bd777fc16ef5f966f14'),
    'N2':('ce94f88fd93f65215799168f880e1b31e7e05d80fa003d1d5929a3ae77cb9d77',
          '7a177f9508251ada67dd6906d08b852ad6722986659f7f7e7ac9797f7588ec1c'),
    'N4':('ff008f9c41c9d6a468370ba422eae46a50a1c97d0296c884ab6e2dae7fdd6070',
          '1eab6875c87c934e03aff712cd9ec593031a446f49a69ca0ff5a4ea832567f0f'),
    'N6':('ba0f37e8b30be0f9477504786fa261789bf791745ac1a19cd2a865cbd3a2e53d',
          '8d97842df595da0c9cc3b81f486195d6fe4ae18c2aa31a2db3e6c30eb71c80d4'),
    'N8':('21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53',
          'b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9')}


def require(ok,reason):
    if not ok:raise ValueError(reason)


def digest(path):
    require(not path.is_symlink() and path.is_file(),path)
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def write_json(path,doc):
    with path.open('x',encoding='utf8') as f:
        json.dump(doc,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')


def provenance(info,name,prev,summary):
    require(info['preview'] is False and info['input']==dict(zip(
            ('mesh.bin','campus.json'),EXPECTED['H'],strict=True)) and
            (info['mesh'],info['catalogue'])==EXPECTED[name] and
            info['summary']==summary,('different splice',name))
    if name=='N1':require(prev=='H' and 'parent' not in info,name)
    else:
        require(info['parent']==dict(zip(('mesh','catalogue'),EXPECTED[prev],strict=True)),
                ('wrong parent',name,prev))


def inspect(site,name='N8'):
    require(site.is_dir() and not site.is_symlink(),site)
    keys=list(EXPECTED)
    parts={k:digest(site/k) for k in ('mesh.bin','campus.json')}
    require(tuple(parts.values())==EXPECTED[name],('different assembly',name,parts))
    data=read_json(site/'campus.json')
    summary=data['summary']
    if name!='H':
        parts['splice.json']=digest(site/'splice.json')
        provenance(read_json(site/'splice.json'),name,keys[keys.index(name)-1],summary)
    frame=data['frame']
    require(frame['epsg']==32651 and frame['E0']==250848.2950311833 and
            frame['N0']==3471915.2933987537 and data['seed']==202612,'survey frame')
    channels=data['cameras']
    require(len(channels)==(1406 if name=='H' else 1436) and
            all(f'At{i:02}' in channels for i in range(1,60)),'missing station or camera')
    shots=data['meta']['chapters']
    require(len(shots)==59 and len(data['route'])==6330 and data['meta']['fps']==24 and
            [n for s in shots for n in range(s['first'],s['last']+1)]==list(range(1,6331)),
            'camera coverage')
    require(len(data['parts'])==summary['parts'] and
            sum(p['instances'] for p in data['parts'])==summary['instances'],'placement count')
    return dict(stage=name,files=parts,summary=summary,cameras=len(channels),stations=59,
                fps=data['meta']['fps'],motion=len(data['route']),shots=len(shots))


def execute(root,entry,params,log):
    env={**os.environ,'OMP_NUM_THREADS':'3','OPENBLAS_NUM_THREADS':'1'}
    cmd=[sys.executable,'-I','-B','-u',str(BASE/entry),*map(str,params)]
    with (root/log).open('xb') as stream:
        proc=subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,env=env)
    require(proc.returncode==0,('see',root/log,'return code',proc.returncode))


def rebuild(out,base=None,keep=False):
    require(not out.is_symlink() and not out.exists(),('use a new output directory',out))
    if base:inspect(base,'H')
    out.mkdir(parents=True)
    logs=out/'logs'
    logs.mkdir()
    proof=[]
    prev=None
    # Use local transient workspaces only for newly regenerated stages.
    # Input sites, user files, logs and the final N8 site are never temporary.
    with ExitStack() as resources:
        last=None
        for name,entry,options in STAGES:
            start=time.monotonic()
            origin='generated'
            current=None
            print(name,'checking source' if name=='H' and base else 'building',flush=True)
            if name=='H' and base:
                origin='existing'
                site=base
            else:
                if name=='N8':dest=out/'north8'
                elif keep:dest=out/name
                else:
                    current=resources.enter_context(ExitStack())
                    temporary=current.enter_context(TemporaryDirectory(prefix='tmp-'+name+'-',dir=out))
                    dest=Path(temporary)/name
                site=dest/'site'
                if name=='H':
                    dest.mkdir()
                    params=[site]
                else:params=[prev,dest,*options]
                execute(logs,entry,params,name+'.log')
            stamp=inspect(site,name)
            stamp.update(origin=origin,program=entry,options=options,
                         seconds=round(time.monotonic()-start,3))
            write_json(logs/(name+'.json'),stamp)
            print(name,*stamp['files'].values(),stamp['seconds'],'s',flush=True)
            proof.append(stamp)
            if prev:require(inspect(prev,proof[-2]['stage'])['files']==proof[-2]['files'],'changed input')
            if last:last.close()
            last,prev=current,site
        execute(logs,'campus/check.py',[prev,'--report',out/'geometry.json'],'geometry.log')
        require(read_json(out/'geometry.json')['summary']==proof[-1]['summary'] and
                inspect(prev)['files']==proof[-1]['files'],'final mesh validation')
        if base:require(inspect(base,'H')['files']==proof[0]['files'],'base changed')
    result=dict(schema='SZ01-rebuild/1',site='north8/site',steps=proof,
                retained_intermediates=keep,geometry=digest(out/'geometry.json'),
                python=sys.version.split()[0],entry=digest(Path(__file__).resolve()))
    write_json(out/'rebuild.json',result)
    print('N8 verified',out/'north8/site',digest(out/'rebuild.json'),flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--base',type=Path,help='Verified original H site directory, read only')
    parser.add_argument('--keep',action='store_true',help='Keep all intermediate editions')
    parser.add_argument('--check',action='store_true',help='Inspect a completed N8 site directory')
    a=parser.parse_args()
    if a.check:
        if a.keep or a.base:parser.error('--check takes only a site path')
        print(json.dumps(inspect(a.path),indent=2))
    else:rebuild(a.path,a.base,a.keep)
