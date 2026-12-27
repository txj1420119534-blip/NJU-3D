"""Procedural location sound. No recordings or media libraries."""
from pathlib import Path
import json,sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import sosfilt,butter

RATE=48000
def make(shot,dest):
    rng=np.random.default_rng(1976)
    poses=np.array(shot['poses'])
    fps=shot['fps']
    assert RATE%fps==0
    n=len(poses)*(RATE//fps)
    out=np.zeros((n,2),np.float32)
    duration=n/RATE
    inside=next(f/fps for f,name in shot['chapters'] if name=='门厅')
    def noise(size,lo,hi):
        sos=butter(2,[lo,hi],fs=RATE,btype='bandpass',output='sos')
        x=sosfilt(sos,rng.standard_normal(size))
        return x/(x.std()+1e-9)
    def add(t,w,pan):
        p=round(t*RATE)
        if p>=n or p<0:return
        clip=w[:n-p]
        out[p:p+len(clip)]+=clip[:,None]*np.array([np.sqrt(1-pan),np.sqrt(pan)])
    # Overlap crossfaded beds for constant memory even on long walks.
    for sec in range(-2,int(duration)+1,2):
        length=RATE*4
        tick=np.arange(length)/RATE
        tm=sec+tick
        fade=np.sin(tick*np.pi/4)
        fade*=1-.94*np.clip((tm-inside+1.6)/2.8,0,1)
        breeze=.27*np.sin(2.26*tm)+.14*np.sin(.93*tm)+.072*np.sin(3.4*tm)
        city=.28+.86*np.exp(-np.maximum(0,tm)/31)
        for lo,hi,vol in [(60,330,.0065*city),(700,4400,.0028*(.94+breeze)),(180,1440,.005*(1+.35*breeze))]:
            for pan in (.05,.94):
                wave=noise(length,lo,hi)*vol*fade
                add(max(0,sec),wave[max(0,-sec*RATE):],pan)
    # Irregular, short phrases from alternating trees, quiet near the street.
    for start in np.arange(23,inside-12,13.5):
        t=start+rng.uniform(0,7)
        freq=rng.uniform(1890,3820)
        pan=rng.uniform(.03,.97)
        for k in range(rng.integers(2,6)):
            tick=np.arange(round(rng.uniform(.083,.23)*RATE))/RATE
            shape=np.sin(tick/tick[-1]*np.pi)**1.8
            f=freq*(1+.09*np.sin(k*2.22)+.14*np.sin(tick*28)+.015*np.sin(212*tick))
            phase=np.cumsum(f)*2*np.pi/RATE
            add(t,(np.sin(phase)+.12*np.sin(2*phase))*shape*rng.uniform(.007,.024),pan)
            t+=tick[-1]+rng.uniform(.06,.23)
    for i,frame in enumerate(shot['footfalls']):
        t=frame/fps
        distance=np.linalg.norm(poses[frame,:2])
        hall=np.clip((t-inside+2)*.48,0,1)
        steps=(21<distance<24.2 or 12<distance<15)
        tick=np.arange(round(RATE*.39))/RATE
        def decay(offset,speed):
            v=np.maximum(0,tick-offset)
            return (1-np.exp(-v*720))*np.exp(-v*speed)
        hit=decay(.002,rng.uniform(18,39))
        sole=decay(rng.uniform(.065,.128),rng.uniform(14,28))
        wave=(.048*hit+.018*sole)*noise(len(tick),85,320)
        wave+=.017*(hit+sole)*noise(len(tick),700,1800)
        wave+=.008*(hit+.82*sole)*noise(len(tick),2250,6110)
        wave*=rng.uniform(.68,1.14)*(1+.32*steps+.15*hall)
        add(t,wave,.42+.16*(i%2))
        if hall:
            for dt in (.017,.023,.033,.047,.055,.079,.102,.164,.23):
                add(t+dt,wave*(.29*hall*np.exp(-dt*12)),rng.uniform(.02,.98))
    fade=np.linspace(0,1,RATE*2)[:,None]
    out[:2*RATE]*=fade
    out[-2*RATE:]*=fade[::-1]
    peak=float(abs(out).max())
    if not .04<peak<1:raise ValueError(peak)
    with dest.open('xb') as f:wavfile.write(f,RATE,np.int16(out*(.47*32767/peak)))
    print('Footfalls',len(shot['footfalls']),'stereo frames',n,'peak',peak)
if __name__=='__main__':make(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]))
