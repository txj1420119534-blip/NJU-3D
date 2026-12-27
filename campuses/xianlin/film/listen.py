"""Add quiet, synthesized, distance-timed shoe sounds on the two walking shots.

The camera is the listener. Step length and acoustic responses are editorial
choices, not a recording of the library or a measurement of its acoustics.
No sample assets are required. All pulse timing follows world distances.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


def read(path):
    return json.loads(path.read_text())


def shoe(rng,freq,inside,speed):
    t=np.arange(round(.625*freq))/freq
    def quiet_band(lo,hi):
        b=signal.butter(2,[lo,hi],'bandpass',fs=freq,output='sos')
        return signal.sosfilt(b,rng.standard_normal(t.shape[0]))
    def shape(when,attack,decay):
        age=np.maximum(t-when,0)
        return (1.-np.exp(-age/attack))*np.exp(-age/decay)
    pressure=np.clip(.57+.28*speed,.68,1.19)
    tone=rng.uniform(.93,1.09)
    onset=shape(0,.0027,.025)
    roll=rng.uniform(.063,.104)/pressure
    toe=shape(roll,.006,.033)
    resonant=0.
    # Low heel and shoe cavity. Decay on the stone floor persists longer.
    for hz,amt,tau in [(106,.38,.035),(174,.195,.019),(287,.085,.016)]:
        phase=rng.uniform(0,2*np.pi)
        o=2*np.pi*tone*hz*(t+.005*(1.-np.exp(-84.*t)))
        resonant+=amt*np.sin(o+phase)*shape(0.,.003,tau)
    base=quiet_band(59,316)*(2.3*onset+1.52*toe)+resonant
    texture=quiet_band(665,3830)*(.223*onset+.19*toe)
    rasp=quiet_band(2432,7500)*(.05 if inside else .089)
    granules=np.clip(quiet_band(190,1400)*1.95+.37,.07,1.15)
    direct=base+texture+rasp*granules*shape(.048,.009,.047)
    stereo=[]
    for ear in range(2):
        if inside:
            wet=np.exp(-t*9.4)*quiet_band(273,5600)*(t>.039)
            wet*=.24/max(np.linalg.norm(wet),1e-6)
            rvb=signal.fftconvolve(direct,wet)[:len(t)]
        else:
            rvb=np.zeros_like(direct)
        for seconds,level in [(.009,.215),(.024,.145),(.051,.109),(.119,.04)]:
            shift=round(freq*(seconds+rng.uniform(0,.0027)))
            rvb[shift:]+=direct[:-shift]*level*(1 if inside else .29)
        stereo.append(direct+rvb)
    return np.stack(stereo,axis=1)


def contacts(edit):
    rng=np.random.default_rng(81342)
    for c in edit['cuts']:
        if c['name'] not in ('AxisToLibrary','StairsToLecture'):
            continue
        i=c['start']-1
        poses=edit['frames'][i:c['end']]
        eyes=np.array([q['eye'] for q in poses])
        advance=np.linalg.norm(np.diff(eyes,axis=0),axis=1)
        speed=np.convolve(np.pad(advance,6,'edge'),np.ones(13)/13,mode='valid')*edit['fps']
        room=0
        next_step=.296
        left=1
        for j,(d,v) in enumerate(zip(advance,speed)):
            # Silence crane moves, elevators, quick dollies and held shots.
            if v<.335 or v>2.18 or d>.138:
                room=0.
                next_step=.27
                continue
            room+=d
            if room>=next_step:
                inside=bool(poses[j].get('indoor',False))
                t=(i+j+1-(room-next_step)/d)/edit['fps']
                if min(t-i/edit['fps'],c['end']/edit['fps']-t)>.21:
                    yield t,left,inside,float(v),c['name']
                room-=next_step
                next_step=np.clip(.48+.164*(v-1),.436,.719)+.08+rng.uniform(-.045,.045)
                left=-left


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('edit','mix','output'):
        p.add_argument(name,type=Path)
    p.add_argument('--level',type=float,default=-27.,help='Single step peak dB relative to the mix peak')
    opt=p.parse_args()
    timing=read(opt.edit)
    rate,sound=wavfile.read(opt.mix)
    if rate!=48000 or sound.shape[1]!=2 or abs(len(sound)-len(timing['frames'])*rate/timing['fps'])>1:
        raise ValueError('Expected a matching stereo audio file')
    if opt.output.exists() or opt.output.with_suffix('.json').exists():
        raise FileExistsError(opt.output)
    factor=1./(1<<(sound.itemsize*8-1)) if sound.dtype.kind=='i' else 1.
    track=sound.astype(np.float32)*factor
    peak=np.max(np.abs(track))
    rng=np.random.default_rng(57)
    records=[]
    for t,side,inside,v,cut in contacts(timing):
        strike=shoe(rng,rate,inside,v)
        pan=side*rng.uniform(.05,.143)
        when=round(t*rate)
        amplitude=peak*10**(opt.level/20)*rng.uniform(.743,1.218)*np.clip(v/.92,.59,1.29)
        strike*=amplitude*np.sqrt([1.-pan,1.+pan])/np.max(np.abs(strike))
        track[when:when+len(strike)]+=strike
        records.append(dict(seconds=t,side=side,indoor=inside,metres_per_second=v,shot=cut))
    if not records:
        raise ValueError('No walk at a human speed')
    track*=.914/max(np.abs(track).max(),.2)
    wavfile.write(opt.output,rate,track)
    opt.output.with_suffix('.json').write_text(json.dumps(records,indent=2))
    print('Steps',len(records),'indoor',sum(int(q['indoor']) for q in records))


if __name__=='__main__':
    main()
