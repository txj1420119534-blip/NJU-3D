"""Independent trunk picks on additional F frames. Do not use these to size crowns."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from orchard import STEMS,AXES,proj,samples,require
from orchard_stage import verify,PARENT
from revision import model,write,digest,read,checked

# Trunk measured just above the soil. The thin distant trunk is partly
# occulted at 58 and cannot be read unambiguously until frame 63.
CHECK={1:((63,550.5,279.5),(67,551.,280.),(72,552.,280.5)),
       2:((28,521.,287.),(36,522.5,287.5),(44,524.,289.),(52,525.5,291.5),
          (58,527.5,293.),(63,529.,294.),(67,530.5,294.5),(72,532.,295.5))}


def stems(pair,cam,k):
    data,get=pair
    p,=[w for w in data['meta']['hill']['trees'] if w['bed']==k and w['key'].startswith('leaf_')]
    a=get(p['key'])[3][p['index']]
    position=a[:3]@AXES
    require(np.linalg.norm(position-p['position'])<.00001,'trunk pose')
    gates,px,py=np.array(CHECK[k]).T
    require(set(gates).isdisjoint(r[0] for r in STEMS[k]) and 75 not in gates,'holdout')
    guess=proj(cam[gates.astype(int)],(position+[0.,0.,.044])[None])[:,0]
    delta=guess-np.c_[px,py]
    e=np.linalg.norm(delta,axis=1)
    return dict(key=p['key'],instance=p['index'],count=len(e),mean_px=float(e.mean()),
                max_px=float(e.max()),errors_px=delta.tolist())


def check(site,prior,folder,out):
    require(digest(prior/'campus.json')==PARENT,'prior')
    cam=samples()
    before=model(site,prior)
    after=verify(site,folder)
    records={}
    for k in CHECK:
        a,b=[stems(pair,cam,k) for pair in (before,after)]
        print('other frames',k,a['mean_px'],b['mean_px'],b['max_px'],flush=True)
        require(b['mean_px']<a['mean_px'] and b['max_px']<6.,'stem shift')
        records[str(k)]=dict(points=CHECK[k],before=a,after=b)
    result=checked(dict(reads=records,assembly=read(folder/'assembly.json'),
                        prior=read(prior/'assembly.json'),code=digest(Path(__file__))))
    write(out,result)
    require(read(out)==result,'observation record')
    print('trunks',digest(out))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','prior','folder','out'):cli.add_argument(k,type=Path)
    check(**vars(cli.parse_args()))
