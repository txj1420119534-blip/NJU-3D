"""Curtain wall reflections, compared at the same coordinates in every pass."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_optics import STUDY,LIT,SHA,require,read,digest,write
from slot_filter import FINISH,colour
from eave_pixels import targets,display
from hill_views import INDEX
from PIL import Image

WINDOW=[287,288]


def fetch(folder,measure,frames):
    proof=read(measure/'rays.json')
    require(proof['poses']==SHA and proof['model']==read(folder/'assembly.json')
            and proof['engine']['after']==STUDY and proof['sun']==list(LIT)
            and proof['code']==digest(HERE/'slot_rays.cpp') and
            proof['script']==digest(HERE/'slot_optics.py'),'inputs')
    rays=np.load(measure/'terms.npz',allow_pickle=False)['rays']
    require(rays.shape==(proof['counts'],21) and sha256(rays).hexdigest()==proof['samples'],
            'linear terms')
    rows=rays[np.isin(rays[:,3],WINDOW)].astype(float)
    require(len(rows)==sum(proof['surfaces'][str(j)] for j in WINDOW),'window labels')
    return proof,rows,targets(frames,rows)


def score(pred,truth,mask):
    n=int(mask.sum())
    if not n:return dict(count=0)
    p=pred[mask]
    t=truth[mask]
    return dict(count=n,mae=float(abs(p-t).mean()),p90=float(np.percentile(abs(p-t),90)),
                mean=p.mean(0).tolist(),source=t.mean(0).tolist())


def summary(rows,pred,truth,part):
    frame=rows[:,0].astype(int)
    chosen=frame%6==0
    tests={'fit':part & chosen,'others':part & ~chosen,
           'sky':part & (rows[:,4]<0),'objects':part & (rows[:,4]>=0)}
    return {k:score(pred,truth,v) for k,v in tests.items()}


def fit(folder,measure,frames,out):
    proof,rows,D=fetch(folder,measure,frames)
    i,_,_,kind=rows[:,:4].astype(int).T
    F=rows[:,11:12]
    R,T,P=rows[:,12:15],rows[:,15:18],display(rows[:,18:21])
    results={}
    for j,w in enumerate(WINDOW):
        s=kind==w
        fit=s&(i%6==0)
        coefficients=[]
        for k in range(3):
            r=F[:,0]
            A=np.c_[R[:,k]*(1.-r),R[:,k]*r,T[:,k]*(1.-r)][fit]
            y=D[fit,k]
            init=[.38,.66,.025] if j else [.07,.18,.04]
            lower=[.16,.46,.001] if j else [.004,.08,.001]
            upper=[.81,.99,.14] if j else [.17,.95,.12]
            solve=least_squares(lambda x:display(A@x)-y,init,bounds=(lower,upper),
                                loss='soft_l1',f_scale=8.)
            require(solve.success,'coefficient fit')
            coefficients.append(solve.x.tolist())
        new=display(colour(j,R,T,F))
        before=summary(rows,P,D,s)
        after=summary(rows,new,D,s)
        key=FINISH[j][0]
        results[key]=dict(coefficients=coefficients,before=before,after=after)
        for k in before:
            if not before[k]['count']:continue
            print(key,k,before[k]['count'],before[k]['mae'],after[k]['mae'],flush=True)
        require(after['others']['mae']<before['others']['mae'],'held frame loss')
    doc=dict(source=proof,weights=FINISH,results=results,code=digest(Path(__file__)),
             palette=digest(HERE/'slot_filter.py'))
    write(out,doc)
    require(read(out)==doc,'fit readback')
    print('fit',digest(out),flush=True)


def pixels(folder,imgs,frames,measure,out):
    proof,rows,D=fetch(folder,measure,frames)
    i,x,y,kind=rows[:,:4].astype(int).T
    folders=[read(p/'report.json') for p in imgs]
    for root,doc in zip(imgs,folders,strict=True):
        require(doc['spp']==4 and doc['light']==list(LIT) and doc['gates']==SHA and
                doc['input']==proof['model']['mesh'] and doc['scene']==proof['model']['scene']
                and doc['poses']==digest(root/'lenses.json')==folders[0]['poses'],'camera or model')
        for name,h in doc['photos'].items():
            require(Path(name).name==name and digest(root/'views'/name)==h,'changed frame')
    require(folders[0]['tool']==proof['engine'] and folders[1]['tool']['before']==STUDY and
            folders[1]['tool']['weights']==FINISH and
            folders[1]['tool']['script']==digest(HERE/'slot_render.py') and
            folders[0]['photos']['camera.txt']==folders[1]['photos']['camera.txt'],'renderers')
    # The same 7 by 7 median as targets(). Every selected centre is retained.
    d=np.arange(-3,4)
    stats={}
    for j,w in enumerate(WINDOW):
        P=[np.zeros_like(D) for _ in imgs]
        series={}
        for frame in INDEX:
            pick=(i==frame)&(kind==w)
            if not pick.any():continue
            for root,dest in zip(imgs,P,strict=True):
                with Image.open(root/'views'/f'Lawn{frame:02}.jpg') as src:
                    require(src.size==(960,540),'size')
                    im=np.array(src.convert('RGB'))
                    dest[pick]=np.median(im[y[pick,None,None]+d[:,None],
                                           x[pick,None,None]+d[None,:]],(1,2))
            series[str(frame)]=[score(p,D,pick) for p in P]
        pick=(kind==w)&np.isin(i,INDEX)
        whole=[score(p,D,pick) for p in P]
        print(FINISH[j][0],whole[0]['count'],[k['mae'] for k in whole],flush=True)
        stats[FINISH[j][0]]=dict(whole=whole,views=series)
    doc=dict(versions=[digest(p/'report.json') for p in imgs],stats=stats,
             script=digest(Path(__file__)),probe=digest(measure/'rays.json'))
    write(out,doc)
    require(doc==read(out),'pixels readback')
    print('pixels',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='task',required=True)
    for choice in ('fit','pixels'):
        p=sub.add_parser(choice)
        for k in ('folder','measure','frames'):p.add_argument(k,type=Path)
        if choice=='pixels':p.add_argument('imgs',nargs=2,type=Path)
        p.add_argument('out',type=Path)
    args=vars(cli.parse_args())
    (fit if args.pop('task')=='fit' else pixels)(**args)
