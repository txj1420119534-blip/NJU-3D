"""One continuous camera over both flights of the North portal.
The lens is level in roll. Poses include a small periodic step response.
Re-project against rendered geometry using negative_check before exposure.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import Track,FPS


def key(x,q):
    a,b=np.array(q).T
    return PchipInterpolator(a,b)(np.clip(x,a[0],a[-1]))


def height(y):
    # Ray survey 06, 0.02 m spacing. Smooth approach, individual stone
    # treads and short grade changes. z=0 is the tower's exterior datum.
    lawn=np.interp(y,[-45,-42.5,-40,-37.5,-35,-32.5,-30,-27.5,-26,-23.8],
                     [-1.9916,-1.9735,-2.0245,-2.0606,-2.0308,-1.9852,-1.9126,-1.8521,-1.82,-1.64])
    terrace=np.interp(y,[-21,-19],[-.224,-.006])
    a=-1.64+.177*np.clip(1+np.floor((y+23.806)/.35),0,8)
    b=.15235*np.clip(1+np.floor((y+14.605)/.267),0,7)
    return np.where(y<-23.806,lawn,np.where(y<-21,a,np.where(y<-14.605,terrace,b)))


def plan(duration):
    n=round(duration*FPS)
    t=(np.arange(n)+.5)/FPS
    s=np.linspace(-32.79,-2.941,5010)
    v=key(s,[(-33,1.176),(-29,1.41),(-26,1.21),(-24.27,.77),(-23.74,.686),
             (-21.36,.719),(-20.83,.82),(-18.,1.307),(-15.804,1.032),(-14.839,.66),
             (-14.124,.535),(-13.03,.571),(-12.313,.97),(-10.4,1.244),(-6.5,1.194),
             (-4.554,.956),(-3.35,.681),(-2.941,.247)])
    clock=np.r_[0,np.cumsum(np.diff(s)/(v[:-1]+v[1:])*2)]
    y=np.interp(t,clock*duration/clock[-1],s)
    base=height(y)
    def blend(a,b):
        q=np.clip((y-a)/(b-a),0,1)
        return q*q*(3.-2.*q)
    x=-.491+.221*blend(-45,-27.66)-1.13*blend(-27.66,-23.81)+1.4*blend(-21.284,-15.818)
    # 8 + 7 steps. Phase locks on to each flight so feet land on stone.
    index=key(y,[(-32.79,0),(-27.66,7),(-25.,11),(-23.8,13.5),(-21.,21.5),
                 (-19.39,24.5),(-16.,29.5),(-14.6,32.5),(-12.731,39.5),
                 (-11.252,42.5),(-7.92,47.5),(-3.877,53.75),(-2.941,55.4)])
    phase=np.pi*index
    amplitude=np.minimum(1.,np.gradient(y)*FPS/.68)
    x+=.0093*np.sin(phase)*amplitude
    z=gaussian_filter1d(base,5.1,mode='nearest')+1.613-.0067*np.cos(2*phase)*amplitude
    yaw=key(y,[(-32.8,.17),(-28.7,-.631),(-25.4,-3.042),(-23.4,-4.158),
               (-21,-4.496),(-18.37,-2.871),(-15.585,-.276),(-13.99,.071),
               (-11.6,.36),(-7.581,1.184),(-5.11,-.312),(-2.94,-4.53)])
    pitch=key(y,[(-32.8,5.31),(-29.,7.971),(-26.,6.866),(-24.843,4.53),
                 (-22,3.126),(-20.513,3.257),(-16.514,8.63),(-15.71,8.497),
                 (-13.556,2.43),(-11.436,1.267),(-9.1,2.96),(-6.13,5.438),(-2.94,2.376)])
    yaw+=.017*np.sin(phase)*amplitude
    pitch+=.016*np.cos(2*phase)*amplitude
    ev=key(y,[(-33,.339),(-27,.27),(-21,.221),(-17,.162),(-15,.277),
              (-12.78,.386),(-10.82,.512),(-8.25,.69),(-3.,.67)])
    warm=key(y,[(-26,.221),(-14,.154),(-9,.027),(-2.94,-.043)])
    lens=key(y,[(-32.8,23.945),(-25.558,22.031),(-17.31,20.24),(-13.948,19.498),
                 (-10.226,19.276),(-4.,20.453)])
    focus=key(y,[(-33,19.7),(-26,14.36),(-18.,7.43),(-14.4,6.11),(-11.07,9.97),
                  (-7.6,10.174),(-3.0,8.117)])
    return dict(n=n,t=t,x=x,y=y,z=z,base=base,index=index,phase=phase,
                yaw=yaw,pitch=pitch,lens=lens,focus=focus,ev=ev,warm=warm)


class OnFoot(Track):
    def samples(self,rig,start,idx):
        q=plan(self.seconds)
        M=np.array(rig['frames']['north'])
        n=q['n']
        local=np.c_[q['x'],q['y'],q['z'],np.ones(n)]
        pos=(local@M.T)[:,:3]
        axis=np.degrees(np.arctan2(M[1,0],M[0,0]))
        one=np.ones(n)
        result=np.c_[pos,axis+q['yaw'],q['pitch'],q['lens'],q['focus'],self.aperture*one,
                     q['ev'],q['warm'],one*self.chroma,(start+np.arange(n))/FPS,
                     one*self.haze,one*self.key,one*self.fill,idx*one]
        if result.shape!=(n,16) or not np.isfinite(result).all():raise ValueError('North promenade')
        return result.round(8)


def passage(a):
    a.tracks.append(OnFoot('threshold','从树荫走进北大楼',29.5,None,None,None,
                          aperture=2.712,chroma=.935,haze=1.046,floor=True,space='north'))


class Numerals(Track):
    # Centroid of the cut-out numerals on the south stone (study/walls.py).
    # The optical focus plane is normal to the viewing ray. Keep the date
    # in focus throughout the lateral move even though it is not centred.
    def samples(self,rig,start,idx):
        rows=super().samples(rig,start,idx)
        anchor=np.array(rig['frames']['north'])@[-31.9485,-9.717,.809,1.]
        a,b=np.radians(rows[:,3:5]).T
        v=np.c_[-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)]
        rows[:,6]=np.sum((anchor[:3]-rows[:,:3])*v,axis=1).round(8)
        return rows


def end(a):
    a.dolly('date','一九一九',3.5,'north_cornerstone',2.239,
            [(-.419,-.309,-.044),(-.111,-.124,.021),(.15,.033,.059)],
            follow=[(-.353,0,.017),(-.114,0,-.016)],
            zoom=38.78,ev=1.178,kelvin=.234,aperture=3.42)
    a.tracks[-1]=Numerals(**vars(a.tracks[-1]))
    passage(a)
    a.dolly('corridor','走廊',3.75,'north_corridor',9.641,
            [(.114,-.41,-.063),(.056,.647,-.003),(-.121,2.021,.043)],
            follow=[(.271,0,-.148),(-.192,0,.066)],zoom=23.763,
            aperture=2.5,ev=.91,kelvin=.079,chroma=.927,floor=True)
    a.dolly('reading','灯下',4.75,'north_seminar',4.62,
            [(-.357,-.289,-.071),(.11,-.018,-.044),(.544,.35,.142)],
            follow=[(-.658,0,-.229),(.548,0,.259)],zoom=22.42,
            aperture=2.05,focus=(2.156,2.328,4.823,6.177),ev=.796,kelvin=.098,chroma=.952)
    a.dolly('frominside','回望门口',4.25,'north_outward',6.82,
            [(-.136,-.91,-.073),(.137,.316,.012),(.15,1.804,.073)],
            follow=[(-.049,0,.011),(.399,0,.063)],zoom=22.24,
            aperture=2.47,focus=(5.566,6.28,18.,21.015),ev=(.688,.633,.336),kelvin=.08,floor=True)
    a.add('depart','日光中的塔楼',6.5,
          [(1.83,-55.792,8.398),(-2.41,-65.28,14.96),(-6.144,-74.964,21.444),(-7.84,-80.56,25.81)],
          [(-.112,-8.912,17.26),(.137,-8.993,15.417),(1.936,-8.946,13.229)],
          21.89,space='north',ev=.172,kelvin=.283,haze=1.134,chroma=.963,
          aperture=3.65,ease=.84)
