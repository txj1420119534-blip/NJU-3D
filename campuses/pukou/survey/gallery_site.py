"""Yuying Road gallery, metres. Local u west, v south. See gallery_fit.py."""
import numpy as np

KEY="noticeGallery"
X,Y,PITCH=-179.614256,-169.242547,4.065703
S=.002732156
C=(1-S*S)**.5
Z=-2.031377
SLOPE=.00660231
HEIGHT=2.744566
LIP=.379249
END=PITCH*7.5
EDGE=-2.923
EAST=-3.936
WEST=END+.486
FLIGHTS=((5.918,9.635,3,.314,.164),(14.171,17.758,2,.311,.144))


def xy(u,v):
    return X-C*u+S*v,Y-S*u-C*v


def local(x,y):
    return -C*(x-X)-S*(y-Y),S*(x-X)-C*(y-Y)


def deck(u):
    return Z-SLOPE*u


def world(u,v,z):
    return (*xy(u,v),deck(u)+z)


def drop(u):
    return np.interp(u,[-9.,-5.,-1.2,2.3,5.7,9.6,14.,17.82,21.9,25.9,30.7,34.],
                     [.816,.774,.722,.657,.528,.464,.308,.273,.167,.126,.087,.058])


def grade(s,smooth):
    u,v=local(s.xx,s.yy)
    # Depress the forecourt up to the wall. Keep both sides of the first
    # tread at the same rise within a small crossfall, also in the preview.
    dz=drop(u)
    front=deck(u)-dz-.097-.004*(v-EDGE)
    fade=smooth((u+11.)/5.)*smooth((44.-u)/7.)
    amt=fade*smooth((v+14.)/9.)*smooth((15.-v)/8.)
    s.zz+=amt*(front-s.zz)
    # Under the elevated row keep the ridge beneath the paving. A short
    # retaining wall wraps towards Xingzhi Road along the east edge.
    back=deck(u)-.265-.032*np.maximum(v-1.,0.)
    cut=fade*smooth((20.-v)/13.)*smooth((v+2.)/3.)
    s.zz-=cut*np.maximum(0.,s.zz-back)
    hill=smooth((v-2.)/11.)*smooth((35.-v)/13.)*smooth((u+3.)/7.)*smooth((39.-u)/7.)
    s.zz+=hill*np.maximum(0.,-.872-.032*u-s.zz)
    a=-175.67-s.xx
    shoulder=(-2.792-.041*np.maximum(-s.yy-167.,0.))-.119
    amount=smooth((a+6.)/3.9)*smooth((6.-a)/5.6)*smooth((v+6.)/4.)
    s.zz+=amount*(shoulder-s.zz)*smooth((30.-v)/10.)
    # The western footway and the final approach to Yuying Road share
    # the two coarse grid cells across Xingzhi. Finish the approach as
    # a single cambered plane there, not an extension of the hill.
    x,y=s.xx,s.yy
    crest=np.interp(y,[-198.,-190.,-184.,-180.,-176.,-172.,-168.,-164.,-160.],
                        [-3.58,-3.542,-3.385,-3.268,-3.120,-2.994,-2.853,-2.791,-2.737])
    zone=smooth((x+183.)/7.)*smooth((-145.-x)/10.)*smooth((y+204.)/10.)*smooth((-159.-y)/9.)
    s.zz+=zone*(crest-.091+.003*(x+166.7)-s.zz)


def level(x,y,base,geometry):
    u,v=local(x,y)
    if EAST<=u<=WEST:
        if EDGE<=v<=1.183:return deck(u)+.003
        for a,b,n,t,left,right in geometry["flights"]:
            if a<=u<=b and EDGE-(n-1)*t<=v<EDGE:
                fall=left+(right-left)*(u-a)/(b-a)
                return deck(u)+.005-fall/n*(1+int((EDGE-v)/t))
    return base+.024


def walks():
    loop=[(7.71,-15.908),(7.716,-7.427),(7.711,-4.17),(7.71,-2.073),
          (8.11,-1.61),(8.715,-1.383),(12.077,-1.378),(14.96,-1.435),
          (15.513,-1.531),(15.893,-1.931),(15.921,-2.512),(15.938,-4.717),
          (15.955,-8.937),(16.083,-12.56)]
    return [("StonePosters","育英路 · 东梯上西梯下（推定）",1.008,[xy(*a) for a in loop])]


def gaze(x,y,z,u,v,h,d,blend):
    # Look along the gallery on the landing, slow the rotation at each stair.
    a,b=local(x,y)
    w=.573*blend(d,9.5,14.)*blend(d,22.1,19.)
    tx,ty=xy(min(16.31,a+2.79),-.087)
    tilt=1.062*blend(d,4.,9.6)*blend(d,13.416,10.18)
    tilt+=1.379*blend(d,18.274,21.73)*blend(d,26.171,23.)
    return (u+w*(tx-u),v+w*(ty-v),h+w*(Z+1.61-h)-tilt)
