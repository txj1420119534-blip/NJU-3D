"""Recheck the exported shoes, benches and body clearances in the WebGL scene."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from pack import read_model,pack_assets,terse


def probes(model):
    data,read=read_model(model)
    probes=[]
    for p in data['parts']:
        key=p['key']
        if not key.startswith(('person_','sitting_','canteen_17_guest_')):continue
        v,_,_,tr=read(p)
        # In the local frame +X points forward. Include every vertex,
        # without discarding low or high geometry, props or clothing.
        rear=float(np.min(v[:,0]))
        if not np.isfinite(rear) or rear>=0:raise ValueError(('rear',key))
        sole=v[abs(v[:,2])<=.0001]
        feet=[]
        for sign in (-1,1):
            shoe=sole[sole[:,1]*sign>0,:2].astype(float)
            if len(shoe)<8 or not np.all(np.isfinite(shoe)):raise ValueError(('sole',key))
            feet.append([shoe.mean(0).tolist(),*shoe.tolist()])
        for i,(x,y,z,a,s) in enumerate(tr.tolist()):
            seat=.475 if key.startswith('canteen_17_guest_') else .5 if key.startswith('sitting_') else 0
            probes.append(dict(key=key,index=i,x=x,y=y,z=z,a=a,scale=s,soles=feet,seat=seat,rear=rear))
    if not probes:raise ValueError('no figure markers')
    return probes


def audit(model):
    tests=probes(model)
    meta,raw=pack_assets(model,contacts_only=True)
    spec=terse(dict(meta=meta,tests=tests)).encode()
    source='\n'.join((HERE/(q+'.js')).read_text() for q in
                     ('reflection','draw','walk','test_stream','separation','people'))
    out=subprocess.run(['node','-e',source],input=len(spec).to_bytes(4,'little')+spec+raw,
                       stdout=subprocess.PIPE,check=True)
    results=json.loads(out.stdout)
    if [(q['key'],q['index']) for q in results]!=[(t['key'],t['index']) for t in tests]:
        raise ValueError('missing or reordered marker')
    gaps=[p['gap'] for t in results for p in t['behind']]
    if not all(np.isfinite(g) and g>.002 for g in gaps):raise ValueError('gap')
    return dict(instances=len(results),seated=sum(bool(t['seat']) for t in tests),
        cylinder_alerts=sum(bool(t['behind'] or t['walls']) for t in results),
        separated_faces=len(gaps),min_rear_gap_m=min(gaps,default=None),
        max_sole_centre_m=max(t['centre'] for t in results),
        max_sole_edge_m=max(t['edge'] for t in results),
        max_seat_m=max(abs(t['contact']) for t in results),
        failures=sum(not t['ok'] for t in results),checks=results)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('model',type=Path)
    cli.add_argument('report',type=Path)
    args=cli.parse_args()
    results=audit(args.model)
    with args.report.open('x') as out:
        json.dump(results,out,ensure_ascii=False,allow_nan=False,indent=1)
        out.write('\n')
    print({k:v for k,v in results.items() if k!='checks'})
    if results['failures']:
        for q in results['checks']:
            if not q['ok']:print(q)
        raise ValueError('figure placement')
