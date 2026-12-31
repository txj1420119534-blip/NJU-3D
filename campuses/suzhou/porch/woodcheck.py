"""Audit hillside instances and the revised map against the installed mesh."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gardencheck import Audit, slice3, garden
from assemble import digest, record
from wood import COARSE


def audit_drive(original,study,series=None):
    """Check the serialized short line on the map against asphalt, not the spline."""
    triangles=study.triangles('link_east_inner','asphalt')
    triangles=triangles[(triangles[:,:,1].max(axis=1)>-6.) &
                        (triangles[:,:,1].min(axis=1)<146.)]
    grid=np.arange(-5.5,145.,.25)
    centre=[]
    for y in grid:
        edge=slice3(triangles,1,y)[:,0]
        centre.append([edge.min(),edge.max()])
    centre=np.array(centre)
    def test(model,step):
        src,=[r for r in model.meta['meta']['routes_xy'] if r['key']=='east_inner']
        coords=np.array(src['points'])[:,:2]
        # Match the projection in web/pack.py, including decimal rounding.
        if step==2:
            coords=coords[::step].round(1)
        points=garden.local(coords)
        values=[]
        for y in grid:
            a,b=points[:-1],points[1:]
            spans=(a[:,1]<y)!=(b[:,1]<y)
            p,=a[spans]
            q,=b[spans]
            values.append(p[0]+(q[0]-p[0])*(y-p[1])/(q[1]-p[1]))
        err=np.abs(centre.mean(axis=1)-values)
        if series is not None and step==2:
            series['previous' if model is original else 'current']=np.array(values)-centre.mean(axis=1)
        return dict(n=len(grid),max_m=round(float(err.max()),6),
                    rms_m=round(float(np.sqrt(np.mean(err**2))),6),
                    outside=int(np.count_nonzero(err>np.ptp(centre,axis=1)*.5)),
                    worst_y_m=grid[err.argmax()])
    if series is not None:
        series.update(m=grid,half=np.ptp(centre,axis=1)*.5)
    return dict(old=test(original,1),old_map=test(original,2),
                altered=test(study,1),map=test(study,2))


def audit(base,changed):
    old=Audit(base)
    study=Audit(changed)
    parent=json.loads((base/'splice.json').read_text())
    entry=json.loads((changed/'splice.json').read_text())
    source={k:parent[k] for k in ('mesh','catalogue')}
    if source!=entry['parent'] or old.parts.keys()!=study.parts.keys():
        raise ValueError('requires original and revised installations')
    for path,item in [(base,parent),(changed,entry)]:
        if digest(path/'mesh.bin')!=item['mesh'] or digest(path/'campus.json')!=item['catalogue']:
            raise ValueError('stale mesh '+str(path))
    for k in ('cameras','route','frame','seed','materials'):
        if study.meta[k]!=old.meta[k]:
            raise ValueError('changed '+k)
    rows=[]
    for key,p in old.parts.items():
        q=study.parts[key]
        if not COARSE.fullmatch(key):
            if record(old.raw,p)!=record(study.raw,q):
                raise ValueError('changed unrelated record '+key)
            continue
        if entry['changed'][key]!=[sha256(record(old.raw,p)).hexdigest(),
                                   sha256(record(study.raw,q)).hexdigest()]:
            raise ValueError('revised record '+key)
        v,f,m,t=old.data(key)
        V,F,M,T=study.data(key)
        if not (np.array_equal(v[:10],V[:10]) and np.array_equal(f[:5],F[:5]) and
                np.array_equal(t,T) and np.array_equal(m[:5],M[:5])):
            raise ValueError('stem or placement '+key)
        if np.any(V.min(0)<v.min(0)-1.e-5) or np.any(V.max(0)>v.max(0)+1.e-5):
            raise ValueError('outside prior envelope '+key)
        rows.append(dict(key=key,instances=len(t),old=p['triangles'],new=q['triangles'],
                         top_delta_m=round(float(V[:,2].max()-v[:,2].max()),4)))
    report=audit_drive(old,study)
    if report['map']['max_m']>.1 or report['altered']['max_m']>.1 or report['map']['outside']:
        raise ValueError(('map offset',report))
    return dict(parent=entry['parent'],mesh=entry['mesh'],catalogue=entry['catalogue'],
                previous=old.meta['summary'],summary=study.meta['summary'],
                road=report,trees=sum(r['instances'] for r in rows),rows=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('model',type=Path)
    p.add_argument('target',type=Path)
    args=p.parse_args()
    result=audit(args.base,args.model)
    with args.target.open('x') as f:
        json.dump(result,f,indent=1,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    print(result['road'],result['trees'])
