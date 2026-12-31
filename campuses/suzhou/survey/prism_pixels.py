"""Compare the same F pixels on installed and previous inclined windows."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_solve import FRAMES
from prism_views import GROUPS,cameras
from eave_pixels import targets,display
from slot_statistics import score,STUDY,LIT,SHA
from revision import read,write,digest,require,checked

PANELS=[281,282]


def images(folder):
    h=sha256()
    for i in range(76):h.update((folder/f'F{i:02}.jpg').read_bytes())
    require(h.hexdigest()==FRAMES,'source images')


def fetch(packet,measure):
    proof=read(measure/'rays.json')
    require(proof['poses']==SHA and proof['model']==read(packet/'assembly.json')
            and proof['model']['exchange']==digest(packet/'campus.json')
            and proof['engine']['after']==STUDY and proof['sun']==list(LIT)
            and proof['code']==digest(HERE/'slot_rays.cpp') and
            proof['script']==digest(HERE/'slot_optics.py'),'inputs')
    a=np.load(measure/'terms.npz',allow_pickle=False)['rays']
    require(a.shape==(proof['counts'],21) and sha256(a).hexdigest()==proof['samples'],
            'linear terms')
    rows=a[np.isin(a[:,3],PANELS)].astype(float)
    require(len(rows)==sum(proof['surfaces'][str(j)] for j in PANELS),'selected probes')
    return proof,rows


def rendered(folder,model,rows,key='field'):
    info=read(folder/(key+'.json'))
    poses,size=cameras(key)
    path=folder/key
    for name,h in info['pictures'].items():
        require(Path(name).name==name and digest(path/name)==h,'image file')
    run=read(path/'run.json')
    require(info['assembly']==model and info['size']==size==[960,540] and
            info['poses']==poses and run['frames']==list(poses) and
            run['spp']==4 and not run['motion'] and
            [run[k] for k in ('sun','ambient','exposure')]==list(LIT),'render parameters')
    i,x,y=rows[:,:3].astype(int).T
    values=np.full((len(rows),3),np.nan)
    b=np.arange(-3,4)
    for frame in GROUPS[key]:
        with Image.open(path/f'Lawn{frame:02}.jpg') as image:
            require(image.size==tuple(size),'image shape')
            a=np.array(image.convert('RGB'))
        take=i==frame
        values[take]=np.median(a[y[take,None,None]+b[:,None],x[take,None,None]+b[None,:]],(1,2))
    require(np.isfinite(values).all(),'missing frame')
    return info,values


def common(a,b):
    def encode(r):
        i,x,y,m=r[:,:4].astype(np.int64).T
        key=((i*540+y)*960+x)*300+m
        require(len(np.unique(key))==len(r),'duplicate pixel')
        return key
    _,u,v=np.intersect1d(encode(a),encode(b),assume_unique=True,return_indices=True)
    require(np.array_equal(a[u,:4],b[v,:4]),'pixel identity')
    return a[u],b[v]


def metrics(pred,ref,r):
    stats={}
    for w in PANELS:
        m=r[:,3]==w
        stats[str(w)]=row=[score(a,ref,m) for a in pred]
        print(w,row[0]['count'],[round(k['mae'],3) if k['count'] else None for k in row],
              flush=True)
    return stats


def compare(before,after,old,new,frames,left,right,out):
    images(frames)
    base,a=fetch(before,old)
    revised,b=fetch(after,new)
    require(base['cameras']==revised['cameras'] and base['engine']==revised['engine'],
            'common optics')
    x,y=common(a,b)
    mask=np.isin(x[:,0],GROUPS['field'])
    truth=targets(frames,x)
    all_views=metrics([display(r[:,18:21]) for r in (x,y)],truth,x)
    r=x[mask]
    prev,old_rgb=rendered(left,base['model'],r)
    this,new_rgb=rendered(right,revised['model'],r)
    require(prev['gate']==this['gate'] and
            prev['pictures']['camera.txt']==this['pictures']['camera.txt'],'matched setup')
    pred=[old_rgb,new_rgb]
    whole=metrics(pred,truth[mask],r)
    per_frame={}
    for i in GROUPS['field']:
        pick=r[:,0]==i
        print('frame',i,flush=True)
        per_frame[str(i)]=metrics([v[pick] for v in pred],truth[mask][pick],r[pick])
    doc=checked(dict(series=FRAMES,code=digest(Path(__file__)),geometry=all_views,
                     field=whole,frames=per_frame,counts=[base['surfaces'],revised['surfaces']],
                     images=[digest(p/'field.json') for p in (left,right)],
                     probes=[digest(p/'rays.json') for p in (old,new)]))
    write(out,doc)
    require(read(out)==doc,'score report')
    print('pixels',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('before','after','old','new','frames','left','right','out'):
        cli.add_argument(k,type=Path)
    compare(**vars(cli.parse_args()))
