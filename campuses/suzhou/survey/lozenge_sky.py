"""Recheck the visible edge against the roof sheet, not the glass head.

Vertical uncertainty is ill conditioned. Solve the height of a proposed
fascia after fixing its horizontal location. Options do not move cameras
or the gallery floors. Distances are measured on the image plane, with
an extra intercept on a horizontal slice in metres for interpretation.
"""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lozenge_fit import FRAMES,RESERVE,SHA,shot,samples,axes,rays,require,digest,read,write

PRIOR=(11.843,25.489)
# Outside line of the fascia, 91 mm beyond the displaced glazing head.
FASCIA=10.228
READINGS={'A19':[[673.,394.5],[871.5,83.]],
          'A20':[[650.8,216.2],[955.2,1.0],[581.1,266.1]],
          'A15':[[425.5,296.],[320.5,402.],[350.5,372.],[385.5,337.],[460.5,260.]]}


def frame(cam,i,im):
    lines=cv.createLineSegmentDetector(cv.LSD_REFINE_STD).detect(im)[0][:,0]
    lines=lines[np.argsort(-np.linalg.norm(lines[:,2:]-lines[:,:2],axis=1))]
    a,b,c,d=lines.T
    m=(a-c)/(b-d+1.e-10)
    select=(np.minimum(a,c)>532)&(np.maximum(a,c)<901)&(np.minimum(b,d)<176)
    select&=(np.maximum(b,d)<299)&(m>-.99)&(m<-.35)&(np.abs(b-d)>32)
    for line in lines[select][:8]:
        uv=line.reshape(2,2)+.5
        r=rays(cam,[i,i],uv)
        x=cam[i,0]+r[:,0]/r[:,2]*(25.28-cam[i,2])
        if np.ptp(x)>1.45 or not 6<x.mean()<15:continue
        u,v=uv.mean(0)
        row=im[int(v)]
        delta=np.mean(row[int(u)-7:int(u)-1])-np.mean(row[int(u)+1:int(u)+7])
        if delta>=14:return [u,v]


class Edge:
    def __init__(self,c,uv):
        self.cam=c
        self.uv=uv
        self.r=rays(c,np.arange(len(c)),uv)
        self.eye=c[:,:3]

    def intercept(self,z):
        return self.eye[:,0]+(z-self.eye[:,2])*self.r[:,0]/self.r[:,2]

    def distance(self,x,z):
        # In the plane containing the eye and the (infinite) building line,
        # n dot (u-cx,v-cy,f) is zero. Report signed perpendicular distance.
        n=np.c_[z-self.eye[:,2],np.zeros(len(self.eye)),self.eye[:,0]-x]
        direction=(axes(self.cam)@n[:,:,None])[:,:,0]
        r=np.c_[self.uv-[480.,270.],self.cam[:,5]]
        return (direction*r).sum(1)/np.linalg.norm(direction[:,:2],axis=1)

    def assess(self,x,z):
        def summary(a):
            return np.percentile(abs(a),[50,90]).tolist()
        return dict(count=len(self.eye),xz=[x,z],dx_m=summary(self.intercept(z)-x),
                    distance_px=summary(self.distance(x,z)))


def evaluate(images,out):
    cv.setNumThreads(1)
    h=sha256()
    c=samples()
    t=[]
    for i in range(76):
        path=images/f'F{i:02}.jpg'
        h.update(path.read_bytes())
        p=frame(c,i,cv.imread(str(path),0))
        if p:t.append([i,*p])
    require(h.hexdigest()==FRAMES and len(t)==59,'input')
    i=np.asarray(t)[:,0].astype(int)
    uv=np.asarray(t)[:,1:]
    test=np.isin(i,RESERVE)
    fit=Edge(c[i[~test]],uv[~test])
    trial=Edge(c[i[test]],uv[test])
    all_views=Edge(c[i],uv)
    r=least_squares(lambda p:fit.distance(FASCIA,p[0]),[24.8],loss='soft_l1',f_scale=2.)
    z=round(float(r.x[0]),3)
    pairs={'fit':fit,'test':trial,'all':all_views}
    for key,vals in READINGS.items():
        a,d=shot(key)
        pairs[key]=Edge(np.tile(a,(len(vals),1)),np.array(vals)-d)
    results={}
    for name,view in pairs.items():
        old=view.assess(*PRIOR)
        new=view.assess(FASCIA,z)
        print('edge',name,old,new,flush=True)
        results[name]=dict(previous=old,candidate=new)
    doc=dict(script=digest(Path(__file__)),frames=FRAMES,poses=SHA,cv=cv.__version__,
             ids=i.tolist(),held=i[test].tolist(),checks=results)
    write(out,doc)
    require(read(out)==doc,'readback')
    print('profile',digest(out),flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('images','out'):parser.add_argument(name,type=Path)
    evaluate(**vars(parser.parse_args()))
