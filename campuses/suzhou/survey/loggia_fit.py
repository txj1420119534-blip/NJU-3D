"""Robust intervals for the loggias at Ren. Keep dimensional assumptions separate."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import read,write,checked,digest,require

TABLE=HERE.parent/'evidence'/'ren-loggias.json'
WALL=22.87
TRAIN=(49,50)

# Use the same bound for the side at the upper and lower opening. The fitted
# offset and widths are slightly incompatible. Give priority to a vertical jamb.
PITCH,STEP=3.53,3.57
AXIS=48.13
OFFSET=.43
LOW=1.46
WIDE=LOW+2.*OFFSET
VENT=1.50
LOUVRE=VENT+2.*OFFSET
HEAD,TOP=4.90,.70
SILL,DROP=2.30,1.10
FAN,SCREEN=2.93,1.80
PODIUM=7.20
CAP=27.24

# Integer row 0 is the top residential balcony, row -1 the blind.
def side(row):
    return 1 if row%2 else -1


def gauge():
    return dict(pitch=PITCH,rise=STEP,centre_from_west=AXIS,offset=OFFSET,
                room=[WIDE,LOW,HEAD,SILL,DROP],blind=[LOUVRE,VENT,TOP,FAN,SCREEN],
                platform_soffit=PODIUM,parapet=CAP,source=digest(TABLE),estimated=True)


def terms(m):
    r,j,y,l,t,a,b,s,d=np.array(m,float).T
    x=(l+t)/2
    glass=(a+b)/2
    v=r<0
    k,p=np.nonzero((r[:,None]==r[None,:])&(j[None,:]==j[:,None]+1))
    f,g=np.nonzero((r[None,:]==r[:,None]+1)&(j[:,None]==j[None,:])&(~v[:,None]))
    q=(2*(r%2)-1)
    return dict(x=x,j=j,r=r,sign=q,glass=glass,pitch=x[k]-x[p],step=y[g]-y[f],
                stagger=(x[f]-x[g])*q[f],slots=(glass[f]-glass[g])*q[f],head=y[r==0],vent=y[v],
                width=(t-l)[~v],shade=(t-l)[v],narrow=(b-a)[~v],slit=(b-a)[v],height=d[~v],
                upper=d[v],shelf=s[~v],grille=s[v])


VERTICAL=('step','head','vent','height','upper','shelf','grille')
EXPECTED=dict(pitch=PITCH,step=STEP,stagger=OFFSET*2,slots=0.,head=HEAD,vent=TOP,
              width=WIDE,shade=LOUVRE,narrow=LOW,slit=VENT,height=SILL,upper=FAN,
              shelf=DROP,grille=SCREEN)
# The clear upper opening of the previous repeated loggia, between
# its two jambs, had the same centre on all storeys.
BEFORE=dict(pitch=3.72,step=3.78,stagger=0.,slots=0.,width=3.72-.862-.278,
            height=2.694-.972)


def errors(values,t):
    a=abs(values-t)
    return dict(median=float(np.median(a)),p90=float(np.percentile(a,90)))


def result(rows,span):
    data={}
    for k,t in EXPECTED.items():
        a=rows[k]
        v=a[np.isfinite(a)]*(span if k in VERTICAL else 1.)
        row=dict(count=len(v),observed=float(np.median(v)),after=errors(v,t))
        if k in BEFORE:row['before']=errors(v,BEFORE[k])
        data[k]=row
    return data


def run(out):
    table=read(TABLE)
    require(table['script']==digest(HERE/'loggia_read.py') and
            table['width_m']==50.4 and set(table['readings'])=={'49','50','51','53'},'readings')
    samples={int(k):terms(v) for k,v in table['readings'].items()}
    fit={k:np.concatenate([samples[i][k] for i in TRAIN]) for k in samples[49]}
    c=samples[53]
    height_est=WALL*np.median(fit['step'])/c['step']
    edge=CAP-float(np.median(height_est))
    station=float(np.nanmedian(fit['glass']+np.median(fit['pitch'])*fit['j']))
    require(abs(edge-PODIUM)<.024 and abs(station-AXIS)<.009,'origin')
    results={k:result(r,WALL if k!='C' else CAP-PODIUM) for k,r in
             [('A49_50',fit),('A51',samples[51]),('C',c)]}
    for key,cells in results.items():
        print(key,[(k,a['count'],round(a['observed'],3),round(a['after']['median'],3))
                   for k,a in cells.items() if k in BEFORE],flush=True)
        for name in ('pitch','stagger','width'):
            f=cells[name]
            require(f['count']>10 and f['after']['median']<f['before']['median'],
                    (key,name,'no improvement'))
    require(all(abs(v['observed']-EXPECTED[k])<.061 for k,v in results['A49_50'].items()),
            'fixed spacing')
    print('soffit',edge,'centre',station,flush=True)
    doc=checked(dict(script=digest(Path(__file__)),geometry=gauge(),statistics=results,
                     axis_estimate_m=station,soffit_estimate_m=edge,
                     soffit_range_m=np.percentile(CAP-height_est,[10,90]).tolist()))
    write(out,doc)
    require(read(out)==doc,'fit evidence')
    print('controls',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    run(**vars(cli.parse_args()))
