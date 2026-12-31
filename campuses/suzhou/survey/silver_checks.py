"""Replay photo, roof, passage and lift tests against the same revision."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision
from revision import digest,require,write,read
from garden_solids import join


def source(site,folder):
    data,get=revision.model(site,folder)
    proof=read(folder/'assembly.json')
    require(len(data['materials'])==285 and data['summary']==proof['summary'] and
            data['meta']['workset']=='suzhou silver' and
            proof['exchange']==digest(folder/'campus.json'),'candidate')
    return data,get


def run(mode,site,folder,out):
    data,get=source(site,folder)
    receipt=read(folder/'assembly.json')
    if mode=='walk':
        import hill_pass
        with patch.object(hill_pass.site,'source',source):hill_pass.run(site,folder,out)
        return
    if mode=='garden':
        import hill_probe,shaft_views
        combined=join(get('ridge_veil'),get('ridge_eaves'))
        tests=hill_probe.check(data,lambda k:combined if k=='ridge_veil' else get(k))
        require(tests['minimum'][0]>2.1 and tests['maximum']<.082 and
                all(row['hits']==0 for row in tests['plants'].values()),'garden')
        tests['visible']=shaft_views.visible(data,get)
    elif mode=='photo':
        import arcfit,moonfit,linkfit,photogates
        with patch.object(photogates,'read_model',lambda _:(data,lambda p:get(p['key']))):
            tests={k:module.run(None)['views'] for k,module in (
                ('stair',arcfit),('screens',moonfit),('bridges',linkfit))}
        lamps=tests['stair']['A26']['rows']
        require(len(lamps)==27 and max(r['snap_m'] for r in lamps)<.003,'photo registration')
    elif mode=='middle':
        import eastmid
        with patch.object(eastmid,'read_model',lambda _:(data,lambda p:get(p['key']))):
            tests=eastmid.run(None)
        print('middle',tests,flush=True)
        eastmid.validate(tests)
    else:
        import shaftcheck
        with patch.object(shaftcheck,'read_model',lambda _:(data,lambda p:get(p['key']))):
            tests=shaftcheck.check(None)
        print('cars',[(r['car'],r['travel_m'],len(r['hits']),r['pit']) for r in tests],flush=True)
        require(tests and not any(r['hits'] for r in tests) and
                all(r['pit']['walls']==r['pit']['probes'] for r in tests),'lift')
    write(out,dict(mode=mode,assembly=receipt,results=tests,source=digest(Path(__file__))))
    print(mode,digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('photo','garden','middle','lift','walk'))
    for k in ('site','folder','out'):cli.add_argument(k,type=Path)
    run(**vars(cli.parse_args()))
