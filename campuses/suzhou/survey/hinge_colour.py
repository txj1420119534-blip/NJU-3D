"""Evaluate the daylight response on identical rays and independently rendered frames."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hinge_light
from hinge_views import cameras,SERIES
from hinge_probe import SHA,SHEETS,LIT
from slot_statistics import score
from revision import read,digest,write,checked,require
import prism_pixels as pixels
from eave_pixels import targets,display

# Effective reflectance of the second sheet. This is not a material IOR.
GRID=(.2,.4,.5,.6,.65,.69,.72,.75,.8,.85,.9,1.)
FOLD=SERIES['fold']


def validate(packet,probe):
    proof=read(probe/'rays.json')
    require(proof['poses']==SHA and proof['model']==read(packet/'assembly.json') and
            proof['model']['exchange']==digest(packet/'campus.json') and
            proof['engine']['after']==hinge_light.PARENT and proof['sun']==list(LIT) and
            proof['code']==digest(HERE/'hinge_rays.cpp') and
            proof['script']==digest(HERE/'hinge_probe.py'),'probe inputs')
    raw=np.load(probe/'terms.npz',allow_pickle=False)['rays']
    require(raw.shape==(proof['counts'],21) and sha256(raw).hexdigest()==proof['samples']
            and np.unique(raw[:,3]).tolist()==SHEETS,'rays')
    a=raw.astype(float)
    side=a[:,7]
    require(((side<0.)|((a[:,3]==281)&(a[:,5]==283)&(side<=1.))).all(),'double hit')
    return proof,a


def light(a,w):
    side=a[:,7,None]
    tint=(np.array([176.,189.,192.])/255.)**2.2
    again=a[:,12:15]+tint*(.689+.21*a[:,6,None])*a[:,15:18]
    result=a[:,18:21]
    return display(result+np.where(side>=0.,w+(1.-w)*side,0.)*(again-result))


def report(a,b,c,d):
    frame,side=a[:,0],a[:,7]
    twice=side>=0.
    masks=dict(all=np.full(len(a),True),twice=twice,train=twice&(frame%6==0),
               other=twice&(frame%6!=0),south=twice&(frame<=17),
               middle=twice&(frame>17)&(frame<=71),end=twice&(frame>71),
               lower=a[:,3]==281,return_face=a[:,3]==282,upper=a[:,3]==283,
               ordinary=(a[:,3]==281)&~twice)
    result={k:[score(t,d,f) for t in (b,c)] for k,f in masks.items()}
    for k in ('all','twice','train','other','south','middle','end','ordinary'):
        q=result[k]
        print(k,q[0]['count'],[round(t['mae'],3) for t in q if t['count']],flush=True)
    return result


def render(path,model,a):
    with patch.object(pixels,'cameras',lambda k:cameras(k,None)),patch.object(pixels,'GROUPS',SERIES):
        return pixels.rendered(path,model,a,'fold')


def compare(packet,probe,frames,out,views):
    pixels.images(frames)
    proof,a=validate(packet,probe)
    d=targets(frames,a)
    sub=(a[:,7]>=0.)&(a[:,0]%6==0)
    options=[dict(w=w,mae=float(np.abs(light(a[sub],w)-d[sub]).mean())) for w in GRID]
    best=min(options,key=lambda r:r['mae'])
    w=hinge_light.WEIGHT
    b,c=display(a[:,18:21]),light(a,w)
    require(np.array_equal(b[a[:,7]<0.],c[a[:,7]<0.]),'ordinary product')
    print('sample grid',best,'tested',w,flush=True)
    stats=report(a,b,c,d)
    require(stats['other'][1]['mae']<stats['other'][0]['mae'],'no gain on remaining frames')
    doc=dict(model=proof['model'],probe=digest(probe/'rays.json'),reference=pixels.FRAMES,
        controls=SHA,script=digest(Path(__file__)),response=digest(Path(hinge_light.__file__)),
        trial=options,selected=w,sampled=stats)
    if views:
        take=np.isin(a[:,0],FOLD)
        r,t=a[take],d[take]
        (left,v),(right,z)=[render(p,proof['model'],r) for p in views]
        require(left['gate']==proof['engine'] and
                left['pictures']['camera.txt']==right['pictures']['camera.txt'] and
                right['gate']['before']==left['gate']['after'] and
                right['gate']['weight']==w and right['gate']['script']==doc['response'],
                'independent render pair')
        print('images',flush=True)
        doc['rendered']=report(r,v,z,t)
        doc['images']=[digest(p/'fold.json') for p in views]
        doc['frames']={str(i):[score(pred,t,r[:,0]==i) for pred in (v,z)] for i in FOLD}
        require(doc['rendered']['twice'][1]['mae']<doc['rendered']['twice'][0]['mae'],
                'full frame gain')
    doc=checked(doc)
    write(out,doc)
    require(read(out)==doc,'photometry readback')
    print('colour',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('packet','probe','frames','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--views',type=Path,nargs=2)
    compare(**vars(cli.parse_args()))
