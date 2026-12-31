"""High treads on the Nanyong approach. Local metres, frame F at 960 x 540.

Measurements by visible lamp centroid. Refs and rights in NOTICE.txt. At
25 fps take presentation times from 72.0 to 74.2 s, not frame numbers in
a partial stream. The 74.4 and 74.6 s frames have cleared the steps.
Both camera scale and step heights remain inferred. No photo is embedded.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares,minimize_scalar

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stair_measure import lamp_xyz,proj
from stair_frame import CAMERAS as C,require
from stair_replay import write,digest

# West coping and lower edge. Bridge centre and west end. Negative is missing.
WEST=np.array([[-13.25,-130.646,23.94],[-13.25,-130.592,9.126],
 [0.,-113.97,18.593],[0.,-113.97,13.486],[-13.24,-113.97,18.593],[-13.24,-113.97,13.486]])
ANCHOR={
1: [(351,78),(322,270),(-1,220),(-1,268)],
4: [(332,50),(303,264),(-1,213),(-1,263)],
6: [(315,28),(281,260),(-1,208),(-1,261)],
9: [(-1,-1),(242,253),(-1,201),(-1,258),(394,205),(394,262)],
11:[(-1,-1),(139,236),(-1,185),(-1,253),(378,191),(375,255)],
12:[(-1,-1),(-1,-1),(-1,166),(-1,244),(361,172),(352,249)]}
# First riser (zero-based), then image x,y centres in order up the stair.
# Missing and partially obscured lights are excluded from pair counts.
OBS={
 1:(18,[(454,494),(503,452),None,(506,384),None,None,(494,353),(508,347),
         (495,342),(507,338),(499,335),(509,331),(500,328),(509,326),None,(509,323),(503,321),(510,319)]),
 2:(19,[(499,505),None,None,None,(507,371),(492,358),(508,351),(495,346),
         (507,340),(498,337),(509,333),(500,330),(509,327),None,(510,324),(503,322),(510,320)]),
 3:(20,[(472,440),(505,416),(481,396),(507,382),(490,364),(507,356),(493,350),(508,344),
         (497,339),(509,335),(499,331),(509,328),None,(510,325),(502,322),(509,320)]),
 4:(22,[(474,416),(506,396),(488,371),(507,362),(492,354),(507,348),(497,342),
         (509,337),(498,333),(509,330),None,(510,326),(502,323),(510,321)]),
 5:(21,[(502,492),(466,446),(506,418),(485,382),(507,370),(489,361),(507,352),
         (496,345),(509,340),(498,336),(509,332),(501,330),(510,327),(502,325),(510,322)]),
 6:(22,[(451,500),(506,453),(481,396),(507,381),(487,369),(507,359),(495,349),
         (509,343),(497,339),(510,334),(501,332),(510,328),(502,326),(510,323)]),
 7:(23,[(506,518),(476,417),(507,397),(484,381),(508,368),(494,355),(510,348),
         (496,342),(509,337),(500,334),(511,331),(501,327),(510,324)]),
 8:(24,[(470,447),(508,419),(481,397),(508,381),(492,362),(510,354),(496,347),
         (510,341),(500,336),(511,332),(501,330),(511,326)]),
 9:(24,[(458,501),(509,455),(475,422),(509,399),(491,371),(511,361),(494,353),
         (511,346),(499,340),(511,336),(501,332),(511,329)]),
 10:(25,[(511,518),(466,460),(510,425),(489,383),(512,370),(493,360),(511,352),
          (499,344),(512,339),(500,334),(511,330)]),
 11:(28,[(475,477),(519,438),(486,410),(516,390),(497,365),(515,356),(499,349),(514,343)]),
 12:(32,[(493,443),(526,415),(496,394),(521,378)])}
GUESS={1:C[-1],4:[.18,-149,4.1,97,13,314,2],5:[.18,-148,4.2,97,13,315,2],
6:[.18,-147.4,4.3,97,13,316,2],8:[.18,-145,4.7,97,13,316,2],9:[.18,-144,4.9,97,13,317,2],
10:[.18,-143,5.1,97,13,317,2],11:[.1,-141,5.4,97,13,318,2],12:[.1,-138,5.9,97,13,318,2]}
for k in (2,3,7):
    GUESS[k]=[.2,-151.42+(k-1)*.745,3.76+(k-1)*.116,96,13,314,2]
HOLD={2,5,9,11,12}
def rms(d):
    return float(np.sqrt(np.mean(np.asarray(d)**2)))


def rays(i):
    start,samples=OBS[i]
    pairs={j:xy for j,xy in enumerate(samples,start) if xy}
    rows=np.array(sorted(pairs))
    obs=np.array([pairs[int(j)] for j in rows])
    left=np.array([k for k,j in enumerate(rows) if j>=24 and j%2==0 and j+1 in rows])
    return rows,obs,left


def midpoints(i):
    rows,obs,left=rays(i)
    lower=rows<24
    centre=np.where(lower,np.where(rows%2,.16,-.16),0.)
    points=lamp_xyz(rows,centre)
    marks=np.asarray(ANCHOR.get(i,[]))
    seed=GUESS[i]
    def parts(v):
     err=proj(v[None],points)[0]-obs
     g=(proj(v[None],WEST[:len(marks)])[0]-marks)[marks>=0] if len(marks) else np.empty(0)
     # Only use the midpoint above step 24, never the lateral order.
     return err[lower].ravel(),(err[left]+err[left+1]).ravel()*.5,g
    def score(v):
     a,b,g=parts(v)
     return np.r_[a/2.8,b/2.,g/8.,(v-seed)/[.6,1.8,.48,1.8,1.4,9.,1.7]]
    result=least_squares(score,seed,loss="soft_l1",f_scale=2.)
    return result.x,parts(result.x)


def project(v,i,mode,span):
    rows,obs,left=rays(i)
    x=np.where(rows%2,span,-span) if mode!='original' else np.where(rows%2,-.358,.358)
    if mode=='shift':x=np.where(rows>=32,x-.966,x)
    pred=proj(v[None],lamp_xyz(rows,x))[0]
    target=obs[left+1,0]-obs[left,0]
    gap=pred[left+1,0]-pred[left,0]
    return target,gap,(pred-obs)[rows>=24]


def fit():
    poses={i:midpoints(i) for i in sorted(OBS)}
    def measure(test,mode,span):
        arrays=[project(v,i,mode,span) for i,(v,_) in poses.items() if (i in HOLD)==test]
        a,b,x=[np.concatenate(a) for a in zip(*arrays)]
        return dict(pairs=len(a),centres=len(x),correct=int((a*b>0).sum()),
                    delta_px=rms(a-b),u_px=rms(x[:,0]),v_px=rms(x[:,1]))
    def score(span):
        return measure(False,'test',span)['delta_px']
    measured=minimize_scalar(score,bounds=(.06,.46),method='bounded')
    require(measured.success and .18<measured.x<.182,'pair calibration')
    policy={'initial':('original',.358),'continued':('test',.16),
            'free':('test',float(measured.x)),'A19':('shift',.177)}
    views=[]
    for i,(v,(lo,m,g)) in poses.items():
        views.append(dict(seconds=round(72.+(i-1)/5,2),pose=v.tolist(),held=i in HOLD,
                          lower=lo.tolist(),centres=m.tolist(),building=g.tolist()))
    result={key:dict(half_m=span,train=measure(False,mode,span),held=measure(True,mode,span))
            for key,(mode,span) in policy.items()}
    st=result['continued']
    require(st['train']['correct']==st['train']['pairs']==38 and
            st['held']['correct']==st['held']['pairs']==23 and
            st['held']['delta_px']<1.7 and result['initial']['held']['delta_px']>65
            and result['A19']['held']['u_px']>29,'unexpected control error')
    return dict(views=views,policy=result,source=digest(Path(__file__)))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('file',type=Path)
    target=cli.parse_args().file
    doc=fit()
    write(target,doc)
    print(doc['policy']['continued'],digest(target))
