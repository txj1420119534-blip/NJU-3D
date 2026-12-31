"""Read the staggered balcony openings on three approaches and a second block.

Use local observation copies only. All four 1920x1080 frames have been
inspected before choosing the search bands. Compare neighbouring slots on
the same wall to reduce the effect of extrapolated building corners.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import checked,digest,read,write,require

HASH={
    49:'e53a286bfa329d9954a3ac4a7b72d38d6d83deaa785b2cd784940616bdf9f502',
    50:'f95472a6b8625da2eeffa60a72b32cdc62d2270c1dcc0e1c4b22eedfd129b454',
    51:'305a18340f58f1c62530b8217770ec44b07c82362a1dd0ef1f40ee9226317775',
    53:'d3d7ac09f2e47f03b1afa7c1b689b5cbfd9000b750d83aaf4d36627628ee2c84'}

# Top left, top right, lower right, lower left of the white facade.
# The west end is partly hidden at 49, 50 and 53 s and out of frame at 51 s.
GATES={
    49:[(691,343),(1106,308),(1105,581),(709,542)],
    50:[(384,385),(924,348),(915,735),(393,661)],
    51:[(-114,401),(726,373),(704,1053),(-117,839)],
    53:[(144,575),(660,684),(674,1019),(183,834)]}
P=30
WIDTH=50.4


def height(i):
    # Only a scale for sampling. Pitch fractions use the full vertical
    # extent and are later compared before assigning the height of C.
    return 19.2 if i==53 else 22.87


def ortho(i,folder):
    path=folder/f'F-{i}.jpg'
    require(digest(path)==HASH[i],'reference')
    image=cv.imread(str(path))
    require(image.shape==(1080,1920,3),'source size')
    h=height(i)
    shape=np.array([(0,0),(WIDTH,0),(WIDTH,h),(0,h)],np.float32)
    M=cv.getPerspectiveTransform(np.array(GATES[i],np.float32),shape*P)
    return cv.warpPerspective(image,M,(int(WIDTH*P),int(h*P)))

def gradient(a):
    y=cv.cvtColor(a,cv.COLOR_BGR2GRAY).astype(np.float32)
    y=cv.GaussianBlur(y,(7,7),1.3)
    def slope(j):
        return np.clip((np.roll(y,2,j)-np.roll(y,-2,j))/52.,-1.52,1.52)
    return slope(1),slope(0)


def guess(i,j,r):
    # j=0 east, r=0 top occupied
    sign=1 if r%2 else -1
    x=48.42-j*3.54+.45*sign
    y=.81 if r<0 else 5.0+r*3.59
    if i==49:x-=.27-.07*r
    if i==50:
        x+=.07*r
    if i==51:x+=.086*j
    if i==53:
        x-=1.37*(1.-((j-6)/6)**2)
        x-=.48*j/12
        y=.91 if r<0 else 5.065+r*3.54-.028*j
    return x,y


def marks(i,sx,sy):
    # Horizontal signal on a two-metre wide strip, then refine boundary points
    ed=cv.boxFilter(sy,-1,(59,1))
    h=cv.boxFilter(sx,-1,(1,22))
    q=np.zeros((6,13,8))
    for r in range(-1,4 if i==53 else 5):
        for j in range(13):
            x0,y0=guess(i,j,r)
            xs=np.arange(round(x0*P)-29,round(x0*P)+30)
            ys=np.arange(round(y0*P)-15,round(y0*P)+16)
            # favour full-width shadows with a vertical reveal on each side
            ids=np.ix_(ys,xs)
            w=34 if r!=-1 else 35
            def pick(d):
                a=xs+d
                return np.clip(a,6,sy.shape[1]-7)
            def side(d):
                return -np.sign(d)*h[ys[:,None]+14,pick(d)[None,:]]
            base=ed[ids]-.25*((xs/P-x0)/1.02)**2-.19*((ys/P-y0)[:,None]/.46)**2
            scores=base+.45*(side(-w)+side(w))
            u,v=np.unravel_index(scores.argmax(),scores.shape)
            y,x=ys[u],xs[v]
            z=ed[y,x]
            L,R=[],[]
            for s in [-1,1]:
                ids=np.clip(x+(w+np.arange(-13,13))*s,4,sy.shape[1]-5)
                strength=-h[y+14,ids]*s
                b=np.argmax(strength-.24*((abs(ids-x)-w)/13)**2)
                L.append(ids[b]/P)
                R.append(strength[b])
            q[r+1,j]=x/P,y/P,z,*L,*R,scores[u,v]
    return q


def panel(i,folder):
    gx,gy=gradient(ortho(i,folder))
    h=cv.boxFilter(gx,-1,(1,18))
    part=cv.boxFilter(gy,-1,(15,1));sole=cv.boxFilter(gy,-1,(26,1))
    q=marks(i,gx,gy)[:5 if i==53 else 6].copy()
    extra=np.zeros((*q.shape[:2],7))
    for r,j in np.ndindex(q.shape[:2]):
        x0,y0,g0,ll,rr,lw,rw,st=q[r,j]
        # lower slit, search relative to a measured upper corner
        even=r%2==1
        x1=(ll+rr)*.5+(.45 if even else -.45)
        y1=y0+(2.20 if r==0 else 1.69)
        X=np.arange(-26,27)
        R=int(round(y1*P))
        if R>=h.shape[0]-6:continue
        def edge(s):
            xs=np.clip(np.rint(x1*P)+X*.5+s*.695*P,5,h.shape[1]-6).astype(int)
            p=-h[R,xs]*s
            k=(p-.25*(X/26)**2).argmax()
            return xs[k]/P,p[k]
        l,c=edge(-1);t,d=edge(1)
        # horizontal step on the plugged side, then the full glass foot
        a1,b1=((ll,l) if even else (t,rr))
        z=1.07 if r else 1.8
        ys=np.rint(P*(y0+z)).astype(int)+np.arange(-10,10)
        top=-part[ys,int(P*(a1+b1)/2)]
        k=(top-.15*(np.arange(-10,10)/10.)**2).argmax()
        z2=2.24 if r else 2.82
        vs=np.rint(P*(y0+z2)).astype(int)+np.arange(-10,10)
        base=-sole[vs,int(P*(l+t)/2)]
        km=(base-.15*(np.arange(-10,10)/10.)**2).argmax()
        extra[r,j]=l,t,min(c,d),ys[k]/P-y0,top[k],vs[km]/P-y0,base[km]
    return q,extra

def samples(i,folder):
    q,x=panel(i,folder)
    rows,cols=np.indices(q.shape[:2])
    top=(q[:,:,2]>.25)&(q[:,:,5:7].min(2)>.22)
    span=q[:,:,4]-q[:,:,3]
    top&=(span>1.93)&(span<2.8)
    # Known foreground occluders and two open outside corners.
    if i==49:top&=(rows<2)|(cols<=5)
    if i==50:top&=(rows<3)|(cols<=7)
    if i==51:top&=(cols<11)
    if i==53:top&=(rows<3)|(cols<=4)|(cols>=9)
    top&=~((cols==0)&((rows==2)|(rows==4)))
    out=[]
    for r,j in zip(*np.nonzero(top),strict=True):
        _,y,_,l,t,*_=q[r,j]
        a,b,w,step,c,foot,d=x[r,j]
        valid=w>.22 and 1.00<b-a<1.95
        out.append([int(r)-1,int(j),round(y/height(i),7),round(l,6),round(t,6),
                    round(a,6) if valid else None,round(b,6) if valid else None,
                    round(step/height(i),7) if valid and c>.18 else None,
                    round(foot/height(i),7) if valid and d>.18 else None])
    require(len(out)>=30 and len({k[1] for k in out})>=9,'coverage')
    print('measured',i,len(out),sum(k[5] is not None for k in out),flush=True)
    return out


def measure(folder,out):
    cv.setNumThreads(1)
    doc=checked(dict(script=digest(Path(__file__)),opencv=cv.__version__,sources=HASH,
                image_corners=GATES,width_m=WIDTH,
                columns='row_from_top east_index head_fraction left_m right_m lower_left_m lower_right_m step_fraction depth_fraction'.split(),
                readings={str(i):samples(i,folder) for i in GATES}))
    write(out,doc)
    require(read(out)==doc,'observation table')
    print('record',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('folder','out'):cli.add_argument(k,type=Path)
    measure(**vars(cli.parse_args()))
