"""Check the full radius of the roof lights against multiview edge picks.

All images stay outside the source tree. Edge taps are selected near a rough
starting outline using a colour and texture rule. Hedges and reflections
can produce false positives. Results test reprojection, not absolute size.
"""
from argparse import ArgumentParser
from hashlib import sha256
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_plan import (SKY,BEDS,arcs,ceiling,island,rim,grade,step,path_stones,
                       trail,ridge,require)
from hill_views import samples
from hill_solve import axes,FRAMES,proj

P=samples()
level_d=np.arange(0,170,2)
old=np.array([ridge.height(d)+.07 for d in level_d])
top=np.array([step(d) for d in level_d])

# Radius of each arc and plane at the mean of the three centres.
starts=[
 np.array([-4.46,104.53,1.47, -3.34,107.05,1.48, -4.92,108.73,1.45,6.60,-.133,0]),
 np.array([.61,113.95,1.38,2.55,115.57,1.39,.62,118.00,1.35,5.94,-.032,0])]

def profile(p,count):
    xy=arcs(p,count=count)[::-1]
    return np.column_stack((xy,ceiling(p,*xy.T)))


def sample(folder,ref,cams):
    # Pick grey against grass using the exterior image normal.
    pts=profile(ref,32)
    xs=proj(P[cams],pts)
    masks=[]
    for i in cams:
        b,g,r=np.moveaxis(cv.imread(str(folder/f'F{i:02}.jpg')).astype(float),2,0)
        dark=(g<96)|(b<89)|(r<85)|(b<g*.853)|(r<g*.84)
        bright=(g>100)&(r>93)&(b>93)&(b>=g*.886)&(r>=g*.845)
        masks.append((dark,bright))
    vals=[]
    for k,(i,poly) in enumerate(zip(cams,xs)):
        z=poly.mean(0)
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            L=np.linalg.norm(a-b)
            norm=np.array([b[1]-a[1],a[0]-b[0]])/max(L,.01)
            if np.dot(norm,a-z)<0:norm=-norm
            m=min(44,max(1,math.ceil(L/5)))
            s0=min(24,max(7,round(.054*np.linalg.norm(np.clip(poly.max(0)-poly.min(0),0,440)))))
            dark,bright=masks[k]
            for u in range(m):
                t=(u+.5)/m
                p=a*(1.-t)+b*t
                if not (4<p[0]<956 and 317<p[1]<534):continue
                d=np.arange(-s0-3,s0+4)
                w=np.rint(p[None]+d[:,None]*norm).astype(int)
                if w[:,0].min()<0 or w[:,0].max()>959 or w[:,1].min()<0 or w[:,1].max()>539:continue
                ix=w[:,1],w[:,0]
                code=bright[ix].astype(float)-dark[ix].astype(float)
                edge=np.convolve(code,[-1.,-1.,-1.,1.,1.,1.],mode='valid')
                delta=np.arange(-s0,s0+2)-.5
                best=np.argmax(edge-np.abs(delta)/s0*.94)
                if edge[best]<5.:continue
                Y=p+delta[best]*norm
                vals.append([k,*Y,*norm,delta[best]])
    return np.asarray(vals)

def distances(params,cameras,tracks):
    # Use homogeneous tangent lines even for corners behind the eye.
    uv=(profile(params,20)[None]-P[cameras,None,:3])@axes(P[cameras]).transpose(0,2,1)
    uv[:,:,:2]*=P[cameras,None,5:6]
    h=-np.cross(uv,np.roll(uv,-1,axis=1))
    h/=np.maximum(.001,np.linalg.norm(h[:,:,:2],axis=2,keepdims=True))
    s=h[tracks[:,0].astype(int)]
    X=tracks[:,1:3]
    return np.abs(np.max(s[:,:,0]*(X[:,0,None]-480)
                         +s[:,:,1]*(X[:,1,None]-270)+s[:,:,2],axis=1))


def compare(folder,k):
    cameras=list(range(18,50)) if not k else list(range(9,26))
    ref=starts[k]
    tracks=sample(folder,ref,cameras)
    hold=np.asarray([i%4==2 for i in cameras])[tracks[:,0].astype(int)]
    keep=(tracks[:,1]>475) if k else (tracks[:,1]<551)
    a=distances(ref,cameras,tracks)
    b=distances(SKY[k],cameras,tracks)
    for f in (~hold&keep,hold&keep):
        print('edges',k,f.sum(),np.percentile(a[f],[50,90]).round(3),
              np.percentile(b[f],[50,90]).round(3),'improved',int((b[f]<a[f]).sum()))
        require(f.sum()>250 and np.median(b[f])<np.median(a[f]),'rim fit')



def measure(cam,im,revised,dmin=84,dmax=130,xmin=-6.5,xmax=3.):
    D=-cam[1]
    lo=max(dmin,round(D-19,1))
    hi=min(dmax,round(D-2.7,1))
    sc=32
    if hi<=lo:return []
    xd=np.arange(xmin,xmax,1/sc)
    yd=np.arange(lo,hi,1/sc)
    xx,dd=np.meshgrid(xd,yd)
    z=np.interp(dd,level_d,(top if revised else old))
    pts=np.stack((xx,-dd,z),axis=2)
    uv=proj(cam[None],pts.reshape(-1,3))[0].reshape(len(yd),len(xd),2)
    bp=cv.remap(im,uv.astype('f4'),None,cv.INTER_LINEAR)
    b,g,r=bp.astype(float).transpose((2,0,1))
    target=(g>123)&(r>127)&(b>89)&(r>g*.945)&(b>g*.58)&(np.abs(xx-approx(dd))<1.89)
    out=[]
    n,idx,stats,cc=cv.connectedComponentsWithStats(target.astype('u1'))
    for j,((l,t,w,h,count),(x,y)) in enumerate(zip(stats,cc)):
        if j==0 or count<.153*sc**2 or count>4*sc**2:continue
        yx=np.argwhere(idx[t:t+h,l:l+w]==j)+[t,l]
        ptsxy=yx[:,::-1].astype('f4')
        (X,Y),(a,b),ang=cv.minAreaRect(ptsxy)
        if b>a:a,b,ang=b,a,ang-90
        if a<.62*sc or b<.145*sc:continue
        centre=ptsxy.mean(0)
        ur,vr=uv[tuple(centre[::-1].astype(int))]
        out.append([round(v,3) for v in (X/sc+xmin,Y/sc+lo,a/sc,b/sc,ang,count/(a*b),ur,vr)])
    return out

def approx(d):
    return np.interp(d,[82,90,96,99,103,106,109,111,115,118,123,129,130],[-1.1,-3,-3.84,-3,-1,0,.06,-.91,-3.2,-3.31,-2,-.86,-.88])


def detect(folder):
    cv.setNumThreads(1)
    h=sha256()
    for i in range(76):
        h.update((folder/f'F{i:02}.jpg').read_bytes())
    require(h.hexdigest()==FRAMES,'observations')
    for k in (0,1):compare(folder,k)
    for revised in (False,True):
        xy=[]
        for i,cam in enumerate(P):
            im=cv.imread(str(folder/f'F{i:02}.jpg'))
            xy.extend(measure(cam,im,revised))
        print('candidates',revised,len(xy))
        for lo,hi in ((94,103),(103,115),(119,128.6)):
            filtered=np.array([s for s in xy if lo<s[1]<=hi and 1.10<s[2]<2.55 and
                            .24<s[3]<1.2 and s[5]>.52 and 352<s[7]<506 and
                            abs((s[4]+90)%180-90)<46])
            x,d=filtered.T[:2]
            err=np.array([u-(trail(v) if revised else ridge.trail(v)) for u,v in zip(x,d)])
            print('pavers',lo,hi,len(x),'width and length',
                  np.median(filtered[:,2:4],axis=0).round(3),'offset',
                  np.percentile(abs(err),[50,90]).round(3),flush=True)


def check():
    blocks=path_stones()
    obs=[sh.Polygon(arcs(p)) for p in SKY]+[sh.Polygon(island(b)) for b in BEDS]
    widths=[b[1] for b in blocks]
    spacing=[a[3].distance(b[3]) for a,b in zip(blocks,blocks[1:])]
    print('stones',len(blocks),'min width',min(widths),'gaps',min(spacing),max(spacing))
    require(len(blocks)==93 and min(widths)>1.52 and .071<min(spacing) and
            max(spacing)<.42,'spacing')
    for k,p in enumerate(obs):
        distance=min(s.distance(p) for d,w,l,s in blocks)
        x,y=np.asarray(p.exterior.coords).T
        turf=np.array([grade(-v) for v in y])
        alt=(ceiling(SKY[k],x,y) if k<2 else rim(k-2,y))-turf
        print('rim',k,'clear',round(distance,4),'height',round(alt.min(),4),
              round(alt.max(),4),'area',round(p.area,3))
        require(p.is_valid and p.exterior.is_ccw and
                min(p.distance(a) for a in obs if a is not p)>.35 and
                distance>.30 and alt.min()>.12 and alt.max()<.62,'island')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--images',type=Path)
    root=cli.parse_args().images
    check()
    if root:detect(root)
