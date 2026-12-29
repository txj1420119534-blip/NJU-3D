"""Joint screen fit for main-building interior A23 and the four FPV views.

The plan offset and size priors are assumptions. The fit is deliberately
independent of any local reference files. Horizontal and vertical pixel
observations are read at the gates in moon_frame.VIEWS. The FPV is cropped
and stabilised so each gate has a slightly different effective focal length.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess, command
import moon_frame as frame

# For each panel: top L/R, base L/R, aperture L/top/R, reveal feet L/R.
# The second and third screens have no opening. One mostly hides the last.
PHOTO=[
 [(705,271),(824,279),(705,535),(824,534),(719,477),(765,432),(810,477),(742,535),(781,534)],
 [(545,317),(648,306),(545,520),(648,524)],
 [(478,362),(532,350),(478,503),(532,510)],
 [(468,387),None,(468,496)]]
DRONE=[
 [(321,113),(377,119),(318,232),(375,231),(326,206),(347,186),(368,206),(336,232),(357,232)],
 [(340,92),(406,98),(340,234),(406,233),(347,204),(372,179),(398,205),(360,233),(386,233)],
 [(343,51),(435,57),(343,242),(435,241),(355,202),(389,168),(423,202),(372,242),(406,241)],
 [None,None,(303,263),(478,260),(325,187),(390,121),(456,187),(359,262),(424,261)]]
SIDE=[[],[(1,2,(126,284)),(1,3,(233,349)),(2,3,(279,254))],[(2,3,(251,279))],[],[]]

# Weak observations on round column centres, including the partially hidden
# bases. Do not treat these as known immovable ground control points.
POSTS=[[(0,0,(409,538)),(0,1,(382,509)),(1,0,(779,519))],
       [(0,1,(107,242)),(1,1,(445,248))],
       [(0,1,(47,258)),(1,1,(506,258))],
       [(0,2,(231,235)),(1,2,(491,235)),(1,1,(667,335))],
       [(0,2,(158,242)),(1,2,(574,251))]]
X,D=-5.82,68.72
SHAPE=[2.4,5.25,1.14,.908,.429,10.,2.6,5.,65.,2.6,10.,75.,17.8,-8.]
SIGMA=[.12,.12,.07,.06,.026,25.,1.2,2,28,1.2,2,32.,2.8,16.]
EYES=np.array([[2.,-55,1.6,-107,0,760,540,451],
               *[[-5.8,-D-y,1.15,-90,-1,360,378,212.5] for y in (2,4,8,12)]])
GATE_SIGMA=[[4,4,.15,10,.12,65,10,11],[.32,2,.24,2.,2.,19,4,3]]
POST_INIT=[.49,-8.67,-70.8,7.65]


def screens(p):
    a,x,y,b,u,v,c,t,e=p[5:]
    return [(X,-D,a),(X+x,-D-y,b),(X+u,-D-v,c),(X,-D-t,e)]


def nodes(panel,p):
    w,h,d,r,k=p[:5]
    return [frame.local(panel,u,z) for u,z in [
        (-w/2,h),(w/2,h),(-w/2,0),(w/2,0),(-r,d),(0,d+r),(r,d),(-k,0),(k,0)]]


def marks(i,held=False):
    rows=enumerate(PHOTO) if i==0 else [(3,DRONE[i-1])]
    return ([(j,k,q) for j,row in rows for k,q in enumerate(row)
             if q and (k>=6)==held]+([] if held else SIDE[i]))


def separate(a):
    return a[:14],a[14:-4].reshape(-1,8),a[-4:]


def error(a):
    p,c,b=separate(a)
    err=list((p-SHAPE)/SIGMA*2.1)
    panels=[nodes(panel,p) for panel in screens(p)]
    for i,cam in enumerate(c):
        err.extend((cam-EYES[i])/GATE_SIGMA[int(i>0)]*1.5)
        target=marks(i)
        pix=project(cam,[panels[j][k] for j,k,q in target],trial=True)
        err.extend((pix-[q for j,k,q in target]).flatten())
    err.extend((b-POST_INIT)/[.15,.08,.28,.16])
    for cam,rows in zip(c,POSTS):
        e=project(cam,[[b[i],b[2]-j*b[3],0] for i,j,q in rows],trial=True)
        err.extend((e-[q for i,j,q in rows]).flatten()*.13)
    err.extend(np.diff(c[1:,5])*.145)
    return err


def run(model,out=None,tool=None,spp=6):
    solution=least_squares(error,np.r_[SHAPE,EYES.flatten(),POST_INIT],max_nfev=400)
    assert solution.success
    p,c,b=separate(solution.x)
    q=[frame.SPAN,frame.HEIGHT,frame.CENTRE,frame.RADIUS,frame.NECK]
    assert np.max(np.abs(np.array(screens(p))-frame.PANELS))<.003
    assert np.max(np.abs(p[:5]-q))<.001
    assert np.max(np.abs(b-[frame.EAST,frame.WEST,frame.FIRST,frame.PITCH]))<.001
    points=[nodes(panel,q) for panel in frame.PANELS]
    def samples(held):
        return [[(f'screen{j+1}.{k}','atrium_moon',points[j][k],v)
                for j,k,v in marks(i,held)] for i in range(len(c))]
    data=assess(model,frame.VIEWS,c.flatten(),samples(False),samples(True),None,
                pad=.07,out=out,tool=tool,spp=spp)
    rows=[r for view in data.values() for r in view['rows']]
    assert max(r['snap_m'] for r in rows)<.002
    return dict(views=data,panels=frame.PANELS,panel_dimensions=q,
                column_rows=b.round(4).tolist(),post_observations=sum(map(len,POSTS)))


if __name__=='__main__':command(run)
