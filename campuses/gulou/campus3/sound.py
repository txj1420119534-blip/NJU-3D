"""A synthesized stereo atmosphere. No field recordings, music or third-party samples."""
from pathlib import Path
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

S=48000
N=S*38
t=np.arange(N)/S
mix=np.zeros((N,2))
r=np.random.default_rng(1919)

def ramp(x):
    y=np.clip(x,0.,1.)
    return y*y*(3-2*y)
def interval(t,a,b,start,end):
    return ramp((t-a)/start)*ramp((b-t)/end)
def noise(low,high,n=N):
    z=signal.butter(2,[low,high],btype='band',output='sos',fs=S)
    data=signal.sosfilt(z,r.normal(size=n))
    return data/data.std()
def sine(f):
    return np.sin(2*np.pi*np.cumsum(f)/S)
def add(x,a,pan):
    i=round(a*S)
    gain=np.array([np.sqrt((1-pan)*.5),np.sqrt((1+pan)*.5)])
    mix[i:i+len(x)]+=x[:,None]*gain
def slow(hz):
    knots=int(38*hz)+2
    return np.interp(t,np.linspace(0,38,knots),r.uniform(.35,1,knots))
# Diffuse air thins through the lintel. Two spatial scales of rustle.
outside=1-.968*ramp((t-26.9)/1.95)
air=(.31+.92*interval(t,4.5,19.5,4,7))*(.45+slow(.91))*outside
canopy=(interval(t,1,8.35,2.35,1.5)+.77*interval(t,13.1,27.75,3,2.5))*outside
for ch in (0,1):
    mix[:,ch]+=noise(82,358)*air*.16
    mix[:,ch]+=noise(379,1420)*(.028+.09*slow(1.6))*air
    mix[:,ch]+=noise(2740,7950)*(.065*slow(5)*slow(17)+.018)*canopy
    mix[:,ch]+=noise(226,717)*(.24-.214*ramp((t-1.5)/4))*slow(.72)*outside
    mix[:,ch]+=noise(62,175)*(.079+.028*slow(2.5))
    mix[:,ch]+=noise(306,671)*(.084+.02*slow(2.1))*(1-outside)
# Soft traffic receding behind the gate. No vehicle model or identifiable sound.
x=(t-1.15)*.97
g=.42/(1+x*x)*outside
z=(noise(85,308)*.64+noise(510,1750)*.43+.13*sine(132-11*np.tanh(x)))*g
mix[:,0]+=z*(.84-.3*np.tanh(x))
mix[:,1]+=z*(.84+.3*np.tanh(x))
# Sparse bursts. Each has a curved fundamental, faint upper partials and a short diffuse tail.
def bird(start,pan,base,gain,count):
    a=start
    for j in range(count):
        dt=r.uniform(.078,.179)
        u=np.arange(int(S*dt))/S
        q=u/dt
        pitch=base*r.uniform(.93,1.1)*(1+.26*np.sin(np.pi*(q-.13))-.08*q+.016*np.sin(2*np.pi*u*37))
        if j%3==2:pitch*=.91+.14*q
        x=np.sin(np.pi*q)**1.7*(sine(pitch)+.099*sine(pitch*2.012)+.038*noise(2450,4880,len(u)))
        x*=gain*r.uniform(.7,1.06)
        add(x,a,pan)
        for _ in range(8):
            delay=r.uniform(.034,.31)
            add(x*(.131*np.exp(-delay*10)),a+delay,r.uniform(-.9,.9))
        a+=dt+r.uniform(.023,.131)
for call in [(2.75,-.45,2720,.159,3),(4.38,.31,1900,.20,4),(6.07,.42,2010,.17,3),
             (13.78,-.41,2870,.096,2),(16.21,-.37,2270,.16,3),(18.38,.58,1790,.19,5),
             (20.22,.48,1960,.16,2),(23.7,-.5,2680,.11,4),(26.07,.14,2080,.081,2)]:
    bird(*call)
# Subtle room tone, coloured by the imaginary vestibule, without implied footsteps.
indoor=ramp((t-27.27)/1.62)
for ch in (0,1):
    mix[:,ch]+=indoor*(.034*np.sin(2*np.pi*99.98*t+ch*.64)+.054*noise(122,144)+.008*noise(1000,3650))
mix*=interval(t,0,38,.45,1.62)[:,None]
mix*=.039/np.sqrt(np.mean(mix*mix))
assert np.max(abs(mix))<.9
with Path(sys.argv[1]).open('xb') as out:
    wavfile.write(out,S,np.int16(mix*32767))
