"""A20 from the west side. Original gate 1080 by 891. No photograph needed.

Use positive d to the south while fitting this photograph, including
the eye. Convert back to local x,y,z and then to east,north,up only
when preparing a render. Vertical lines assumed upright.
"""
from argparse import ArgumentParser
from pathlib import Path
from math import cos,sin,radians
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_solve import samples,design,PARAM,proj,metrics,require,digest,write
from link_frame import point

# Longitudinal and transverse marks. Use the two independent sets to
# estimate the vanishing line. Exclude the direction of the sloping rail.
ALONG=[(357,0,260,406),(650,216,955,1),(571,282,988,0),(400,395,651,216)]
ACROSS=[(262,407,376,415),(251,456,331,459),(226,534,367,531),
        (184,863,262,844),(437,801,555,773)]
BARS=np.array([(943,525),(780,493),(694,475),(642,464),(604,456),(576,451),
               (553,447),(535,444),(520,441),(507,439),(495,437),(484,436),
               (475,435),(465,434)])
# F readings for post pairs 10..13. Camera centre at half pixel.
FAR=np.array([[52,450,298,461,294,469,291,476,288],
              [63,442,303,455.5,297,465.5,293,473,290],
              [69,437,306.5,452,300,463.5,295,471.5,292],
              [74,431,311,449,303,461,297.5,470,293]])
# Five further images, read after solving. Bright horizontal near the
# cap, dark centre 6 to 12 pixels below. The posts are sub-pixel pairs.
ALSO=np.array([[55,448.5,299.5,459.5,294.5,468.5,291.5,475.5,289.5],
               [59,445.5,301.5,457.5,296.5,466.5,292.5,474.5,289.5],
               [66,439.5,304.5,453.5,299.5,464.5,294.5,472.5,291.5],
               [71,435.5,308.5,451.5,301.5,462.5,296.5,470.5,292.5],
               [75,430.5,311.5,448.5,304.5,460.5,298.5,469.5,293.5]])
GATE=(-13.43,-109.32,7.30,61.87663,595.65768,553.52,508.19)
SIGN=np.array([1.,-1.,1.])


def lens():
    x,y,z,a,f,u,v=GATE
    angle=radians(a)
    return dict(eye=point(x,y,z),target=point(x+20*cos(angle),y+20*sin(angle),z),
                lens=f*36/1080,offset=(u/1080-.5,(v-891/2)/1080))


def vanish(lines):
    pts=np.asarray(lines)
    v=pts[:,2:]-pts[:,:2]
    n=v[:,::-1]*[-1.,1.]
    n=n/np.linalg.norm(n,axis=1)[:,None]
    d=np.sum(n*pts[:,:2],axis=1)
    p=np.linalg.lstsq(n,d,rcond=None)[0]
    return dict(image=p.tolist(),residual_px=(d-n@p).tolist())


def basis(c):
    x,d,H,cx,U,V,h=c
    s=np.sqrt((cx-U)/(V-U))
    return s,np.sqrt(1.-s*s),np.sqrt((cx-U)*(V-cx))


def project(c,p):
    x,d,H,cx,U,V,h=c
    s,co,f=basis(c)
    u,v,z=p.T
    D=s*(u-x)+co*(d-v)
    return np.c_[cx+f*(co*(u-x)-s*(d-v))/D,h+f*(H-z)/D]


def bridge(c):
    x,d,H,cx,U,V,h=c
    s,co,f=basis(c)
    top=h-(18.593-H)*(V-262)*s/(d-42.81)
    low=h-(13.486-H)*(V-251)*s/(d-42.81)
    return np.array([top,low])


def initial(j):
    return design(PARAM,np.arange(len(BARS))+j)*SIGN


def residual(c,j):
    # Nine close posts for j=2. The last is at the start of the bend.
    k=max(6,11-j)
    e=project(c,initial(j))-BARS
    return np.r_[e[:k].ravel()/3.5,(bridge(c)-[407,456])/4.2,
                 (c[4:]-[235,1656,508])/[3,55,3],
                 (c[:4]-[-12.48,106.,6.92,532.])/[1.1,6.,1.,65.]]


def solve(j):
    fit=least_squares(residual,[-12.48,108.,7.1,526.,235.,1656.,508.],
                      bounds=([-16.,98.,5.,312.,211.,1380.,478.],[-9.5,121.,13.,786.,263.,1910.,531.]),
                      args=(j,),loss='soft_l1')
    require(fit.success,'A20')
    x,d,H,cx,U,V,h=c=fit.x
    s,co,f=basis(c)
    # Estimate two recess abscissae independently. Use the leading edge
    # overhead and the rate of change of spacing of the left mullions.
    rim=x+(356.5-U)*co*(8.92-H)/h
    marks=np.array([65,123,153,171,182,190,196,201])
    gain=np.polyfit(np.arange(len(marks)),1./(U-marks),1)[0]
    face=x-1.502/(gain*s*(V-U))
    doc=dict(first=j,cost=float(fit.cost),parameters=c.tolist(),
             local=[x,-d,H,np.degrees(np.arctan2(co,s)),f,cx,h],
             soffit_x=float(rim),glass_x=float(face),bridge=(bridge(c)-[407,456]).tolist(),
             differences=(project(c,initial(j))-BARS).tolist())
    return doc


def station(j,c,C):
    original=design(PARAM,np.array([j]))[0]
    gate=FAR[:,1+2*(j-10):3+2*(j-10)]
    window=BARS[j-2]
    def scores(p):
        return proj(C,p[None])[:,0]-gate,project(c,(p*SIGN)[None])[0]-window
    def objective(p):
        r,w=scores(p)
        return np.r_[r.ravel(),w*1.2,(p[1]-original[1])/.29]
    fit=least_squares(objective,original,loss='soft_l1')
    require(fit.success,'post station')
    def measure(p):
        r,w=scores(p)
        return dict(position=p.tolist(),video=r.tolist(),photo=w.tolist())
    return dict(post=j,straight=measure(original),recovered=measure(fit.x))


def held(points):
    require(not set(FAR[:,0])&set(ALSO[:,0]),'repeated gate')
    cams=samples()[ALSO[:,0].astype(int)]
    r=proj(cams,np.asarray(points))-ALSO[:,1:].reshape(-1,4,2)
    return metrics(np.linalg.norm(r,axis=2).ravel())


def main(out):
    directions=[vanish(group) for group in (ALONG,ACROSS)]
    alternatives=[solve(j) for j in range(1,6)]
    best=alternatives[1]
    errors=[np.hypot(d['soffit_x']+13.023,d['glass_x']+13.943) for d in alternatives]
    require(np.argmin(errors)==1 and errors[1]<.23 and
            np.allclose(best['local'],GATE,rtol=0.,atol=.0051),'west reveal')
    C=samples()[FAR[:,0].astype(int)]
    points=[station(j,np.asarray(best['parameters']),C) for j in range(10,14)]
    summary={}
    for key in ('straight','recovered'):
        r=np.array([d[key]['video'] for d in points])
        w=np.array([d[key]['photo'] for d in points])
        other=held([d[key]['position'] for d in points])
        summary[key]=dict(video=metrics(np.linalg.norm(r,axis=2).ravel()),
                          photo=metrics(np.linalg.norm(w,axis=1)),extra=other)
    doc=dict(gates=directions,alternatives=alternatives,comparison=summary,chosen=2,turn=points,
             pose=lens(),code=digest(Path(__file__)))
    print('directions',directions,flush=True)
    print('reveal',errors,'pose',best['local'],flush=True)
    print('stations',[p['recovered']['position'] for p in points],flush=True)
    print('comparison',summary,flush=True)
    write(out,doc)
    print('A20',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    main(**vars(cli.parse_args()))
