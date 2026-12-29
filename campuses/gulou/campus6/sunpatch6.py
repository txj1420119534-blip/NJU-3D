"""Rank plausible W47 lighting, withholding roof strips for visual review.

Fractions are intentionally broad choices based on areas of sunlight in the
photograph, not measurements of absolute brightness. See notes/lawn-06.md.
"""
import argparse,csv,math,hashlib,subprocess,sys,json
from pathlib import Path

# Approximate fraction of geometry samples receiving direct light at
# every patch. Uncertain boundaries can attract at most one unit each.
TARGET=[
    ('ivy_light',.101,.16,1.09),('ivy_shade',.02,.087,1.08),
    ('high_light',.87,.40,1.38),('high_dark',.024,.29,.76),
    ('willow',.26,.29,.84),('bush_west',.05,.12,.66),
    ('left_lawn',.10,.288,.79),('right_lawn',.673,.36,1.13),
    ('right_edge',.054,.20,.83),('soil',.001,.20,.9),
    ('far_path',.004,.186,1.35),('stripe',.785,.333,1.43),
    ('near_path',.018,.143,1.25),('door',.05,.18,.51),
    ('edge_right',.65,.377,.55)]
REFERENCES=[(102.77,17.38),(96.35,15.1),(82.45,17.43),(99.7,19.85)]


def rank(row):
    # Cauchy loss saturates sufficiently distant lighting estimates.
    total=0.
    for key,value,width,weight in TARGET:
        x=((row[key]-value)/width)**2
        total+=weight*x/(1.+x)
    return total


def digest(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def survey(o):
    src=json.loads((o.layer/'summer.json').read_text())
    if src['source']!=digest(o.stage/'survey.geo') or src['layer']!=digest(o.layer/'survey.geo'):
        raise ValueError('Geometry changed')
    if src['planting']!=digest(o.layer/'trees.txt') or not src['full']:raise ValueError('Planting')
    o.out.mkdir(parents=True,exist_ok=False)
    pts=o.out/'angles.txt'
    rows=REFERENCES+[(86.+i*1.2,14.+j*.55) for i in range(22) for j in range(16)]
    lens=o.out/'camera.txt'
    with lens.open('x') as f:f.write(src['pose'].strip()+'\n')
    with pts.open('x') as f:f.writelines(f'{a:.4f} {b:.4f}\n' for a,b in rows)
    samples=o.out/'coverage.csv'
    with samples.open('xb') as f,(o.out/'survey.log').open('xb') as log:
        subprocess.run([o.sensor.resolve(),o.stage,o.layer,lens,pts],stdout=f,stderr=log,check=True)
    with samples.open() as f:data=[{k:float(v) for k,v in a.items()} for a in csv.DictReader(f)]
    if len(data)!=len(rows):raise ValueError('Missing rows')
    for (a,b),r in zip(rows,data):
        if abs(a-r['azimuth'])+abs(b-r['elevation'])>.001:
            raise ValueError('Angle key')
        if not all(0<=v<=1.0001 for k,v in r.items() if k not in ('azimuth','elevation')):
            raise ValueError('Out of bounds coverage')
        r['loss']=round(rank(r),6)
    out=[]
    for r in sorted(data,key=lambda t:t['loss']):
        # Pick directions at least a degree apart to include light alternatives.
        if all(math.hypot(r['azimuth']-t['azimuth'],r['elevation']-t['elevation'])>1 for t in out):
            out.append(r)
        if len(out)==6:break
    with (o.out/'choices.json').open('x') as f:
        json.dump(dict(sensor=digest(o.sensor),code=digest(Path(__file__)),geometry=src['source'],
            layer=src['layer'],planting=src['planting'],pose=src['pose'],coverage=digest(samples),
            count=len(rows),reference=data[:4],shortlist=out),f,indent=2,allow_nan=False)
    print(len(rows),'directions',len(TARGET),'guides')
    for r in data[:4]+out:
        print(*(round(r[k],3) for k in ('azimuth','elevation','loss','near_path','stripe',
              'far_path','right_lawn','left_lawn','ivy_light','ivy_shade','high_light','high_dark')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('stage','layer','sensor','out'):p.add_argument(n,type=Path)
    survey(p.parse_args())
