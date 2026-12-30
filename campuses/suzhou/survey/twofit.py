"""#13. Joint V125 and V274 geometry, then read the actual corner vertices."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from geometry import GRID,read_model,rotate
from photogates import command
from two_frame import JOINT,GROUND,NOTCH,L,C,ROOF,PAR
from stand_frame import ORIGIN,AIR,DX
from civic import xyz
from forumfit import project
from visibility import hits

# Widths 913 of V125 crop (1282,566 + 812 by 456) and 1177 of V274 full.
AERIAL=np.array([(206,20),(524,34),(154,95),(479,108),
                 (114,143),(452,154),(64,221),(401,236),
                 (153,137),(478,149),(65,263),(399,276),
                 (531,68),(830,78),(482,139)])
BALL=np.array([(244,288),(689,282),(244,437),(689,437),
               (631.6,145.6),(1021.6,137.6),(1033.9,173.3),(630.3,180.),
               (598.4,186.8),(286,193.)])
AHOLD=[2,5,7,9,10]
BHOLD=[3,5,8]
GOAL=np.array([[DX+i*3.66,-52.42,z] for z in [2.44,-.019] for i in [1,-1]])


def contours(c):
    w,e,n,d,b,s,top,h,L,R,N,H,Y,g=c
    roof=[(x,y,top) for y in [n,d,b,s] for x in (w,e)]
    slab=[(x,y,h) for y in [d,s] for x in (w,e)]
    east=[(L,N,H),(R,N,H),(L,Y,H)]
    air=roof+slab+east
    goal=[(e,n,top),(w,n,top),(w-1.137,n+g,h),(e+.13,n+g,h),*east[:2]]
    return np.array(air),np.vstack([GOAL,goal])


def sky(points):
    return (project(AIR[:8],points,roll=AIR[8])-[1282.,566.])*913./812


def pitch(q,points):
    return project(q[:8],points,roll=q[8])


def result(c,q):
    a,b=contours(c)
    return sky(a)-AERIAL,pitch(q,b)-BALL


def solve13():
    c0=np.array([82.,130.,-166.,-213.,-242.,-286.,29.51,23.89,
                 134.,179.,-171.,25.12,-213.,1.78])
    cs=np.array([2.32,2.3,3.42,3.73,3.56,4.478,1.745,1.463,
                 2.53,2.772,2.768,1.341,2.728,1.253])
    p0=np.array([123.,-35.,1.316,-86.,1.,1050.,588.5,331.,0.])
    ps=np.array([7.,6.,.472,11.,5.,237.,9.,9.,.013])
    def fn(v):
        c,q=v[:len(c0)],v[len(c0):]
        a,b=result(c,q)
        return np.r_[(c-c0)/cs,(q-p0)/ps,np.delete(a,AHOLD,axis=0).ravel()/2.74,
                     np.delete(b, BHOLD,axis=0).ravel()/2.43]
    opt=least_squares(fn,np.r_[c0,p0])
    assert opt.success
    return opt.x[:len(c0)],opt.x[len(c0):]


def read_points(meta,read):
    c,s=rotate(1.,0.,-GRID)
    axes=np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    cloud={}
    origin=xyz(ORIGIN,0.,0.,0.)
    for item in meta['parts']:
        key=item['key']
        if key not in ('west_field','two_cage','two_c','two_d'):continue
        v,f,m,t=read(item)
        assert len(t)==1
        cloud[key]=(apply(v,t[0])-origin)@axes
    trees={k:cKDTree(t) for k,t in cloud.items()}
    def nearest(name,pts):
        d,i=trees[name].query(pts)
        assert np.max(d)<.364,(name,d)
        return cloud[name][i]
    a,b=contours(JOINT)
    # Two maps show a recess. Compare the rear shoulder in V125 with
    # a separate curtain edge in V274; retain the single-plane result too.
    a[12]=(L,C,ROOF)
    b[8]=(NOTCH,C,PAR)
    a[:12]=nearest('two_cage',a[:12])
    a[12:]=nearest('two_c',a[12:])
    b[4:6]=nearest('two_cage',b[4:6])
    b[6:8]=nearest('two_d',b[6:8])
    b[8:]=nearest('two_c',b[8:])
    # Goal endpoints refer to the post axes, not the bright outside edge.
    posts=cloud['west_field']
    for i,(x,y,z) in enumerate(GOAL):
        rim=posts[(abs(np.hypot(posts[:,0]-x,posts[:,1]-y)-.064)<.0005)
                  &(abs(posts[:,2]-z)<.012)]
        assert len(rim)>=8,(i,rim)
        b[i]=np.mean(rim,axis=0)
    return a,b


def metrics(err,held):
    rms=np.linalg.norm(err,axis=1)
    train=np.array([i not in held for i in range(len(err))])
    return dict(fit_n=int(sum(train)),held_n=int(sum(~train)),
                fit=float(np.mean(rms[train]**2)**.5),held=float(np.mean(rms[~train]**2)**.5),
                delta_px=err.round(3).tolist())


def sight(meta,read,key,camera,width,points,start=(0.,0.)):
    eye=xyz(ORIGIN,*camera[:3])
    view=meta['cameras'][key]
    assert np.linalg.norm(np.subtract(view['eye'],eye))<.001
    assert abs(view['lens']-camera[5]*36/width)<.0001
    assert np.linalg.norm(np.subtract(view['offset'],
           [(camera[6]-start[0])/width-.5,(camera[7]-start[1])/width-9/32]))<.0001
    rays=hits(meta,read,eye,[xyz(ORIGIN,*p) for p in points],pad=.387)
    return [dict(index=i,part=t['part'],gap_m=round(float(t['foreground_m']),3))
            for i,t in enumerate(rays) if t['blocked']]


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    c,q=solve13()
    assert max(abs(c-JOINT))<.0003 and max(abs(q-GROUND))<.0003
    u,v=result(c,q)
    a,b=read_points(meta,read)
    report=dict(datum=JOINT,pose=GROUND,
                simple_air=metrics(u,AHOLD),simple_field=metrics(v,BHOLD),
                air=metrics(sky(a)-AERIAL,AHOLD),field=metrics(pitch(q,b)-BALL,BHOLD),
                v125=sight(meta,read,'LabTwoFlight',AIR,812.,a,(1282.,566.)),
                v274=sight(meta,read,'LabGoal',GROUND,1177.,b))
    print('two views',report,flush=True)
    assert report['air']['fit']<3. and report['air']['held']<4.78
    assert report['field']['fit']<2.4 and report['field']['held']<6.6
    return report


if __name__=='__main__':
    command(run)
