"""Cladding courses on pier 48. Test the southern view jointly with V125.

All coordinates are in the frame used by northfit. Image coordinates were
read on architecture in the 1212 x 909 image. The joint solution defines
the proportions of a possible counterpart, not a new position for the
western pier. Reject that heading using the distant residence wings.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import numpy as np
from scipy.spatial import cKDTree
from geometry import read_model
from photogates import command
from visibility import hits
from civic import xyz
from courtfit import image
from scipy.optimize import least_squares
import north_frame as m
from northfit import mark,gp,OBS,slit,LOWER

FRONT=np.array([[153,51,399,22],[155,98,400,71],[156,143,402,121],
    [158,190,403,171],[159,235,404,220],[160,281,406,269]])
SIDE=np.array([[441,100],[485,131],[642,165],[101,104],[29,232],[28,266]])
initial=np.array([194.,272.,1.63,107.,1.,1082.,606.,454.5,-.004,8.67,.913,1.54,1.491,10.061])
sigma=np.array([7.,7.,.32,16.,9.,360.,22.,22.,.035,1.22,.161,.73,.711,2.8])


def anchors(t):
    z,r,y,w,deep=t[9:14]
    X,Y,D,H,B,K,R,W,T,L,S,Z,LONG,M,N,U,O=t[14:]
    A=N+U
    B0=S+O
    u,v=X+R+W,Y+T-.273
    return np.array([*[(x,B0,z-j*r) for j in range(6) for x in (N,A)],
            (A,B0+y,z-r),(A,B0+y+w,z-r),
            (A,B0+deep,Z+.02182*(A-L+.231*(O+deep))-M-.086),
            (u,v,H-.197),(u-W/2+.933,v,6.87),(u-W/2+.933,v,6.05)])


def solve(weak=False,freeze=False,balance=4.):
    target=np.vstack((FRONT.reshape(-1,2),SIDE))
    weight=np.r_[np.ones(12)*1.8,2.7,2.7,6.,5.,7.,7.]
    if weak:weight[-3:]=1e9
    sigma1=np.r_[sigma,[1.5,4.7,1.21,1.,2.8,.315,1.14,.84,3.64,1.39,3.81,1.01,2.67,1.2,1.22,1.1,1.34]]
    if freeze:sigma1[-17:]=.000001
    ini=np.r_[initial,m.AIR_ONLY]
    def cost(t):
        d=image(t[:9],anchors(t))-target
        q=t[14:]
        e=gp(mark(q))-OBS
        x,y,wd,h,b,k,r,w,dt,X,Y,Z,L,m,n,u,o=q
        xx,yy=image(t[:9],[(x,y,h),(x+wd,y,h)]).T
        low=yy[0]+(yy[1]-yy[0])*(np.array([0.,151.])-xx[0])/(xx[1]-xx[0])
        return np.r_[(low-[59.,41.])/6.6,max(0.,151.-xx[1])/6.4,
          (t-ini)/sigma1,(d/weight[:,None]).ravel(),e.ravel()/balance,
          (gp(slit(q))-LOWER).ravel()/4.28,
          (t[13]+q[-1]-q[12]-1.2)/2.25,
          (q[0]+q[6]+q[7]-q[14]+1.48)/1.11,
          (q[8]-.36)/2.94,
          (q[10]+q[-1]-q[1]-q[8]) /3.]
    bounds=([182.,242.,.98,91.,-8.,516.,530.,375.,-.164,6.3,.47,.25,.25,5.4,
             -np.inf,275.,4.,3.,4.,.2,.35,2.,.24,166.,275.,8.,7.,.31,171.2,3.,.202],
    [220.,284.,2.87,152.,28.,2323.,682.,553.,.163,10.52,1.42,4.,4.,23.4,
     175.,300.,16.,13.,16.,4.,7.,8.,10.1,180.,300.,16.,25.,4.,183.,9.,3.])
    t=least_squares(cost,ini,x_scale=sigma1,bounds=bounds,loss='soft_l1',f_scale=2.).x
    e=image(t[:9],anchors(t))-target
    return t,e

def rms(pts):return float(np.sqrt(np.sum(pts*pts)/len(pts)))


from dorm_frame import BLOCKS
v,w=BLOCKS['28a'],BLOCKS['27c']
dorm=np.array([[v[1],v[3],12.],[w[1],w[5],w[7]],[w[1],w[3],w[7]]])
A=m.TRIAL[14]+m.TRIAL[15]
B=m.TRIAL[10]+m.TRIAL[-1]


def turn(t,pt):
    x,y,a,s=t
    r=np.deg2rad(a)
    rotation=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]])
    a=np.array(pt)
    return np.column_stack(([x,y]-s*(a[:,:2]-[A,B])@rotation.T,a[:,2]*s))


def camera(t):
    pose=np.array(m.PIER)
    pose[:3]=turn(t,[pose[:3]])[0]
    pose[3]+=180+t[2]
    return pose


def distance(t):
    pred=image(camera(t),dorm)
    return np.r_[pred[0,0]-831.,(pred[1:]-[[935.,159.],[961.,192.]]).ravel()]


def estimate():
    pose=[207.46,305.64,4.71,1.]
    def cost(t):return np.r_[distance(t)/[12.,8.,11.,9.,13.],(t-pose)/[3.1,3.66,4.8,.135]]
    return least_squares(cost,pose).x

def background(meta,read):
    from qin_frame import PEAK
    x=estimate()
    assert np.allclose(x,m.EAST,atol=.00004,rtol=0.)
    pose=camera(x)
    assert np.max(np.abs(pose-m.LOOK))<.00004
    # The two outer tips of the annex roof are excluded from the pose fit.
    _,_,_,north,_,left,_,right,h,_,k=PEAK
    ridges=np.array([[right,north,k],[left,north,h]])
    projected=image(pose,ridges)
    delta=projected-[[851.,324.],[910.,319.]]
    pts=np.vstack([dorm,ridges])
    observed=hits(meta,read,xyz(m.ORIGIN,*pose[:3]),
                  [xyz(m.ORIGIN,*a) for a in pts],pad=1.012)
    print('Background',distance(x).round(2),'annex',delta.round(2))
    return dict(pose=pose.tolist(),transform=x.tolist(),dorm_xy=image(pose,dorm).tolist(),
                skyline_error_px=distance(x).tolist(),held_delta_px=delta.tolist(),
                held_rms=rms(delta),sight=observed)


def run(model,out=None,tool=None,spp=4):
    from forumfit import render
    from northfit import fit
    meta,read=read_model(model)
    assert np.allclose(fit(),m.AIR_ONLY,atol=.000005,rtol=0)
    report={}
    for key,kw in [('frozen',dict(freeze=True)),('air_preferred',dict(balance=2.2)),
                   ('photo_preferred',dict(balance=5.328)),('joint',{})]:
        t,e=solve(**kw)
        q=t[14:]
        report[key]=dict(solution=t.tolist(),front=rms(e[:12]),flank=rms(e[12:]),
                  return_px=rms(e[15:]),errors_px=e.round(3).tolist(),
                  offset_m=float(q[10]+q[-1]-q[1]-q[8]),
                  air_px=rms((gp(mark(q))-OBS)*263/947),
                  air_slits_px=rms((gp(slit(q))-LOWER)*263/947))
        print(key,*[round(report[key][k],3)
                for k in ('front','flank','return_px','offset_m','air_px','air_slits_px')])
    assert np.allclose(t,np.r_[m.PIER,m.COURSE,m.TRIAL],atol=.00003,rtol=0.)
    report['background']=background(meta,read)
    # The mesh query includes both rims of each bed joint. Window corners
    # in the smaller return were read at the outer lip of the reveal.
    points=anchors(t)
    v,_,_,poses=read(next(p for p in meta['parts'] if p['key']=='gate_48_outer'))
    assert len(poses)==1
    from check import apply
    d,j=cKDTree(v).query(points)
    actual=v[j].astype(float)
    world=apply(actual,poses[0])
    oriented=turn(m.EAST,actual)
    dirs=np.array([xyz(m.ORIGIN,*a) for a in oriented])
    assert np.max(np.abs(world-dirs))<.00016
    q=meta['cameras']['NorthJoints']
    assert np.linalg.norm(np.subtract(q['eye'],xyz(m.ORIGIN,*m.LOOK[:3])))<.0002
    assert abs(q['lens']-m.PIER[5]*36/716)<.0002
    err=image(m.LOOK,oriented)-np.vstack((FRONT.reshape(-1,2),SIDE))
    seen=hits(meta,read,q['eye'],world,pad=.149)
    hide=[(i,x['part'],float(x['foreground_m'])) for i,x in enumerate(seen) if x['blocked']]
    report['actual']=dict(points=actual.tolist(),errors_px=err.round(3).tolist(),
           front=rms(err[:12]),flank=rms(err[12:]),hidden=hide,snap_m=d.tolist())
    print('Mesh',d.round(3),round(rms(err[:12]),3),round(rms(err[12:]),3),hide)
    assert max(d[:16])<.026 and max(d)<.054 and rms(err[:12])<2.1 and rms(err[12:])<12.6
    if tool and out:
        render(tool,model,meta,out,'NorthJoints',q,1000,562,spp)
    return report


if __name__=='__main__':
    command(run)
