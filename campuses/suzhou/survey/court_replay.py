"""Carry the same clearance and correspondence checks across cumulative revisions."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_stage
import slot_corridor
import silver_checks
import pool_walk
from revision import digest,write,read,require

MODES=['gallery','garden','strip','middle','photo','lift','walk']


def replay(site,folder,dest,verify,modes=MODES):
    verify(site,folder)
    initial=read(folder/'assembly.json')
    dest.mkdir()
    records={}
    with patch.object(slot_corridor,'verify',verify),patch.object(pool_walk,'verify',verify), \
         patch.object(silver_checks,'source',verify):
        for mode in modes:
            out=dest/(mode+'.json')
            if mode=='gallery':slot_corridor.inspect(site,folder,out)
            elif mode=='strip':pool_walk.run(site,folder,out)
            else:silver_checks.run(mode,site,folder,out)
            doc=read(out)
            if mode=='strip':
                require(doc['packet']==initial['exchange'],'strip record')
            else:
                require(doc['assembly']==initial,mode+' input')
            records[mode]=digest(out)
            print('checked',mode,records[mode],flush=True)
    require(initial==read(folder/'assembly.json') and
            initial['exchange']==digest(folder/'campus.json'),'replay model')
    write(dest/'tests.json',dict(assembly=initial,tests=records,script=digest(Path(__file__))))
    require(read(dest/'tests.json')['tests']==records,'readback')
    print('tests',digest(dest/'tests.json'),flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for k in ('site','folder','dest'):parser.add_argument(k,type=Path)
    parser.add_argument('--modes',nargs='+',choices=MODES,default=MODES)
    replay(**vars(parser.parse_args()),verify=court_stage.verify)
