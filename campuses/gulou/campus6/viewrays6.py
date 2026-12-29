"""Verify observed browser pixels against an independent ray calculation."""
import argparse,json,sys
from pathlib import Path
from PIL import Image
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from apron6 import parts,sample
from stills6 import read,digest


def audit(o):
    meta=read(o.gallery/'index.json')
    opts=meta['settings']
    side,b=opts['side'],opts['border']
    page=digest(o.html)
    summary=[]
    for log in o.logs:
        report=read(log)
        if page!=report['sha256'] or report['errors'] or report['requests']:
            raise ValueError(('Browser page',log))
        traces=report['samples']
        found=set()
        old=None
        metrics=[]
        for test in traces:
            index=test['index']
            record=meta['nodes'][index-1]
            if old!=index:
                src=o.gallery/record['atlas']
                if digest(src)!=record['sha256']:raise ValueError('Different atlas')
                with Image.open(src) as im:images=parts(np.asarray(im),side+b*2)
                old=index
            if test['tag'].startswith('start-'):
                found.add(index)
                row=record['node']
                phi,el=map(float,row['pose'].split()[3:5])
                if (abs(test['pitch']-el)>.0006 or abs((test['yaw']+phi+180)%360-180)>.0006
                        or test['title']!=row['title'] or test['fov']!=64):
                    raise ValueError(('Incorrect launch pose',test['tag']))
            # Construct the viewing triad by rotating a level camera. The
            # browser uses direct component formulae. Heading is east of north.
            z,a=np.deg2rad([-test['yaw'],test['pitch']])
            R=np.array([[np.cos(z),-np.sin(z),0.],[np.sin(z),np.cos(z),0.],[0.,0.,1.]])
            L=np.array([[1.,0.,0.],[0.,np.cos(a),-np.sin(a)],[0.,np.sin(a),np.cos(a)]])
            x,y,r,g,blue=np.array(test['pixels']).T
            w,h=test['w'],test['h']
            focal=h/(2*np.tan(np.deg2rad(test['fov']*.5)))
            local=np.column_stack((x+.5-w*.5,np.full(len(x),focal),h*.5-y-.5))
            world=(local@(R@L).T).astype('float32')
            expect=sample(images,side,world)
            got=np.column_stack([r,g,blue])
            gap=abs(got-expect)
            if len(gap)!=187 or gap.mean()>2.5 or np.percentile(gap,99)>11:
                raise ValueError((report['mode'],test['tag'],gap.mean(),np.percentile(gap,99),gap.max()))
            metrics.append(dict(view=test['tag'],node=index,samples=len(x),mae=round(float(gap.mean()),4),
                    p99=round(float(np.percentile(gap,99)),3),maximum=int(gap.max())))
        if len(found)!=(7 if report['mode'] in ['phone','pocket'] else len(meta['nodes'])):
            raise ValueError('Expected all desktop sites or seven mobile stops')
        summary.append(dict(mode=report['mode'],engine=traces[0]['engine'],log=digest(log),observations=metrics))
        print(report['mode'],len(found),'sites',len(traces),'views',
              sum(t['samples'] for t in metrics),'rays',max(t['mae'] for t in metrics),'worst mean error')
    with o.out.open('x') as f:json.dump(dict(page=page,checks=summary),f,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('gallery','html','out'):p.add_argument(k,type=Path)
    p.add_argument('logs',nargs='+',type=Path)
    audit(p.parse_args())
