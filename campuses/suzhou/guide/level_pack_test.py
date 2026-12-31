"""Read a trusted original, check evidence and exercise a tiny round trip."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import mmap
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from level_pack import body,scene,roundtrip,emit,info,EDITION
from level import require,load,digest,write,assemble,original


def check(site,links,routes,proof,viewer,out,base):
    checks=[]
    def fails(tag,fn,*a):
        try:
            fn(*a)
        except ValueError:
            checks.append(tag)
            return
        raise AssertionError(('accepted',tag))
    record=load(proof/'verified.json')
    old=original(site,links)
    require(digest(viewer)==base and record['record']['source']==digest(routes),'inputs')
    route=load(routes)
    network=assemble(old,route['origin'],route['edges'])
    data=info(network,record)
    app,applied=body(data)
    require(b'new LevelGuide(meta.guide,screened)' in applied and
            b'const follow=()=>followLevel(location.hash);' in applied,'init')
    with viewer.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as h:
        scene(h,old[0])
        fails('other network',scene,h,network)
    for mode in ('links','matrix'):
        original_data=record[mode]
        for key,v in [('radius_m',.18),('figure_min_m',.14),('guard_m',0),
                      ('pairs',0),('scene','modified'),('mode','typo'),
                      ('rows',original_data['rows'][:-1]),('rows',original_data['rows'][::-1])]:
            bad=deepcopy(record)
            bad[mode][key]=v
            fails(mode+' '+key+str(len(checks)),info,network,bad)
        for key,v in [('minimum_m',.385),('minimum_m',.62),('metres',0),
                      ('ids',[0,1]),('ids',[1,1]),('ids',[]),('ids',[1,'1'])]:
            bad=deepcopy(record)
            bad[mode]['rows'][0][key]=v
            fails(mode+' row '+key+str(len(checks)),info,network,bad)
    fails('unexpected closing tag',body,{'bad':'</script>'})
    with TemporaryDirectory(dir=out.parent) as root:
        src=Path(root)/'a'
        dst=Path(root)/'b'
        raw=b'leading text'+app+b'payload remains unchanged'
        src.write_bytes(raw)
        with src.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as h:
            emit(h,app,applied,dst)
        require(roundtrip(dst,app,applied,digest(src))==digest(dst),'recovery')
        fails('bad input checksum',roundtrip,dst,app,applied,'-')
        for tag,blob in [('duplicate',raw+app),('missing',raw.replace(app,b''))]:
            fails(tag,emit,blob,app,applied,Path(root)/tag)
        for tag,blob in [('changed asset',dst.read_bytes()[:-2]),
                         ('changed application',dst.read_bytes().replace(applied,applied[:-1]))]:
            d=Path(root)/tag
            d.write_bytes(blob)
            fails(tag,roundtrip,d,app,applied,digest(src))
    write(out,dict(viewer=base,network=digest(routes),script=sha256(applied).hexdigest(),
                   proof=digest(proof/'verified.json'),negative=len(checks),checks=checks))
    print('planner dry run, rejected',len(checks))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','links','routes','proof','viewer','out'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--base',default=EDITION)
    check(**vars(cli.parse_args()))
