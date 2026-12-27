"""Trace walkways and close-up contacts against the exported scene geometry."""
from collections import Counter
from pathlib import Path
import argparse
import io
import json
import subprocess as sp
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
import actions


def rises(points,start,length):
    p=points.reshape(-1,3)
    return np.column_stack((p+[0.,0.,start],np.tile((0.,0.,1.,length),(len(p),1))))


def falls(points,start,length):
    p=points.reshape(-1,3)
    return np.column_stack((p+[0.,0.,start],np.tile((0.,0.,-1.,length),(len(p),1))))


def measure(rays,binary,cache,layers):
    inp=io.BytesIO()
    np.savetxt(inp,rays,fmt='%.7f')
    text=sp.check_output([binary,cache/'stage.xl',layers],input=inp.getvalue())
    dst=np.loadtxt(io.BytesIO(text))
    if len(dst)!=len(rays):
        raise ValueError('Unexpected ray report length')
    return dst


def run(a):
    labels=json.loads((a.cache/'stage.json').read_text())['prototype_names']
    def histogram(hits):
        return Counter(labels[int(i)] if i>=0 else 'miss' for i in hits[:,1])
    def deviation(heights):
        return [round(float(x*1000),3) for x in np.percentile(heights,[0,5,50,95,100])]
    requests={}
    if a.paths:
        cloud=[]
        for line in json.loads(a.paths.read_text()):
            data=np.array(line['path'])
            axis=np.gradient(data[:,:2],axis=0)
            side=axis/np.linalg.norm(axis,axis=1)[:,None]
            left=np.column_stack((-side[:,1],side[:,0],np.zeros(len(side))))
            cloud.extend([data+left*i for i in (-.32,-.14,0.,.14,.32)])
        points=np.concatenate(cloud)
        requests['lanes']=falls(points,.3,.53)
        requests['obstacles']=rises(points,.13,1.79)
    names,motion=actions.matrices(a.people,np.arange(a.start,a.end+1))
    pick=[i for i,name in enumerate(names) if name.endswith('Shoe')]
    foot=motion[:,pick]
    # At base, shoe sole extends x = -.061..+.171 and z = -.088 m.
    # The heel and toe stand on a sloped brick walkway.
    sole=np.array([[x,0.,-.088,1.] for x in (-.052,.056,.167)])
    pos=np.einsum('fsij,kj->fski',foot,sole)
    requests['feet']=falls(pos,.238,.61)
    result=measure(np.concatenate(list(requests.values())),a.binary,a.cache,a.layers)
    report={'rays':len(result),'percentiles':[0,5,50,95,100],'frames':[a.start,a.end]}
    for key,r in requests.items():
        chunk,result=result[:len(r)],result[len(r):]
        which=histogram(chunk)
        note={'prototypes':which,'count':len(r)}
        if key=='obstacles':
            amax=len(r)-which.get('miss',0)
            note['hits']=amax
        if key=='lanes':
            note['pavement_minus_guide_mm']=deviation(.3-chunk[:,0])
        if key=='feet':
            arr=chunk[:,0].reshape(len(motion),len(pick)//2,2,3)-.238
            note['lower_sole_mm']=deviation(arr.min((2,3)))
            note['upper_sole_mm']=deviation(arr.max((2,3)))
            note['both_feet_20mm_aloft']=int((arr.min((2,3))>.02).sum())
            note['below_paving_20mm']=int((arr.min((2,3))<-.02).sum())
        report[key]=note
    with a.out.open('x') as f:
        json.dump(report,f,indent=1)
    print(json.dumps(report,ensure_ascii=False))
    if a.strict:
        if report['obstacles']['hits'] or report['feet']['both_feet_20mm_aloft'] or report['feet']['below_paving_20mm']:
            raise ValueError('Check routes and slopes')
        if set(report['feet']['prototypes'])!={'xl_RedWalks'}:
            raise ValueError('Footprint leaves the walk')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('cache','layers','binary','people','paths','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--start',type=int,default=130)
    p.add_argument('--end',type=int,default=3014)
    p.add_argument('--strict',action='store_true')
    run(p.parse_args())
