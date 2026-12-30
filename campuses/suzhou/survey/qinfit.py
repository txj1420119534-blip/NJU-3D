"""Raking view of the west end of the Qin podium, V272.70.
Do not extrapolate a measured height for the hidden east wing.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from clubfit import stats
from courtfit import ud
from west_court_frame import FLIGHT
from photogates import command
from geometry import read_model
from pufit import hidden
from stand_frame import FIELD

# SW, NW, first peak, valley, second peak and slope samples at the
# front, then the low roof over the water and the covered connector.
CORNERS=[(352.,242.),(195.,55.),(535.,92.),(639.,159.),(769.,85.)]
RAKE=[(420.,170.),(470.,131.),(495.,118.),(520.,101.),(745.,99.)]
WATER=[(161.,386.),(404.,378.),(478.,321.),(605.,466.),(830.,445.)]
M1=np.array([212.,233.73,159.86,180.86,7.948,218.39,222.94,227.16,12.54,9.82,12.71])
QUE=np.array([204.26,212.47,157.08,3.934,216.99,224.62,145.44,160.31,4.04])


def photo(Q):return (ud(FLIGHT,Q)-[2310.,0])*986/458


def gable(q):
    x,X,y,Y,z,l,v,r,u,b,d=q
    return np.array([(x,y,z),(x,Y,z),(l,y,u),(v,y,b),(r,y,d)])


def seam(q):
    Q=photo(gable(q))
    delta=[]
    for (x,y),(i,j) in zip(RAKE,[(0,2)]*4+[(3,4)]):
        u,v=Q[i];a,b=Q[j]
        delta.append(v+(b-v)*(x-u)/(a-u)-y)
    return np.array(delta)


def low(q):
    x,X,y,z,l,r,a,b,h=q
    return np.array([(x,y,z),(X,y,z),(l,b,h),(l,a,h),(r,a,h)])


def fit():
    def cost(q):
        return np.r_[((photo(gable(q))-CORNERS).ravel()/6.71),seam(q)[::2]/4.37,
                     (q-M1)/[.433,1.,.63,.752,.46,.821,.63,.81,.61,.47,.661]]
    def awning(q):
        return np.r_[(photo(low(q))-WATER)[:4].ravel()/6.17,
                     (q-QUE)/[.634,.279,1.34,.471,.31,.286,.58,.65,.304]]
    return least_squares(cost,M1).x.round(6),least_squares(awning,QUE).x.round(6)


def run(model,out=None,tool=None,spp=4):
    from qin_frame import PEAK,LOW
    meta,read=read_model(model)
    a,b=fit()
    assert np.allclose(a,PEAK,rtol=0.,atol=.00001) and np.allclose(b,LOW,rtol=0.,atol=.00001)
    roof=next(v for v in meta['parts'] if v['key']=='dorm_27_a_ridge')
    pts=read(roof)[0]
    targets=np.vstack([gable(a),low(b)])
    dist=np.linalg.norm(pts[:,None,:]-targets,axis=2)
    actual=pts[np.argmin(dist,axis=0)].astype(float)
    delta=(photo(actual)-np.vstack((CORNERS,WATER)))*458/986
    mask=hidden(meta,read,'QinFlight',FLIGHT,FIELD,(2111.,0.,724.,407.25),actual)
    report=dict(trial=a.tolist(),low=b.tolist(),gable=stats(delta[:5]),
                rake_held=stats(seam(a)[1::2]*458/986),awning=stats(delta[5:-1]),
                awning_held=stats(delta[-1:]),nearest=dist.min(0).tolist(),hidden=mask)
    print('Qin',[(k,round(r['rms'],3)) for k,r in report.items() if type(r)==dict],mask,flush=True)
    assert max(report['nearest'])<.001
    return report


if __name__=='__main__':
    command(run)
