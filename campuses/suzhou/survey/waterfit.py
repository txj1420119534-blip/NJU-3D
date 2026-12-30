"""#41 west water street. Fit three gable silhouettes under the locked
V272.70 model. Dimensions use M1 and M2 as priors, not survey measurements.
"""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from courtfit import ud
from west_court_frame import FLIGHT
from clubfit import stats
from photogates import command

# Image points on three separate enlargements in order of the two ridge
# ends (north first) and NW, SW, SE corners. Native positions preserved.
def crop(x,y,w,t,ps):
    return np.array(ps)*w/t+[x,y]


MARKS=[
    crop(2863,729,594.,607,[(193,147),(246,212),(137,190),(184,252),(303,247)]),
    crop(2490,550,676.,880,[(478,154),(571,241),(382,221),(488,290),(636,278)]),
    crop(2440,228,365.,600,[(181,103),(230,160),(98,164),(120,193),(298,198)])]
SEED=np.array([[207.,-2.,7.51,10.27,8.1,2.44],
               [207.,32.8,8.83,10.9,8.6,2.61],
               [206.3,123.8,7.88,10.,8.12,2.32]])
HELD=[4,2,2]


def gable(q):
    x,y,w,d,h,t=q
    return [(x,y+i*d/2,h) for i in (1,-1)]+[
        (x+j*w/2,y+i*d/2,h-t) for j,i in [(-1,1),(-1,-1),(1,-1)]]


def fit(i):
    def cost(q):
        delta=ud(FLIGHT,gable(q))-MARKS[i]
        return np.r_[np.delete(delta,HELD[i],axis=0).ravel()/4.,
                     (q-SEED[i])/[2.,3.,1.41,1.55,1.12,.424]]
    return least_squares(cost,SEED[i]).x

# The pale top above the middle pond. Distinct east-west roof ridge.
PALE=crop(2490,550,676.,880,[(350,43),(496,34),(516,111),(355,128)])


def shed(q):
    x,y,w,d,h,t=q
    return [(x+i*w/2,y+j*d/2,h+t*j/2)
            for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]]


def awning():
    seed=[206.8,58.,9.18,9.5,6.4,1.9]
    def cost(q):
        return np.r_[(ud(FLIGHT,shed(q))-PALE).ravel()/4.71,
                     (q-seed)/[2.,3.,1.03,1.08,.942,.574]]
    return least_squares(cost,seed).x


def clearance(meta):
    import shapely as sh
    from geometry import mapxy,SCALE,rotate,GRID
    from stand_frame import ORIGIN
    x,y=mapxy(*ORIGIN)
    plans={k:sh.Polygon(a) for k,a in meta['meta']['water_street']['bays'].items()}
    homes={}
    for b in meta['meta']['residences']:
        X,Y=mapxy(b['u'],b['v'])
        offset=rotate(X-x,Y-y,-GRID)
        homes[b['key']]=sh.Polygon(np.array(b['plan'])+offset)
    ways={}
    for road in meta['meta']['routes_xy']:
        v=sh.LineString([rotate(u-x,w-y,-GRID) for u,w,z in road['points']])
        if v.intersects(sh.box(180,-44,230,184)):
            ways[road['key']]=v.buffer(road['width']/2)
    gaps=[]
    for k,plan in plans.items():
        others={**homes,**ways,**{a:b for a,b in plans.items() if a>k}}
        for name,p in others.items():
            gaps.append((round(plan.distance(p),4),k,name))
    assert all(a>.15 for a,k,n in gaps),sorted(gaps)[:6]
    return dict(number=len(gaps),nearest=sorted(gaps)[:7])


def run(model,out=None,tool=None,spp=4):
    from geometry import read_model
    from water_frame import WEST,COVER
    from stand_frame import FIELD
    from pufit import hidden
    meta,read=read_model(model)
    parts={v['key']:v for v in meta['parts']}
    samples=[];train=[];test=[];gaps=[]
    for i in range(4):
        if i==3:
            assert np.allclose(awning(),COVER,rtol=0.,atol=.0001)
            key='quay_spans'
            pts=shed(COVER)
        else:
            assert np.allclose(fit(i),WEST[i],rtol=0.,atol=.0001)
            key='quay_shop_'+str(i+1)
            pts=gable(WEST[i])
        vertices=read(parts[key])[0]
        delta=np.linalg.norm(vertices[:,None,:]-pts,axis=2)
        nearest=vertices[np.argmin(delta,axis=0)]
        gaps.extend(delta.min(0).tolist())
        samples.extend(nearest.tolist())
        if i<3:
            residual=ud(FLIGHT,nearest)-MARKS[i]
            train.extend(np.delete(residual,HELD[i],axis=0))
            test.append(residual[HELD[i]])
        else:
            pale=ud(FLIGHT,nearest)-PALE
    report=dict(in_fit=stats(train),held=stats(test),shed=stats(pale),
                gap_m=max(gaps),clearance=clearance(meta),
                hidden=hidden(meta,read,'QuayNear',FLIGHT,FIELD,
                              (2147.,292.,1571.,1571.*9/16),samples[:10]+samples[15:]),
                north=hidden(meta,read,'QuayNorth',FLIGHT,FIELD,
                             (2011.,2.,1320.,742.5),samples[10:15]))
    print('Water street',report,flush=True)
    assert report['gap_m']<.0001 and report['in_fit']['rms']<6.5
    assert report['held']['rms']<21 and report['shed']['rms']<11.
    return report


if __name__=='__main__':
    command(run)
