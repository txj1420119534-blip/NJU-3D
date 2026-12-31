"""Measure both directions of the upper net in the architectural photos and F.

The old model only supplies coordinate conventions and a coarse visibility
mask. No render intensity is used as evidence of a seam. No reference
pixels or line maps are written to disk. A local licensed source is needed
only to repeat the measurements. Units are metres, d=-y.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares,minimize

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_section as old
from hill_solve import axes,rays,samples,FRAMES
from hill_views import SHA
from revision import read,require,write,digest,checked
from link_frame import VIEWS
from turn_gate import GATE
from stair_frame import A15

LOOK=(0,3,6,9,12,16,23,24,27,29,32,35,38,40,43,47,50,52,55,58,61,65,69,72,75)
RESERVE=(3,12,24,35,43,52,61,72)
X=10.19
Z=13.343
SLOPE=.012


def shot(key):
    if key=='A20':
        x,y,h,a,f,U,V=GATE
    else:
        x,y,h,a,_,f,U,V=(VIEWS[0][-1] if key=='A19' else A15[:8])
    return [x,y,h,a,0.,f,0.],np.array([U,V])-[480.,270.]


def mask(i,uv):
    cam=samples()
    e=cam[i,:3]
    r=rays(cam,i,uv)
    p=e+r*((X-e[:,0])/np.maximum(.01,r[:,0]))[:,None]
    d=-p[:,1]
    base=np.interp(d,old.STATIONS,old.SECTIONS[:,2,2])
    w=(p[:,2]-base)/(24.06-base)
    ok=(w>.03)&(w<.95)&(d>68.)&(d<130.)&(r[:,0]>.095)
    # Reject bridge panels in front of the wall. Seen below the deck,
    # the candidate must clear the remaining soffit on the way out.
    R=np.maximum(.001,r[:,1])
    front=e[:,2]+r[:,2]*(-113.97-e[:,1])/R
    back=e[:,2]+r[:,2]*(-110.23-e[:,1])/R
    return ok&np.where(i<21,(d>114.12)|(front>18.62),
                       (back<13.18)|(e[:,1]>-110.23))


def frame(image,crop):
    lines=cv.createLineSegmentDetector(cv.LSD_REFINE_STD).detect(
        image[:247,510:] if crop else image)[0][:,0].astype(float)+.5
    if crop:lines[:,::2]+=510.
    return lines


def table(images,photos):
    cam=samples()
    h=sha256()
    parts=[]
    for i in range(76):
        path=images/f'F{i:02}.jpg'
        h.update(path.read_bytes())
        if i not in LOOK:continue
        lines=frame(cv.imread(str(path),0),True)
        # Do not use fitted seam directions to choose the support.
        a,b,c,d=lines.T
        gate=(np.hypot(a-c,b-d)>10.)&(np.minimum(a,c)>545.)
        lines=lines[gate]
        ids=np.full(len(lines),i)
        good=mask(ids,(lines[:,:2]+lines[:,2:])*.5)
        parts.append(np.c_[ids[good],lines[good],cam[ids[good]]])
    require(h.hexdigest()==FRAMES,'F')
    blocks=[('A19',-1,(796,1014),lambda x,y:(x>700)&(y<388)&(y>1090-1.25*x)),
            ('A20',-2,(891,1080),lambda x,y:(x>638)&(y<360-.235*(x-635))&(y>621.-.593*x)),
            ('A15',-3,(769,1080),lambda x,y:(x>325)&(x<474)&(y<486)&(y>721-x))]
    sources={}
    if photos:
        for k,t,size,gate in blocks:
            path=photos/(k+'.png')
            image=cv.imread(str(path),0)
            require(image.shape==size,'gate '+k)
            lens,delta=shot(k)
            lines=frame(image,False)
            x,y=(lines[:,:2]+lines[:,2:]).T*.5
            span=np.linalg.norm(lines[:,2:]-lines[:,:2],axis=1)
            lines=lines[gate(x,y)&(span>17.)]-np.tile(delta,2)
            parts.append(np.c_[np.full(len(lines),t),lines,np.tile(lens,(len(lines),1))])
            sources[k]=digest(path)
    return np.vstack(parts),sources


class Lines:
    def __init__(self,rows):
        self.frame=rows[:,0].astype(int)
        cameras=rows[:,5:]
        p=rows[:,1:5]
        xy=(p[:,:2]+p[:,2:])/2.
        self.centre=cameras[:,:3]
        self.rays=rays(cameras,np.arange(len(rows)),xy)
        v=p[:,:2]-p[:,2:]
        self.length=np.linalg.norm(v,axis=1)
        self.weight=np.minimum(self.length,118.)
        self.normal=v[:,::-1]*[1.,-1.]/self.length[:,None]
        orient=axes(cameras)
        self.det=orient[:,:2]-(xy-[480.,270.])[:,:,None]*orient[:,2:]/cameras[:,5:6,None]
        self.learn=(self.frame>=0)&~np.isin(self.frame,RESERVE)
        self.test=np.isin(self.frame,RESERVE)

    def angle(self,a):
        d=self.det@np.array([a[0],-a[1],1.])
        v=np.sum(self.normal*d,axis=1)/np.linalg.norm(d,axis=1)
        return np.rad2deg(np.arcsin(np.clip(v,-1.,1.)))

    def candidates(self,sign):
        size=19 if sign>0 else 10
        return (np.abs(self.angle([0.,sign*1.1]))<12.)&(self.length>size)

    def direction(self,sign):
        good=self.candidates(sign)&self.learn
        require(good.sum()>100,'too few structural lines')
        def error(a):
            return (self.angle(a)*self.weight)[good]/(58. if sign>0 else 24.)
        fit=least_squares(error,[0.,1.11*sign],loss='cauchy',f_scale=1.16)
        require(fit.success,'vanishing direction')
        return fit.x

    def along(self,x,k,g):
        e=self.centre
        r=self.rays
        depth=(x-e[:,0]+k*(e[:,2]-Z))/(r[:,0]-k*r[:,2])
        p=e+r*depth[:,None]
        return -p[:,1]-g*(p[:,2]-Z)

    def amplitude(self,values,m):
        w=self.weight[m]
        return w@np.exp(2j*np.pi*values[m])/w.sum()


def stats(v):
    if not len(v):return dict(count=0,median_p90=None)
    return dict(count=len(v),median_p90=np.percentile(abs(v),[50,90]).tolist())


def solve(first,sign):
    k,g=first.direction(sign)
    a=first.angle((k,g))
    support=first.candidates(sign)&(abs(a)<2.4)
    fit=first.learn&support
    # Look for repeats in along-building distance at sill height.
    t=first.along(X,SLOPE,g)
    periods=np.arange(1.2,3.811,.005)
    y=np.array([first.amplitude(t/d,fit) for d in periods])
    pp=periods[np.argmax(abs(y))]
    def loss(v):
        slope,pitch=v
        mean=first.amplitude(first.along(X,SLOPE,slope)/pitch,fit)
        return 1.-abs(mean)+.023*((slope-g)/.028)**2
    opt=minimize(loss,[g,pp],method='Nelder-Mead',tol=1.e-10)
    rate,pitch=opt.x
    require(opt.success and 1.20<pitch<3.81,'repeat fit')
    units=first.along(X,SLOPE,rate)/pitch
    mean=first.amplitude(units,fit)
    phase=float(np.angle(mean)/(2*np.pi))
    def check(mask):
        take=mask&first.candidates(sign)
        keep=mask&support
        out=dict(angle_deg=stats(a[take]),vertical_deg=stats(first.angle([0.,0.])[take]))
        if keep.sum():
            cycles=units[keep]-phase
            out.update(strength=abs(first.amplitude(units,keep)),
                       misfit_m=stats((cycles-np.round(cycles))*pitch))
        return out
    select={'fit':first.learn,'test':first.test}
    for i,k0 in [(1,'A19'),(2,'A20'),(3,'A15')]:
        if (first.frame==-i).any():select[k0]=first.frame==-i
    results={mode:check(m) for mode,m in select.items()}
    return dict(direction=[float(k),float(g)],module=[float(rate),float(pitch),phase*pitch],
                camera_groups=results)


def study(images,photos,out):
    cv.setNumThreads(1)
    data,sources=table(images,photos)
    lines=Lines(data)
    report=dict(code=digest(Path(__file__)),frames=FRAMES,cameras=SHA,photographs=sources,
                views=LOOK,held=RESERVE,cv=cv.__version__,support=len(data),
                plane=[X,Z,SLOPE],long=solve(lines,1),short=solve(lines,-1))
    doc=checked(report)
    write(out,doc)
    require(read(out)==doc,'readback')
    print('reading',digest(out),flush=True)
    for key in ['long','short']:
        a=doc[key]
        print('direction',key,a['direction'],a['module'],flush=True)
        for name,b in a['camera_groups'].items():
            print(key,name,b['angle_deg'],b.get('strength'),b.get('misfit_m'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('images','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--photos',type=Path)
    study(**vars(cli.parse_args()))
