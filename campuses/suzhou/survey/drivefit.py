"""Reproject the western portal, read back sections and test vehicle envelopes.

Native gates of F33.4 / F33.6 from slopefit. The hidden route is hypothetical.
The body test samples static orientations. It is not a driving simulation.
"""
from math import atan,cos,sin,tan
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply,tri,shaft
from geometry import AXIS,read_model
from photogates import assess,command
from shaftcheck import intersect
from slope_frame import FILM,VIEWS
import garage_drive as d
from forumfit import project

# In order: two road contacts, near cap, two outer corners, two soffit ends.
# Missing marks are off the screen. Only the first five are used in the solve.
EYES=([ (1339,861),(1484,1009),(1341,838),(1646,733),(1857,827),(1642,762),(1822,847)],
      [(1415,946),None,(1420,916),(1787,801),None,(1778,837),None])
# Approximate plan footprint + intersection of the two rays with grade.
START=(-76.82,-136.21,.04396,3.315,23.61,1.084)


def targets(x,y,t,w,h,z):
    a=atan(t)
    def p(s,u,b):return x+s*cos(a)-u*sin(a),y+s*sin(a)+u*cos(a),b
    return [p(0,w,-.043),p(0,-w,-.043),p(0,w,z),p(h-.04,w+.258,z),p(h-.04,-w-.258,z),
           p(h-.064,w,.144),p(h-.064,-w,.144)]


def solve(scale=.5):
    def r(v):
        q=targets(*v)
        err=[]
        for c,obs in zip(FILM[:2],EYES):
            px=project(c[:8],q,roll=c[8])
            err.extend(uv-o for uv,o in zip(px[:5],obs[:5]) if o is not None)
        return np.r_[np.ravel(err)/11.,(np.array(v)-START)/np.array([.643,.71,.026,.221,1.21,.176])/scale]
    ans=least_squares(r,START)
    return ans.x


def window(model):
    """Clip using transformed bounds, then retain the original triangles."""
    data,read=read_model(model)
    lo,hi=np.array([[-81.,-141.,-6.73],[-30.,-84.,4.22]])
    c,s=cos(AXIS),sin(AXIS)
    inv=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
    surfaces=[]
    labels=[]
    for p in data['parts']:
        v,f,_,poses=read(p)
        r=np.linalg.norm(np.maximum(abs(v.min(0)),abs(v.max(0))))
        # The broad sphere also covers non-centred source meshes.
        delta=np.maximum(abs(poses[:,:3]@inv-(hi+lo)/2)-(hi-lo)/2,0.)
        for pose in poses[np.linalg.norm(delta,axis=1)<=poses[:,4]*r]:
            q=apply(v,pose)@inv
            if (q.min(0)>hi).any() or (q.max(0)<lo).any():continue
            xyz=q[tri(f)]
            hits=xyz[((xyz.min(1)<hi)&(xyz.max(1)>lo)).all(1)]
            if len(hits):
                surfaces.append(hits)
                labels.extend([p['key']]*len(hits))
    return np.vstack(surfaces),np.array(labels)


def clearance(model):
    tris,labels=window(model)
    hits=shaft(tris,(-80.,-141.,-31.,-84.))
    samples=[]
    for s in np.linspace(.01,d.TOTAL+30.,238):
        for u in np.linspace(-3.012,3.012,13):
            x,y,h=d.sample(s,u)
            col=hits(x,y)
            floor=col[abs(col-h)<.04]
            assert len(floor),(s,u,'no supporting surface',h,col)
            upper=col[col>floor[-1]+.06]
            if s>d.PORT:assert len(upper),(s,u,'missing ceiling')
            gap=upper[0]-floor[-1] if len(upper) else 1000.
            samples.append([s,u,abs(floor[-1]-h),gap])
    table=np.array(samples)
    worst=table[np.argmin(table[:,3])]
    delta=table[:,2].max()
    print('vertical probes',len(samples),'minimum',worst,'max residual',delta)
    assert worst[3]>2.4 and delta<.02
    low=tris.min(1)
    high=tris.max(1)
    poses=0
    first=None
    for u in (-1.519,1.519):
        for s in np.linspace(.03,d.TOTAL+28.,281):
            pos=np.array(d.sample(s,u))
            t=np.array(d.sample(s+.002,u))-d.sample(s-.002,u)
            t/=np.linalg.norm(t)
            left=np.cross([0.,0.,1.],t)
            left/=np.linalg.norm(left)
            frame=np.array([t,left,np.cross(t,left)]).T
            sel=((low<pos+3.47)&(high>pos-3.47)).all(1)
            zone=(tris[sel]-pos)@frame
            pieces=intersect(zone,np.array([-2.405,-.98,.175]),np.array([2.405,.98,2.]))
            if len(pieces) and first is None:
                first=(s,u,np.unique(labels[sel][pieces]))
            poses+=1
    assert first is None,first
    return dict(probes=len(samples),min_headroom_m=round(float(worst[3]),5),
        worst_station_m=round(float(worst[0]),5),max_deck_delta_m=round(float(delta),5),
        body_poses=poses,length_m=d.TOTAL,radius_m=d.R,width_m=2*d.W,
        max_grade=d.GRADE,max_inner_grade=d.GRADE*d.RATIO*d.R/(d.R-d.W))


def run(model,out=None,tool=None,spp=6):
    report=clearance(model)
    constants=[*d.START,tan(d.AX),d.W,d.PORT,d.CROWN]
    fit=solve()
    assert np.allclose(fit,constants,atol=1e-6,rtol=0)
    report['sensitivity']={str(s):solve(s).tolist() for s in (.5,1.,2.)}
    selected=[]
    held=[]
    for obs in EYES:
        # Read the cap overhang and lintel edge, not the nominal inner
        # intersections used when digitising the plan.
        marks=targets(*fit)
        marks[2]=(*d.pos(0,d.W-.028),d.CROWN)
        for j,sign in ((5,1),(6,-1)):
            marks[j]=(*d.pos(d.PORT-.064,sign*(d.W+.024)),.144)
        rows=[(k,'garage_drive' if i<2 else 'garage_drive_wall',p,o)
              for i,(p,k,o) in enumerate(zip(marks,('lip_N','lip_S','cap','top_N',
                                                  'top_S','soffit_N','soffit_S'),obs))]
        selected.append([v for v in rows[:5] if v[-1]])
        held.append([v for v in rows[5:] if v[-1]])
    cam=np.array(FILM[:2])
    report['gates']=assess(model,VIEWS[:2],cam[:,:8].ravel(),selected,held,None,pad=.22,
                           rolls=cam[:,8],out=out,tool=tool,spp=spp)
    for name,gate in report['gates'].items():
        assert max(r['snap_m'] for r in gate['rows'])<.005,name
        assert gate['fit']['rms_px']<17. and gate['other']['rms_px']<25.,name
    return report


if __name__=='__main__':command(run)
