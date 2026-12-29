"""Rephotograph six parts of the model for the field spread.

The photographs are optional document inputs. They are not used by the
renderer. Keep the licensed originals in a separate, non-versioned folder.
This program never fetches media and does not alter the camera timeline.
"""
from pathlib import Path
import argparse,csv,math,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stills6 as lab


def records(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def expose(o):
    models=records(HERE/'photographs6.csv')
    angles=HERE/'siteangles6.csv'
    sequence=records(angles)
    inputs,checks=lab.common(o)
    checks.pop('plates')
    checks['angles']=lab.digest(angles)
    if o.lawn:
        path=o.lawn/'fit.json'
        spec=lab.read(path)
        ref=next(row for row in models if row['ref']=='W47')
        if spec['scene']!=checks['scene'] or spec['reference']!=ref['sha256']:
            raise ValueError('Resection is from another photograph or model')
        checks['resection']=lab.digest(path)
        sequence=[dict(ref='W47_'+row['id'],pose=row['pose']) for row in spec['solutions']]
        models=[dict(ref=row['ref'],place=ref['place']) for row in sequence]
    selected=o.only or [s['ref'] for s in models]
    if (len(set(selected))!=len(selected) or
            [row['ref'] for row in sequence]!=[row['ref'] for row in models] or
            not set(selected)<=set(row['ref'] for row in models)):
        raise ValueError('Unknown, repeated or unregistered photograph')
    batch=[]
    for i,(s,camera) in enumerate(zip(models,sequence),1):
        if s['ref'] not in selected:continue
        pose=camera['pose']
        fields=list(map(float,pose.split()))
        if (len(fields)!=16 or not all(map(math.isfinite,fields)) or not 9<=fields[5]<=310 or
                fields[6]<.1 or fields[7]<0):raise ValueError('Camera bounds')
        batch.append(dict(name=s['ref'],title=s['place'],pose=pose,frame=None,
                          filename=s['ref'],passes=o.passes,gate='4:3',index=i))
    if not 1<=o.passes<=64 or o.width%64 or o.width<320:raise ValueError('Resolution')
    if not o.proof and (o.width<1280 or o.passes<6):raise ValueError('Only use small images for proofs')
    o.out.mkdir(exist_ok=False,parents=True)
    lab.plate(o,inputs,checks,batch,(o.width,o.width*3//4,o.passes,'normal'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('stage','maps','field','take','film','out'):p.add_argument(key,type=Path)
    p.add_argument('--only',nargs='+',default=[])
    p.add_argument('--lawn',type=Path,help='resection6.py results directory')
    p.add_argument('--proof',action='store_true')
    p.add_argument('--width',default=1536,type=int)
    p.add_argument('--passes',default=10,type=int)
    expose(p.parse_args())
