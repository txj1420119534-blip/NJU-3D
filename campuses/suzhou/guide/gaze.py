"""Fixed-foot, two-gate gaze test for the two reading buildings in N8."""
from argparse import ArgumentParser
from hashlib import file_digest,sha256
from io import BytesIO
from pathlib import Path
import json
import math
import subprocess
import sys
from types import SimpleNamespace

import numpy as np

HERE=Path(__file__).resolve().parent
WEB=HERE.parent/'web'
sys.path.insert(0,str(HERE.parent/'film'))
from frame import run

VIEWS=[('Door',7,275),('Approach',7,271),('Turn',7,277),
       ('Landing',7,193),('Spiral',6,444),('Gallery',1,396)]


def require(value,why):
    if not value:raise ValueError(why)


def digest(p):
    with p.open('rb') as f:return file_digest(f,'sha256').hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def write(p,data):
    with p.open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=1,allow_nan=False)
        f.write('\n')


def tracks(site,proof):
    verified=read(proof/'entrance.json')
    require(verified['model']==digest(site/'mesh.bin') and
            verified['scene']==digest(site/'campus.json'),'scene')
    require(all(verified['files'][k]==digest(proof/k)
                for k in ('routes.json','samples.txt','check.json')),'changed walk')
    scripts=[WEB/(s+'.js') for s in ('levelwalk','levelui','bearing')]
    test=HERE/'gaze_check.js'
    code=test.read_text().replace('/* INSERT_VIEW */','\n'.join(p.read_text() for p in scripts))
    stream=subprocess.check_output(['node','-e',code,proof])
    rows=np.asarray(json.loads(stream),dtype=float)
    require(rows.ndim==2 and rows.shape[1]==12 and np.isfinite(rows).all(),'clock')
    specs=read(proof/'routes.json')
    require([s['key'] for s in specs]==['bridge','highhall','canopy','upper','spiral','folds','return'],
            'routes')
    require(np.sum(rows[:,1]==0)==verified['contacts_per_rate']+len(specs),'positions')
    for num in range(1,len(specs)+1):
        runs=rows[rows[:,0]==num]
        require(len(set(map(tuple,runs[:,1:3])))==9,'rates')
        control=runs[runs[:,1]==0]
        require(np.array_equal(control[:,3],np.arange(len(control))),'samples')
        require(np.array_equal(runs[:,3:9],control[runs[:,3].astype(int),3:9]),'pose drift')
    script_hashes={p.name:digest(p) for p in scripts+[test,HERE/'gaze.cpp',HERE/'gaze.py',
                         HERE.parent/'film/preview.cpp',HERE.parent/'atlas/pick.cpp']}
    return rows,dict(model=verified['model'],scene=verified['scene'],entry=digest(proof/'entrance.json'),
                     timeline=sha256(stream).hexdigest(),code=script_hashes)


def pose(row,index):
    eye=row[6:9]
    a,b=row[index],row[10]
    d=np.array([math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)])
    return dict(eye=eye.tolist(),target=(eye+d*14.).tolist(),lens=21.5)


def fixed(rows,part,step):
    cases=rows[(rows[:,0]==part)&(rows[:,1]==0)&(rows[:,3]==step)]
    require(len(cases)==1,'invalid key')
    return cases[0]


def compare(site,proof,tool,out,webproof):
    rows,identity=tracks(site,proof)
    row=fixed(rows,7,275)
    if webproof:
        log=read(webproof)
        sample=log['entry']['middle']
        require(log['part']=='entrance' and sample['key']=='return' and
                sample['step']==275 and sample['rate']==8 and
                np.linalg.norm(np.array(sample['eye'])-row[6:9])<.000001,'different pause')
        identity['browser_pause']=dict(viewer=log['sha256'],sample=sample)
    cameras={}
    for key,part,step in VIEWS:
        sample=fixed(rows,part,step)
        for index,side in [(9,'Old'),(11,'New')]:
            cameras[key+side]=dict(pose(sample,index),part=part,step=step,
                                   yaw_deg=math.degrees(sample[index]))
    scene=read(site/'campus.json')
    out.mkdir()
    aux=out/'positions'
    aux.mkdir()
    (aux/'mesh.bin').symlink_to((site/'mesh.bin').resolve())
    write(aux/'campus.json',dict(cameras=cameras,materials=scene['materials'],parts=scene['parts']))
    run(SimpleNamespace(model=aux,out=out/'views',tool=tool,cameras=list(cameras),
                        width=1152,height=720,samples=9,motion=False,threads=1,
                        movie=False,preview_jpeg=True,sun=1.,ambient=1.,exposure=1.))
    write(out/'comparison.json',dict(**identity,cameras=cameras,renderer=digest(tool),
                                    run=digest(out/'views/run.json')))


def measure(eyes,tool,site,layout):
    quantity=len(eyes)
    buffer=BytesIO()
    fmt='%d %.11g %.11g %.11g %.11g %.11g %.11g'
    np.savetxt(buffer,np.column_stack((np.arange(1,quantity+1),eyes)),fmt=fmt)
    result=subprocess.check_output([tool,site/'mesh.bin',layout],input=buffer.getvalue())
    hits=np.loadtxt(BytesIO(result))
    require(hits.shape==(quantity,10) and np.isfinite(hits).all() and
            np.array_equal(hits[:,0],np.arange(1,quantity+1)),'missing rays')
    require((hits[:,1]>0).all() and (hits[:,1]<=50).all() and
            (hits[:,4:9]>=0).all() and (hits[:,4:7]<=375).all() and (hits[:,7:9]<=45).all() and
            (hits[:,4]<=hits[:,5]).all() and (hits[:,5]<=hits[:,6]).all() and
            (hits[:,7]<=hits[:,8]).all(),'invalid range or bins')
    return hits,sha256(result).hexdigest()


def stats(group):
    return dict(centre_min=float(group[:,1].min()),axis_150=int(sum(group[:,1]<1.5)),
                axis_200=int(sum(group[:,1]<2)),near_90=int(sum(group[:,4])),
                near_150=int(sum(group[:,5])),near_200=int(sum(group[:,6])),
                central_90=int(sum(group[:,7])),central_150=int(sum(group[:,8])),
                mean_capped_centre=float(group[:,9].mean()))


def report(site,proof,tool,layout,out):
    rows,identity=tracks(site,proof)
    blocks=[]
    for aspect in (1.6,390/813):
        for index in (9,11):
            blocks.append(np.column_stack((rows[:,6:9],rows[:,index],rows[:,10],
                                           np.full(len(rows),aspect))))
    hits,sig=measure(np.vstack(blocks),tool,site,layout)
    values=[]
    for j,gate in enumerate(('desktop','portrait')):
        old,new=np.split(hits[len(rows)*2*j:len(rows)*2*(j+1)],2)
        require(np.max(np.abs(old[:,1]-new[:,1])[np.isin(rows[:,0],(2,4))])<.0002,
                'straight control changed')
        for rate,fps in sorted(set(map(tuple,rows[:,1:3]))):
            which=(rows[:,1]==rate)&(rows[:,2]==fps)
            a,b=stats(old[which]),stats(new[which])
            values.append(dict(view=gate,rate=int(rate),fps=int(fps),count=int(sum(which)),
                               before=a,after=b))
            print(gate,int(rate),int(fps),int(sum(which)),a['axis_200'],b['axis_200'],
                  a['central_150'],b['central_150'],a['near_150'],b['near_150'])
        if j==0:
            lookup=[int(np.flatnonzero((rows[:,0]==part)&(rows[:,1]==0)&(rows[:,3]==i))[0])
                    for _,part,i in VIEWS+[('Half',7,273)]]
            sample=[dict(part=int(rows[i,0]),step=int(rows[i,3]),distance=float(rows[i,5]),
                         eye=rows[i,6:9].tolist(),
                         old_deg=math.degrees(rows[i,9]),new_deg=math.degrees(rows[i,11]),
                         old_m=float(old[i,1]),new_m=float(new[i,1])) for i in lookup]
    write(out,dict(**identity,layout=digest(layout),scanner=digest(tool),hits=sig,
                   positions=len(rows),gates=len(blocks),rays=len(hits)*375,
                   cases=values,sample=sample))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('compare','report'))
    for k in ('site','proof','tool','out'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--layout',type=Path)
    cli.add_argument('--webproof',type=Path)
    a=cli.parse_args()
    if a.action=='compare':compare(a.site,a.proof,a.tool,a.out,a.webproof)
    else:report(a.site,a.proof,a.tool,a.layout,a.out)
