"""Additional oblique check independent of the lettering in F.

The locations and hand observations below are study data. See survey/README.
The A13/V127 cameras remain the original canopy solutions. A15 is estimated
as a shifted architectural view using walls, roof and bridge, never letters.
"""
import numpy as np
from scipy.optimize import least_squares

from field_frame import VIEWS
from forumfit import project
from link_frame import point
from visibility import hits
from stair_frame import A15,require

# Inner and outer red wall, east terminal, east gable, canopy and back post,
# return sill, south face of the crossing. Last three points held separately.
A=np.array([[9.603,-157.475,3.986],[14.396,-157.475,3.986],[9.603,-149.711,3.986],
             [11.841,-149.249,25.509],[17.812,-149.249,25.509],[11.841,-139.54,25.509],
             [20.83,-148.446,24.382],[13.626,-153.42,6.875],[13.47,-154.49,7.2],
             [11.92,-139.54,6.14],[0,-113.97,18.593],[0,-113.97,13.486]])
B=np.array([[834,562],[891,584],[584,601],[645,75],[699,140],[483,247],
             [727,229],[735,493],[822,524],[484,605],[0,0],[0,0]])
dev=np.array([[6,6],[8,6],[7,7],[18,11],[15,10],[16,16],[18,12],
              [25,18],[22,10],[0,0],[0,0],[0,0]],float)
view=np.array([-2,-164.,2.,44.,0.,535.,540.,654.,0.])
prior=np.array([6,5,.58,14,.22,111.,33.,43.,.004])


def projection(c,a):
    return project(c[:8],a,roll=c[8],trial=True)

# (index of the left or right front-edge point, u, v). A13 and V127 are
# small distant targets. Do not infer sub-pixel accuracy from those checks.
CHECKS=[
    [('A13',VIEWS[0][2],(*VIEWS[0][3],0.)),
     [(0,480,544),(1,536,544),(5,516,537),(7,565,534)]],
    [('V127',VIEWS[1][2],(*VIEWS[1][3],0.)),
     [(0,654,680),(1,746,680),(4,711,664),(5,764,664),(6,818,654)]],
    [('A15',(1080,769),A15),
     [(1,501,700),(3,623,670),(5,201,642),(6,263,634),(7,391,641)]]]
SILL=np.array([[658,299],[674,299],[693,299],[710,300],[739,298],[793,294],[931,278]])


def camera15():
    def score(c):
        uv=projection(c,A)
        # Same bridge has a different vanishing direction from the glass wall.
        bridge=uv[10:,1]-np.array([463.8+.211*(uv[10,0]-185),539.+.146*(uv[11,0]-185)])
        return np.r_[((uv-B)/np.where(dev>0,dev,1e8))[dev>0],(c-view)/prior,bridge/6.]
    result=least_squares(score,view,loss='soft_l1')
    require(result.success and abs(result.x-A15).max()<.001,'A15 camera')
    return result.x


def distant(data,block,ends,numerics,trace=False):
    checks={}
    for (key,size,camera),refs in CHECKS:
        idx=[r[0] for r in refs]
        pixels=np.array([r[1:] for r in refs])
        uv=projection(camera,ends[idx])
        err=uv-pixels
        info=dict(gate=size,points=idx,predicted=uv.round(2).tolist(),
                  dx=numerics(err[:,0]),dy=numerics(err[:,1]),
                  displacement=numerics(np.linalg.norm(err,axis=-1)))
        if trace:
            rays=hits(data,block,point(*camera[:3]),[point(*pt) for pt in ends[idx]],pad=.06)
            info['rays']=rays
            ok=np.array([not r['blocked'] for r in rays])&(uv>=0).all(axis=1)&(uv<size).all(axis=1)
            info['visible']=numerics(np.linalg.norm(err[ok],axis=-1))
        checks[key]=info
    return checks


def return_sill(c,proj,numerics):
    """Challenge the station with F and an unrelated gate. Do not move glass."""
    camera=camera15()
    def observations(pt):
        return proj(c,np.array([pt]))[:,0]-SILL
    def fit(take):
        def score(x):
            return np.r_[observations(x)[take].ravel()/4,
                         (np.asarray(x)-[11.92,-139.54,6.14])/[.5,1.7,.58]]
        sol=least_squares(score,[11.92,-139.54,6.14],loss='soft_l1')
        require(sol.success,'sill fit')
        return sol.x
    result={}
    for name,p in [('built',A[9]),('first5',fit(np.arange(5))),('all',fit(np.arange(7)))]:
        diff=observations(p)
        a15=projection(camera,np.array([p]))[0]-B[9]
        result[name]=dict(xyz=p.tolist(),F=diff.round(2).tolist(),
                          early=numerics(np.linalg.norm(diff[:5],axis=1)),
                          late=numerics(np.linalg.norm(diff[5:],axis=1)),
                          A15=a15.round(2).tolist())
    return dict(camera=camera.tolist(),control=numerics((projection(camera,A)-B)[dev>0]),
                scenarios=result)
