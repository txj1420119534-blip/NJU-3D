"""Measure every camera in the common mesh with upward and frustum probes."""
from pathlib import Path
import sys
import argparse,csv,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import prepare


def inspect(args):
    model,out=args.model,args.out
    out.mkdir(parents=True,exist_ok=False)
    data=json.loads((model/'campus.json').read_text())
    job=out/'layout.txt'
    prepare(model,job,data)
    cc=data['route']
    chapters=data['meta']['chapters']
    with (out/'cam.txt').open('x') as target:
        for camera in cc:
            print(*camera['eye'],*camera['target'],camera['lens'],0,file=target)
    with (out/'probe.csv').open('x') as log:
        subprocess.run([args.tool,'--inspect',model/'mesh.bin',job,out/'cam.txt'],stdout=log,check=True)
    vals=[{k:float(v) for k,v in row.items()} for row in csv.DictReader((out/'probe.csv').open())]
    assert len(vals)==len(cc)
    report=[]
    samples=[]
    for shot in chapters:
        first=shot['first'];end=shot['last']
        frames=vals[first-1:end]
        samples.extend([first,round((first+end)/2),end])
        nearest=min(frames,key=lambda f:f['near'])
        cls=int(nearest['closest_material'])
        a={k:round(min(x[k] for x in frames),3) for k in ['front','front_min','near','down','up']}
        a['where']=int(nearest['frame']);a['material']=data['materials'][cls][0] if cls>=0 else None
        print(shot['key'],a)
        report.append(dict(key=shot['key'],first=first,last=end,results=a))
    (out/'summary.json').write_text(json.dumps(report,indent=2))
    (out/'samples.txt').write_text(' '.join(map(str,samples))+'\n')
    if not args.explore:
        for q in report:
            p=q['results']
            if p['near']<.29 or p['front_min']<.59 or p['front']<2.25:
                raise RuntimeError(('blocked shot',q))
    print('frames',len(vals),'shots',len(chapters))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tool',type=Path);ap.add_argument('model',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--explore',action='store_true')
    inspect(ap.parse_args())
