"""Original stereo score and synthetic campus ambience for the Xianlin traversal.

No samples, recognition data or field recordings. Render in the GIS venv.
Use the final cut list rather than hard-wiring the length of the picture.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

HZ = 48000
TAU = 2 * math.pi
# Concert D. D2 and the upper pentatonic series carry the opening figure.
SCALE = (0, 2, 4, 7, 9)


def degree(n):
    octave, step = divmod(n, 5)
    return 50 + octave * 12 + SCALE[step]


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def seconds(d):
    return np.arange(round(d * HZ), dtype=np.float32) / HZ


def smooth(x):
    s = np.clip(x, 0, 1)
    return s*s*(3 - 2*s)


def env(t, rise, fall):
    return smooth(t / rise) * smooth((t[-1] - t) / fall)


def panmix(dest, start, data, pan, gain=1):
    # Use centred square-law balance even for moving sources.
    s = round(start * HZ)
    i = max(0, -s)
    j = min(len(data), len(dest) - s)
    if j <= i:
        return
    x = data[i:j] * gain
    p = np.clip(pan, -.98, .98)
    if np.ndim(p):
        p = p[i:j]
    dest[s+i:s+j, 0] += x * np.sqrt(.5 - .5*p)
    dest[s+i:s+j, 1] += x * np.sqrt(.5 + .5*p)


def noise(rng, n, low, high):
    b = signal.butter(3, [low, high], fs=HZ, btype='bandpass', output='sos')
    x = signal.sosfilt(b, rng.standard_normal(n, dtype=np.float32)).astype(np.float32)
    return x / max(1e-6, x.std())


def felt(rng, note, velocity, bell=False):
    """Soft struck strings with stretched partials and beating unisons."""
    f = hz(note + rng.normal(0, .007))
    t = seconds(7.6 if note < 55 else 5.6)
    out = np.zeros_like(t)
    # Short felt impulse and the residual box resonance.
    h = round(.15*HZ)
    out[:h] = .035 * noise(rng, h, 250, 2100) * np.exp(-68*t[:h])
    phase = TAU*f*t
    for n, weight in enumerate((.85, .53, .28, .13, .071, .043, .027, .015), 1):
        harmonic = (1., 2.001, 2.76, 3.33, 4.021, 4.81, 5.68, 7.93)[n-1] if bell else n*math.sqrt(1 + .000115*n*n)
        decay = (.55 + .17*n + .00086*f) * (.66 if bell else 1)
        ph = phase * harmonic
        out += weight * ((.68 + .31*velocity) ** (n-1)) * np.exp(-decay*t) * (
            .67*np.sin(ph) + .33*np.sin(ph*1.00084 + .31*n))
    return velocity * env(t, .005 if bell else .013, .7) * out


def bow(rng, note, hold):
    """Small, diffuse ensemble. Bow noise modulates a three-voice vibrato."""
    t = seconds(hold + 2.2)
    out = np.zeros_like(t)
    for drift in (-.063, .011, .046):
        start = rng.uniform(0, TAU)
        ph = TAU*hz(note+drift)*t + start
        ph += (.07 + .14*smooth(t)) * np.sin(TAU*rng.uniform(4.65,5.3)*t + start)
        ph += .47*np.sin(TAU*rng.uniform(.21,.33)*t + start)
        out += np.sin(ph) + .35*np.sin(2*ph+.4) + .126*np.sin(3*ph+.8) + .056*np.sin(4*ph)
    return env(t, 1.85, 2.6) * (.34 + .047*np.cos(1.75*t)) * out


def chirp(rng, root, duration, curve):
    t = seconds(duration)
    s = t / t[-1]
    f = root * (1 + curve[0]*s + curve[1]*s*s + .014*np.sin(182*t))
    ph = TAU * np.cumsum(f/HZ, dtype=np.float64)
    return (env(t, .015, .045) * (np.sin(ph) + .14*np.sin(2*ph))).astype('f')


def wind(rng, dest, control):
    """Distant traffic, high leaves, low water and the fountain plume."""
    for chan in range(2):
        # Short overlapping bands keep memory bounded.
        for j in range(-6, math.ceil(len(dest)/HZ), 6):
            t = seconds(9)
            a = env(t, 3, 3)
            w, water, jets, street = [control(key, j+t) for key in ('outside','water','jets','street')]
            out = noise(rng, len(t), 50, 245)*(.0021 + .0026*w + .0041*street)
            out += noise(rng, len(t), 190, 640) * (.0007 + .0031*w + .0047*jets)
            gust = .72 + .18*np.sin(1.71*t + j*1.71) + .24*np.cos(3.8*t+j*3.8+chan)
            out += noise(rng, len(t), 1600, 7700) * (.00021 + .0022*w + .0032*water + .0042*jets) * gust
            out += noise(rng, len(t), 800, 2000) * water * (.003+.0019*np.cos(4.5*t+.6*chan))
            i, k = max(0,-j*HZ), min(len(t), len(dest)-j*HZ)
            dest[j*HZ+i:j*HZ+k, chan] += (out*a)[i:k]


def far_birds(rng, dest, control):
    j = 3.7
    while j < len(dest)/HZ:
        pan = rng.uniform(-.92,.92)
        weight = control('outside', j)*(1-control('night',j))*rng.uniform(.0033, .0109)
        if weight > .002:
            root = rng.uniform(1470, 3020)
            pattern = rng.choice((0,1,2))
            for ratio, sec, curve in (
                ((1,.18,(.56,-.52)),(.85,.09,(.13,.28)),(1,.25,(.75,-1))),
                ((1,.12,(-.21,.36)),(1.11,.11,(-.32,.35)),(1.16,.16,(-.42,.23))),
                ((1,.28,(.31,.031)),(1.18,.17,(-.25,-.13))),
            )[pattern]:
                panmix(dest, j, chirp(rng, root*ratio, sec, curve), pan, weight)
                j += sec + rng.uniform(.027, .13)
        j += rng.uniform(3, 9.5)


def train(rng, dest, when, velocity, lateral, level):
    t = seconds(15)
    # Doppler phase sampled from the slant range of each axle relative to camera.
    out = np.zeros_like(t)
    for car in range(6):
        s = t - 4 - car*22.8/abs(velocity)
        d = np.sqrt(lateral**2 + (velocity*s)**2)
        ph = TAU*(t - d/343)
        tone = np.sin(104*ph) + .38*np.sin(208*ph) + .21*np.sin(622*ph)
        axle = .37*noise(rng,len(t),75,620) + .113*noise(rng,len(t),810,6200)
        rhythm = .86 + .14*np.sin(ph*3.25)
        out += (axle*rhythm + tone*.12) * (lateral/d)**1.5
    panmix(dest, when-4, out*env(t,3,3), np.tanh(velocity*(t-7)/68), level)


def ambience(rng, dest, control):
    wind(rng, dest, control)
    far_birds(rng, dest, control)
    train(rng, dest, 4., 18, 24, .026)
    train(rng, dest, 11.3, -16., 10, .036)


def score(rng, dest, control):
    # Eight bars at 72 bpm. The reed-like line first appears at the steps,
    # recurs over the stacks in inversion, then resolves in the last exterior.
    beat = 60/72
    bar = beat*4
    length = len(dest) / HZ
    changes = [
        ((0, 3, 6), (-1, 2, 5), (-2, 1, 4), (-3, 0, 3),
         (-1, 2, 5), (0, 3, 6), (-3, 0, 4), (-2, 1, 5)),
        ((0, 3, 5), (1, 4, 6), (-1, 2, 4), (-3, 0, 2),
         (0, 3, 6), (-1, 2, 5), (-2, 1, 4), (0, 3, 5)),
        ((-3, 0, 2), (-1, 2, 5), (-2, 1, 3), (-1, 2, 5),
         (1, 4, 6), (-2, 1, 3), (-1, 2, 4), (0, 3, 5)),
    ]
    # Arc, descent, response. List entries give beat offset and scale degree.
    lines = (
        ((1,8), (2.5,9), (3,10), (5,12), (7,10), (8,8), (13,6), (14.5,8)),
        ((0,10), (1,9), (3,8), (4,6), (7.5,5), (10,8), (11,7), (14,5)),
        ((2,8), (4,10), (6.5,11), (7,12), (8.5,13), (11,11), (12,10), (15,8)),
        ((0,5), (2,8), (5,9), (6,10), (8,8), (9,7), (10.5,6), (12,5)),
    )
    def key(when, n, volume, ring=False):
        midi = degree(n)
        t = when + rng.normal(0, .014)
        pan = np.clip((midi-64)/50 + rng.normal(0,.044), -.6,.65)
        panmix(dest,t,felt(rng,midi,volume,ring),pan,rng.uniform(.91,1.04))
    # Avoid cutting an unresolved phrase at the end.
    bars = int((length - 7.2) / bar)
    for m in range(bars):
        t = m * bar + .74
        intensity = float(control('music', t))
        current = changes[(0,1,0,2,1)[(m//8)%5]][m%8]
        if m >= bars-2:
            current = (0, 3, 5) if m == bars-1 else (-2, 1, 3)
        r, fifth, color = current
        if m == 0 or m%4 or m%8 == 4 or intensity > .6:
            key(t, r-5, .060+.019*intensity)
        if (m%8 not in (3,7) or intensity>.55) and m < bars-1:
            pattern = (
                ((1.5, fifth), (2, color)), ((1, color), (3, fifth+5)),
                ((.5, fifth), (1, color), (2.5, color+5)), ((2.5, fifth),)
            )[(m//3+m)%4]
            for b,n in pattern:
                key(t+beat*b, n, .018+.018*intensity)
            if intensity>.63:
                key(t+beat*3.5, r+5, .023)
        # Leave air for birds, footsteps and water.
        if m%4 == 0 and m < bars-3 and m%12 != 8:
            line = lines[(m//4)%4]
            for j, (b,n) in enumerate(line):
                if j%3 and intensity < .33:
                    continue
                key(t+beat*b, n, (.045+.019*intensity)*(.77 if j%3 else 1))
                if j in (0,6) and intensity > .72:
                    key(t+beat*b+.044,n+5,.009,True)
        if m%2 == 0:
            for c, n in enumerate((r-5, fifth, color)):
                if c == 2 and intensity<.5:
                    continue
                panmix(dest,t-.62+.07*c,bow(rng, degree(n),bar*2),(-.16,.41,-.5)[c],.011+.011*intensity)
    for b,n in ((0,-5),(.55,0),(1,3),(2,5),(3,8),(4,10)):
        key(bars*bar+.7+b*beat,n,.048 if b<1 else .029,b==4)


def space(rng, dest):
    """Decaying stereo impulse and seven early room reflections."""
    t = seconds(3.45)
    for chan in range(2):
        filt = noise(rng, len(t), 130, 4900) * np.exp(-2.86*t) * env(t,.095,.29)
        filt *= .155 / np.linalg.norm(filt)
        for delay,w in ((.034,.1),(.058,.076),(.083,.073),(.121,.06),(.165,.044),(.198,.038),(.272,.03)):
            filt[round(HZ*(delay + rng.normal(0,.002)))] += w
        dest[:,chan] += signal.oaconvolve(dest[:,chan],filt,mode='full')[:len(dest)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('map', type=Path, help='Sound cue envelope CSV, one row per video frame')
    ap.add_argument('out', type=Path)
    ap.add_argument('--fps', type=int, default=24)
    ap.add_argument('--seed', type=int, default=15202)
    ap.add_argument('--solo', choices=('score','environment','mix'), default='mix')
    a = ap.parse_args()
    data = np.genfromtxt(a.map, delimiter=',',names=True)
    if a.fps <= 0 or HZ%a.fps or len(data) < 4*a.fps or not all(np.all(np.isfinite(data[k])) for k in data.dtype.names):
        raise ValueError('Use at least four seconds of finite envelope controls')
    def control(key, t):
        # Frames start at t=0. Smooth camera-dependent ambience through hard cuts.
        if key not in cache:
            w = np.hanning(2*a.fps+1)
            v = np.clip(data[key], 0., 1.)
            cache[key] = np.convolve(np.pad(v,a.fps,mode='edge'), w/w.sum(),mode='valid').astype('f')
        x = np.clip(t*a.fps, 0, len(data)-1)
        j = np.asarray(x, dtype='i')
        return cache[key][j]*(1-(x-j)) + cache[key][np.minimum(j+1,len(data)-1)]*(x-j)
    cache = {}
    out = np.zeros((len(data)*(HZ//a.fps),2), dtype='f')
    if a.solo != 'environment':
        score(np.random.default_rng(a.seed),out,control)
        space(np.random.default_rng(a.seed+1),out)
    if a.solo != 'score':
        ambience(np.random.default_rng(a.seed+2),out,control)
    fade = min(round(HZ*2.4),len(out)//2)
    out[:fade] *= smooth(np.linspace(0,1,fade))[:,None]
    out[-fade:] *= smooth(np.linspace(1,0,fade))[:,None]
    if not np.isfinite(out).all():
        raise ValueError('Invalid audio')
    peak = np.abs(out).max()
    if peak < .001:
        raise ValueError('Empty audio')
    out *= .87/peak
    wavfile.write(a.out, HZ, out)
    print(json.dumps(dict(samples=len(out), seconds=len(out)/HZ, sample_rate=HZ, channels=2,
                          mix=a.solo, seed=a.seed, rms=float(np.sqrt(np.mean(out*out))),
                          controls_sha256=hashlib.sha256(a.map.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main()
