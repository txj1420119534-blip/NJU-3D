"""Synthesised stereo after rain. No field recording or third-party samples."""
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile

def make(base,output):
    rate,sound=wavfile.read(base)
    dry=sound.astype(float)/32768
    if rate!=48000 or dry.shape!=(1824000,2):
        raise ValueError('Run campus3/sound.py to generate the underlying stereo wind and birds')
    t=np.arange(len(sound))/rate
    gust=.5+.33*np.sin(2.26*t)+.14*np.sin(.93*t)
    dry*=1+(.3*(gust-.5)*np.clip((27-t)/2,0,1))[:,None]
    mix=dry.copy()
    # Passing canopy. Impacts have two decaying modes and a soft diffuse tail.
    rng=np.random.default_rng(1917)
    for start,stop,count in ((.5,6.7,17),(15,24.5,17),(24.8,28.2,10)):
        for moment in rng.uniform(start,stop,count):
            k=int(moment*rate)
            tick=np.arange(int(.29*rate))/rate
            f=rng.uniform(430,1730)
            wave=np.sin(2*np.pi*f*(tick-.0012*np.exp(-tick*60)))
            wave+=.35*np.sin(2*np.pi*f*1.684*tick)
            wave*=np.minimum(1,tick*1240)*np.exp(-tick*rng.uniform(42,93))
            wave*=rng.uniform(.009,.058)
            pan=rng.uniform(.12,1.43)
            mix[k:k+len(tick)]+=wave[:,None]*np.array([np.cos(pan),np.sin(pan)])
    # Early reflections in the hall increase as the outdoor field falls away.
    room=np.clip((t-27.1)/1.5,0,1)
    for shift in [.014,.0247,.0304,.0421,.0482,.073,.114,.178]:
        k=int(shift*rate)
        mix[k:]+=(dry[:-k,::-1]*room[k:,None])*(.145*np.exp(-9*shift))
    if abs(mix).max()>.95:raise ValueError('Sound clipping')
    with output.open('xb') as out:wavfile.write(out,rate,np.int16(mix*32767))

if __name__=='__main__':
    import subprocess
    target=Path(sys.argv[1])
    path=target.with_name('base-03.wav')
    subprocess.run([sys.executable,'-I',Path(__file__).resolve().parents[1]/'campus3/sound.py',path],check=True)
    make(path,target)
