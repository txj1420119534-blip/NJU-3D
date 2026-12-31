"""Exercise the heading comparison invariants on copies in memory."""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gaze_plate import inspect_scan,read,require


def test(path):
    evidence=read(path)
    scan=evidence['scan']
    inspect_scan(scan)
    for gate in ('desktop','portrait'):
        for k in ('before','after'):
            require(all(c[k]['centre_min']>0 for c in scan['cases'] if c['view']==gate),
                    'empty axis')
    total=0

    def reject(change):
        nonlocal total
        edited=deepcopy(scan)
        change(edited,edited['cases'])
        try:
            inspect_scan(edited)
        except ValueError:
            total+=1
            return
        raise AssertionError('accepted a bad record')

    reject(lambda d,r:r.pop())
    reject(lambda d,r:r.__setitem__(0,r[-1]))
    for k in ['positions','gates','rays']:
        reject(lambda d,r:d.update({k:d[k]+1}))
    for i in range(len(scan['cases'])):
        reject(lambda d,r:r[i].update(count=r[i]['count']+1))
        reject(lambda d,r:r[i]['before'].update(centre_min=0))
        for k,v in [('centre_min',1.99),('centre_min',float('nan')),('central_150',1),
                    ('axis_200',1),('near_90',1),('mean_capped_centre',7),('near_150',-1)]:
            reject(lambda d,r:r[i]['after'].update({k:v}))
    require(total==167,'negative coverage')
    print('accepted original, rejected',total)


if __name__=='__main__':
    test(Path(sys.argv[1]))
