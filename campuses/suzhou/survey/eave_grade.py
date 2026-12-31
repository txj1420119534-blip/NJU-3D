"""Compare constant tints, directional cloud and roughness on held-out gates."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_palette import SHEETS
import eave_fit as fit
from eave_pixels import require,digest,write


def run(folder,samples,secondary,observations,out):
    data=fit.load(folder,samples,secondary,observations)
    full=data['old'].copy()
    detail=[]
    for k,(key,rgb,roughness,params) in SHEETS.items():
        gates=data['zone'][k]
        nominal=list(bytes.fromhex(rgb))
        plain,_=fit.trial(data,k,(0.,0.,1.))
        best,_=fit.trial(data,k,params)
        row,test=fit.trial(data,k,params,nominal)
        full[gates]=test
        require(k=='return' or nominal==best['rgb'],'updated tint')
        detail.append(dict(row,sky=int(data['hit'][gates].sum()),
                           unique_faces=len(set(data['ids'][gates])),
                           tint_only=plain,fitted=best))
        r=row['scores']['held']
        print('held',k,r,flush=True)
    def report(mask):
        truth=data['truth'][mask]
        return dict(count=int(mask.sum()),before=fit.error(data['old'][mask],truth),
                    trial=fit.error(full[mask],truth))
    totals={k:report(m) for k,m in data['part'].items()}
    group={str(i):report(data['cam']==i) for i in fit.GATES}
    result=dict(names=['mean absolute','median absolute','bias','absolute p90'],
                gates=group,totals=totals,regions=detail,
                alignment=data['distance'],source=digest(secondary/'report.json'),
                script=digest(Path(__file__)))
    write(out,result)
    print('total',totals,digest(out),flush=True)
    print('held cameras',[(k,v['before'][0],v['trial'][0]) for k,v in group.items()])


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('folder','samples','secondary','observations','out'):cli.add_argument(k,type=Path)
    run(**vars(cli.parse_args()))
