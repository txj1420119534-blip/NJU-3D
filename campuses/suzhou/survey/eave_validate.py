"""Replay the exposed soffit and probe the entire channel from both sides."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_channel import profile,construct,START,END,GUTTER,SEAM
from shaft_views import pickup,LOOK
from finite import SegmentTree
from revision import require,digest,read,write,model
from check import tri

PIXELS=tuple((x,y) for y in (240,310,375) for x in range(580,957,30))


def norm(a):return a/np.linalg.norm(a)


def east(data,get):
    c=pickup(LOOK)['EastTop']
    e=np.array(c['eye'])
    f=norm(c['target']-e)
    r=norm(np.cross(f,[0,0,1]))
    u=np.cross(r,f)
    tips=[e+29.*norm(f+((x+.5-480)*r+(269.5-y)*u)*36./960/c['lens']) for x,y in PIXELS]
    scene=SegmentTree(data,get,np.vstack([e,tips]))
    hits=[scene.cast(e,p) for p in tips]
    return [None if h is None else [h['key'],h['face'],h['material']] for h in hits]


def sweep(data,row,check):
    # The gutter is tested in its own coordinates. Neither trees nor
    # the fold, wall, bridge or adjacent deck can hide a gap here.
    v,f,m,t=row
    pose,=t
    require(np.array_equal(pose[:3],np.zeros(3)) and pose[-1]==1.,'local origin')
    ident=np.array([[0.,0.,0.,0.,1.]],dtype='<f4')
    doc=dict(parts=[dict(key=GUTTER)],materials=data['materials'])
    tree=SegmentTree(doc,lambda key:(v,f,m,ident),[(4.,-131.,1.),(11.,-65.,15.)])
    names=[a[0] for a in data['materials']]
    above=Counter()
    below=Counter()
    at=[]
    for d in range(START,END,2):
        a,b=profile(d),profile(d+2)
        for s in (.069,.287,.53,.798,.954):
            end=(1-s)*a['x']+s*b['x']
            y=-d-2*s
            for t in np.linspace(.03,.97,21):
                x=SEAM+(end-.027-SEAM)*t
                p,q=(x,y,15.),(x,y,1.)
                h=tree.cast(p,q,0.)
                key=h['material'] if h else 'gap'
                above[key]+=1
                if key in ('paper','gap','white'):at.append([d,float(x),float(y),key])
                if x>4.448:
                    other=tree.cast(q,p,0.)
                    below[other['material'] if other else 'gap']+=1
    print('channel',sum(above.values()),dict(above),'inside',dict(below),
          'exposed',len(at),at[:2],flush=True)
    if check:
        require(not at and not below['gap'],'unclosed channel')
        # Soft ceiling down, east inner edge towards the hall, darker
        # weather-side cover looking west. Check both halves of a quad.
        for key,axis,sign in (('paper',2,-1),('white',0,1),('charcoal',0,-1)):
            a,b,c=v[tri(f[m==names.index(key)])].astype(float).transpose(1,0,2)
            require(len(a)>=54 and np.all(np.cross(b-a,c-a)[:,axis]*sign>0),
                    'inverted '+key)
    return dict(exterior=dict(above),interior=dict(below),errors=len(at))


def run(site,folder,out,final=None):
    data,get=model(site,folder)
    row,stats=construct()
    pair=[sweep(data,get(GUTTER),False),sweep(data,row,True)]
    final_data=data
    if final:
        from eave_inner import extend
        final_data,after=model(site,final)
        finished,web=extend(row)
        stats['web']=web
        require(all(np.array_equal(a,b) for a,b in zip(finished,after(GUTTER),strict=True)),
                'changed channel')
        pair.append(sweep(final_data,finished,False))
        require(pair[-1]['errors']==0 and not pair[-1]['interior'].get('gap'),
                'channel after adding supports')
    else:
        def after(k):return row if k==GUTTER else get(k)
    prior=east(data,get)
    now=east(final_data,after)
    def paper(h):return h is not None and h[0]==GUTTER and h[2]=='paper'
    bad=[i for i,h in enumerate(prior) if paper(h)]
    require(len(bad)==17 and not any(map(paper,now)) and all(now[i][0]==GUTTER for i in bad),
            'EastTop soffit')
    summary=dict(Counter(now[i][2] for i in bad))
    result=dict(before=digest(folder/'campus.json'),after=digest(final/'campus.json') if final else None,
                sample=PIXELS,old=prior,new=now,materials=summary,sweeps=pair,
                channel=stats,script=digest(Path(__file__)))
    write(out,result)
    print('EastTop',summary,digest(out),flush=True)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('site','folder','out'):cmd.add_argument(k,type=Path)
    cmd.add_argument('--final',type=Path)
    run(**vars(cmd.parse_args()))
