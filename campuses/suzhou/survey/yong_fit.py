"""Measure repeated bays from the Yong observation table without any photos."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import digest,read,write,checked,require

REF=HERE.parent/'evidence'/'yong-heads.json'
SHA='d7a3631651df9ce34a1587d4c4d44d03d962c66907eff42d480ba815893ff280'
WIDTH=(40.68,41.14,41.35)
PITCH,STEP,OFFSET=3.65,3.64,.445
FIRST=(5.47,5.78,5.85)
HEAD=(5.02,5.02,5.18)
SHAFT=(2.64,2.81,2.94)
SPAN=1.71
CAP=45.34
WIDE=2.32*PITCH/3.53
OPEN=2.30*STEP/3.57


def sign(r):
    return -1 if r%2 else 1


def gauge():
    return dict(pitch=PITCH,step=STEP,origin=FIRST,top=HEAD,shaft=SHAFT,slot=SPAN,
                opening=WIDE,height=OPEN,offset=OFFSET,roof=CAP)


def measure(k,row,scale):
    r,j,a,b,h=np.array(row['headers']).T
    require(len(set(zip(r,j)))==len(r) and r.min()==0 and r.max()<10 and
            j.min()==0 and j.max()==9 and np.all(b>a),'observation table')
    u=(a+b)/(2.*scale)
    depth=h/scale
    wide=(b-a)/scale
    hand=(-1.)**r
    A=np.array([np.ones(len(r)),j,hand,r]).T
    # The drift coefficient absorbs the residual tilt. Keep the model's
    # jamb line vertical. Each band contributes one vertical observation.
    origin,pitch,stagger,drift=np.linalg.lstsq(A,u,rcond=None)[0]
    rows=np.array(sorted(set(zip(r,depth))))
    require(len(rows)==1+r.max(),'vertical bands')
    step,head=np.polyfit(rows[:,0],rows[:,1],1)
    _,left,right=np.array(row['shaft']).T
    slot=(left+right)/(2.*scale)
    span=(right-left)/scale
    def stats(v):
        return dict(count=len(v),mae=np.abs(v).mean(),median=np.median(abs(v)),
                    rms=np.sqrt((v*v).mean()),max_abs=np.abs(v).max())
    # Previous clear width between the two ivory cheeks. Their x limits
    # derive from the original 0.862 and 0.278 metre solids in ren.balcony.
    old=WIDTH[k]/2+(j-4.5)*3.72+(.862-.278)/2
    oldhead=CAP-(4.58+3.78*(9-rows[:,0])+2.694)
    current=FIRST[k]+PITCH*j+OFFSET*hand
    level=HEAD[k]+STEP*rows[:,0]
    return dict(columns=len(j),bands=len(rows),origin=origin,pitch=pitch,drift=drift,
                stagger=stagger,head=head,step=step,wide=np.median(wide),
                shaft=np.median(slot),shaft_width=np.median(span),shaft_bands=len(slot),
                x=[stats(t-u) for t in (old,current)],
                top=[stats(t-rows[:,1]) for t in (oldhead,level)],
                size=[stats(t-wide) for t in (3.72-.862-.278,WIDE)],
                shaft_error=stats(slot-SHAFT[k]))


def report(out):
    require(digest(REF)==SHA,'observations')
    src=read(REF)
    result={}
    for key,frame in src['frames'].items():
        blocks=[measure(k,r,src['scale']) for k,r in enumerate(frame['blocks'])]
        require(len(blocks)==3,'three blocks')
        result[key]=blocks
        for k,row in enumerate(blocks):
            print(key,k,row['columns'],row['bands'],
                  *[(c,round(row[c][0]['rms'],3),round(row[c][1]['rms'],3))
                    for c in ('x','top','size')],flush=True)
    doc=checked(dict(evidence=SHA,gauge=gauge(),frames=result,script=digest(Path(__file__))))
    write(out,doc)
    require(read(out)==doc,'summary')
    print(digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    report(**vars(cli.parse_args()))
